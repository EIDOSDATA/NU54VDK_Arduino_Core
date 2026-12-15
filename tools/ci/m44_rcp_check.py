#!/usr/bin/env python3
"""! @brief M44의 DK B용 단일 RCP 빌드에서 설정과 실제 링크·기록 범위를 대조합니다.
@details 장치 접근과 업로드 기능이 없습니다. 보존과 실기 동작의 증명으로 사용하지 않습니다.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools/ci"))
from m42_matter_layout import config
from m42_matter_security import check, digest
import m42_matter_storage as storage
from m42_matter_storage import FACTORY, PAGE

BOARD = "nrf54l15dk/nrf54l15/cpuapp"
REQUIRED = (
    "SOC_NRF54L15", "OPENTHREAD", "OPENTHREAD_COPROCESSOR", "OPENTHREAD_COPROCESSOR_RCP",
    "OPENTHREAD_NORDIC_LIBRARY_RCP", "OPENTHREAD_SETTINGS_RAM", "SERIAL", "UART_20_INTERRUPT_DRIVEN",
)
EXCLUDED = (
    "BOOTLOADER_MCUBOOT", "FLASH", "FLASH_MAP", "MPU_ALLOW_FLASH_WRITE", "SPI_NOR",
    "SETTINGS", "SETTINGS_ZMS", "ZMS", "NVS", "FCB", "FILE_SYSTEM", "SECURE_STORAGE",
    "TRUSTED_STORAGE", "OPENTHREAD_PSA_NVM_BACKEND_KMU", "NRFX_RRAMC", "NRFX_KMU",
    "HW_UNIQUE_KEY", "HW_UNIQUE_KEY_WRITE_ON_CRYPTO_INIT", "CRACEN_LIB_KMU",
    "CRACEN_PROVISION_PROT_RAM_INV_SLOTS_ON_INIT", "CRACEN_PROVISION_PROT_RAM_INV_SLOTS_WITH_IMPORT",
    "CRACEN_IKG_SEED_LOAD", "PSA_NEED_CRACEN_KMU_DRIVER", "UART_CONSOLE", "LOG_BACKEND_UART",
)
FUNCTIONS = {"main", "otPlatUartEnable", "otPlatUartSend", "otPlatRadioReceive"}
STORAGE = ("lib_kmu_", "cracen_kmu_", "cracen_provision_", "cracen_push_prot_ram_",
           "hw_unique_key_", "nrfx_rramc_", "flash_write", "flash_erase", "zms_", "nvs_",
           "settings_subsys_init", "settings_save", "settings_load")


def settings(cfg: dict[str, str], dts: str) -> None:
    """! @brief 최종 보드·RCP·저장소 설정과 UART20 전용 구성을 검사합니다."""
    check(cfg.get("CONFIG_BOARD_TARGET") == f'"{BOARD}"', "DK 대상 불일치")
    for flag in REQUIRED:
        check(cfg.get("CONFIG_" + flag) == "y", "필수 설정 누락 " + flag)
    for flag in EXCLUDED:
        check(cfg.get("CONFIG_" + flag, "n") == "n", "허용하지 않는 설정 " + flag)
    tree = re.sub(r"/\*.*?\*/", "", dts, flags=re.S)
    uart = re.search(r"\buart20:\s*uart@c6000\s*\{([^{}]+)\}", tree)
    check(uart is not None and "zephyr,ot-uart = &uart20;" in tree and
          'status = "okay";' in uart[1] and "current-speed = < 0xf4240 >;" in uart[1] and
          "hw-flow-control;" in uart[1], "Spinel UART20 불일치")
    check("slot1_partition" not in tree and "storage_partition" not in tree and
          re.findall(r"\bpartition@([0-9a-fA-F]+)\s*\{", tree) == ["0", "10000"] and
          "reg = < 0x0 0xf800 >;" in tree and "reg = < 0x10000 0xb2000 >;" in tree,
          "DK 파티션 불일치")


def functions(names: set[str]) -> None:
    """! @brief 폐기된 섹션을 제외하고 실제 ELF의 무선 및 저장 함수 표를 확인합니다."""
    check(FUNCTIONS <= names, "RCP 함수 누락")
    check(not any(name.startswith(STORAGE) for name in names), "저장소 또는 KMU 함수 포함")


def read_elf(path: Path):
    """! @brief ELF의 파일 내용을 가진 할당 섹션만 물리 적재 주소로 변환합니다."""
    from elftools.elf.elffile import ELFFile
    from intelhex import IntelHex

    result = IntelHex()
    with path.open("rb") as stream:
        elf = ELFFile(stream)
        table = elf.get_section_by_name(".symtab")
        check(elf["e_machine"] == "EM_ARM" and table is not None, "ELF 형식 오류")
        functions({sym.name for sym in table.iter_symbols() if sym["st_info"]["type"] == "STT_FUNC"
                   and sym["st_shndx"] != "SHN_UNDEF"})
        for segment in elf.iter_segments():
            if segment["p_type"] != "PT_LOAD" or not segment["p_filesz"]:
                continue
            for section in elf.iter_sections():
                if (section["sh_type"] == "SHT_NOBITS" or not section["sh_size"] or
                        not section["sh_flags"] & 2 or not segment.section_in_segment(section)):
                    continue
                start = segment["p_paddr"] + section["sh_offset"] - segment["p_offset"]
                check(0 <= start < start + section["sh_size"] <= FACTORY, "ELF 적재 범위 초과")
                result.puts(start, section.data())
    return result


def compare(segments: list[tuple[int, int]], linked: list[tuple[int, int]],
            hex_data: bytes, elf_data: bytes, binary: bytes) -> dict:
    """! @brief HEX의 빈 구간·끝 주소·실제 바이트와 페이지 상한을 독립적으로 대조합니다."""
    check(segments and segments == linked and segments[0][0] == 0, "RCP 시작 주소 또는 구간 불일치")
    end = segments[-1][1]
    check(0 < end == len(binary) and binary == hex_data == elf_data, "RCP 이미지 불일치")
    limit = (end + PAGE - 1) // PAGE * PAGE
    check(limit <= FACTORY, "보호 영역의 페이지와 중첩")
    before = hashlib.shake_256(b"M44 synthetic DK B").digest(storage.END)
    after = binary + b"\xff" * (limit - end) + before[limit:]
    preserved = storage.compare(before, after, storage.Span("rram", 0, limit))
    check(all(preserved.values()), "가상 RRAM 보호 영역 변경")
    return {"segments": segments, "page_envelope": [0, limit], "simulated_preservation": preserved,
            "replaces_prior_application": True, "programming": "BLOCKED", "spinel": "NOT_RUN"}


def inspect(build: Path) -> dict:
    """! @brief NCS·도구 모음과 실제 RCP 빌드 산출물을 검사해 공개 가능한 지문만 반환합니다."""
    from intelhex import IntelHex

    out = build / "zephyr"
    version = (out / "include/generated/ncs_version.h").read_text(encoding="utf-8")
    cache = (build / "CMakeCache.txt").read_text(encoding="utf-8").replace("\\", "/")
    check(re.search(r'^#define NCS_VERSION_STRING\s+"3\.4\.2"$', version, re.M) and
          re.search(r"^APPLICATION_SOURCE_DIR:PATH=.+/v3\.4\.2/nrf/samples/openthread/coprocessor$", cache, re.M)
          and re.search(r"^ZEPHYR_SDK_INSTALL_DIR:INTERNAL=.+/5f5ef0cea0/opt/zephyr-sdk$", cache, re.M),
          "고정 SDK 또는 도구 모음 불일치")
    settings(config(out / ".config"), (out / "zephyr.dts").read_text(encoding="utf-8"))
    elf = read_elf(out / "zephyr.elf")
    image = IntelHex(str(out / "zephyr.hex"))
    check(len(image) > 0 and image.maxaddr() < FACTORY, "HEX 주소 초과")
    result = compare(image.segments(), elf.segments(), image.tobinstr(), elf.tobinstr(),
                     (out / "zephyr.bin").read_bytes())
    files = (".config", "zephyr.dts", "zephyr.elf", "zephyr.map", "zephyr.hex", "zephyr.bin")
    return dict(result, result="OFFLINE_MATCH_ONLY", target=BOARD, ncs="3.4.2", toolchain="5f5ef0cea0",
                uart="uart20", bps=1000000, hardware_flow_control=True,
                files={name: {"bytes": (out / name).stat().st_size, "sha256": digest(out / name)}
                       for name in files})


def main() -> None:
    """! @brief 장치 없이 단일 RCP 빌드 디렉터리만 읽습니다."""
    parser = argparse.ArgumentParser(description="DK B용 RAM 설정 RCP의 오프라인 검사")
    parser.add_argument("--build", type=Path, required=True)
    try:
        result = inspect(parser.parse_args().build)
    except (OSError, ValueError, ImportError) as exc:
        parser.exit(1, f"RCP 검사 중단 ({type(exc).__name__})\n")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
