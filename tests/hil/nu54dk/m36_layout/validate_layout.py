#!/usr/bin/env python3
"""Verify the Nordic DK M36 address and signing budget without flashing a device."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory

from intelhex import IntelHex


SECTOR = 0x1000
ALIGN = 16
MAX_SECTORS = 160
RRAM_END = 0x17D000
REGIONS = {
    "boot_partition": (0x000000, 0x00F800),
    "tfm_ps_partition": (0x010000, 0x014000),
    "tfm_its_partition": (0x014000, 0x018000),
    "tfm_otp_partition": (0x018000, 0x01A000),
    "slot0_partition": (0x01A000, 0x0B8000),
    "slot1_partition": (0x0B8000, 0x157000),
    "migration_partition": (0x157000, 0x16C000),
    "arduino_fs_partition": (0x16C000, 0x174000),
    "storage_partition": (0x174000, RRAM_END),
}
PRIMARY = {
    "header": (0x01A000, 0x01B000),
    "secure": (0x01B000, 0x03A000),
    "nonsecure": (0x03A000, 0x0B5000),
    "tlv_budget": (0x0B5000, 0x0B6000),
    "trailer": (0x0B6000, 0x0B8000),
}
STAGING = {
    "journal_a": (0x157000, 0x158000),
    "journal_b": (0x158000, 0x159000),
    "littlefs_copy": (0x159000, 0x161000),
    "settings_copy": (0x161000, 0x16A000),
    "manifest_and_metadata": (0x16A000, 0x16C000),
}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def size(interval):
    return interval[1] - interval[0]


def ranges(items):
    return {name: [hex(start), hex(end)] for name, (start, end) in items.items()}


def reg_addresses(dts, node_pattern):
    pattern = rf"{node_pattern}\s*\{{[^{{}}]*?reg\s*=\s*<\s*(0x[0-9a-f]+)\s+(0x[0-9a-f]+)\s*>"
    match = re.search(pattern, dts, re.I)
    require(match is not None, f"Missing numeric reg for {node_pattern}")
    start, length = (int(field, 16) for field in match.groups())
    return start, start + length


def partition(dts, label):
    return reg_addresses(dts, rf"\b{label}:\s*partition@[0-9a-f]+")


def cover(items, interval):
    cursor, end = interval
    for start, stop in sorted(items):
        require(start == cursor and stop > start, f"Layout gap or overlap at {hex(cursor)}")
        cursor = stop
    require(cursor == end, f"Layout ended at {hex(cursor)}, expected {hex(end)}")


def verify_geometry(dts, legacy_dts, stock_dts):
    actual = {label: partition(dts, label) for label in REGIONS}
    require(actual == REGIONS, "Generated MCUboot partitions differ from the M36 contract")
    rram_node = r"cpuapp_rram:\s*rram@0"
    rram = re.search(rf"{rram_node}\s*\{{([^{{}}]*?)\bpartitions\s*\{{", dts)
    require(rram is not None, "Missing CPUAPP RRAM node")
    require(reg_addresses(dts, rram_node) == (0, RRAM_END), "RRAM size changed")
    require(re.search(r"erase-block-size\s*=\s*<\s*0x1000\s*>", rram[1]), "Wrong erase block size")
    require(re.search(r"write-block-size\s*=\s*<\s*0x10\s*>", rram[1]), "Wrong write block size")
    require("zephyr,code-partition = &boot_partition;" in dts, "Wrong MCUboot code partition")
    boot_gap = actual['boot_partition'][1], 0x010000
    cover([*actual.values(), boot_gap], (0, RRAM_END))
    for label, interval in actual.items():
        if label != 'boot_partition':
            require(all(address % SECTOR == 0 for address in interval), f"Unaligned {label}")
    cover(PRIMARY.values(), actual['slot0_partition'])
    cover(STAGING.values(), actual['migration_partition'])

    primary_slot = actual['slot0_partition']
    secondary_slot = actual['slot1_partition']
    secondary_data = secondary_slot[0] + SECTOR
    trailer_bytes = size(PRIMARY['trailer'])
    require(size(secondary_slot) == size(primary_slot) + SECTOR, "Wrong offset swap slot size")
    require(size(secondary_slot) // SECTOR <= MAX_SECTORS, "MCUboot sector table too small")
    # The pinned imgtool reserves three entries per sector even in offset mode.
    runtime_trailer = MAX_SECTORS * 2 * ALIGN + 6 * ALIGN
    imgtool_trailer = MAX_SECTORS * 3 * ALIGN + 5 * ALIGN
    require(max(runtime_trailer, imgtool_trailer) <= trailer_bytes, "Swap trailer does not fit")

    for label, copy in [('arduino_fs_partition', 'littlefs_copy'), ('storage_partition', 'settings_copy')]:
        require(partition(legacy_dts, label) == actual[label], f"Moved existing {label}")
        require(size(STAGING[copy]) == size(actual[label]), f"Wrong backup capacity for {label}")
    stock_app = partition(stock_dts, 'slot0_ns_partition')
    stock_overlaps = {
        label: max(0, min(stock_app[1], actual[label][1]) - max(stock_app[0], actual[label][0]))
        for label in ('arduino_fs_partition', 'storage_partition')
    }
    require(stock_overlaps == {'arduino_fs_partition': 32768, 'storage_partition': 4096},
            "Unexpected SDK /ns storage overlap")
    return {
        "rram_bytes": RRAM_END,
        "erase_block_bytes": SECTOR,
        "write_block_bytes": ALIGN,
        "partitions_end_exclusive": ranges(actual),
        "boot_gap_end_exclusive": [hex(x) for x in boot_gap],
        "primary_components_end_exclusive": ranges(PRIMARY),
        "secondary_components_end_exclusive": ranges({
            'offset_swap_work_sector': (secondary_slot[0], secondary_data),
            'signed_image': (secondary_data, secondary_slot[1] - trailer_bytes),
            'trailer': (secondary_slot[1] - trailer_bytes, secondary_slot[1]),
        }),
        "staging_components_end_exclusive": ranges(STAGING),
        "max_signed_bytes_with_header_tlvs": PRIMARY['trailer'][0] - primary_slot[0],
        "runtime_trailer_bound_bytes": runtime_trailer,
        "imgtool_trailer_bound_bytes": imgtool_trailer,
        "reserved_trailer_bytes_per_slot": trailer_bytes,
        "stock_ns_overlap_bytes": stock_overlaps,
    }


def check_boot(config, boot_hex):
    for choice in ('FPROTECT=y', 'BOOT_SWAP_USING_OFFSET=y', 'BOOT_MAX_IMG_SECTORS=160',
                   'MCUBOOT_BOOT_MAX_ALIGN=16', 'BOOT_SIGNATURE_TYPE_ECDSA_P256=y',
                   'BOOT_VALIDATE_SLOT0=y'):
        require(f"CONFIG_{choice}" in config.splitlines(), f"Missing MCUboot setting {choice}")
    require('CONFIG_BOOT_ENCRYPT_IMAGE=y' not in config.splitlines(), "Encrypted fixture image")
    lo, hi = REGIONS['boot_partition']
    segments = IntelHex(str(boot_hex)).segments()
    require(segments and all(lo <= start < end <= hi for start, end in segments),
            "MCUboot HEX writes outside its 62 KiB partition")
    return {"hex_sha256": sha256(boot_hex.read_bytes()).hexdigest(),
            "hex_segments_end_exclusive": [[hex(a), hex(b)] for a, b in segments],
            "unused_bytes_after_last_hex_record": hi - max(end for _, end in segments)}


def run_imgtool(tool, *args):
    return subprocess.run([sys.executable, str(tool), *map(str, args)],
                          capture_output=True, text=True, check=False)


def check_signing(mcuboot, max_signed_bytes):
    tool = mcuboot / 'scripts/imgtool.py'
    key = mcuboot / 'root-ec-p256.pem'
    with TemporaryDirectory(prefix='m36-imgtool-') as directory:
        work = Path(directory)
        payload, signed, tampered = (work / name for name in ('payload.bin', 'signed.bin', 'tampered.bin'))
        payload_bytes = size(PRIMARY['secure']) + size(PRIMARY['nonsecure'])
        payload.write_bytes(b'\xa5' * payload_bytes)
        args = ('sign', '--key', key, '--version', '1.0.0+1', '--security-counter', '1',
                '--header-size', hex(SECTOR), '--pad-header', '--align', ALIGN, '--max-align', ALIGN,
                '--max-sectors', MAX_SECTORS, '--slot-size', hex(size(REGIONS['slot0_partition'])))
        result = run_imgtool(tool, *args, payload, signed)
        require(result.returncode == 0, result.stderr or result.stdout)
        blob = signed.read_bytes()
        require(SECTOR + payload_bytes < len(blob) <= max_signed_bytes, "Signed TLVs exceed their budget")
        result = run_imgtool(tool, 'verify', '--key', key, signed)
        require(result.returncode == 0, result.stderr or result.stdout)
        corrupted = bytearray(blob)
        corrupted[SECTOR] ^= 1
        tampered.write_bytes(corrupted)
        require(run_imgtool(tool, 'verify', '--key', key, tampered).returncode != 0,
                "imgtool verified a changed payload")
        payload.write_bytes(b'\xa5' * max_signed_bytes)
        rejected = run_imgtool(tool, *args, payload, work / 'oversized.bin')
        require(rejected.returncode != 0 and 'exceeds requested size' in rejected.stderr,
                f"Expected imgtool size rejection, got: {rejected.stderr}")
        return {"synthetic_payload_bytes": payload_bytes, "signed_bytes": len(blob),
                "signed_sha256": sha256(blob).hexdigest(), "signature": "PASS",
                "changed_payload": "REJECTED", "oversize": "REJECTED"}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--sdk', type=Path, required=True)
    parser.add_argument('--boot-build', type=Path, required=True)
    parser.add_argument('--stock-ns-build', type=Path, required=True)
    parser.add_argument('--report', type=Path, required=True)
    args = parser.parse_args()
    repo = Path(__file__).resolve().parents[4]
    zephyr = args.boot_build / 'zephyr'
    stock = args.stock_ns_build / 'zephyr'
    legacy = repo / 'dts/nucode/nu54dk-arduino-storage.dtsi'
    try:
        geometry = verify_geometry((zephyr / 'zephyr.dts').read_text(), legacy.read_text(),
                                   (stock / 'zephyr.dts').read_text())
        report = {
            'scope': 'Nordic nRF54L15 DK M36 standalone MCUboot build and host checks',
            'geometry': geometry,
            'mcuboot': check_boot((zephyr / '.config').read_text(), zephyr / 'zephyr.hex'),
            'imgtool': check_signing(args.sdk / 'bootloader/mcuboot', geometry['max_signed_bytes_with_header_tlvs']),
            'hardware_runtime': 'NOT_RUN',
        }
        args.report.write_text(json.dumps(report, indent=2) + '\n')
    except (ValueError, OSError) as error:
        parser.exit(1, f'M36 layout check failed: {error}\n')
    print('M36_LAYOUT_PASS', args.report)


if __name__ == '__main__':
    main()
