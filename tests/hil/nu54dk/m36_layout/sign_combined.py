#!/usr/bin/env python3
"""Link the resolved TF-M/Zephyr payloads into one MCUboot signing envelope."""

import argparse
from hashlib import sha256
from pathlib import Path
import json
import struct
import subprocess
import sys

from intelhex import IntelHex

from validate_layout import ALIGN, MAX_SECTORS, PRIMARY, REGIONS, SECTOR, require, size


def read_image(path, region, stack_range):
    image = IntelHex(str(path))
    start, end = PRIMARY[region]
    require(image.segments() and image.minaddr() == start, f'{region} starts outside its link range')
    require(image.maxaddr() < end, f'{region} image exceeds its link range')
    stack, handler = struct.unpack('<II', bytes(image.tobinarray(start=start, size=8)))
    require(stack_range[0] < stack <= stack_range[1] and handler & 1 and start <= handler & ~1 < end,
            f'{region} vector table addresses invalid')
    return image, {'sha256': sha256(path.read_bytes()).hexdigest(),
                   'segments': [[hex(a), hex(b)] for a, b in image.segments()],
                   'stack': hex(stack), 'reset': hex(handler)}


def signed_length(data):
    magic, _, header, protected, payload = struct.unpack_from('<IIHHI', data)
    require(magic == 0x96f3b83d and header == size(PRIMARY['header']), 'Bad MCUboot header')
    tlv_start = header + payload + protected
    tlv_magic, tlv_size = struct.unpack_from('<HH', data, tlv_start)
    require(tlv_magic == 0x6907 and tlv_size >= 4, 'Missing unprotected MCUboot TLVs')
    return tlv_start + tlv_size


