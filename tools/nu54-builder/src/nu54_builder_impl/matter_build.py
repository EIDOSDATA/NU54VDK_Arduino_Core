"""! @brief Matter over Thread 빌드 전용 프로필을 고정된 NCS 샘플의 데이터 모델에 연결합니다."""
from __future__ import annotations

import hashlib
import io
from pathlib import Path
import re
import struct

from .common import (
    AdapterError, atomic_write_bytes_if_changed, atomic_write_text, canonical_path, exact_git_revision,
    file_sha256, tree_content_sha256,
)

DEVELOPMENT_DAC = "modules/lib/matter/credentials/development/attestation/Matter-Development-DAC-FFF1-8000-Cert.der"
DAC_SHA256 = "c8a61ea163c0c5074475d8a6a996a41f402bd84864c8079f25feda74805ee172"

MODELS = (
    "template", "light_bulb", "contact_sensor", "temperature_sensor", "light_switch",
    "thermostat", "window_covering", "closure", "manufacturer_specific", "smoke_co_alarm",
)


ICD_MODELS = ("contact_sensor", "temperature_sensor", "smoke_co_alarm")


def validate_windows_archive_path(build: Path, sdk: Path, model: str) -> None:
    """! @brief 고정 GN의 제조사 오브젝트가 Windows GNU ar의 260자 경계에 닿는지 확인합니다."""
    if model != "manufacturer_specific":
        return
    generated = (sdk / "nrf" / zap_path(model)).parent / "zap-generated"
    folder = build / "app/modules/connectedhomeip/obj/ABS_PATH" / generated.as_posix().replace(":", "")
    obj = folder / "app-common/zap-generated/libClusterObjects.cluster-objects.cpp.o"
    length = len(obj.as_posix().encode("utf-16-le")) // 2
    if length >= 260:
        raise AdapterError(
            f"[NU54:E_MATTER_PATH] 제조사 모델의 GNU ar 입력 경로가 {length}자입니다. "
            f"NUCODE_BUILD_CACHE_ROOT에 현재보다 {length - 259}자 이상 짧은 로컬 전용 폴더를 지정해 주세요."
        )


def selected_model(fqbn: str) -> str:
    """! @brief Arduino 메뉴가 생략된 기존 스케치는 템플릿을 사용합니다."""
    options = fqbn.split(":", 3)
    values = [token.partition("=")[2] for token in options[3].split(",")
              if token.partition("=")[0] == "matter_model"] if len(options) == 4 else []
    require(not values or (len(values) == 1 and values[0] in MODELS), "Matter 모델 선택이 중복되거나 잘못됐습니다.")
    return values[0] if values else "template"


def zap_path(model: str) -> str:
    """! @brief 모델별 SDK 원본 파일명을 허용 목록에 한정합니다."""
    require(model in MODELS, "지원하지 않는 Matter 모델입니다.")
    stem = "window-app" if model == "window_covering" else model
    return f"samples/matter/{model}/src/default_zap/{stem}.zap"


PARTITIONS = {
    "boot": (0, 0xD000), "slot0": (0xD000, 0xA9000), "slot1": (0xB6000, 0xAA000),
    "factory_data": (0x161000, 0x1000), "storage": (0x162000, 0xA000),
}
UPDATE_START = PARTITIONS["slot1"][0] + 0x1000
CAPACITY = PARTITIONS["slot1"][1] - 0x1000 - 0x3000


def validate_sources(paths: dict[str, Path], records: list[dict]) -> None:
    """! @brief 스케치, 코어, 보드와 전용 라이브러리 밖의 소스와 헤더 전용 라이브러리를 거부합니다."""
    platform = paths["platform_root"]
    roots = tuple(canonical_path(path) for path in (
        paths["sketch_root"], paths["build_path"] / "sketch", platform / "cores/arduino",
        platform / "variants/nu54dk", platform / "libraries/NUCODE_Matter/src",
    ))
    for record in records:
        for name in (record["source"], *record["include_dirs"]):
            path = canonical_path(name)
            if not any(path.is_relative_to(root) for root in roots):
                raise AdapterError("[NU54:E_FEATURE_PROFILE] Matter는 NUCODE_Matter 라이브러리만 허용합니다.")


