"""Configure and assemble the Nordic DK M36 Secure + Non-secure signed image."""

from hashlib import sha256
from pathlib import Path
import shutil
import struct
from tempfile import TemporaryDirectory

from .common import AdapterError, atomic_write_text, atomic_write_bytes_if_changed, run_checked
from .artifacts import generated_mapped_partition
from .host import resolve_toolchain_executable
from .signed_update_layout import (
    ALIGN, BOOT_HOOK, MAX_SECTORS, PRIMARY, REGIONS, SECTOR,
    prepare_platform, replace_once, size,
)


def support_path(platform):
    return platform / "variants/nu54dk/signed_update"


def imgtool(tools, *args):
    python = resolve_toolchain_executable(tools["toolchain_root"], "python")
    sdk = tools["ncs_root"]
    return run_checked(
        [python, sdk / "bootloader/mcuboot/scripts/imgtool.py", *args],
        cwd=sdk, environment=tools["environment"], capture=True,
    )


def prepare_uart_mcuboot(app, sdk):
    """Keep the UART upload policy in the build workspace for the pinned MCUboot."""
    source = sdk / "bootloader/mcuboot"
    relative = Path("boot/boot_serial/src/boot_serial.c")
    original = (source / relative).read_bytes()
    if sha256(original).hexdigest() != "a604d9b7163676eeff0284808c03329ba7f33033422fdb0acc2ca8234f7dce11":
        raise AdapterError("[NU54:E_M37_UART] MCUboot serial source differs from the pinned NCS 3.4.2 source")
    limit = size(REGIONS["slot1_partition"]) - SECTOR - size(PRIMARY["trailer"])
    policy = f"""    /* Validate writes before direct upload can open or erase a partition. */
    if (img_chunk_off == 0) {{
        if (img_num_tmp != 2 || img_size_tmp < {SECTOR}U ||
            img_size_tmp > {limit}U || img_chunk_len == 0 || img_chunk_len > img_size_tmp) {{
            goto out_invalid_data;
        }}
    }} else if ((img_num_tmp != UINT_MAX && img_num_tmp != 2) || img_num != 2 ||
               img_chunk_off > img_size || img_chunk_len == 0 || img_chunk_len > img_size - img_chunk_off) {{
        goto out_invalid_data;
    }}

"""
    marker = "    /* Use image number only from packet with offset == 0. */"
    try:
        guarded = replace_once(original.decode("utf-8"), marker, policy + marker)
        guarded = replace_once(guarded, "    uint32_t slot;\n    uint8_t image_index = 0;",
                               "    uint32_t slot = BOOT_NUM_SLOTS;\n    uint8_t image_index = 0;")
        guarded = replace_once(guarded, "set_image_state:\n    rc = boot_set_pending_multi(image_index, confirm);", """set_image_state:
    /* UART can request a test of the identified secondary image. */
    if (confirm || slot != BOOT_SLOT_SECONDARY) {
        rc = MGMT_ERR_EINVAL;
        goto out;
    }
    rc = boot_set_pending_multi(image_index, false);""")
        destination = app / "mcuboot-uart"
        if not destination.is_dir():
            with TemporaryDirectory(prefix="mcuboot-uart-", dir=app) as temporary:
                prepared = Path(temporary) / "mcuboot"
                shutil.copytree(source, prepared, ignore=shutil.ignore_patterns(".git"))
                (prepared / relative).write_text(guarded, encoding="utf-8")
                prepared.rename(destination)
        atomic_write_text(destination / relative, guarded)
    except (OSError, ValueError) as error:
        raise AdapterError(f"[NU54:E_M37_UART] MCUboot UART workspace preparation: {error}") from error
    return destination / "boot/zephyr"


