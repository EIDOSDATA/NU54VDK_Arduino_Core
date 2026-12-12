#!/usr/bin/env python3
"""! @brief M42의 Matter 저장 배치를 Arduino 보드 정의로 빌드하고 결과를 비교합니다.
@details Windows x64와 NCS 3.4.2 전용입니다. SDK·보드 소스 변경과 장치 접근은 하지 않습니다.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import lzma
import os
from pathlib import Path
import re
import struct
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[2]
BOARD = ROOT / "board_package/NU54DK_Zephyr_DTS"
TARGET = "nrf54l15dk/nrf54l15/cpuapp/nu54dk"
DK = "nrf54l15dk_nrf54l15_cpuapp"
KIB = 1024
PAGE = 4096
ALIGN = 16
SAMPLES = {"t": "template", "l": "light_bulb"}
SLOTS_KIB = {"ext": (1360, 1360), "zip": (864, 496), "off": (676, 680)}
CASES = tuple(key + mode for mode in SLOTS_KIB for key in SAMPLES)
MODES = {"off": "SWAP_USING_OFFSET", "ext": "SWAP_USING_MOVE", "zip": "OVERWRITE_ONLY"}


def require(condition: bool, reason: str) -> None:
    """! @brief 조건을 만족하지 못한 결과를 성공으로 기록하지 않습니다."""
    if not condition:
        raise ValueError(reason)


def digest(path: Path) -> str:
    """! @brief 파일의 바이트 단위 해시를 구합니다."""
    return hashlib.sha256(path.read_bytes()).hexdigest()


def partition(node: str, addr: int, size: int, label: str) -> str:
    """! @brief RRAM 파티션의 바이트 주소와 KiB 크기를 DTS로 변환합니다."""
    return f'''        {node}_partition: partition@{addr:x} {{
            compatible = "zephyr,mapped-partition";
            label = "{label}";
            reg = <0x{addr:x} 0x{size*1024:x}>;
        }};
'''


def layout(mode: str, sdk: Path) -> str:
    """! @brief 공통 파티션을 만듭니다. 외장 시험에만 SDK의 Nordic DK SPI00 정의를 사용합니다."""
    first, second = SLOTS_KIB[mode]
    result = ""
    if mode == "ext":
        src = sdk / "zephyr/boards/nordic/nrf54l15dk/nrf54l_05_10_15_cpuapp_common.dtsi"
        spi = re.search(r"^&spi00 \{.*?^\};", src.read_text(encoding="utf-8"), re.M | re.S)
        if spi is None or "mx25r64:" not in spi[0]:
            raise ValueError("고정 SDK에서 Nordic DK의 SPI00과 MX25R64 정의를 찾지 못했습니다.")
        result += spi[0] + "\n"
        result += '''/ { chosen { nordic,pm-ext-flash = &mx25r64; }; };
&mx25r64 {
    partitions {
        compatible = "fixed-partitions";
        #address-cells = <1>;
        #size-cells = <1>;
        slot1_partition: partition@0 {
            label = "image-1";
            reg = <0x0 @slot1_size@>;
        };
    };
};
'''
        result = result.replace("@slot1_size@", hex(second * KIB))
    result += '''
&cpuapp_rram {
    /delete-node/ partitions;
    partitions {
        compatible = "fixed-partitions";
        #address-cells = <1>;
        #size-cells = <1>;
'''
    result += partition("boot", 0, 52, "mcuboot")
    result += partition("slot0", 0xd000, first, "image-0")
    if mode != "ext":
        result += partition("slot1", 0xd000 + first * KIB, second, "image-1")
    result += partition("factory_data", 0x161000, 4, "factory-data")
    result += partition("storage", 0x162000, 40, "storage")
    return result + "    };\n};\n"


def overlays(case: str, sdk: Path) -> dict[str, str]:
    """! @brief 조명에 기존 PWM20 채널을 연결하고 양쪽 이미지에 같은 메모리 배치를 적용합니다."""
    common = layout(case[1:], sdk)
    alias = "pwm-led1 = &pwm_led1;" if case[0] == "l" else ""
    return {
        "app.overlay": common + "/ { aliases { watchdog0 = &wdt31; " + alias + " }; };\n"
                       "&wdt31 { status = \"okay\"; };\n",
        "boot.overlay": common + "/ { chosen { zephyr,code-partition = &boot_partition; }; };\n",
    }


def arguments(case: str, sdk: Path, out: Path, jobs: int = 5) -> list[str]:
    """! @brief 대상과 두 이미지의 설정 경로를 명시하고 빌드 명령만 생성합니다."""
    sample, mode = SAMPLES[case[0]], case[1:]
    app = sdk / "nrf/samples/matter" / sample
    inputs = out / "inputs"
    suffix = ".conf" if mode == "ext" else "_internal.conf"
    conf = sdk / "nrf/samples/matter/template/sysbuild/mcuboot/boards" / (DK + suffix)
    args = [
        "build", "-b", TARGET, "--sysbuild", "-d", out.as_posix(), app.as_posix(), f"-o=-j{jobs}", "--",
        "-DBOARD_ROOT=" + BOARD.as_posix(),
        "-DFILE_SUFFIX=" + ("internal" if mode == "zip" else "release"),
        "-D" + sample + "_DTC_OVERLAY_FILE=" + (inputs / "app.overlay").as_posix(),
        "-Dmcuboot_DTC_OVERLAY_FILE=" + (inputs / "boot.overlay").as_posix(),
        "-Dmcuboot_EXTRA_CONF_FILE=" + conf.as_posix(),
        "-D" + sample + "_CONF_FILE=" + (app / "prj_release.conf").as_posix(),
    ]
    if sample == "light_bulb":
        ## @brief 보드에서 비활성인 NFCT를 사용하는 NFC 등록 정보 출력을 제외합니다.
        args.append("-Dlight_bulb_CONFIG_CHIP_NFC_ONBOARDING_PAYLOAD=n")
    if mode == "ext":
        args.extend([
            f"-D{sample}_CONFIG_SPI_NOR_FLASH_LAYOUT_PAGE_SIZE=4096",
            f"-D{sample}_CONFIG_SPI_NOR_SFDP_DEVICETREE=y",
        ])
    if mode == "off":
        args.append("-DSB_CONFIG_MCUBOOT_MODE_SWAP_USING_OFFSET=y")
    return args


def build(case: str, sdk: Path, out: Path, python: Path, env: dict[str, str], jobs: int) -> None:
    """! @brief 새 경로에서 한 조합만 실행하고 실패 기록도 원래 위치에 보존합니다."""
    out.mkdir(parents=True, exist_ok=False)
    inputs = out / "inputs"
    inputs.mkdir()
    for name, text in overlays(case, sdk).items():
        (inputs / name).write_text(text, encoding="utf-8")
    args = arguments(case, sdk, out, jobs)
    (out / "args.json").write_text(json.dumps(args, indent=2), encoding="utf-8")
    started = time.monotonic()
    with (out / "build.log").open("wb") as log:
        process = subprocess.run(
            [python, "-B", "-m", "west", *args], env=env, cwd=sdk, stdout=log,
            stderr=subprocess.STDOUT, check=False,
        )
    status = {"code": process.returncode, "seconds": round(time.monotonic() - started, 1)}
    (out / "result.json").write_text(json.dumps(status), encoding="utf-8")
    require(process.returncode == 0, f"{case} 빌드 실패. {out / 'build.log'} 확인")


def aligned(value: int, unit: int) -> int:
    """! @brief 쓰기와 페이지 예약량을 각 단위에 맞춰 올림합니다."""
    return (value + unit - 1) // unit * unit


def image_fields(data: bytes) -> dict:
    """! @brief MCUboot 헤더와 보호·일반 TLV를 포함한 서명본 길이를 확인합니다."""
    require(len(data) >= 32, "잘린 MCUboot 헤더")
    magic, _, header, protected, body, flags = struct.unpack_from("<IIHHII", data)
    require(magic == 0x96f3b83d and header >= 32, "MCUboot 헤더 불일치")
    require(header + body + protected + 4 <= len(data), "잘린 서명 이미지")
    if protected:
        require(protected >= 4, "잘린 보호 TLV")
        require(struct.unpack_from("<HH", data, header + body) == (0x6908, protected), "보호 TLV 불일치")
    offset = header + body + protected
    marker, size = struct.unpack_from("<HH", data, offset)
    require(marker == 0x6907 and size >= 4 and offset + size == len(data), "서명본 길이 불일치")
    return {
        "header": header, "payload": body, "protected_tlv": protected, "tlv": size,
        "bytes": len(data), "lzma2": bool(flags & 0x400), "sha256": hashlib.sha256(data).hexdigest(),
    }


def tlv_items(data: bytes, start: int, length: int) -> dict[int, bytes]:
    """! @brief 서명에 필요한 단일 값 TLV의 경계를 확인하고 중복된 항목을 거부합니다."""
    cursor, end = start + 4, start + length
    result = {}
    require(0 <= start and cursor <= end <= len(data), "TLV 범위 불일치")
    while cursor < end:
        require(cursor + 4 <= end, "잘린 TLV 항목")
        tag, size = struct.unpack_from("<HH", data, cursor)
        cursor += 4
        require(tag not in result and cursor + size <= end, "중복 또는 잘린 TLV 값")
        result[tag] = data[cursor:cursor + size]
        cursor += size
    return result


def check_compression(raw: bytes, payload: bytes, run: dict, update: dict) -> None:
    """! @brief 압축본의 복원 정보와 실제로 풀어낸 코드를 실행용 HEX와 비교합니다."""
    flags = struct.unpack_from("<I", payload, 16)[0]
    require(flags & 0xe00 == 0xc00, "LZMA2 또는 ARM Thumb 필터 누락")
    begin, end = update["header"], update["header"] + update["payload"]
    block = payload[begin:end]
    require(len(block) > 2 and block[0] <= 24, "LZMA2 헤더 또는 시험용 사전 크기 오류")
    dictionary = (2 | (block[0] & 1)) << (block[0] // 2 + 11)
    decoder = lzma.LZMADecompressor(format=lzma.FORMAT_RAW, filters=[
        {"id": lzma.FILTER_ARMTHUMB}, {"id": lzma.FILTER_LZMA2, "dict_size": dictionary},
    ])
    decoded = decoder.decompress(block[2:], max_length=run["payload"] + 1)
    start = run["header"]
    require(decoder.eof and not decoder.unused_data and decoded == raw[start:start + run["payload"]],
            "압축 해제 결과와 실행 이미지 불일치")
    metadata = tlv_items(payload, end, update["protected_tlv"])
    signed = tlv_items(raw, len(raw) - run["tlv"], run["tlv"])
    require(metadata.get(0x70) == struct.pack("<I", run["payload"]), "복원 크기 불일치")
    require(0x12 in signed and metadata.get(0x71) == signed[0x12], "복원 SHA-512 불일치")
    require(0x24 in signed and metadata.get(0x72) == signed[0x24], "복원 Ed25519 서명 불일치")


def capacity(mode: str, primary: int, secondary: int, sectors: int, run: int, update: int) -> dict:
    """! @brief 비암호화 시험 배치의 쓰기 정렬, 상태 기록과 교환용 한 페이지를 반영합니다."""
    require(mode in SLOTS_KIB and min(primary, secondary, run, update) > 0, "잘못된 슬롯 입력")
    require(primary % PAGE == 0 and secondary % PAGE == 0, "슬롯 페이지 정렬 오류")
    require(sectors >= max(primary, secondary) // PAGE, "MCUboot 섹터 상한 부족")
    if mode == "off":
        require(secondary in (primary, primary + PAGE), "offset 교환 슬롯 크기 오류")
        reserve = aligned(max(32 * sectors + 96, 48 * sectors + 80), PAGE)
        limit0 = limit1 = min(primary, secondary - PAGE) - reserve
    elif mode == "ext":
        require(primary == secondary, "시험용 외장 move 배치의 두 슬롯 크기 불일치")
        reserve = aligned(48 * sectors + 80, PAGE)
        limit0 = limit1 = primary - PAGE - reserve
    else:
        reserve = PAGE
        limit0, limit1 = primary - reserve, secondary - reserve
    remaining = [limit0 - aligned(run, ALIGN), limit1 - aligned(update, ALIGN)]
    return {
        "page_bytes": PAGE, "write_alignment_budget": ALIGN, "calculated_max_sectors": sectors,
        "primary_pages": primary // PAGE, "secondary_pages": secondary // PAGE,
        "trailer_budget_per_slot": reserve, "exchange_page_bytes": 0 if mode == "zip" else PAGE,
        "primary_footer_budget": reserve + (PAGE if mode == "ext" else 0),
        "usable_bytes": [limit0, limit1], "remaining_bytes": remaining, "fits": min(remaining) >= 0,
    }


def parse_dts(text: str, image: str, mode: str) -> dict:
    """! @brief 최종 DTS의 각 파티션 주소와 길이를 읽고 기존 68 KiB 영역 침범을 검사합니다."""
    require(f"zephyr,code-partition = &{image}_partition;" in text, "실행 파티션 선택 오류")
    rram = re.search(r"cpuapp_rram: rram@0 \{([^{}]+)", text)
    require(rram is not None and "erase-block-size = < 0x1000 >;" in rram[1] and
            "write-block-size = < 0x10 >;" in rram[1] and "reg = < 0x0 0x17d000 >;" in rram[1],
            "RRAM의 페이지 또는 쓰기 단위 불일치")
    parts = {}
    for key in ("boot", "slot0", "slot1", "factory_data", "storage"):
        hits = re.findall(
            rf"\b{key}_partition: partition@[a-f0-9]+\s*\{{[^}}]*?reg = <\s*"
            r"(0x[a-f0-9]+)\s+(0x[a-f0-9]+)\s*>;", text,
        )
        require(len(hits) == 1, f"{key} 파티션 누락 또는 중복")
        begin, length = (int(value, 16) for value in hits[0])
        parts[key] = {"offset": begin, "bytes": length}
    external = mode == "ext"
    first, second = SLOTS_KIB[mode]
    expected = {
        "boot": (0, 52), "slot0": (0xd000, first),
        "slot1": (0 if external else 0xd000 + first * KIB, second),
        "factory_data": (0x161000, 4), "storage": (0x162000, 40),
    }
    end = 0
    for key, (offset, size) in expected.items():
        require(parts[key] == {"offset": offset, "bytes": size * KIB}, f"{key} 위치 또는 길이 불일치")
        if external and key == "slot1":
            continue
        require(offset >= end and offset + size * KIB <= 0x16c000, f"{key} 영역 충돌")
        end = offset + size * KIB
    require(("mx25r64:" in text) == external, "외장 장치 선택 오류")
    if external:
        for expected in ("nordic,pm-ext-flash = &mx25r64;", "jedec-id = [ C2 28 17 ];",
                         "cs-gpios = < &gpio2 0x5 0x1 >;", "reset-gpios = < &gpio2 0x0 0x1 >;",
                         "pinctrl-0 = < &spi00_default >;", "spi-max-frequency = < 0x7a1200 >;"):
            require(expected in text, f"외장 플래시 설정 누락 {expected}")
        require(re.search(r"spi00_default:.*?psels = < 0x4000041 >,\s*< 0x5000042 >,\s*< 0x6000044 >;",
                          text, re.S) is not None, "SPI00의 SCK·MOSI·MISO 경로 불일치")
        require("mx25r6435f@0/partitions/partition@0" in text, "보조 슬롯의 상위 장치 불일치")
    return parts


def config(path: Path) -> dict[str, str]:
    """! @brief 최종 설정에서 활성 기호와 값을 읽습니다."""
    return dict(re.findall(r"^((?:SB_)?CONFIG_\w+)=(.*)$", path.read_text(encoding="utf-8"), re.M))


def memory(log: str, sample: str) -> dict:
    """! @brief 앱과 MCUboot의 링크 시점 사용량을 독립적으로 집계합니다."""
    result = {}
    pattern = r"^\s*(FLASH|RAM):\s*(\d+)\s*(B|KB|MB)\s+(\d+)\s+(B|KB|MB)\s+[\d.]+%"
    name = None
    scale = {"B": 1, "KB": KIB, "MB": KIB ** 2}
    for kind, count, unit, total, maximum in re.findall(pattern, log, re.M):
        if kind == "FLASH":
            name = "mcuboot" if int(total) * scale[maximum] <= 52 * KIB else sample
        require(name is not None, "링커 보고서에 FLASH 크기가 없습니다.")
        result.setdefault(name, {})[kind] = int(count) * scale[unit]
    require(set(result) == {"mcuboot", sample} and all("RAM" in row for row in result.values()),
            "링커 보고서에서 앱 또는 부트로더 사용량 누락")
    return result


def linker_map(path: Path, cfg: dict, part: dict, used: dict) -> dict:
    """! @brief 링커 맵의 두 영역과 바이너리 길이를 설정 및 링크 보고서와 교차 검사합니다."""
    text = (path / "zephyr.map").read_text(encoding="utf-8", errors="replace")
    regions = {
        name: (int(origin, 16), int(length, 16))
        for name, origin, length in re.findall(r"^(FLASH|RAM)\s+(0x\w+)\s+(0x\w+)", text, re.M)
    }
    reserved = int(cfg["CONFIG_ROM_END_OFFSET"], 0)
    require(regions.get("FLASH") == (part["offset"], part["bytes"] - reserved), "링커 FLASH 영역 불일치")
    require(regions.get("RAM") == (0x20000000, 256 * KIB), "링커 RAM 영역 불일치")
    ram_end = re.search(r"(0x[0-9a-f]+)\s+_image_ram_end = ", text)
    require(ram_end is not None and int(ram_end[1], 16) - regions["RAM"][0] == used["RAM"],
            "링커 맵과 RAM 사용량 불일치")
    require((path / "zephyr.bin").stat().st_size == used["FLASH"] <= regions["FLASH"][1],
            "링커 맵 또는 바이너리와 FLASH 사용량 불일치")
    return {"flash_origin": regions["FLASH"][0], "flash_length": regions["FLASH"][1],
            "rom_end_offset": reserved, "ram_length": regions["RAM"][1]}


def check_update(bundle: bytes, ota: bytes, payload: bytes) -> None:
    """! @brief DFU의 단일 이미지와 Matter OTA의 길이, SHA-256 및 본문을 확인합니다."""
    import cbor2
    from matter.tlv import TLVReader

    require(len(bundle) > 2 and len(ota) > 16, "잘린 업데이트 파일")
    boundary = 2 + struct.unpack_from("<H", bundle)[0]
    require(2 < boundary < len(bundle) and bundle[boundary:] == payload, "DFU 본문 불일치")
    metadata = cbor2.loads(bundle[2:boundary])
    require(metadata == {"img": [{"id": 0, "size": len(payload)}]}, "DFU 이미지 구성 불일치")
    magic, total, size = struct.unpack_from("<IQI", ota)
    require(magic == 0x1beef11e and total == len(ota) and ota[16 + size:] == bundle,
            "Matter OTA 헤더 또는 DFU 본문 불일치")
    fields = TLVReader(ota[16:16 + size]).get()["Any"]
    require(fields.get(4) == len(bundle) and fields.get(8) == 1 and
            fields.get(9) == hashlib.sha256(bundle).digest(), "Matter OTA 길이 또는 SHA-256 불일치")


def inspect(case: str, sdk: Path, out: Path, python: Path, env: dict[str, str]) -> dict:
    """! @brief 모든 이미지에서 같은 배치를 사용했는지 확인하고 공개할 수 있는 값만 반환합니다."""
    from intelhex import IntelHex

    sample, mode = SAMPLES[case[0]], case[1:]
    require(json.loads((out / "result.json").read_text())["code"] == 0, "완료된 빌드가 아닙니다.")
    args = json.loads((out / "args.json").read_text())
    require(any(args == arguments(case, sdk, out, jobs) for jobs in (5, 12)), "빌드 인수 불일치")
    for name, text in overlays(case, sdk).items():
        require((out / "inputs" / name).read_text(encoding="utf-8") == text, f"{name} 변경 감지")
    app, boot = out / sample / "zephyr", out / "mcuboot/zephyr"
    log = (out / "build.log").read_text(encoding="utf-8", errors="replace")
    require("qualifiers: nrf54l15/cpuapp/nu54dk" in log, "실제 빌드 대상 불일치")
    cfg, bcfg, syscfg = config(app / ".config"), config(boot / ".config"), config(out / "zephyr/.config")
    require(syscfg.get("SB_CONFIG_MCUBOOT_MODE_" + MODES[mode]) == "y", "부팅 방식 불일치")
    boot_mode = "UPGRADE_ONLY" if mode == "zip" else MODES[mode]
    require(cfg.get("CONFIG_MCUBOOT_BOOTLOADER_MODE_" + MODES[mode]) == "y" and
            bcfg.get("CONFIG_BOOT_" + boot_mode) == "y", "앱 또는 MCUboot의 부팅 방식 불일치")
    require((bcfg.get("CONFIG_BOOT_DECOMPRESSION") == "y") == (mode == "zip") and
            (cfg.get("CONFIG_MCUBOOT_COMPRESSED_IMAGE_SUPPORT_ENABLED") == "y") == (mode == "zip"),
            "앱 또는 MCUboot의 압축 설정 불일치")
    require(bcfg.get("CONFIG_BOOT_ENCRYPT_IMAGE") != "y" and bcfg.get("CONFIG_MCUBOOT_BOOT_MAX_ALIGN") == "16",
            "현재 여유 계산은 비암호화, 16바이트 정렬 구성에만 적용합니다.")
    require(bcfg.get("CONFIG_BOOT_SIGNATURE_TYPE_ED25519") == "y", "시험용 서명 방식 불일치")
    required = ["BOOTLOADER_MCUBOOT", "CHIP_FACTORY_DATA", "CHIP_OTA_REQUESTOR", "BT",
                "CHIP_ENABLE_PAIRING_AUTOSTART", "SETTINGS_ZMS"]
    role = "FTD" if sample == "light_bulb" else "MTD"
    required.append("OPENTHREAD_" + role)
    require(not (cfg.get("CONFIG_OPENTHREAD_MTD") == cfg.get("CONFIG_OPENTHREAD_FTD") == "y"),
            "Thread 역할 중복")
    require(cfg.get("CONFIG_CHIP_NFC_ONBOARDING_PAYLOAD") != "y", "NFCT가 없는 대상에 NFC 등록 정보 활성화")
    if sample == "light_bulb":
        required.append("PWM")
    for feature in required:
        require(cfg.get("CONFIG_" + feature) == "y", f"{feature} 누락")
    if mode == "ext":
        for values in (cfg, bcfg):
            require(values.get("CONFIG_SPI_NOR") == "y" and
                    values.get("CONFIG_SPI_NOR_SFDP_DEVICETREE") == "y" and
                    values.get("CONFIG_SPI_NOR_FLASH_LAYOUT_PAGE_SIZE") == "4096", "SPI NOR 페이지 불일치")
    app_dts = (app / "zephyr.dts").read_text(encoding="utf-8")
    boot_dts = (boot / "zephyr.dts").read_text(encoding="utf-8")
    parts = parse_dts(app_dts, "slot0", mode)
    require(parts == parse_dts(boot_dts, "boot", mode), "앱과 MCUboot 배치 불일치")
    if sample == "light_bulb":
        for expected in ("pwm-led1 = &pwm_led1;", "pwms = < &pwm20 0x0 0x1312d00 0x0 >;",
                         "pinctrl-0 = < &pwm20_default >;", "psels = < 0x1600002a >;"):
            require(expected in app_dts, f"조명 핀 구성 누락 {expected}")
    main = IntelHex(str(app / "zephyr.signed.hex"))
    raw = main.tobinstr()
    payload = (app / "zephyr.signed.bin").read_bytes()
    run, update = image_fields(raw), image_fields(payload)
    require(main.minaddr() == parts["slot0"]["offset"], "실행 주소 불일치")
    require(not run["lzma2"] and update["lzma2"] == (mode == "zip"), "압축 여부 불일치")
    linked = memory(log, sample)
    maps = {
        sample: linker_map(app, cfg, parts["slot0"], linked[sample]),
        "mcuboot": linker_map(boot, bcfg, parts["boot"], linked["mcuboot"]),
    }
    require(run["header"] + run["payload"] == linked[sample]["FLASH"], "서명본과 링크 길이 불일치")
    if mode == "zip":
        check_compression(raw, payload, run, update)
    else:
        require(raw == payload, "비압축 HEX와 BIN 불일치")
    for ext in ("hex", "bin"):
        subprocess.run(
            [python, "-B", sdk / "bootloader/mcuboot/scripts/imgtool.py", "verify", "-k",
             sdk / "bootloader/mcuboot/root-ed25519.pem", app / ("zephyr.signed." + ext)],
            env=env, capture_output=True, check=True,
        )
    bundle = (out / "dfu_multi_image.bin").read_bytes()
    check_update(bundle, (out / "matter.ota").read_bytes(), payload)
    factory = IntelHex(str(out / "matter_factory_data/zephyr/factory_data.hex"))
    require(0x161000 <= factory.minaddr() <= factory.maxaddr() < 0x162000, "공장 데이터 배치 오류")
    merged = list(out.glob("merged*.hex"))
    domains = (out / "domains.yaml").read_text(encoding="utf-8")
    order = re.findall(r"^\s*- (\w+)\s*$", domains.split("flash_order:")[-1], re.M)
    require(order == ["mcuboot", "matter_factory_data", sample], "생성된 쓰기 순서 재검토 필요")
    inside = False
    for path in merged:
        combined = IntelHex(str(path))
        addresses = set(combined.addresses())
        inside |= all(i in addresses and combined[i] == factory[i] for i in factory.addresses())
    count = re.search(r"Calculated maximum number of sectors: (\d+)", log)
    if count is None:
        raise ValueError("MCUboot 최대 섹터 수가 없습니다.")
    usage = capacity(mode, parts["slot0"]["bytes"], parts["slot1"]["bytes"], int(count[1]),
                     run["bytes"], update["bytes"])
    usage["app_update_footer_bytes"] = int(cfg["CONFIG_MCUBOOT_UPDATE_FOOTER_SIZE"], 0)
    ## @brief MOVE의 sysbuild 갱신 예약량에는 실행 슬롯의 이동 페이지가 이미 들어 있습니다.
    require(0 < usage["app_update_footer_bytes"] <= usage["primary_footer_budget"], "앱 갱신 영역 예산 초과")
    files = [
        out / "domains.yaml", app / "zephyr.elf", app / "zephyr.map", app / "zephyr.dts",
        app / ".config", app / "zephyr.bin", app / "zephyr.signed.hex",
        app / "zephyr.signed.bin", boot / "zephyr.elf", boot / "zephyr.map", boot / "zephyr.dts",
        boot / "zephyr.bin", boot / ".config", out / "zephyr/.config", out / "dfu_multi_image.bin",
        out / "matter.ota", out / "inputs/app.overlay", out / "inputs/boot.overlay",
    ]
    features = required + ["SPI_NOR", "CHIP_NFC_ONBOARDING_PAYLOAD", "NCS_SAMPLE_MATTER_OPERATIONAL_KEYS_MIGRATION_TO_ITS",
                           "NCS_SAMPLE_MATTER_FACTORY_RESET_ON_KEY_MIGRATION_FAILURE", "NCS_SAMPLE_MATTER_LEDS"]
    warnings = ["Experimental symbol BOOT_DECOMPRESSION is enabled.", "Using default MCUboot signing key file",
                "CONFIG_ASSERT -> OT_ASSERT", "Deprecated symbol NRF_PLATFORM_LUMOS is enabled.",
                "Unable to determine erase size/total size of slot1 partition", "warning: PRINTK",
                "clang-format may not be the right version"]
    return {
        "sample": sample, "thread_role": role, "mode": MODES[mode], "linker_bytes": linked,
        "linker_maps": maps, "decompressed_payload_and_tlvs_verified": mode == "zip",
        "features": {key: cfg.get("CONFIG_" + key) == "y" for key in features},
        "partitions": parts, "slot1_storage": "mx25r64" if mode == "ext" else "rram",
        "signed_hex_image": run, "signed_bin_image": update, "capacity": usage,
        "signatures_verified": ["hex", "bin"], "ota_contains_dfu_and_signed_bin": True,
        "ota_sha256_verified": True, "dfu_image_id": 0,
        "factory_inside_partition": True, "flash_order": order, "merged_hex_count": len(merged),
        "factory_in_merged_hex": inside if merged else None,
        "selected_warnings": [text for text in warnings if text in log],
        "artifacts": {p.relative_to(out).as_posix(): {"bytes": p.stat().st_size, "sha256": digest(p)} for p in files},
    }


def main() -> None:
    """! @brief SDK와 보드 고정값을 검증하고 선택한 조합을 순차 실행합니다."""
    parser = argparse.ArgumentParser(description="Matter 배치의 빌드와 산출물 검사 전용 도구")
    parser.add_argument("--workspace", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--case", choices=CASES, action="append", required=True)
    parser.add_argument("--inspect-only", action="store_true")
    parser.add_argument("--jobs", choices=(5, 12), type=int, default=5)
    options = parser.parse_args()
    sdk, output = options.workspace.resolve(), options.out.resolve()
    require(os.name == "nt", "Windows x64에서 검증한 도구입니다.")
    require(not output.is_relative_to(ROOT) and not output.is_relative_to(sdk),
            "출력은 SDK와 저장소 밖의 새 경로를 지정하십시오.")
    require(output.as_posix().isascii() and " " not in output.as_posix(), "공백 없는 짧은 ASCII 경로가 필요합니다.")
    lock_path = ROOT / "tools/ci/ncs-3.4.2.lock.json"
    lock = json.loads(lock_path.read_text(encoding="utf-8"))
    subprocess.run([sys.executable, "-B", ROOT / "tools/ci/verify_ci_lock.py", "--workspace", sdk],
                   check=True, stdout=subprocess.DEVNULL)
    git = subprocess.check_output(["git", "-C", str(BOARD), "rev-parse", "HEAD"], text=True).strip()
    require(git == lock["board"]["revision"], "보드 서브모듈 리비전 불일치")
    tc = sdk.parent / "toolchains" / lock["windows_toolchain"]["bundle_id"]
    sys.path.insert(0, str(ROOT / "tools/nu54-builder/src"))
    sys.path.insert(0, str(sdk / "modules/lib/matter/src/controller/python"))
    sys.path.append(str(tc / "opt/bin/Lib/site-packages"))
    from nu54_builder_impl.environment import apply_toolchain_environment

    python = tc / "opt/bin/python.exe"
    env = apply_toolchain_environment(tc)
    env.update(ZEPHYR_BASE=str(sdk / "zephyr"), CCACHE_DIR=str(output / "ccache"),
               CMAKE_BUILD_PARALLEL_LEVEL=str(options.jobs), NINJAFLAGS=f"-j{options.jobs}")
    for case in options.case:
        out = output / case
        print(f"{case} {out}", flush=True)
        if not options.inspect_only:
            build(case, sdk, out, python, env, options.jobs)
        result = inspect(case, sdk, out, python, env)
        (out / "measurement.json").write_text(
            json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8",
        )
        print(case, result["linker_bytes"], result["capacity"]["remaining_bytes"], flush=True)
        require(result["capacity"]["fits"], "서명 이미지와 교환·상태 공간이 슬롯 한도를 초과합니다.")


if __name__ == "__main__":
    main()