def materialize(app: Path, sketch: Path, template: Path, profile: dict, model: str = "template") -> None:
    """! @brief 부팅·저장소·무선 소유권을 교체할 수 있는 스케치 입력을 차단합니다."""
    for name in ("prj.conf", "app.overlay", "sysbuild.conf", "sysbuild", "nucode-build.json"):
        if (sketch / name).exists():
            raise AdapterError(f"[NU54:E_MATTER_OVERRIDE] Matter 빌드에서는 {name}을 사용할 수 없습니다.")
    zap = zap_path(model)
    for source in profile["sysbuild_paths"]:
        atomic_write_bytes_if_changed(app / source.name, source.read_bytes())
    cmake = (template / "CMakeLists.txt").read_text(encoding="utf-8")
    cmake += f'\nset(nu54_model "{model}")\nset(nu54_model_id {MODELS.index(model)})\n'
    atomic_write_text(app / "CMakeLists.txt", cmake + 'include("${CMAKE_CURRENT_SOURCE_DIR}/matter.cmake")\n')
    overlay = profile["overlay_path"].read_text(encoding="utf-8")
    conf = profile["conf_path"].read_text(encoding="utf-8")
    conf += f'\nCONFIG_NCS_SAMPLE_MATTER_ZAP_FILE_PATH="${{ZEPHYR_NRF_MODULE_DIR}}/{zap}"\n'
    if model == "light_bulb":
        conf += "CONFIG_PWM=y\n"
        overlay += ("\n&arduino_p1_10 {\n    nucode,capability-mask = <0>;\n"
                    "    nucode,policy = <NUCODE_PIN_POLICY_SYSTEM_RESERVED>;\n};\n")
    if model == "manufacturer_specific":
        conf += f'CONFIG_CHIP_APP_ZAP_DIR="${{ZEPHYR_NRF_MODULE_DIR}}/{Path(zap).parent.as_posix()}/zap-generated"\n'
    if model in ICD_MODELS:
        conf += ("CONFIG_CHIP_ENABLE_ICD_SUPPORT=y\nCONFIG_CHIP_ICD_LIT_SUPPORT=y\n"
                 "CONFIG_CHIP_ICD_SIT_SLOW_POLL_LIMIT=5000\nCONFIG_CHIP_ICD_REPORT_ON_ACTIVE_MODE=y\n")
    if model == "light_switch":
        conf += "CONFIG_CHIP_ENABLE_READ_CLIENT=y\n"
    atomic_write_bytes_if_changed(app / "prj.conf", conf.encode("utf-8"))
    atomic_write_bytes_if_changed(app / "app.overlay", overlay.encode("utf-8"))
    layout, delimiter, _ = overlay.partition("/ { aliases")
    require(bool(delimiter), "부트로더와 앱의 배치 분리 지점이 누락됐습니다.")
    atomic_write_text(app / "boot.overlay", layout + "\n/ { chosen { zephyr,code-partition = &boot_partition; }; };\n")


def attestation_header(sdk: Path) -> bytes:
    """! @brief 고정 템플릿의 개발용 DAC에서 인증서 지문과 검증용 공개키만 추출합니다."""
    der = (sdk / DEVELOPMENT_DAC).read_bytes()
    digest = hashlib.sha256(der).digest()
    require(digest.hex() == DAC_SHA256, "고정한 개발용 기기 인증서와 다릅니다.")
    from cryptography import x509
    from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat

    public_key = x509.load_der_x509_certificate(der).public_key()
    point = public_key.public_bytes(Encoding.X962, PublicFormat.UncompressedPoint)
    require(len(point) == 65 and point[0] == 4, "기기 공개키 형식이 다릅니다.")
    return "".join(
        f"static constexpr uint8_t {name}[] = {{{', '.join(map(str, data))}}};\n"
        for name, data in (("kDacDigest", digest), ("kDacPublicKey", point))
    ).encode("ascii")


