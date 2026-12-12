#!/usr/bin/env python3
"""! @brief M42-W04의 작업별 허용 범위를 W03 산출물과 가상 메모리로 검사합니다.
@details 보드 접근과 실제 쓰기 기능이 없습니다. 시험용 공장 데이터는 주소만 사용합니다.
"""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys
from typing import NamedTuple

ROOT = Path(__file__).resolve().parents[2]
EVIDENCE = ROOT / "00_Docs/04_검증 기록/evidence"
PAGE = 0x1000
END = 0x17d000
FACTORY = 0x161000
ZMS = 0x162000
FS = 0x16c000
SETTINGS = 0x174000
PROTECTED = {
    "factory": (FACTORY, ZMS), "matter_zms": (ZMS, FS),
    "littlefs": (FS, SETTINGS), "arduino_settings": (SETTINGS, END),
}
BOOT_END = 0xd000
PRIMARY_END = {"off": 0xb6000, "zip": 0xe5000, "ext": FACTORY}
SECONDARY = {"off": ("rram", 0xb6000, 0x160000), "zip": ("rram", 0xe5000, FACTORY),
             "ext": ("mx25r64", 0, 0x154000)}
TRAILER = {"off": 3 * PAGE, "zip": PAGE, "ext": 5 * PAGE}
CASES = ("toff", "loff", "tzip", "lzip", "text", "lext")


class Span(NamedTuple):
    """! @brief 한 저장 장치의 시작 주소와 끝 다음 주소입니다."""

    device: str
    start: int
    end: int


def require(condition: bool, reason: str) -> None:
    """! @brief 근거가 없거나 일치하지 않는 작업을 중단합니다."""
    if not condition:
        raise ValueError(reason)


def digest(data: bytes) -> str:
    """! @brief 검증한 바이트의 SHA-256을 반환합니다."""
    return hashlib.sha256(data).hexdigest()


def transition(current: str, requested: str) -> None:
    """! @brief 동일한 배치만 허용합니다. 프로필 간 이전과 복구는 입증되지 않았습니다."""
    require(current in (*PRIMARY_END, "standard") and current == requested, "배치 전환 또는 출처 미확인")


def budget(mode: str, operation: str) -> Span:
    """! @brief 해당 단계에서 변할 수 있는 최대 범위를 계산합니다. 실제 쓰기 승인을 뜻하지 않습니다."""
    require(mode in PRIMARY_END, "등록되지 않은 Matter 배치")
    if operation == "app":
        return Span("rram", BOOT_END, PRIMARY_END[mode] - TRAILER[mode] - (PAGE if mode == "ext" else 0))
    if operation == "factory":
        return Span("rram", FACTORY, ZMS)
    if operation == "reset":
        return Span("rram", ZMS, FS)
    if operation == "download":
        device, start, end = SECONDARY[mode]
        start += PAGE if mode == "off" else 0
        end -= TRAILER[mode] + (PAGE if mode == "ext" else 0)
        return Span(device, start, end)
    raise ValueError("등록되지 않은 작업")