def configure(app, platform, transport, key, tools):
    support = support_path(platform)
    module = app / "trusted-firmware-m"
    if not module.is_dir():
        addresses = {
            "M36_STORE_START": REGIONS["arduino_fs_partition"][0],
            "M36_STORE_END": REGIONS["storage_partition"][1],
            "M36_SLOT1_START": REGIONS["slot1_partition"][0],
            "M36_SLOT1_END": REGIONS["slot1_partition"][1],
            "M36_SECTOR_BYTES": SECTOR,
            "M36_TRAILER_BYTES": size(PRIMARY["trailer"]),
        }
        try:
            with TemporaryDirectory(prefix="tfm-", dir=app) as tmp:
                prepared = prepare_platform(tools["ncs_root"], Path(tmp), addresses)
                if transport == "ble":
                    hook = prepared / BOOT_HOOK
                    for name in ("ble_update_request.h", "secure_ble_update.h", "secure_ble_platform.h"):
                        shutil.copyfile(support / name, hook.parent / name)
                    hook.write_text(replace_once(
                        hook.read_text(), '#include "uart_stdout.h"',
                        '#include "uart_stdout.h"\n#include "secure_ble_platform.h"',
                    ))
                    with (prepared / "secure_fw/CMakeLists.txt").open("a") as cmake:
                        cmake.write('\ntarget_link_options(tfm_s PRIVATE "LINKER:--wrap=tfm_platform_hal_ioctl")\n')
                prepared.rename(module)
        except (OSError, ValueError) as error:
            raise AdapterError(f"[NU54:E_M36_TFM] TF-M workspace preparation: {error}") from error

    atomic_write_bytes_if_changed(app / "sysbuild.cmake", (support / "sysbuild.cmake").read_bytes())
    public_key = app / "mcuboot-public.pem"
    public_pem = imgtool(tools, "getpub", "--encoding", "pem", "--key", key).stdout
    from cryptography.hazmat.primitives.asymmetric import ec
    from cryptography.hazmat.primitives.serialization import load_pem_public_key

    public = load_pem_public_key(public_pem)
    if not isinstance(public, ec.EllipticCurvePublicKey) or not isinstance(public.curve, ec.SECP256R1):
        raise AdapterError("[NU54:E_M36_KEY] MCUboot requires an ECDSA P-256 private signing key")
    atomic_write_bytes_if_changed(public_key, public_pem)
    boot_key_conf = app / "mcuboot-key.conf"
    atomic_write_text(boot_key_conf, f'CONFIG_BOOT_SIGNATURE_KEY_FILE="{public_key.as_posix()}"\n')

    conf = [support / "mcuboot.conf", boot_key_conf]
    overlays = [support / "mcuboot.overlay"]
    if transport == "uart":
        conf.append(support / "mcuboot_uart.conf")
        overlays.append(support / "mcuboot_uart.overlay")
    elif transport == "spi_nor":
        conf.append(support / "mcuboot_external.conf")
        overlays.append(support / "mcuboot_external.overlay")
    flags = [
        f"-DEXTRA_ZEPHYR_MODULES={platform.as_posix()};{module.as_posix()}",
        "-Dmcuboot_EXTRA_CONF_FILE=" + ";".join(path.as_posix() for path in conf),
        "-Dmcuboot_DTC_OVERLAY_FILE=" + ";".join(path.as_posix() for path in overlays),
    ]
    if transport == "spi_nor":
        flags.append(f"-Dmcuboot_EXTRA_ZEPHYR_MODULES={(support / 'external_stage').as_posix()}")
    if transport == "uart":
        uart_boot = prepare_uart_mcuboot(app, tools["ncs_root"])
        flags.append(f"-DNUCODE_UART_MCUBOOT_SOURCE={uart_boot.as_posix()}")
    return flags