def configure(app: Path, sdk: Path, platform: Path) -> list[str]:
    """! @brief sysbuild의 세 이미지에 필요한 모듈과 설정을 명시적으로 선택합니다."""
    sample = sdk / "nrf/samples/matter/template"
    atomic_write_bytes_if_changed(app / "nu54_attestation.h", attestation_header(sdk))
    boot = sample / "sysbuild/mcuboot/boards/nrf54l15dk_nrf54l15_cpuapp_internal.conf"
    atomic_write_bytes_if_changed(app / "VERSION", (sample / "VERSION").read_bytes())
    header = "src/chip_project_config.h"
    atomic_write_bytes_if_changed(app / header, (sample / header).read_bytes())
    return [
        f"-DEXTRA_ZEPHYR_MODULES={platform.as_posix()}",
        "-DFILE_SUFFIX=release",
        f"-Dapp_CONF_FILE={(sample / 'prj_release.conf').as_posix()}",
        f"-Dapp_EXTRA_CONF_FILE={(app / 'prj.conf').as_posix()}",
        f"-Dapp_DTC_OVERLAY_FILE={(app / 'app.overlay').as_posix()}",
        f"-Dmcuboot_DTC_OVERLAY_FILE={(app / 'boot.overlay').as_posix()}",
        f"-Dmcuboot_CONF_FILE={(sample / 'sysbuild/mcuboot/prj.conf').as_posix()}",
        f"-Dmcuboot_EXTRA_CONF_FILE={boot.as_posix()}",
    ]


def require(condition: bool, message: str) -> None:
    """! @brief 검증에 실패하면 공장 정보나 설정 원문을 출력하지 않고 중단합니다."""
    if not condition:
        raise AdapterError("[NU54:E_MATTER_BUILD] " + message)


def sdk_input_groups(model: str) -> dict[str, tuple[str, ...]]:
    """! @brief 공통 SDK 파일과 선택한 모델에만 쓰이는 생성 입력을 구분합니다."""
    zap = Path("nrf") / zap_path(model)
    groups = {
        "common": ("nrf/samples/matter/common",),
        "template": ("nrf/samples/matter/template", DEVELOPMENT_DAC),
        "model": (zap.parent.as_posix(),),
        "generators": ("modules/lib/matter/src/app/chip_data_model.cmake",
                       "modules/lib/matter/config/nrfconnect",
                       "modules/lib/matter/src/app/ota_image_tool.py",
                       "modules/lib/matter/scripts/tools/nrfconnect", "nrf/sysbuild/Kconfig.matter",
                       "nrf/sysbuild/CMakeLists.txt", "nrf/subsys/dfu/dfu_target"),
        "boot": ("bootloader/mcuboot/scripts/imgtool", "bootloader/mcuboot/root-ed25519.pem",
                 "bootloader/mcuboot/boot/bootutil/src/swap_offset.c"),
    }
    if model == "light_bulb":
        groups["persistence"] = tuple(
            "modules/lib/matter/src/app/persistence/DeferredAttributePersistenceProvider." + ext
            for ext in ("cpp", "h")
        )
    if model == "manufacturer_specific":
        groups["extension"] = tuple(
            "nrf/samples/matter/manufacturer_specific/src/basic_information_extension." + ext
            for ext in ("cpp", "h")
        )
    return groups


def sdk_inputs(sdk: Path, lock: dict, git_executable: str | Path = "git", *, model: str = "template") -> dict:
    """! @brief Matter 프로필에서만 고정 SDK의 모듈, 데이터 모델과 빌드 입력을 추적합니다."""
    projects = {}
    for name in ("matter", "mcuboot"):
        pin = lock["west_projects"][name]
        revision = exact_git_revision(sdk / pin["path"], git_executable=git_executable)
        require(revision == pin["revision"], f"{name} 소스가 고정한 NCS 3.4.2와 다릅니다.")
        projects[name] = revision
    zap = Path("nrf") / zap_path(model)
    require((sdk / zap).is_file() and (sdk / zap.with_suffix(".matter")).is_file(),
            "선택한 Matter 모델의 ZAP 또는 IDL이 누락됐습니다.")
    groups = sdk_input_groups(model)
    for paths in groups.values():
        require(all((sdk / name).exists() for name in paths), "고정 SDK의 Matter 빌드 입력이 누락됐습니다.")
    return {"selected_model": model, "revisions": projects, **{key: tree_content_sha256(sdk, value) for key, value in groups.items()}}