def plan(current: str, requested: str, operation: str, domains: tuple[str, ...], data: Span, *,
         state: str, pending: bool | None, blank: bool = False) -> Span:
    """! @brief 가상 시험에서 출처, 작업, 장치, 쓰기·지우기 범위를 먼저 판정합니다."""
    transition(current, requested)
    limit = budget(requested, operation)
    require(pending is False, "진행 중이거나 확인하지 못한 갱신")
    if operation == "factory":
        require(state == "verified_unused_test_kmu" and blank, "최초 기록 조건 불충족")
        expected = ("matter_factory_data",)
    else:
        require(state == "post_migration", "최초 부팅 후 키 이전 상태 미확인")
        expected = ("app",) if operation == "app" else ()
    require(domains == expected, "허용하지 않은 도메인 또는 순서")
    require(data.device == limit.device and data.start == limit.start and data.start < data.end,
            "저장 장치 또는 시작 주소 불일치")
    require(operation != "reset" or data == limit, "초기화 대상 불일치")
    erase = Span(data.device, data.start // PAGE * PAGE, (data.end + PAGE - 1) // PAGE * PAGE)
    require(limit.start <= erase.start < erase.end <= limit.end, "지우기 페이지가 허용 영역을 넘음")
    return erase


def compare(before: bytes, after: bytes, permitted: Span) -> dict:
    """! @brief 허용 페이지 바깥의 모든 바이트와 각 보호 영역을 별도로 비교합니다."""
    require(len(before) == len(after) == END and permitted.device == "rram" and
            0 <= permitted.start < permitted.end <= END, "전후 비교 범위 불일치")
    require(before[:permitted.start] == after[:permitted.start] and
            before[permitted.end:] == after[permitted.end:], "허용 영역 밖의 변경")
    require(before != after, "변경이 없는 모의 시험")
    return {
        name: before[start:end] == after[start:end]
        for name, (start, end) in PROTECTED.items()
    }


def simulate(mode: str, payload: bytes, factory_end: int) -> dict:
    """! @brief 가상 개발용 최초 기록, 일반 업로드, 초기화에서 변경된 영역을 확인합니다."""
    initial = bytearray(hashlib.shake_256(b"M42-W04 synthetic RRAM").digest(END))
    initial[FACTORY:ZMS] = b"\xff" * PAGE
    factory = plan(mode, mode, "factory", ("matter_factory_data",), Span("rram", FACTORY, factory_end),
                   state="verified_unused_test_kmu", pending=False, blank=all(v == 255 for v in initial[FACTORY:ZMS]))
    injected = initial.copy()
    injected[FACTORY:factory_end] = b"\x39" * (factory_end - FACTORY)
    first = compare(initial, injected, factory)
    ## @brief 첫 부팅의 실제 KMU 처리는 모사하지 않습니다. 이전 완료 상태의 별도 표본을 만듭니다.
    baseline = bytearray(hashlib.shake_256(b"M42-W04 post-migration fixture").digest(END))
    app = plan(mode, mode, "app", ("app",), Span("rram", BOOT_END, BOOT_END + len(payload)),
               state="post_migration", pending=False)
    written = baseline.copy()
    written[app.start:app.end] = b"\xff" * (app.end - app.start)
    written[app.start:app.start + len(payload)] = payload
    regular = compare(baseline, written, app)
    require(all(regular.values()) and written[app.start:app.start + len(payload)] == payload, "앱 대조 실패")
    reset = plan(mode, mode, "reset", (), Span("rram", ZMS, FS), state="post_migration", pending=False)
    cleared = written.copy()
    cleared[ZMS:ZMS + 16] = bytes(16)
    changed = compare(written, cleared, reset)
    return {
        "synthetic_factory_only_unchanged": first, "app_erase_span": app,
        "signed_app_sha256": digest(payload), "app_unchanged": regular,
        "app_protected_region_sha256": {
            name: {"before": digest(baseline[start:end]), "after": digest(written[start:end])}
            for name, (start, end) in PROTECTED.items()
        },
        "synthetic_reset_unchanged": changed,
    }


def blocked(call, *args, **kwargs) -> str:
    """! @brief 거부되어야 할 시험이 통과하면 검증 전체를 실패시킵니다."""
    try:
        call(*args, **kwargs)
    except ValueError as error:
        return str(error)
    raise ValueError("차단해야 할 작업을 허용했습니다.")


def check_receiver(objdump: Path, elf: Path, mode: str, update: bytes) -> dict:
    """! @brief 실제 수신 함수의 주소·크기 상수와 MCUboot가 요구하는 이미지 시작 위치를 대조합니다."""
    text = subprocess.check_output([objdump, "-d", "--disassemble=dfu_target_mcuboot_init", elf],
                                   text=True, encoding="utf-8", errors="replace")
    device, base, end = SECONDARY[mode]
    require("<dfu_target_mcuboot_init>:" in text and f"@ 0x{end - base:x}" in text, "DFU 수신 길이 확인 실패")
    result = {"slot": SECONDARY[mode], "payload_limit": budget(mode, "download"),
              "ota_device_test": "NOT_RUN"}
    require(update.startswith(bytes.fromhex("3d b8 f3 96")), "MCUboot 헤더 없음")
    if mode != "ext":
        match = re.search(rf"^\s*([0-9a-f]+):[^\n]*\bmov\.w\b[^\n]*@ 0x{base:x}$", text, re.M)
        require(match is not None, "DFU 쓰기 주소 확인 실패")
        result["receiver_base_instruction"] = int(match[1], 16)
        result["receiver_base"] = base
    if mode == "off":
        result["blocked"] = blocked(plan, mode, mode, "download", (), Span(device, base, base + len(update)),
                                    state="post_migration", pending=False)
        result["decision"] = "BLOCK_WRONG_OFFSET"
    else:
        result["model_erase_span"] = plan(mode, mode, "download", (), Span(device, base, base + len(update)),
                                          state="post_migration", pending=False)
        result["decision"] = "HOLD_RECOVERY" if mode == "zip" else "HOLD_EXTERNAL_GEOMETRY"
    return result


def check_case(folder: Path, name: str, ref: dict, objdump: Path) -> dict:
    """! @brief W03과 같은 입력인지 확인한 뒤 원본 도메인 차단과 단독 앱의 범위를 검사합니다."""
    from intelhex import IntelHex
    import yaml
    from nu54_builder_impl import artifacts
    from nu54_builder_impl.common import AdapterError
    from m42_matter_layout import config, parse_dts

    mode, sample = name[1:], ref["sample"]
    for path, record in ref["artifacts"].items():
        require(digest((folder / path).read_bytes()) == record["sha256"], f"{name} W03 산출물 불일치 {path}")
    app = folder / sample / "zephyr"
    cfg = config(app / ".config")
    required = ("CHIP_FACTORY_DATA", "CHIP_CRYPTO_PSA_MIGRATE_DAC_PRIV_KEY", "CHIP_CRYPTO_PSA_DAC_PRIV_KEY_KMU",
                "CHIP_CRYPTO_PSA_DAC_PRIV_KEY_KMU_ENCRYPTED", "CHIP_LAST_FABRIC_REMOVED_ERASE_AND_REBOOT",
                "CHIP_FACTORY_RESET_ERASE_SETTINGS", "SETTINGS_ZMS", "TRUSTED_STORAGE_STORAGE_BACKEND_SETTINGS",
                "DFU_TARGET_MCUBOOT", "DFU_TARGET_STREAM")
    require(all(cfg.get("CONFIG_" + k) == "y" for k in required) and
            cfg.get("CONFIG_PARTITION_MANAGER_ENABLED") != "y" and
            cfg.get("CONFIG_SETTINGS_ZMS_SECTOR_SIZE_MULT") == "1", "키 이전 또는 설정 저장소 구성 변경")
    dts = (app / "zephyr.dts").read_text(encoding="utf-8")
    parts = parse_dts(dts, "slot0", mode)
    require(parts == ref["partitions"] and "zephyr,settings-partition" not in dts, "설정 파티션 변경")
    order = yaml.safe_load((folder / "domains.yaml").read_text(encoding="utf-8"))["flash_order"]
    require(order == ["mcuboot", "matter_factory_data", sample], "기본 쓰기 순서 변경")
    guards = {}
    for label, path, sysbuild in (("root", folder, True), ("app", app.parent, False)):
        try:
            artifacts.reject_matter_flash(path, sysbuild=sysbuild)
        except AdapterError as error:
            require("E_FLASH_MATTER" in str(error), "다른 원인으로 거부됨")
            guards[label] = "E_FLASH_MATTER"
        else:
            raise ValueError("일반 업로드에서 Matter 대상 허용")
    factory = IntelHex(str(folder / "matter_factory_data/zephyr/factory_data.hex"))
    require(factory.minaddr() == FACTORY and factory.maxaddr() < ZMS, "공장 데이터 범위 불일치")
    boot = IntelHex(str(folder / "mcuboot/zephyr/zephyr.hex"))
    require(boot.minaddr() == 0 and boot.maxaddr() < BOOT_END and
            boot.tobinstr() == (folder / "mcuboot/zephyr/zephyr.bin").read_bytes(), "부트 이미지 불일치")
    image = IntelHex(str(app / "zephyr.signed.hex"))
    raw = image.tobinstr()
    require(image.minaddr() == BOOT_END and digest(raw) == ref["signed_hex_image"]["sha256"], "앱 불일치")
    return {
        "sample": sample, "mode": mode, "source_domain_order": order, "regular_upload_guard": guards,
        "boot_pages_end": (boot.maxaddr() // PAGE + 1) * PAGE,
        "factory_hex_inside_page": True, "factory_boot_key_migration": "KMU_ENCRYPTED",
        "settings_reset": "ZMS_CLEAR", "last_fabric_removed_reboot": True,
        "simulation": simulate(mode, raw, factory.maxaddr() + 1),
        "dfu": check_receiver(objdump, app / "zephyr.elf", mode, (app / "zephyr.signed.bin").read_bytes()),
    }


def check_standard(folder: Path) -> dict:
    """! @brief W02의 설치본 BoardInfo와 HEX·링커 파티션을 비교합니다."""
    from intelhex import IntelHex
    from nu54_builder_impl import artifacts

    ref = json.loads((EVIDENCE / "m42-ncs342-only-windows11.json").read_text(encoding="utf-8"))
    manifest = json.loads((folder / "BoardInfo.ino.nu54-build.json").read_text(encoding="utf-8"))
    build = Path(manifest["context"]["zephyr_build_dir"])
    ctx = manifest["context"]
    request = argparse.Namespace(
        manifest=folder / "BoardInfo.ino.nu54-build.json", project_name="BoardInfo.ino", build_path=folder,
        sketch_root=ctx["sketch_root"], platform_root=ctx["platform_root"], board=manifest["board"],
        fqbn=manifest["fqbn"],
    )
    verified = artifacts.validate_flash_manifest(request)
    require(verified["zephyr_build"] == build, "W02 업로드 입력 불일치")
    layout = artifacts.validate_linked_code_partition(build / "zephyr", loaderless=True)
    require(layout["flash_end"] == FS and manifest["context"]["profile"] == "standard", "일반 배치가 다릅니다.")
    require(digest((folder / "BoardInfo.ino.elf").read_bytes()) == ref["build"]["elf_sha256"], "W02 ELF 불일치")
    path = folder / "BoardInfo.ino.hex"
    require(digest(path.read_bytes()) == manifest["artifacts"]["hex"]["sha256"] ==
            digest((build / "zephyr/zephyr.hex").read_bytes()), "일반 HEX 불일치")
    image = IntelHex(str(path))
    require(image.minaddr() == 0 and image.maxaddr() < FACTORY, "W02의 일반 이미지가 보호 영역과 겹칩니다.")
    return {"manifest_guard": "PASS", "hex_sha256": digest(path.read_bytes()),
            "segments": image.segments(), "layout": layout,
            "overlap_with_matter_data": [FACTORY, FS], "board_layout_detection": "NOT_RUN"}


def main() -> None:
    """! @brief 보존된 원본을 읽어 검증 결과 JSON만 표준 출력으로 보냅니다."""
    parser = argparse.ArgumentParser(description="M42-W04 기존 빌드의 영역 비교 전용 검사")
    parser.add_argument("--builds", type=Path, required=True)
    parser.add_argument("--toff", type=Path, help="첫 선행 빌드가 별도 위치에 있을 때 지정")
    parser.add_argument("--standard", type=Path, required=True)
    parser.add_argument("--toolchain", type=Path, required=True)
    args = parser.parse_args()
    sys.path.insert(0, str(ROOT / "tools/nu54-builder/src"))
    sys.path.append(str(args.toolchain / "opt/bin/Lib/site-packages"))
    objdump = args.toolchain / "opt/zephyr-sdk/gnu/arm-zephyr-eabi/bin/arm-zephyr-eabi-objdump.exe"
    path = EVIDENCE / "m42-matter-layout-windows11.json"
    source = json.loads(path.read_text(encoding="utf-8"))
    require(source["toolchain_bundle"] == args.toolchain.name and source["ncs"] == "3.4.2", "도구 번들 불일치")
    checks = {}
    for name in CASES:
        folder = args.toff if name == "toff" and args.toff else args.builds / name
        checks[name] = check_case(folder, name, source["builds"][name], objdump)
    denied = []
    for mode in PRIMARY_END:
        for other in ("standard", "secure_ble_dfu", "tfm_minimal", "tfm_dfu_ble", "tfm_dfu_uart",
                      "tfm_dfu_spi_nor", "unknown", *PRIMARY_END):
            if mode != other:
                for old, new in ((mode, other), (other, mode)):
                    blocked(transition, old, new)
                    denied.append((old, new))
    files = [Path(__file__), *(ROOT / "tools/nu54-builder/src/nu54_builder_impl" / name
                               for name in ("artifacts.py", "upload.py"))]
    result = {
        "schema_version": 1, "milestone": "M42-W04", "source": path.name,
        "base_revision": "82abcfe1b7b6bc1830f85eca86618e3a71058045",
        "toolchain_bundle": args.toolchain.name, "target": source["target"],
        "source_files_lf_sha256": {
            f.resolve().relative_to(ROOT).as_posix(): digest(f.read_text(encoding="utf-8").encode())
            for f in files
        },
        "source_lf_sha256": digest(path.read_text(encoding="utf-8").encode()),
        "scope": "W02·W03 Windows 산출물 대조, 일반 업로드 거부 및 가상 RRAM 변경 범위 검사",
        "standard": check_standard(args.standard), "protected_ranges_end_exclusive": PROTECTED,
        "blocked_model_transitions": sorted(set(denied)), "cases": checks, "result": "PASS_HOST_ONLY",
        "production_matter_upload": "DISABLED", "first_boot_and_kmu": "NOT_RUN",
        "device_flash_and_readback": "NOT_RUN", "ota_install": "NOT_RUN", "power_loss_and_recovery": "NOT_RUN",
    }
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