def validate_configuration(output, boot, transport, memory_layout):
    devicetree = (output / "zephyr.dts").read_text(encoding="utf-8")
    for label in ("arduino_fs_partition", "storage_partition"):
        region = REGIONS[label]
        if generated_mapped_partition(devicetree, label) != (region[0], size(region)):
            raise AdapterError(f"[NU54:E_M36_CONFIG] Unexpected storage partition: {label}")
    ns = set((output / ".config").read_text().splitlines())
    boot = set((boot / ".config").read_text().splitlines())
    required_ns = {
        "CONFIG_NUCODE_ARDUINO_TFM_NS=y", "CONFIG_BUILD_WITH_TFM=y",
        "CONFIG_TRUSTED_EXECUTION_NONSECURE=y",
        "# CONFIG_BOOTLOADER_MCUBOOT is not set",
        "# CONFIG_PARTITION_MANAGER_ENABLED is not set",
    }
    required_boot = {
        "CONFIG_BOOT_SWAP_USING_OFFSET=y", "CONFIG_BOOT_MAX_IMG_SECTORS=160",
        "CONFIG_BOOT_SIGNATURE_TYPE_ECDSA_P256=y", "CONFIG_BOOT_VALIDATE_SLOT0=y",
        "CONFIG_MCUBOOT_DOWNGRADE_PREVENTION=y", "CONFIG_MCUBOOT_DOWNGRADE_PREVENTION_SECURITY_COUNTER=y",
    }
    if (
        not required_ns <= ns or not required_boot <= boot
        or memory_layout["code_partition"] != "slot0_ns_partition"
        or (memory_layout["flash_origin"], memory_layout["flash_end"]) != PRIMARY["nonsecure"]
        or ("CONFIG_BT=y" in ns) != (transport == "ble")
        or (transport == "ble" and "CONFIG_SETTINGS_ZMS=y" not in ns)
        or ("CONFIG_NUCODE_ARDUINO_TFM_DFU_BLE=y" in ns) != (transport == "ble")
        or ("CONFIG_MCUBOOT_SERIAL=y" in boot) != (transport == "uart")
        or ("CONFIG_MCUBOOT_SERIAL_DIRECT_IMAGE_UPLOAD=y" in boot) != (transport == "uart")
        or "CONFIG_SPI_NOR=y" in ns
        or ("CONFIG_SPI_NOR=y" in boot) != (transport == "spi_nor")
        or ("CONFIG_BOOT_GO_HOOKS=y" in boot) != (transport == "spi_nor")
    ):
        raise AdapterError("[NU54:E_M36_CONFIG] Link region or selected transport differs from the M36 contract")


def read_image(path, region, *, vector=None):
    from intelhex import IntelHex

    image = IntelHex(str(path))
    ranges = image.segments()
    low, high = region
    if not ranges or ranges[0][0] != low or any(
        not low <= start < end <= high for start, end in ranges
    ):
        raise AdapterError(f"[NU54:E_M36_IMAGE] Out of range: {path.name}")
    if vector is not None:
        stack, handler = struct.unpack("<II", image.tobinarray(start=low, size=8))
        if not (vector[0] < stack <= vector[1] and handler & 1 and low <= handler & ~1 < high):
            raise AdapterError(f"[NU54:E_M36_IMAGE] Invalid vector table: {path.name}")
    image.start_addr = None
    return image


def signed_length(data):
    if len(data) < 16:
        raise AdapterError("[NU54:E_M36_IMAGE] Truncated signed image header")
    magic, _, header, protected, payload = struct.unpack_from("<IIHHI", data)
    tlv_offset = header + payload + protected
    limit = size(REGIONS["slot0_partition"]) - size(PRIMARY["trailer"])
    if magic != 0x96F3B83D or header != SECTOR or tlv_offset + 4 > min(len(data), limit):
        raise AdapterError("[NU54:E_M36_IMAGE] Invalid signed image header")
    tag, length = struct.unpack_from("<HH", data, tlv_offset)
    if tag != 0x6907 or length < 4 or tlv_offset + length > min(len(data), limit):
        raise AdapterError("[NU54:E_M36_IMAGE] Invalid signed image TLV")
    return tlv_offset + length