def validate_domains(build: Path) -> None:
    """! @brief 생산용·일반 flash 경로와 분리하여 세 개의 로컬 빌드 디렉터리를 대조합니다."""
    import yaml

    try:
        data = yaml.safe_load((build / "domains.yaml").read_text(encoding="utf-8"))
    except yaml.YAMLError as error:
        raise AdapterError("[NU54:E_MATTER_BUILD] sysbuild 도메인을 읽지 못했습니다.") from error
    expected = ["mcuboot", "matter_factory_data", "app"]
    require(isinstance(data, dict) and data.get("default") == "app" and data.get("flash_order") == expected
            and Path(data.get("build_dir", "")).resolve() == build.resolve(), "sysbuild 구성 또는 루트가 다릅니다.")
    domains = data.get("domains")
    require(isinstance(domains, list) and len(domains) == len(expected), "도메인 개수가 다릅니다.")
    for domain in domains:
        require(isinstance(domain, dict) and domain.get("name") in expected, "중복되거나 알 수 없는 도메인입니다.")
        name = domain["name"]
        expected.remove(name)
        require(Path(domain.get("build_dir", "")).resolve() == build.resolve() / name, "도메인 경로가 다릅니다.")


def settings(path: Path) -> dict[str, str]:
    """! @brief Kconfig에서 실제 활성화된 항목만 읽습니다."""
    return dict(re.findall(r"^((?:SB_)?CONFIG_\w+)=(.*)$", path.read_text(encoding="utf-8"), re.M))


