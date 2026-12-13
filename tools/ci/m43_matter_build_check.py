#!/usr/bin/env python3
"""! @brief M43의 Arduino CLI 빌드를 다시 읽어 서명과 생성 모델, 이미지 분리를 확인합니다.
@details 빌드 캐시가 보존된 개발 PC에서 고정 SDK의 Python으로 실행합니다. 장치와 통신하지 않습니다.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import re
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools/nu54-builder/src"))
sys.path.insert(0, str(ROOT / "tools/ci"))
from m42_matter_layout import linker_map, parse_dts
from m42_matter_security import check_factory
from nu54_builder_impl import artifacts, matter_build
from nu54_builder_impl.cache import cache_key_for_manifest
from nu54_builder_impl.common import AdapterError, file_sha256, optional_file_sha256
from nu54_builder_impl.environment import tool_environment


def expect(condition: bool, reason: str) -> None:
    """! @brief 검증 실패 시 설정 원문을 출력하지 않습니다."""
    if not condition:
        raise ValueError(reason)


def load(path: Path, profile: str) -> tuple[dict, Path]:
    """! @brief 현재 빌드에 연결된 캐시, 실제 소스와 내보낸 네 파일을 대조합니다."""
    manifest = json.loads(path.read_text(encoding="utf-8"))
    context = manifest["context"]
    cache = manifest["cache"]
    target = cache["input_manifest"]["target"]
    expect(context["profile"] == target["profile"] == profile and context["state"] == "built",
           "선택한 Feature set 또는 빌드 완료 상태 불일치")
    expect(context["sysbuild"] is manifest["sysbuild"] is target["sysbuild"] is (profile == "matter"),
           "sysbuild 활성 상태 불일치")
    expect(context["fqbn"] == target["fqbn"] == manifest["fqbn"], "Arduino 보드 선택 불일치")
    expect(context["ncs_version"] == "v3.4.2", "SDK 버전 불일치")
    expect(context["cache_key"] == cache["key"] == cache_key_for_manifest(cache["input_manifest"]),
           "캐시 키 불일치")
    build = Path(context["zephyr_build_dir"])
    expect(build.resolve() == Path(cache["cache_dir"]).resolve() / "build", "캐시 디렉터리 불일치")
    expect(optional_file_sha256(Path(context["app_dir"]) / "sources.cmake") == cache["source_manifest_sha256"],
           "소스 목록 불일치")
    for source in manifest["source_inputs"]["sources"]:
        expect(file_sha256(Path(source["compiled_path"])) == source["sha256"], "컴파일 소스 변경")
    expect(set(manifest["artifacts"]) == {"elf", "map", "bin", "hex"}, "내보내기 목록 불일치")
    for extension in manifest["artifacts"]:
        artifacts.validate_manifest_artifact(manifest, extension, path.parent)
    return manifest, build


def linked_images(build: Path) -> dict:
    """! @brief 두 이미지의 최종 메모리 배치와 부트로더 보호를 앱과 별도로 대조합니다."""
    results = {}
    for image, label in (("app", "slot0"), ("mcuboot", "boot")):
        directory = build / image / "zephyr"
        parts = parse_dts((directory / "zephyr.dts").read_text(encoding="utf-8"), label, "off")
        config = matter_build.settings(directory / ".config")
        layout = (directory / "zephyr.map").read_text(encoding="utf-8", errors="replace")
        end = re.search(r"(0x[0-9a-f]+)\s+_image_ram_end = ", layout)
        expect(end is not None, "RAM 끝 주소 누락")
        used = {"RAM": int(end[1], 16) - 0x20000000, "FLASH": (directory / "zephyr.bin").stat().st_size}
        expect(0 < used["RAM"] <= 262144, "RAM 영역 초과")
        results[image] = {
            "map": linker_map(directory, config, parts[label], used),
            "bin_bytes": used["FLASH"], "ram_extent_bytes": used["RAM"],
            "boot_write_protection": config.get("CONFIG_FPROTECT") == "y",
        }
    return results


def check_installation(path: Path, platform: Path, archive: Path, revision: str) -> dict:
    """! @brief 설치 바이트, 캐시의 리비전과 실제로 컴파일한 스케치를 함께 확인합니다."""
    from host_native_package_consumer import check_installed

    data = json.loads(path.read_bytes())
    context = data["context"]
    adapter = data["cache"]["input_manifest"]["adapter"]
    model = matter_build.selected_model(data["fqbn"])
    expect(platform == Path(context["platform_root"]).resolve() == Path(adapter["platform_root"]).resolve(),
           "설치 폴더와 빌드한 플랫폼 경로가 다릅니다.")
    expect(adapter["embedded_core_revision"] == revision, "빌드 캐시의 소스 커밋이 다릅니다.")
    receipt = check_installed(platform, archive, data["product_identity"]["package_version"], revision)
    root = Path(context["sketch_root"]).resolve()
    metadata = json.loads((platform / "libraries/example-metadata.json").read_bytes())
    matches = [platform / entry["path"] for entry in metadata["examples"].values()
               if entry.get("recommended_profile") == "matter" and entry.get("matter_model") == model]
    expect(len(matches) == 1 and matches[0].resolve().parent == root, "설치 예제와 선택한 모델이 다릅니다.")
    expect(matches[0].name + ".nu54-build.json" == path.name, "예제 파일명과 빌드 기록이 다릅니다.")
    files = {Path(item["source_path"]).resolve() for item in data["source_inputs"]["sources"]}
    library = platform / "libraries/NUCODE_Matter/src"
    expected = {source.resolve() for source in library.rglob("*") if source.suffix in {".cpp", ".c"}}
    expect(bool(expected) and expected <= files, "설치한 Matter 소스가 빌드 입력에서 누락됐습니다.")
    return {**receipt, "sketch": matches[0].name, "model": model, "archive_sha256": file_sha256(archive),
            "sketch_sha256": file_sha256(matches[0]), "cache_reused": context["cache_reused"]}


def check_matter(path: Path) -> dict:
    """! @brief 개발용 인증서와 산출물, SDK 단일 진입점, 수신 제한의 적용 대상을 확인합니다."""
    data, build = load(path, "matter")
    tools = tool_environment(ROOT)
    sdk = tools["ncs_root"]
    recorded = data["cache"]["input_manifest"]["ncs"]["matter"]
    model = matter_build.selected_model(data["fqbn"])
    expect(recorded == matter_build.sdk_inputs(sdk, tools["sdk_lock"], tools["git"], model=model),
           "데이터 모델 또는 SDK 변경")
    files, report = matter_build.inspect(build, tools, model)
    expect(report == data["matter"], "빌드 직후의 검증 원장과 다름")
    for key, file in files.items():
        expect(file_sha256(file) == data["artifacts"][key]["sha256"], "내보낸 앱과 캐시 산출물 불일치")
    check_factory(build / "matter_factory_data/zephyr/factory_data.hex",
                  sdk / "modules/lib/matter/credentials", 0x8000)
    commands = json.loads((build / "app/compile_commands.json").read_text(encoding="utf-8"))
    sources = [Path(item["file"]).as_posix() for item in commands]
    sketch = path.name.removesuffix(".nu54-build.json") + ".cpp"
    for name in ("cores/arduino/main.cpp", sketch, "NUCODE_Matter.cpp",
                 "NUCODE_Matter/src/internal/MatterEndpoint.cpp", "NUCODE_Matter/src/internal/MatterButton.cpp",
                 "NUCODE_Matter/src/internal/MatterBackend.cpp", "NUCODE_Matter/src/internal/MatterBoot.c",
                 "samples/matter/common/src/app/matter_init.cpp", f"{model}/src/default_zap/zap-generated/callback-stub.cpp"):
        expect(sum(source.endswith("/" + name) for source in sources) == 1, "소스 누락 또는 중복 " + name)
    for option, target in (("Nu54DeferConfirmation", "matter_init.cpp"),
                           ("Nu54DeferRequestor", "matter_event_handler.cpp"),
                           ("matter_stream.h", "dfu_target_mcuboot.c")):
        matches = [Path(item["file"]).name for item in commands if option in item["command"]]
        expect(matches == [target], "소스별 보호 옵션 불일치 " + option)
    dts = (build / "app/zephyr/zephyr.dts").read_text(encoding="utf-8")
    pins = re.findall(r"^\s*arduino_p[012]_\d\d:", dts, re.M)
    expect(len(pins) == 31, "Arduino 핀 개수 불일치")
    expect(all(marker in dts for marker in ("pwm-led0 = &pwm_led1;", "pwms = < &pwm20 0x0 0x1312d00 0x0 >;",
                                            "pinctrl-0 = < &pwm20_default >;", "psels = < 0x1600002a >;",
                                            "arduino_p1_10: pin-p1-10", "gpios = < &gpio1 0xa 0x0 >;")),
           "보드의 LED1과 PWM20 채널 배치 불일치")
    pwm = matter_build.settings(build / "app/zephyr/.config").get("CONFIG_PWM") == "y"
    expect(pwm == (model == "light_bulb"), "조명 모델과 PWM 점유 불일치")
    expect(all(f"NUCODE_MATTER_MODEL={matter_build.MODELS.index(model)}" in item["command"]
               for item in commands if Path(item["file"]).name in (sketch, "MatterEndpoint.cpp")),
           "스케치 또는 endpoint의 모델 번호 불일치")
    expect(data["context"]["selected_libraries"] == ["NUCODE_Matter"], "라이브러리 선택 불일치")
    return {
        "result": "PASS_BUILD_ONLY", "matter": report, "sdk_inputs": recorded, "pin_count": len(pins),
        "linked_images": linked_images(build), "led1": {"pwm": "PWM20.0", "gpio": "P1.10", "pwm_driver": pwm},
        "development_dac_challenge": True, "signature_verification": ["hex", "bin"],
        "artifacts": {name: {"bytes": file.stat().st_size, "sha256": file_sha256(file)} for name, file in files.items()},
        "flash": data["resource_audit"]["flash"], "ram": data["resource_audit"]["ram"],
        "cache_key": data["cache"]["key"], "hardware": "NOT_RUN",
    }


def check_rejections(path: Path) -> list[str]:
    """! @brief 성공한 빌드의 복사본만 변경하고 수신 범위와 보호 설정 위반을 거부하는지 확인합니다."""
    from intelhex import IntelHex

    manifest, build = load(path, "matter")
    model = matter_build.selected_model(manifest["fqbn"])
    sdk = tool_environment(ROOT)["ncs_root"]
    app = build / "app/zephyr"
    binary = app / "zephyr.signed.bin"
    data = binary.read_bytes()
    bundle = (build / "dfu_multi_image.bin").read_bytes()
    ota = (build / "matter.ota").read_bytes()
    refused = []

    def reject(name, operation, *args):
        """! @brief 빌더가 명시적으로 거부한 경우만 집계합니다."""
        try:
            operation(*args)
        except AdapterError:
            refused.append(name)
            return
        raise ValueError("잘못된 입력이 통과했습니다. " + name)

    def flip(value: bytes, offset: int) -> bytes:
        """! @brief 한 비트만 변경합니다."""
        copy = bytearray(value)
        copy[offset] ^= 1
        return bytes(copy)

    for name, index in (("ota_magic", 0), ("ota_total", 4), ("ota_header_size", 12),
                        ("ota_digest", len(ota) - len(bundle) - 2), ("ota_payload", -1),
                        ("ota_number", ota.index(bytes.fromhex("00020403"), 16)),
                        ("ota_label", ota.index(b"3.4.2+0", 16))):
        reject(name, matter_build.validate_update, bundle, flip(ota, index), data, sdk)
    reject("dfu_image", matter_build.validate_update, bundle, ota, flip(data, 4096), sdk)
    reject("dfu_length", matter_build.validate_update, flip(bundle, 1), ota, data, sdk)
    reject("factory_as_app", matter_build.app_write_plan, build / "matter_factory_data/zephyr/factory_data.hex", binary)
    reject("boot_as_app", matter_build.app_write_plan, build / "mcuboot/zephyr/zephyr.hex", binary)
    with tempfile.TemporaryDirectory() as folder:
        root = Path(folder)
        raw = root / "test.bin"
        image = root / "test.hex"
        for name, index in (("magic", 0), ("origin", 4), ("header", 8),
                            ("length", 12), ("flags", 16), ("version", 20)):
            content = flip(data, index)
            raw.write_bytes(content)
            lines = IntelHex()
            lines.frombytes(content, offset=0xd000)
            lines.write_hex_file(str(image))
            reject("app_" + name, matter_build.app_write_plan, image, raw)
        raw.write_bytes(bytes(matter_build.CAPACITY + 1))
        reject("oversize", matter_build.app_write_plan, app / "zephyr.signed.hex", raw)

        for file in ("app/zephyr/zephyr.dts", "app/build.ninja", "mcuboot/zephyr/zephyr.dts",
                     "app/zephyr/.config", "zephyr/.config", "mcuboot/zephyr/.config", "domains.yaml"):
            target = root / file
            target.parent.mkdir(parents=True, exist_ok=True)
            content = (build / file).read_text(encoding="utf-8")
            if file == "domains.yaml":
                content = content.replace(build.as_posix(), root.as_posix())
            target.write_text(content, encoding="utf-8", newline="\n")
        matter_build.validate_configuration(root, sdk, model)
        alternative = "template" if model != "template" else "light_bulb"
        reject("wrong_model", matter_build.validate_configuration, root, sdk, alternative)
        if model in matter_build.ICD_MODELS:
            config = root / "app/zephyr/.config"
            original = config.read_text(encoding="utf-8")
            for flag in ("CHIP_ICD_CHECK_IN_SUPPORT", "CHIP_ICD_UAT_SUPPORT"):
                config.write_text(original.replace(f"CONFIG_{flag}=y", f"# CONFIG_{flag} is not set"),
                                  encoding="utf-8", newline="\n")
                reject(flag.lower(), matter_build.validate_configuration, root, sdk, model)
            config.write_text(original, encoding="utf-8", newline="\n")
        graph = root / "app/build.ninja"
        ninja = graph.read_text(encoding="utf-8")
        graph.write_text(ninja + f"\nDEFINES = -DNUCODE_MATTER_{alternative.upper()}=1\n", encoding="utf-8")
        reject("duplicate_model", matter_build.validate_configuration, root, sdk, model)
        graph.write_text(ninja, encoding="utf-8", newline="\n")
        if model == "light_bulb":
            dts = root / "app/zephyr/zephyr.dts"
            original = dts.read_text(encoding="utf-8")
            dts.write_text(original.replace("nucode,policy = < 0x5 >;", "nucode,policy = < 0x2 >;"), encoding="utf-8")
            reject("gpio_conflict", matter_build.validate_configuration, root, sdk, model)
            prefix, label, rest = original.partition("pwm20_default: pwm20_default")
            dts.write_text(prefix + label + rest.replace("0x1600002a", "0x1600002b", 1), encoding="utf-8")
            reject("pwm_pin", matter_build.validate_configuration, root, sdk, model)
            dts.write_text(original, encoding="utf-8", newline="\n")
        for file, name, old, new in (
            ("mcuboot/zephyr/.config", "boot_protection", "CONFIG_FPROTECT=y", "# CONFIG_FPROTECT is not set"),
            ("app/zephyr/.config", "huk_write", "# CONFIG_HW_UNIQUE_KEY_WRITE_ON_CRYPTO_INIT is not set",
             "CONFIG_HW_UNIQUE_KEY_WRITE_ON_CRYPTO_INIT=y"),
            ("app/zephyr/.config", "key_import", "# CONFIG_NCS_SAMPLE_MATTER_OPERATIONAL_KEYS_MIGRATION_TO_ITS is not set",
             "CONFIG_NCS_SAMPLE_MATTER_OPERATIONAL_KEYS_MIGRATION_TO_ITS=y"),
            ("app/zephyr/.config", "model_path", matter_build.zap_path(model), matter_build.zap_path(alternative)),
            ("app/zephyr/.config", "serial", "CONFIG_NUCODE_ARDUINO_SERIAL=y", "CONFIG_NUCODE_ARDUINO_SERIAL=n"),
            ("app/zephyr/.config", "auto_window", "# CONFIG_CHIP_ENABLE_PAIRING_AUTOSTART is not set",
             "CONFIG_CHIP_ENABLE_PAIRING_AUTOSTART=y"),
            ("app/zephyr/.config", "erase_all_settings", "# CONFIG_CHIP_FACTORY_RESET_ERASE_SETTINGS is not set",
             "CONFIG_CHIP_FACTORY_RESET_ERASE_SETTINGS=y"),
            ("app/zephyr/.config", "dac_slot", "CONFIG_CHIP_CRYPTO_PSA_DAC_PRIV_KEY_KMU_SLOT_ID=176",
             "CONFIG_CHIP_CRYPTO_PSA_DAC_PRIV_KEY_KMU_SLOT_ID=177"),
            ("app/zephyr/.config", "thread_auto_start", "CONFIG_OPENTHREAD_MANUAL_START=y",
             "# CONFIG_OPENTHREAD_MANUAL_START is not set"),
            ("app/zephyr/.config", "missing_mtd", "CONFIG_OPENTHREAD_MTD=y",
             "# CONFIG_OPENTHREAD_MTD is not set"),
            ("app/zephyr/.config", "conflicting_ftd", "# CONFIG_OPENTHREAD_FTD is not set",
             "CONFIG_OPENTHREAD_FTD=y"),
            ("app/zephyr/.config", "duplicate_thread", "# CONFIG_NUCODE_ARDUINO_OPENTHREAD is not set",
             "CONFIG_NUCODE_ARDUINO_OPENTHREAD=y"),
            ("app/zephyr/.config", "last_fabric_reset", "CONFIG_CHIP_LAST_FABRIC_REMOVED_NONE=y",
             "CONFIG_CHIP_LAST_FABRIC_REMOVED_ERASE_AND_REBOOT=y"),
            ("app/zephyr/.config", "test_triggers", "# CONFIG_NCS_SAMPLE_MATTER_TEST_EVENT_TRIGGERS is not set",
             "CONFIG_NCS_SAMPLE_MATTER_TEST_EVENT_TRIGGERS=y"),
            ("zephyr/.config", "factory_merge", "# SB_CONFIG_MATTER_FACTORY_DATA_MERGE_WITH_FIRMWARE is not set",
             "SB_CONFIG_MATTER_FACTORY_DATA_MERGE_WITH_FIRMWARE=y"),
            ("mcuboot/zephyr/zephyr.dts", "boot_storage", "0x162000 0xa000", "0x163000 0xa000"),
            ("app/zephyr/zephyr.dts", "app_storage", "0x161000 0x1000", "0x162000 0x1000"),
            ("app/build.ninja", "early_confirm", "Nu54DeferConfirmation", "Invalid"),
            ("app/build.ninja", "early_start", "Nu54DeferRequestor", "Invalid"),
            ("app/build.ninja", "unbounded", "matter_stream.h", "other.h"),
        ):
            target = root / file
            content = target.read_text(encoding="utf-8")
            expect(old in content, "검사 기준 누락 " + name)
            target.write_text(content.replace(old, new), encoding="utf-8", newline="\n")
            reject(name, matter_build.validate_configuration, root, sdk, model)
            target.write_text(content, encoding="utf-8", newline="\n")
    return refused


def check_isolation(path: Path, profile: str) -> dict:
    """! @brief 일반 스케치의 설정과 링크 입력에 Matter 의존성이 없는지 검사합니다."""
    data, build = load(path, profile)
    expect("matter" not in data and "matter" not in data["cache"]["input_manifest"]["ncs"], "일반 캐시 오염")
    config = matter_build.settings(build / "zephyr/.config")
    expect(config.get("CONFIG_CHIP") != "y" and config.get("CONFIG_BOOTLOADER_MCUBOOT") != "y",
           "일반 스케치에 Matter 또는 MCUboot 활성화")
    graph = (build / "build.ninja").read_text(encoding="utf-8")
    expect(all(name not in graph for name in (
        "NUCODE_Matter.cpp", "MatterBackend.cpp", "MatterBoot.c", "MatterEndpoint.cpp", "MatterButton.cpp",
        "matter_init.cpp", "matter_stream.h", "matter_guard.cpp", "zap-generated/callback-stub.cpp")),
           "일반 빌드에 Matter 소스 포함")
    thread = profile == "openthread_mtd"
    expect((config.get("CONFIG_BT") == "y") == (profile == "ble"), "BLE 소유권 불일치")
    expect((config.get("CONFIG_NUCODE_ARDUINO_OPENTHREAD") == "y") == thread and
           ("openthread_resume.c" in graph) == thread, "기존 Thread 복구 경로 불일치")
    if thread:
        expect(config.get("CONFIG_OPENTHREAD_MTD_SED") == config.get("CONFIG_OPENTHREAD_SHELL") == "y",
               "Thread 자식 역할 또는 셸 누락")
    if profile == "ble":
        expect("NUCODE_BLE.cpp" in graph and "NUCODE_BLE" in data["context"]["selected_libraries"],
               "NUS 라이브러리 누락")
    artifacts.reject_matter_flash(build, sysbuild=False)
    return {"result": f"PASS_{profile.upper()}_ISOLATION", "elf_sha256": data["artifacts"]["elf"]["sha256"],
            "flash": data["resource_audit"]["flash"], "ram": data["resource_audit"]["ram"],
            "cache_key": data["cache"]["key"]}


def main() -> None:
    """! @brief 경로와 등록 비밀값을 제외한 검증 수치만 출력합니다."""
    parser = argparse.ArgumentParser()
    parser.add_argument("--matter", type=Path, required=True)
    parser.add_argument("--standard", type=Path)
    parser.add_argument("--ble", type=Path, help="BLE NUS 회귀 빌드의 매니페스트입니다.")
    parser.add_argument("--openthread-mtd", type=Path, help="Thread CLI 회귀 빌드의 매니페스트입니다.")
    parser.add_argument("--test-rejections", action="store_true", help="복사한 빌드의 거부 조건을 검사합니다.")
    parser.add_argument("--installed", type=Path, help="Boards Manager로 설치한 플랫폼 폴더입니다.")
    parser.add_argument("--archive", type=Path, help="설치한 ZIP입니다.")
    parser.add_argument("--revision", help="패키지를 생성한 소스 커밋입니다.")
    options = parser.parse_args()
    inputs = (options.installed, options.archive, options.revision)
    if any(inputs) and not all(inputs):
        parser.error("설치본 대조에는 --installed, --archive, --revision이 모두 필요합니다.")
    try:
        report = check_matter(options.matter.resolve())
        if options.installed:
            report["installation"] = check_installation(
                options.matter.resolve(), options.installed.resolve(), options.archive.resolve(), options.revision)
        if options.test_rejections:
            report["rejected_inputs"] = check_rejections(options.matter.resolve())
        keys = {report["cache_key"]}
        for profile in ("standard", "ble", "openthread_mtd"):
            path = getattr(options, profile)
            if path:
                report[profile] = check_isolation(path.resolve(), profile)
                key = report[profile]["cache_key"]
                expect(key not in keys, "프로필 간 캐시 키 중복")
                keys.add(key)
    except (ValueError, AdapterError) as error:
        raise SystemExit(str(error)) from None
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