def image_paths(output, boot):
    secure = output.parent / "tfm/bin"
    return {
        "elf": output / "zephyr.elf",
        "hex": output / "m36-install.hex",
        "bin": output / "m36-update.bin",
        "map": output / "zephyr.map",
        "boot.hex": boot / "zephyr.hex",
        "secure.elf": secure / "tfm_s.axf",
        "secure.hex": secure / "tfm_s.hex",
        "nonsecure.hex": output / "zephyr.hex",
        "update.bin": output / "m36-update.bin",
    }


def install_image(paths, update, trailer):
    boot = read_image(paths["boot.hex"], REGIONS["boot_partition"])
    boot.frombytes(update, offset=PRIMARY["header"][0])
    boot.frombytes(trailer, offset=PRIMARY["trailer"][0])
    magic = bytes.fromhex("10002de15d29410b8d77679c110f1f8a")
    if (
        len(trailer) != size(PRIMARY["trailer"])
        or trailer[-2 * ALIGN] != 1 or bytes(trailer[-ALIGN:]) != magic
    ):
        raise AdapterError("[NU54:E_M36_IMAGE] Missing confirmed primary slot trailer")
    return boot


def assemble(output, boot, app, key, tools, *, security_counter):
    paths = image_paths(output, boot)
    secure = read_image(paths["secure.hex"], PRIMARY["secure"], vector=(0x20000000, 0x20020000))
    nonsecure = read_image(paths["nonsecure.hex"], PRIMARY["nonsecure"], vector=(0x20020000, 0x20040000))
    secure.merge(nonsecure)
    with TemporaryDirectory(prefix="m36-sign-", dir=output) as tmp:
        payload = Path(tmp) / "combined-payload.bin"
        payload.write_bytes(secure.tobinarray(start=PRIMARY["secure"][0], end=nonsecure.maxaddr()))
        signed = Path(tmp) / "combined-signed.bin"
        imgtool(
            tools, "sign", "--key", key, "--version", "0.8.0+0",
            "--security-counter", str(security_counter), "--header-size", str(SECTOR), "--pad-header",
            "--align", str(ALIGN), "--max-align", str(ALIGN), "--max-sectors", str(MAX_SECTORS),
            "--slot-size", str(size(REGIONS["slot0_partition"])), "--pad", "--confirm",
            payload, signed,
        )
        imgtool(tools, "verify", "--key", app / "mcuboot-public.pem", signed)
        data = signed.read_bytes()
    if len(data) != size(REGIONS["slot0_partition"]):
        raise AdapterError("[NU54:E_M36_IMAGE] Signed slot size differs from layout")
    used = signed_length(data)
    update = data[:used] + b"\xff" * (-used % 4)
    trailer = data[-size(PRIMARY["trailer"]):]
    image = install_image(paths, update, trailer)
    image.write_hex_file(str(paths["hex"]))
    atomic_write_bytes_if_changed(paths["update.bin"], update)
    return paths


def validate_install(output, boot, transport, memory_layout):
    from intelhex import IntelHex

    validate_configuration(output, boot, transport, memory_layout)
    paths = image_paths(output, boot)
    update = paths["update.bin"].read_bytes()
    used = signed_length(update)
    if update[used:] != b"\xff" * (-used % 4):
        raise AdapterError("[NU54:E_M36_IMAGE] Invalid update padding")

    image = IntelHex(str(paths["hex"]))
    trailer = image.tobinarray(start=PRIMARY["trailer"][0], size=size(PRIMARY["trailer"]))
    expected = install_image(paths, update, trailer)
    if image.segments() != expected.segments() or any(
        image.tobinarray(start=start, end=end - 1) != expected.tobinarray(start=start, end=end - 1)
        for start, end in expected.segments()
    ):
        raise AdapterError("[NU54:E_M36_IMAGE] Installation HEX differs from bootloader or signed image")
    return paths