def validate_configuration(build: Path, sdk: Path, model: str = "template") -> None:
    """! @brief 두 이미지의 저장 영역과 초기화 경로를 기록 옵션이 아닌 최종 산출물로 검사합니다."""
    from .artifacts import generated_mapped_partition

    validate_domains(build)
    app = build / "app/zephyr"
    boot = build / "mcuboot/zephyr"
    system = settings(build / "zephyr/.config")
    cfg = settings(app / ".config")
    loader = settings(boot / ".config")
    require(all(system.get("SB_CONFIG_" + key) == "y" for key in (
        "MATTER", "MATTER_FACTORY_DATA_GENERATE", "MATTER_OTA", "MCUBOOT_MODE_SWAP_USING_OFFSET",
        "BOOTLOADER_MCUBOOT", "BOOT_SIGNATURE_TYPE_ED25519", "DFU_MULTI_IMAGE_PACKAGE_APP"
    )), "Matter sysbuild 설정이 다릅니다.")
    require(system.get("SB_CONFIG_MATTER_FACTORY_DATA_MERGE_WITH_FIRMWARE") != "y"
            and system.get("SB_CONFIG_PARTITION_MANAGER") != "y", "공장 데이터 병합 또는 배치 변경을 거부합니다.")
    required = (
        "CHIP", "CHIP_FACTORY_DATA", "CHIP_FACTORY_DATA_USE_DEFAULT_CERTS", "CHIP_CRYPTO_PSA",
        "CHIP_CRYPTO_PSA_MIGRATE_DAC_PRIV_KEY", "CHIP_CRYPTO_PSA_DAC_PRIV_KEY_KMU_ENCRYPTED",
        "TRUSTED_STORAGE_BACKEND_AEAD_KEY_DERIVE_FROM_HUK", "MCUBOOT_BOOTLOADER_MODE_SWAP_USING_OFFSET",
        "CHIP_CRYPTO_PSA_DAC_PRIV_KEY_KMU", "TRUSTED_STORAGE_STORAGE_BACKEND_SETTINGS",
        "OPENTHREAD_PSA_NVM_BACKEND_ITS", "PSA_INTERNAL_TRUSTED_STORAGE", "CHIP_OTA_REQUESTOR",
        "SERIAL", "NUCODE_ARDUINO_SERIAL", "OPENTHREAD_MANUAL_START", "CHIP_LAST_FABRIC_REMOVED_NONE",
        "CHIP_FACTORY_DATA_NRFCONNECT_BACKEND", "HW_UNIQUE_KEY",
        "NUCODE_ARDUINO_CORE", "NUCODE_ARDUINO_RUNTIME", "OPENTHREAD_MTD", "BT", "SETTINGS_ZMS",
    )
    denied = (
        "HW_UNIQUE_KEY_WRITE_ON_CRYPTO_INIT", "NCS_SAMPLE_MATTER_OPERATIONAL_KEYS_MIGRATION_TO_ITS",
        "NCS_SAMPLE_MATTER_FACTORY_RESET_ON_KEY_MIGRATION_FAILURE", "CHIP_DFU_OVER_BT_SMP",
        "CHIP_CRYPTO_PSA_DAC_PRIV_KEY_ITS", "CHIP_STORE_KEYS_IN_KMU", "FPROTECT",
        "CHIP_ENABLE_PAIRING_AUTOSTART", "CHIP_FACTORY_RESET_ERASE_SETTINGS",
        "CHIP_LAST_FABRIC_REMOVED_ERASE_AND_REBOOT", "CHIP_LAST_FABRIC_REMOVED_ERASE_ONLY",
        "CHIP_LAST_FABRIC_REMOVED_ERASE_AND_PAIRING_START", "NCS_SAMPLE_MATTER_TEST_EVENT_TRIGGERS",
        "NUCODE_ARDUINO_PWM", "NUCODE_ARDUINO_SERVO", "UART_CONSOLE", "SHELL",
        "OPENTHREAD_SHELL", "CHIP_LIB_SHELL", "NCS_SAMPLE_MATTER_WATCHDOG",
        "NUCODE_ARDUINO_OPENTHREAD", "DFU_TARGET_STREAM_SAVE_PROGRESS", "OPENTHREAD_FTD",
    )
    require(cfg.get("CONFIG_CHIP_CRYPTO_PSA_DAC_PRIV_KEY_KMU_SLOT_ID") == "176"
            and all(cfg.get("CONFIG_" + key) == "y" for key in required)
            and all(cfg.get("CONFIG_" + key) != "y" for key in denied), "무선 역할 또는 키 보호 설정이 다릅니다.")
    require(all(loader.get("CONFIG_" + name) == "y" for name in (
        "BOOT_SWAP_USING_OFFSET", "BOOT_SIGNATURE_TYPE_ED25519", "FPROTECT", "BOOT_MAX_IMG_SECTORS_AUTO",
    )) and loader.get("CONFIG_MCUBOOT_BOOT_MAX_ALIGN") == "16"
            and loader.get("CONFIG_BOOT_ENCRYPT_IMAGE") != "y", "MCUboot 보호, 교환 또는 서명 설정이 다릅니다.")
    key = (sdk / "bootloader/mcuboot/root-ed25519.pem").resolve()
    for config, name in ((system, "SB_CONFIG_BOOT_SIGNATURE_KEY_FILE"), (cfg, "CONFIG_MCUBOOT_SIGNATURE_KEY_FILE"),
                         (loader, "CONFIG_BOOT_SIGNATURE_KEY_FILE")):
        require(Path(config.get(name, "").strip('"')).resolve() == key, "SDK 시험용 서명 키만 허용합니다.")
    for output in (app, boot):
        dts = (output / "zephyr.dts").read_text(encoding="utf-8")
        partition = "slot0" if output == app else "boot"
        require(f"zephyr,code-partition = &{partition}_partition;" in dts and "mx25r64:" not in dts,
                "내장 실행 영역 선택이 다릅니다.")
        for label, area in PARTITIONS.items():
            require(generated_mapped_partition(dts, label + "_partition") == area,
                    f"{label} 영역이 고정 배치와 다릅니다.")
    graph = (app.parent / "build.ninja").read_text(encoding="utf-8")
    zap = zap_path(model)
    require(cfg.get("CONFIG_NCS_SAMPLE_MATTER_ZAP_FILE_PATH") == f'"${{ZEPHYR_NRF_MODULE_DIR}}/{zap}"'
            and (cfg.get("CONFIG_PWM") == "y") == (model == "light_bulb")
            and set(re.findall(r"-DNUCODE_MATTER_[A-Z_]+(?:=\w+)?", graph)) ==
                {f"-DNUCODE_MATTER_{model.upper()}=1", f"-DNUCODE_MATTER_MODEL={MODELS.index(model)}"}
            and f"{model}/src/default_zap/zap-generated/callback-stub.cpp" in graph.replace("\\", "/"),
            "선택한 Matter 모델과 생성 코드 또는 PWM 설정이 다릅니다.")
    require((cfg.get("CONFIG_CHIP_ENABLE_ICD_SUPPORT") == "y") == (model in ICD_MODELS),
            "선택한 모델과 ICD 서버 설정이 다릅니다.")
    if model in ICD_MODELS:
        require(all(cfg.get("CONFIG_" + name) == "y" for name in (
            "CHIP_ICD_LIT_SUPPORT", "CHIP_ICD_CHECK_IN_SUPPORT", "CHIP_ICD_UAT_SUPPORT",
            "CHIP_ICD_REPORT_ON_ACTIVE_MODE", "OPENTHREAD_MTD_SED",
        )) and cfg.get("CONFIG_CHIP_ICD_SIT_SLOW_POLL_LIMIT") == "5000", "ICD 등록과 사용자 활성화 설정이 다릅니다.")
    if model == "manufacturer_specific":
        require(cfg.get("CONFIG_CHIP_APP_ZAP_DIR") ==
                f'"${{ZEPHYR_NRF_MODULE_DIR}}/{Path(zap).parent.as_posix()}/zap-generated"'
                and "basic_information_extension.cpp" in graph, "제조사 확장 클러스터의 생성 입력이 다릅니다.")
    if model == "light_bulb":
        text = (app / "zephyr.dts").read_text(encoding="utf-8")
        pin = re.search(r"arduino_p1_10: pin-p1-10\s*\{([^}]+)", text)
        default = re.search(r"pwm20_default: pwm20_default\s*\{([^}]+)", text)
        controller = re.search(r"pwm20: pwm@d2000\s*\{([^}]+)", text)
        led = re.search(r"pwm_led1: pwm_led_1\s*\{([^}]+)", text)
        require(pin and "nucode,capability-mask = < 0x0 >;" in pin[1] and "nucode,policy = < 0x5 >;" in pin[1]
                and "pwm-led0 = &pwm_led1;" in text and led and "pwms = < &pwm20 0x0 0x1312d00 0x0 >;" in led[1]
                and controller and 'status = "okay";' in controller[1] and "pinctrl-0 = < &pwm20_default >;" in controller[1]
                and default and "psels = < 0x1600002a >;" in default[1], "조명 LED의 PWM20 전용 배치가 다릅니다.")
    require(all(item in graph for item in ("Nu54DeferConfirmation", "Nu54DeferRequestor", "matter_init.cpp",
                                          "matter_stream.h", "dfu_target_mcuboot.c",
                                          "zap-generated", "cores/arduino/main.cpp"))
            and all(item not in graph for item in ("migration_manager.cpp", "openthread_resume.c",
                                                   "samples/matter/template/src/main.cpp")),
            "Matter 초기화 또는 Arduino 진입점이 다릅니다.")


