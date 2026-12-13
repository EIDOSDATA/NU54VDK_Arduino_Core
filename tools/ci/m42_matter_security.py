#!/usr/bin/env python3
"""! @brief M42-W05의 개발용 증명서와 운영 키 이전 실패 경로를 장치 없이 검증합니다.
@details W03 보존 빌드 전용입니다. 키, 식별자, 등록 정보와 파일 내용은 출력하지 않습니다.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[2]
EVIDENCE = ROOT / "00_Docs/04_검증 기록/evidence"
MIGRATE = "CONFIG_NCS_SAMPLE_MATTER_OPERATIONAL_KEYS_MIGRATION_TO_ITS"
RESET = "CONFIG_NCS_SAMPLE_MATTER_FACTORY_RESET_ON_KEY_MIGRATION_FAILURE"
HUK = "CONFIG_HW_UNIQUE_KEY_WRITE_ON_CRYPTO_INIT"
DEFAULT_CERT = "CONFIG_CHIP_FACTORY_DATA_USE_DEFAULT_CERTS"
CASES = ("toff", "loff", "tzip", "lzip", "text", "lext")
PIDS = {"template": 0x8000, "light_bulb": 0x8005}


def check(condition: bool, reason: str) -> None:
    """! @brief 검증 실패 시 입력 내용을 노출하지 않고 원인만 보고합니다."""
    if not condition:
        raise ValueError(reason)


def digest(path: Path) -> str:
    """! @brief 원본 파일의 해시를 구합니다."""
    return hashlib.sha256(path.read_bytes()).hexdigest()


def migration_policy(config: dict, *, fault_test: bool = False) -> None:
    """! @brief 개발 기본값과 별도 실패 시험의 Kconfig 경계를 확인합니다."""
    check(config.get(RESET, "y" if fault_test else "n") == "n", "운영 키 이전 실패 시 자동 초기화 금지")
    check(config.get(MIGRATE, "n") == ("y" if fault_test else "n"), "운영 키 이전 모드 불일치")


def device_gate(*, matched: bool, state: str, factory_empty: bool, kmu_unused: bool,
                huk_provisioned: bool, auto_huk: bool, pending_update: bool, authorized: bool) -> None:
    """! @brief 개발 전용 최초 기록의 필수 조건을 모의 검사합니다. 장치 쓰기를 수행하지 않습니다."""
    check(matched is True and state == "new_test_device", "장치 또는 이전 배치 미확인")
    check(factory_empty is True and kmu_unused is True, "재주입 및 키 슬롯 상태 미확인 거부")
    check(huk_provisioned is True and auto_huk is False, "HUK 사전 준비 미확인 또는 암묵적 자동 기록 거부")
    check(pending_update is False, "미확정 이미지 또는 갱신 상태 미확인")
    check(authorized is True, "최초 기록 미승인")


def check_factory(file: Path, credentials: Path, pid: int) -> None:
    """! @brief SDK 시험 인증서인 경우에만 메모리에서 공개키 일치와 임의 메시지 서명을 확인합니다."""
    import cbor2
    from cryptography import x509
    from cryptography.hazmat.primitives import hashes
    from cryptography.hazmat.primitives.asymmetric import ec
    from intelhex import IntelHex

    image = IntelHex(str(file))
    check(image.minaddr() == 0x161000 and image.maxaddr() < 0x162000, "공장 데이터 영역 불일치")
    fields = cbor2.loads(image.tobinstr())
    check(fields["vendor_id"] == 0xfff1 and fields["product_id"] == pid, "시험 VID/PID 불일치")
    directory = credentials / "development/attestation"
    dac = (directory / f"Matter-Development-DAC-FFF1-{pid:04X}-Cert.der").read_bytes()
    pai = (directory / "Matter-Development-PAI-FFF1-noPID-Cert.der").read_bytes()
    root = credentials / "development/paa-root-certs/Chip-Test-PAA-FFF1-Cert.der"
    check(fields["dac_cert"] == dac and fields["pai_cert"] == pai, "시험 DAC 또는 PAI 불일치")
    device = x509.load_der_x509_certificate(dac)
    intermediate = x509.load_der_x509_certificate(pai)
    intermediate.verify_directly_issued_by(x509.load_der_x509_certificate(root.read_bytes()))
    device.verify_directly_issued_by(intermediate)
    key = ec.derive_private_key(int.from_bytes(fields["dac_key"], "big"), ec.SECP256R1())
    message = os.urandom(32)
    algorithm = ec.ECDSA(hashes.SHA256())
    device.public_key().verify(key.sign(message, algorithm), message, algorithm)
    check(isinstance(fields.get("discriminator"), int) and 0 <= fields["discriminator"] <= 4095,
          "개발용 디스크리미네이터 범위 불일치")
    check(all(fields.get(k) for k in ("spake2_it", "spake2_salt", "spake2_verifier", "passcode")),
          "개발 등록 정보 누락")


def inspect_case(folder: Path, ref: dict, credentials: Path) -> dict:
    """! @brief W03 원장의 설정과 빌드 입력을 확인하고 공개 가능한 판정만 돌려줍니다."""
    from m42_matter_layout import config

    sample = ref["sample"]
    inputs = ["zephyr/.config", sample + "/zephyr/.config", "mcuboot/zephyr/.config",
              sample + "/zephyr/zephyr.elf", sample + "/zephyr/zephyr.map"]
    for name in inputs:
        check(digest(folder / name) == ref["artifacts"][name]["sha256"], "W03 설정 또는 산출물 불일치")
    system, app, boot = [config(folder / name) for name in inputs[:3]]
    migration_policy(app)
    check(app.get(HUK) == "y", "W03의 HUK 자동 쓰기 설정 차이")
    check("migration_manager.cpp" not in (folder / sample / "build.ninja").read_text(encoding="utf-8"),
          "개발 빌드에 운영 키 이전 소스 포함")
    settings = ("CHIP_CRYPTO_PSA", "CHIP_FACTORY_DATA", "CHIP_FACTORY_DATA_GENERATE_ONBOARDING_CODES",
                "CHIP_FACTORY_DATA_GENERATE_SPAKE2_VERIFIER", "CHIP_CRYPTO_PSA_MIGRATE_DAC_PRIV_KEY",
                "CHIP_CRYPTO_PSA_DAC_PRIV_KEY_KMU", "CHIP_CRYPTO_PSA_DAC_PRIV_KEY_KMU_ENCRYPTED",
                "TRUSTED_STORAGE_BACKEND_AEAD_KEY_DERIVE_FROM_HUK", "TRUSTED_STORAGE_STORAGE_BACKEND_SETTINGS",
                "OPENTHREAD_PSA_NVM_BACKEND_ITS", "SETTINGS_ZMS", "PSA_INTERNAL_TRUSTED_STORAGE",
                "CHIP_FACTORY_RESET_ERASE_SETTINGS", "CHIP_LAST_FABRIC_REMOVED_ERASE_AND_REBOOT")
    check(all(app.get("CONFIG_" + key) == "y" for key in settings), "공장 데이터 또는 키 저장 설정 차이")
    check(all(app.get("CONFIG_" + key) != "y" for key in ("CHIP_CRYPTO_PSA_DAC_PRIV_KEY_ITS",
          "CHIP_STORE_KEYS_IN_KMU", "FPROTECT")), "KMU·ITS 또는 공장 영역 보호 설정 차이")
    check(system.get("SB_CONFIG_MATTER_FACTORY_DATA_GENERATE") == "y" and app.get(DEFAULT_CERT) == "y",
          "시험 인증서 전용 검사 대상이 아님")
    check(boot.get("CONFIG_BOOT_SIGNATURE_TYPE_ED25519") == "y" and boot.get("CONFIG_FPROTECT") == "y",
          "MCUboot 설정 불일치")
    for cfg, name in ((system, "SB_CONFIG_BOOT_SIGNATURE_KEY_FILE"), (app, "CONFIG_MCUBOOT_SIGNATURE_KEY_FILE"),
                      (boot, "CONFIG_BOOT_SIGNATURE_KEY_FILE")):
        check(Path(cfg[name].strip('"')).name == "root-ed25519.pem", "공개 예제 서명 키 설정 불일치")
    pid = PIDS[sample]
    check(int(app["CONFIG_CHIP_DEVICE_VENDOR_ID"], 0) == 0xfff1 and
          int(app["CONFIG_CHIP_DEVICE_PRODUCT_ID"], 0) == pid, "앱의 시험 VID/PID 불일치")
    check_factory(folder / "matter_factory_data/zephyr/factory_data.hex", credentials, pid)
    return {
        "sample": sample, "test_vid": "0xFFF1", "test_pid": f"0x{pid:04X}",
        "development_dac_pai_and_test_root_signatures": True,
        "development_dac_challenge_in_host_memory": True, "onboarding_fields_present": True,
        "dac_migration_target": "KMU_ENCRYPTED", "operational_key_migration_compiled": False,
        "reset_on_migration_error": False, "huk_write_on_crypto_init": app.get(HUK) == "y",
        "boot_fprotect": True, "application_fprotect": False, "mcuboot_key": "SDK_EXAMPLE_ED25519",
        "device_provisioning": "BLOCKED", "release_eligible": False,
    }


def inspect_dry_config(folder: Path, sample: str) -> dict:
    """! @brief 부팅 시 HUK 자동 쓰기와 기존 운영 키 이전을 끈 두 구성의 Kconfig를 확인합니다."""
    from m42_matter_layout import config

    path = folder / sample / "zephyr/.config"
    app = config(path)
    migration_policy(app)
    lines = path.read_text(encoding="utf-8").splitlines()
    for symbol in (HUK, MIGRATE):
        check(f"# {symbol} is not set" in lines and symbol not in app, "자동 쓰기 또는 이전 비활성 미확인")
    required = ("TRUSTED_STORAGE_BACKEND_AEAD_KEY_DERIVE_FROM_HUK", "CHIP_CRYPTO_PSA",
                "CHIP_CRYPTO_PSA_DAC_PRIV_KEY_KMU_ENCRYPTED", "CHIP_CRYPTO_PSA_MIGRATE_DAC_PRIV_KEY",
                "SETTINGS_ZMS")
    check(all(app.get("CONFIG_" + item) == "y" for item in required), "저장소 또는 DAC 이전 경로 변경")
    return {
        "scope": "cmake_only", "config_sha256": digest(path), "huk_write_on_crypto_init": False,
        "huk_required": True, "operational_key_migration": False, "reset_on_migration_error": False,
        "dac_migration_still_enabled": True, "link_and_boot": "NOT_RUN",
    }


def sdk_source(project: Path, name: str) -> str:
    """! @brief 줄바꿈을 정규화한 뒤 고정한 SDK 원본과 다른 시험 소스는 거부합니다."""
    original = subprocess.check_output(["git", "-C", project, "show", "HEAD:" + name])
    actual = (project / name).read_text(encoding="utf-8")
    check(actual == original.decode("utf-8").replace("\r\n", "\n"), "SDK 시험 소스가 원본과 다름")
    return actual


def fault_test(nrf: Path, compiler: Path) -> dict:
    """! @brief SDK 원본을 임시 호스트 대역과 연결해 두 번째 패브릭의 이전 오류를 주입합니다."""
    source = nrf / "samples/matter/common/src/migration"
    for name in ("migration_manager.cpp", "migration_manager.h"):
        sdk_source(nrf, "samples/matter/common/src/migration/" + name)
    psa = sdk_source(nrf.parent / "modules/lib/matter", "src/crypto/PSAOperationalKeystore.cpp")
    start = psa.index("CHIP_ERROR PSAOperationalKeystore::MigrateOpKeypairForFabric(")
    method = psa[start:psa.index("\n}\n", start) + 3]
    test = ROOT / "tests/host/m42_migration_fault.cpp"
    env = dict(os.environ)
    env["PATH"] = str(compiler.parent) + os.pathsep + env["PATH"]
    output = {}
    with tempfile.TemporaryDirectory(prefix="m42-fault-") as tmp:
        folder = Path(tmp)
        (folder / "m42_psa_op.inc").write_text(method, encoding="utf-8")
        for path in ("app/server/Server.h", "app/group_data_provider.h", "crypto/OperationalKeystore.h",
                     "crypto/PersistentStorageOperationalKeystore.h", "zephyr/logging/log.h"):
            header = folder / path
            header.parent.mkdir(parents=True, exist_ok=True)
            header.write_text("#pragma once\n", encoding="utf-8")
        for label, reset, expected in (("explicit_no_reset", False, "ERROR_PROPAGATED_MOCK_RETRY_OK"),
                                       ("unsafe_control", True, "CONTROL_RESET_REQUESTED")):
            exe = folder / (label + (".exe" if os.name == "nt" else ""))
            defines = ["-D" + MIGRATE + "=1"]
            if reset:
                defines.append("-D" + RESET + "=1")
            else:
                migration_policy({MIGRATE: "y", RESET: "n"}, fault_test=True)
            subprocess.run([compiler, "-std=c++17", "-Wall", "-Wextra", "-Werror", "-UNDEBUG",
                            *defines, "-I", folder, "-I", source, test, "-o", exe], check=True, env=env)
            observed = subprocess.check_output([exe], text=True, env=env, timeout=15).strip()
            check(observed == expected, "운영 키 오류 주입 결과 불일치")
            output[label] = {"result": observed, "factory_reset_requests_per_fault": int(reset),
                             "original_failure_returned": not reset}
    return {"sdk_manager_sha256": digest(source / "migration_manager.cpp"),
            "mock_lf_sha256": hashlib.sha256(test.read_text(encoding="utf-8").encode()).hexdigest(),
            "compiler": subprocess.check_output([compiler, "--version"], text=True, env=env).splitlines()[0],
            "psa_method_lf_sha256": hashlib.sha256(method.encode()).hexdigest(),
            "scope": "NCS manager + Matter PSA migration method, mock storage and crypto, fabrics 1/2/3",
            "faults": ["export_old", "write_new", "remove_old_after_write"],
            "mock_retries_without_reset": 3, "mock_keys_retained_per_retry": 3,
            "failed_fabric": 2, "injected_results": output, "physical_storage": "NOT_RUN"}


def inspect_rcp(build: Path) -> dict:
    """! @brief 보조 DK용 RCP의 UART·흐름 제어·기존 저장 영역과의 중첩을 확인합니다."""
    from intelhex import IntelHex
    from m42_matter_layout import config

    out = build / "coprocessor/zephyr"
    cfg = config(out / ".config")
    dts = (out / "zephyr.dts").read_text(encoding="utf-8")
    port = re.search(r"uart20: uart@[a-f0-9]+ \{([^{}]+)", dts)
    check(cfg.get("CONFIG_OPENTHREAD_COPROCESSOR_RCP") == "y" and
          cfg.get("CONFIG_OPENTHREAD_NORDIC_LIBRARY_RCP") == "y" and
          "zephyr,ot-uart = &uart20;" in dts and port is not None and
          "current-speed = < 0xf4240 >;" in port[1] and "hw-flow-control;" in port[1], "RCP UART 설정 불일치")
    check("storage_partition: partition@174000" in dts and "reg = < 0x174000 0x9000 >;" in dts and
          cfg.get("CONFIG_SETTINGS_ZMS") == "y", "RCP 저장소 확인 필요")
    check(cfg.get(HUK) != "y", "RCP HUK 자동 기록 설정 확인 필요")
    image = IntelHex(str(out / "zephyr.hex"))
    check(image.minaddr() == 0 and image.maxaddr() < 0x161000, "RCP 이미지 주소 확인 필요")
    return {
        "target": "nrf54l15dk/nrf54l15/cpuapp", "sample": "nrf/samples/openthread/coprocessor",
        "zephyr_ot_uart": "uart20", "bps": 1000000, "hardware_flow_control": True,
        "huk_write_on_crypto_init": False, "shared_arduino_settings": [0x174000, 0x17d000],
        "segments": image.segments(), "flash_and_spinel": "NOT_RUN",
        "files": {name: {"bytes": (out / name).stat().st_size, "sha256": digest(out / name)}
                  for name in ("zephyr.elf", "zephyr.hex", "zephyr.bin", "zephyr.map", "zephyr.dts", ".config")},
    }


def main() -> None:
    """! @brief 고정 SDK와 보존된 개발 빌드를 읽고 비밀값을 제외한 결과만 출력합니다."""
    import sys

    parser = argparse.ArgumentParser(description="M42-W05 개발 자격 증명·이전 실패·RCP 호스트 검사")
    for name in ("workspace", "builds", "rcp", "compiler", "dry-configs"):
        parser.add_argument("--" + name, required=True, type=Path)
    parser.add_argument("--toff", type=Path)
    args = parser.parse_args()
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    workspace = args.workspace.resolve()
    lock = json.loads((ROOT / "tools/ci/ncs-3.4.2.lock.json").read_text(encoding="utf-8"))
    w03 = json.loads((EVIDENCE / "m42-matter-layout-windows11.json").read_text(encoding="utf-8"))
    for project in ("nrf", "zephyr", "modules/lib/matter", "bootloader/mcuboot"):
        actual = subprocess.check_output(["git", "-C", workspace / project, "rev-parse", "HEAD"], text=True).strip()
        check(actual == w03["sdk_revisions_and_local_diff"][project]["revision"], "W03 SDK 리비전 불일치")
    check(lock["windows_toolchain"]["bundle_id"] == w03["toolchain_bundle"], "SDK 도구 번들 불일치")
    check(lock["ncs"]["tag"].removeprefix("v") == w03["ncs"] == "3.4.2", "NCS 버전 불일치")
    check(lock["ncs"]["revision"] == w03["sdk_revisions_and_local_diff"]["nrf"]["revision"], "NCS 커밋 불일치")
    credentials = workspace / "modules/lib/matter/credentials"
    cases = {}
    for name in CASES:
        folder = args.toff if name == "toff" and args.toff else args.builds / name
        cases[name] = inspect_case(folder, w03["builds"][name], credentials)
    result = {
        "schema_version": 1, "milestone": "M42-W05", "result": "PASS_HOST_ONLY",
        "ncs": "3.4.2", "toolchain_bundle": w03["toolchain_bundle"],
        "sdk_revisions": {name: w03["sdk_revisions_and_local_diff"][name]["revision"]
                          for name in ("nrf", "zephyr", "modules/lib/matter", "bootloader/mcuboot")},
        "test_paa": "Chip-Test-PAA-FFF1-Cert.der", "cases": cases,
        "fault_injection": fault_test(workspace / "nrf", args.compiler.resolve()),
        "rcp": inspect_rcp(args.rcp),
        "dry_configs": {name: inspect_dry_config(args.dry_configs / ("check-" + name), cases[name]["sample"])
                        for name in ("toff", "loff")},
        "sdk_local_diff": "See W03. Migration source checked against Git. Clean CI reproduction not established.",
        "physical_kmu_or_its": "NOT_RUN", "ota": "NOT_RUN", "commissioning": "NOT_RUN",
        "m43_entry": "BUILD_AND_HOST_ONLY", "hardware_upload": "HOLD",
    }
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