def sign(sdk, build, key, result, trial, fs_ble=False, kmu=False,
         settings_cut=False, settings_valid_cut=False, swap_cut=False, confirm_cut=False,
         ble_update=False, uart_update=False, external_update=False):
    result.mkdir(parents=True, exist_ok=True)
    config = (build / 'zephyr/.config').read_text().splitlines()
    require('CONFIG_SETTINGS_ZMS=y' in config, 'Non-secure fixture must read the existing ZMS format')
    if fs_ble:
        require('CONFIG_FILE_SYSTEM_LITTLEFS=y' in config, 'LittleFS fixture is missing its filesystem')
    if (fs_ble or settings_cut or settings_valid_cut or swap_cut or confirm_cut or
            ble_update or uart_update or external_update):
        for option in ('CONFIG_BT_SETTINGS=y', '# CONFIG_BT_SMP_SC_PAIR_ONLY is not set',
                       '# CONFIG_BT_SIGNING is not set', '# CONFIG_BT_KEYS_OVERWRITE_OLDEST is not set',
                       'CONFIG_BT_SMP_APP_PAIRING_ACCEPT=y'):
            require(option in config, f'BLE fixture is missing {option}')
    if kmu:
        for option in ('CONFIG_M36_KMU_HIL=y', 'CONFIG_BUILD_WITH_TFM=y',
                       'CONFIG_TFM_PARTITION_CRYPTO=y', 'CONFIG_PSA_NEED_CRACEN_KMU_DRIVER=y',
                       'CONFIG_PSA_NEED_CRACEN_GCM_AES=y', 'CONFIG_TFM_CRYPTO_KEY_MODULE_ENABLED=y',
                       'CONFIG_TFM_CRYPTO_AEAD_MODULE_ENABLED=y'):
            require(option in config, f'KMU fixture is missing {option}')
    secure, secure_info = read_image(build / 'tfm/bin/tfm_s.hex', 'secure', (0x20000000, 0x20020000))
    nonsecure, ns_info = read_image(build / 'zephyr/zephyr.hex', 'nonsecure', (0x20020000, 0x20040000))
    role = 'trial' if trial else 'baseline'
    for label, image in [('S', secure), ('NS', nonsecure)]:
        require(f'M36 {label} image={role}'.encode() in bytes(image.tobinarray()),
                f'{label} image was built for the wrong M36 boot role')
    secure_bytes = bytes(secure.tobinarray())
    for marker, selected in ((b'M36 S STAGE_CUT_READY', settings_cut),
                             (b'M36 S STAGE_VALID_CUT_READY', settings_valid_cut)):
        require((marker in secure_bytes) == (selected and trial),
                f'Unexpected Settings copy checkpoint {marker.decode()}')
    require((b'M36 S CONFIRM_WRITTEN' in secure_bytes) == (confirm_cut and trial),
            'Unexpected Secure confirmation fixture')
    require((b'M36 NS CONFIRM_WAIT' in bytes(nonsecure.tobinarray())) == (confirm_cut and trial),
            'Unexpected Non-secure confirmation fixture')
    require((b'M36 S BLE_UPDATE_ARMED' in secure_bytes) == (ble_update and not trial),
            'Unexpected Secure BLE update fixture')
    require(('CONFIG_M36_BLE_UPDATE=y' in config) == (ble_update and not trial),
            'Unexpected Non-secure BLE update fixture')
    secure.start_addr = None
    nonsecure.start_addr = None
    secure.merge(nonsecure, overlap='error')
    payload = result / 'combined-payload.bin'
    payload.write_bytes(bytes(secure.tobinarray(start=PRIMARY['secure'][0], end=nonsecure.maxaddr())))
    tool = [sys.executable, str(sdk / 'bootloader/mcuboot/scripts/imgtool.py')]
    variants = (True, fs_ble, kmu, settings_cut, settings_valid_cut, swap_cut, confirm_cut,
                ble_update, uart_update, external_update)
    minor = max(version for version, selected in enumerate(variants) if selected)
    version = f'2.{minor}.{int(trial)}+0'
    signed = result / 'combined.signed.bin'
    slot_bytes = size(REGIONS['slot0_partition'])
    command = tool + ['sign', '--key', str(key), '--version', version, '--security-counter', '1',
                      '--header-size', str(SECTOR), '--pad-header', '--align', str(ALIGN),
                      '--max-align', str(ALIGN), '--max-sectors', str(MAX_SECTORS),
                      '--slot-size', str(slot_bytes), '--pad']
    if not trial:
        command.append('--confirm')
    subprocess.run(command + [str(payload), str(signed)], check=True)
    subprocess.run(tool + ['verify', '--key', str(key), str(signed)], check=True)

    data = signed.read_bytes()
    used = signed_length(data)
    trailer = size(PRIMARY['trailer'])
    require(len(data) == slot_bytes and used <= slot_bytes - trailer, 'Signed image or trailer exceeds slot')
    require(data[-2 * ALIGN] == (255 if trial else 1), 'Unexpected image confirmation byte')

    image = IntelHex()
    slot = REGIONS['slot1_partition'] if trial else REGIONS['slot0_partition']
    address = slot[0] + SECTOR if trial else slot[0]
    image.frombytes(data[:used], offset=address)
    image.frombytes(data[-trailer:], offset=slot[1] - trailer)
    if trial:
        image.frombytes(b'\xff' * SECTOR, offset=slot[0])
    flash = result / 'combined.slot.hex'
    image.write_hex_file(flash)
    info = {
        'version': version, 'trial_unconfirmed': trial, 'secure': secure_info, 'nonsecure': ns_info,
        'signed_file_sha256': sha256(data).hexdigest(), 'used_signed_bytes': used,
        'signed_span_sha256': sha256(data[:used]).hexdigest(), 'offset': hex(address),
        'programmed_hex_sha256': sha256(flash.read_bytes()).hexdigest(),
        'programmed_segments': [[hex(a), hex(b)] for a, b in image.segments()],
    }
    (result / 'image.json').write_text(json.dumps(info, indent=2) + '\n')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('sdk', 'build', 'key', 'result'):
        parser.add_argument(f'--{name}', type=Path, required=True)
    parser.add_argument('--trial', action='store_true')
    variant = parser.add_mutually_exclusive_group()
    variant.add_argument('--fs-ble', action='store_true')
    variant.add_argument('--kmu', action='store_true')
    variant.add_argument('--settings-cut', action='store_true')
    variant.add_argument('--settings-valid-cut', action='store_true')
    variant.add_argument('--swap-cut', action='store_true')
    variant.add_argument('--confirm-cut', action='store_true')
    variant.add_argument('--ble-update', action='store_true')
    variant.add_argument('--uart-update', action='store_true')
    variant.add_argument('--external-update', action='store_true')
    args = parser.parse_args()
    try:
        sign(args.sdk, args.build, args.key, args.result, args.trial,
             args.fs_ble, args.kmu, args.settings_cut, args.settings_valid_cut,
             args.swap_cut, args.confirm_cut, args.ble_update, args.uart_update, args.external_update)
    except (ValueError, OSError, subprocess.CalledProcessError) as error:
        parser.exit(1, f'M36 signing failed: {error}\n')


if __name__ == '__main__':
    main()