def app_write_plan(image: Path, binary: Path) -> dict:
    """! @brief 서명 앱의 단독 주소와 OTA 수신 예산을 검사합니다. 장치 접근 권한을 부여하지 않습니다."""
    from .artifacts import validate_hex_span
    from intelhex import IntelHex

    start, _ = PARTITIONS["slot0"]
    size = binary.stat().st_size
    require(32 <= size and ((size + 15) & ~15) <= CAPACITY, "내장 비압축 이미지 크기 초과 또는 잘림")
    validate_hex_span(image, start, start + CAPACITY, binary=binary)
    data = binary.read_bytes()
    require(IntelHex(str(image)).tobinstr() == data, "서명 HEX와 BIN의 빈 공간 또는 내용이 다릅니다.")
    magic, address, header, protected, body, flags = struct.unpack_from("<IIHHII", data)
    tlv = header + body + protected
    require(magic == 0x96F3B83D and address == start and header == 0x800
            and flags == 0x100 and body > 0 and struct.unpack_from("<BBHI", data, 20) == (3, 4, 2, 0)
            and tlv + 4 <= size, "내장 비압축 MCUboot 헤더가 다릅니다.")
    tag, length = struct.unpack_from("<HH", data, tlv)
    require(tag == 0x6907 and length >= 4 and tlv + length == size, "서명 이미지 끝이 다릅니다.")
    return {
        "domain": "app", "source": "zephyr.signed.hex", "sha256": file_sha256(image),
        "first": start, "end_exclusive": start + size, "bytes": size,
        "remaining_aligned_bytes": CAPACITY - ((size + 15) & ~15),
        "ota_first": UPDATE_START, "ota_limit_exclusive": UPDATE_START + CAPACITY,
        "ota_image_id": 0, "upload_enabled": False, "ota_enabled": False,
    }


def validate_update(bundle: bytes, ota: bytes, image: bytes, sdk: Path) -> None:
    """! @brief 전송용 컨테이너와 내부에 실제로 기록할 단일 이미지의 길이·해시를 대조합니다."""
    import cbor2
    import sys

    module = str(sdk / "modules/lib/matter/src/controller/python")
    sys.path.insert(0, module)
    try:
        from matter.tlv import TLVReader
    finally:
        sys.path.remove(module)
    require(len(bundle) > 2 and len(ota) > 16, "잘린 업데이트 파일")
    offset = 2 + struct.unpack_from("<H", bundle)[0]
    require(2 < offset < len(bundle) and bundle[offset:] == image, "DFU 앱 본문이 다릅니다.")
    header = io.BytesIO(bundle[2:offset])
    require(cbor2.load(header) == {"img": [{"id": 0, "size": len(image)}]} and not header.read(1),
            "DFU는 앱 이미지 한 개만 허용합니다.")
    magic, total, length = struct.unpack_from("<IQI", ota)
    require(magic == 0x1BEEF11E and total == len(ota) and ota[16 + length:] == bundle,
            "Matter OTA 길이 또는 컨테이너가 다릅니다.")
    metadata = TLVReader(ota[16:16 + length]).get()["Any"]
    require(metadata.get(2) == 0x03040200 and metadata.get(3) == "3.4.2+0",
            "고정 템플릿의 OTA 버전과 다릅니다.")
    require(metadata.get(0) == 0xFFF1 and metadata.get(1) == 0x8000 and metadata.get(4) == len(bundle)
            and metadata.get(8) == 1 and metadata.get(9) == hashlib.sha256(bundle).digest(),
            "Matter OTA 제품 정보, 길이 또는 SHA-256이 다릅니다.")


def inspect(build: Path, tools: dict, model: str = "template") -> tuple[dict, dict]:
    """! @brief 검증한 앱만 외부로 내보내고 부트·공장·갱신 산출물은 로컬 해시로만 추적합니다."""
    from .signed_update import imgtool
    from .artifacts import validate_hex_span

    sdk = tools["ncs_root"]
    output = build / "app/zephyr"
    files = {"elf": output / "zephyr.elf", "map": output / "zephyr.map",
             "hex": output / "zephyr.signed.hex", "bin": output / "zephyr.signed.bin"}
    factory = build / "matter_factory_data/zephyr/factory_data.hex"
    boot = build / "mcuboot/zephyr/zephyr.hex"
    bundle = build / "dfu_multi_image.bin"
    ota = build / "matter.ota"
    try:
        validate_configuration(build, sdk, model)
        require((build.parent / "app/nu54_attestation.h").read_bytes() == attestation_header(sdk),
                "기기 증명 검증용 공개키 또는 인증서 지문이 다릅니다.")
        validate_hex_span(boot, 0, PARTITIONS["boot"][1])
        validate_hex_span(factory, PARTITIONS["factory_data"][0], PARTITIONS["storage"][0])
        plan = app_write_plan(files["hex"], files["bin"])
        for ext in ("hex", "bin"):
            imgtool(tools, "verify", "-k", sdk / "bootloader/mcuboot/root-ed25519.pem", files[ext])
        header = output / "include/generated/zephyr/app_version.h"
        definitions = header.read_text(encoding="utf-8")
        require(re.search(r"^#define\s+APPVERSION\s+0x0?3040200$", definitions, re.M)
                and re.search(r'^#define\s+APP_VERSION_TWEAK_STRING\s+"3\.4\.2\+0"$', definitions, re.M),
                "고정 템플릿의 앱 버전과 다릅니다.")
        validate_update(bundle.read_bytes(), ota.read_bytes(), files["bin"].read_bytes(), sdk)
        tracked = (boot, factory, bundle, ota, header, build / "domains.yaml", output / ".config", output / "zephyr.dts",
                   build / "zephyr/.config", build / "mcuboot/zephyr/.config", build / "mcuboot/zephyr/zephyr.dts")
        records = {path.relative_to(build).as_posix(): {"sha256": file_sha256(path), "bytes": path.stat().st_size}
                   for path in tracked}
    except AdapterError:
        raise
    except Exception as error:
        raise AdapterError("[NU54:E_MATTER_BUILD] 서명 또는 산출물을 대조하지 못했습니다.") from error
    return files, {"model": model, "app_only": plan, "local_files": records, "credentials": "sdk-development-only",
                   "target_layout": "unknown", "pending_update": "unknown", "confirmation": "blocked"}
