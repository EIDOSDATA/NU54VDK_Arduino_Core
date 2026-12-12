#!/usr/bin/env python3
"""! @brief M8 upload manifest, runner와 probe 안전 계약을 host에서 검증합니다. """

from __future__ import annotations

import argparse
import importlib.util
import json
import os
import shutil
from pathlib import Path
import sys
import tempfile
import unittest
from unittest import mock


MODULE_PATH = (
    Path(__file__).resolve().parents[2]
    / "tools"
    / "nu54-builder"
    / "src"
    / "nu54_builder.py"
)
MODULE_SPEC = importlib.util.spec_from_file_location("nu54_builder_m8", MODULE_PATH)
if MODULE_SPEC is None or MODULE_SPEC.loader is None:
    raise RuntimeError(f"nu54-builder module을 불러올 수 없습니다: {MODULE_PATH}")
MODULE = importlib.util.module_from_spec(MODULE_SPEC)
MODULE_SPEC.loader.exec_module(MODULE)

HIL_MODULE_PATH = (
    Path(__file__).resolve().parents[1] / "hil" / "nu54dk" / "m8_upload.py"
)
HIL_MODULE_SPEC = importlib.util.spec_from_file_location(
    "nu54_m8_upload_hil", HIL_MODULE_PATH
)
if HIL_MODULE_SPEC is None or HIL_MODULE_SPEC.loader is None:
    raise RuntimeError(f"M8 upload HIL module을 불러올 수 없습니다: {HIL_MODULE_PATH}")
HIL_MODULE = importlib.util.module_from_spec(HIL_MODULE_SPEC)
HIL_MODULE_SPEC.loader.exec_module(HIL_MODULE)


class M8FlashContractTests(unittest.TestCase):
    """! @brief M8 일반 upload가 artifact와 probe를 안전하게 선택하는지 검증합니다. """

    def setUp(self) -> None:
        """! @brief non-sysbuild Full Zephyr upload fixture를 생성합니다. """

        self.temporary = tempfile.TemporaryDirectory(prefix="n54-m8-host-")
        self.root = Path(self.temporary.name)
        user_state = mock.patch.object(MODULE.implementation.upload.upload_receipt, "core_application_root",
                                       return_value=self.root / "user-state")
        user_state.start()
        self.addCleanup(user_state.stop)
        sketches = mock.patch.object(MODULE.implementation.debug_paths, "core_application_root",
                                     return_value=self.root / "user-state")
        sketches.start()
        self.addCleanup(sketches.stop)
        self.platform = self.root / "platform"
        self.build = self.root / "arduino-build"
        self.cache_root = self.root / "cache"
        self.platform.mkdir()
        self.build.mkdir()
        self.create_build("standard")

    def create_build(self, profile: str) -> None:
        """! @brief 프로필에 맞는 캐시와 매니페스트를 만듭니다."""
        source = Path(__file__).resolve().parents[2] / "variants/nu54dk/profiles" / profile
        shutil.copytree(source, self.platform / "variants/nu54dk/profiles" / profile)
        self.input_manifest = {
            "schema_version": MODULE.CACHE_SCHEMA_VERSION, "fixture": "m8",
            "target": {"profile": profile, "board": MODULE.DEFAULT_BOARD, "sysbuild": profile == "secure_ble_dfu"},
        }
        self.cache_key = MODULE.cache_key_for_manifest(self.input_manifest)
        self.workspace = MODULE.cache_workspace(self.cache_key, root=self.cache_root)
        self.zephyr_build = self.workspace / "build"
        (self.zephyr_build / "zephyr").mkdir(parents=True)
        (self.zephyr_build / "CMakeCache.txt").write_text("fixture\n", encoding="utf-8")
        (self.zephyr_build / "build.ninja").write_text("fixture\n", encoding="utf-8")
        self.hex_content = b":020000040000FA\n:0100000001FE\n:00000001FF\n"
        self.exported_bin = self.build / "Blink.ino.bin"
        self.exported_bin.write_bytes(b"\x01")
        output = self.zephyr_build / "zephyr"
        (output / ".config").write_text(
            "CONFIG_USE_DT_CODE_PARTITION=y\nCONFIG_FLASH_USES_MAPPED_PARTITION=y\n", encoding="utf-8")
        (output / "zephyr.dts").write_text(
            "zephyr,code-partition = &slot0_partition;\nslot0_partition: partition@0 {\n"
            'compatible = "zephyr,mapped-partition";\nreg = <0x0 0x16c000>;\n};\n', encoding="utf-8")
        (output / "zephyr.map").write_text("FLASH 0x0 0x16c000 xr\n", encoding="utf-8")
        self.elf_content = b"ELF-M8-FIXTURE"
        self.exported_hex = self.build / "Blink.ino.hex"
        self.exported_elf = self.build / "Blink.ino.elf"
        self.exported_hex.write_bytes(self.hex_content)
        self.exported_elf.write_bytes(self.elf_content)
        (self.zephyr_build / "zephyr" / "zephyr.hex").write_bytes(self.hex_content)
        (self.zephyr_build / "zephyr" / "zephyr.elf").write_bytes(self.elf_content)
        (self.zephyr_build / "zephyr" / "runners.yaml").write_text(
            "runners:\n"
            "- nrfutil\n"
            "- jlink\n"
            "- pyocd\n"
            "flash-runner: pyocd\n"
            "debug-runner: pyocd\n"
            "args:\n"
            "  jlink:\n"
            "    - --dt-flash=y\n"
            "    - --device=nRF54L15_M33\n"
            "    - --speed=4000\n"
            "  pyocd:\n"
            "    - --dt-flash=y\n"
            "    - --target=nrf54l\n",
            encoding="utf-8",
        )
        self.manifest_path = self.build / "Blink.ino.nu54-build.json"
        (self.workspace / "input-manifest.json").write_text(
            json.dumps(self.input_manifest, sort_keys=True) + "\n", encoding="utf-8"
        )
        (self.workspace / "state.json").write_text(
            json.dumps(
                {
                    "schema_version": MODULE.CACHE_SCHEMA_VERSION,
                    "cache_key": self.cache_key,
                    "state": "ready",
                    "first_configure_complete": True,
                    "last_build_result": "success",
                }
            )
            + "\n",
            encoding="utf-8",
        )
        self.manifest = {
            "schema_version": MODULE.ARTIFACT_MANIFEST_SCHEMA_VERSION,
            "adapter_version": MODULE.ADAPTER_VERSION,
            "fqbn": "nucode:zephyr:nu54dk",
            "board": MODULE.DEFAULT_BOARD,
            "sysbuild": False,
            "context": {
                "profile": profile,
                "schema_version": MODULE.SESSION_CONTEXT_SCHEMA_VERSION,
                "adapter_version": MODULE.ADAPTER_VERSION,
                "state": "built",
                "sketch_root": (self.root / "sketch").as_posix(),
                "fqbn": "nucode:zephyr:nu54dk",
                "board": MODULE.DEFAULT_BOARD,
                "sysbuild": False,
                "build_path": self.build.as_posix(),
                "platform_root": self.platform.as_posix(),
                "cache_root": self.cache_root.as_posix(),
                "cache_key": self.cache_key,
                "cache_dir": self.workspace.as_posix(),
                "zephyr_build_dir": self.zephyr_build.as_posix(),
            },
            "cache": {
                "schema_version": MODULE.CACHE_SCHEMA_VERSION,
                "key": self.cache_key,
                "input_manifest": self.input_manifest,
                "cache_dir": self.workspace.as_posix(),
            },
            "artifacts": {
                "hex": self.artifact_record(self.exported_hex),
                "bin": self.artifact_record(self.exported_bin),
                "elf": self.artifact_record(self.exported_elf),
            },
        }
        self.write_manifest()
        self.args = argparse.Namespace(
            platform_root=str(self.platform),
            build_path=str(self.build),
            sketch_root=str(self.root / "sketch"),
            fqbn="nucode:zephyr:nu54dk",
            project_name="Blink.ino",
            board=MODULE.DEFAULT_BOARD,
            manifest=str(self.manifest_path),
            runner="pyocd",
            probe_id=None,
            swd_frequency=None,
            connect_mode="normal",
            verbose=False,
        )

    def tearDown(self) -> None:
        """! @brief 각 시험의 임시 fixture를 제거합니다. """

        self.temporary.cleanup()

    def artifact_record(self, path: Path) -> dict[str, object]:
        """! @brief fixture artifact의 manifest record를 반환합니다. """

        return {
            "path": path.as_posix(),
            "sha256": MODULE.file_sha256(path),
            "size": path.stat().st_size,
        }

    def write_manifest(self) -> None:
        """! @brief 현재 fixture manifest를 UTF-8 JSON으로 기록합니다. """

        self.manifest_path.write_text(
            json.dumps(self.manifest, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )

    def test_accepts_matching_non_sysbuild_artifacts(self) -> None:
        """! @brief export와 native artifact가 같을 때 upload 입력을 승인합니다. """

        result = MODULE.validate_flash_manifest(self.args)
        self.assertEqual(result["zephyr_build"], self.zephyr_build)
        self.assertEqual(result["hex_sha256"], MODULE.file_sha256(self.exported_hex))

    def test_rejects_exported_hex_hash_mismatch(self) -> None:
        """! @brief build 후 변경된 export HEX를 거부합니다. """

        self.exported_hex.write_bytes(self.hex_content + b"changed")
        with self.assertRaisesRegex(MODULE.AdapterError, "E_FLASH_ARTIFACT_HASH"):
            MODULE.validate_flash_manifest(self.args)

    def test_rejects_native_hex_mismatch(self) -> None:
        """! @brief west가 기록할 native HEX와 export HEX가 다르면 거부합니다. """

        (self.zephyr_build / "zephyr" / "zephyr.hex").write_bytes(b"different")
        with self.assertRaisesRegex(MODULE.AdapterError, "E_FLASH_ARTIFACT_HASH"):
            MODULE.validate_flash_manifest(self.args)

    def test_rejects_board_mismatch(self) -> None:
        """! @brief 다른 board로 생성된 manifest를 거부합니다. """

        self.manifest["board"] = "different/board"
        self.write_manifest()
        with self.assertRaisesRegex(MODULE.AdapterError, "E_FLASH_BOARD_MISMATCH"):
            MODULE.validate_flash_manifest(self.args)

    def test_rejects_non_boolean_sysbuild_manifest(self) -> None:
        """! @brief 자유 형식 sysbuild manifest 값을 거부합니다. """

        self.manifest["sysbuild"] = "true"
        self.write_manifest()
        with self.assertRaisesRegex(MODULE.AdapterError, "E_FLASH_SYSBUILD"):
            MODULE.validate_flash_manifest(self.args)

    def configure_sysbuild_fixture(self) -> None:
        """! @brief MCUboot과 signed application domain fixture를 구성합니다. """

        self.create_build("secure_ble_dfu")
        runners = (self.zephyr_build / "zephyr" / "runners.yaml").read_bytes()
        application = self.zephyr_build / "app" / "zephyr"
        bootloader = self.zephyr_build / "mcuboot" / "zephyr"
        application.mkdir(parents=True)
        bootloader.mkdir(parents=True)
        signed = b":020000040001F9\n:0100000001FE\n:00000001FF\n"
        self.exported_hex.write_bytes(signed)
        self.manifest["artifacts"]["hex"] = self.artifact_record(self.exported_hex)
        (application / "zephyr.signed.hex").write_bytes(signed)
        (application / "zephyr.elf").write_bytes(self.elf_content)
        (application / "runners.yaml").write_bytes(runners + b"config:\n  hex_file: zephyr.signed.hex\n")
        boot_content = b":0100000002FD\n:00000001FF\n"
        (bootloader / "zephyr.hex").write_bytes(boot_content)
        (bootloader / "runners.yaml").write_bytes(runners + b"config:\n  hex_file: zephyr.hex\n")
        exported_boot = self.build / "Blink.ino.boot.hex"
        exported_update = self.build / "Blink.ino.update.bin"
        exported_boot.write_bytes(boot_content)
        exported_update.write_bytes(b"signed-update")
        (self.zephyr_build / "domains.yaml").write_text(
            f"default: app\n"
            f"build_dir: {self.zephyr_build.as_posix()}\n"
            "domains:\n"
            "  - name: app\n"
            f"    build_dir: {(self.zephyr_build / 'app').as_posix()}\n"
            "  - name: mcuboot\n"
            f"    build_dir: {(self.zephyr_build / 'mcuboot').as_posix()}\n"
            "flash_order:\n"
            "  - mcuboot\n"
            "  - app\n",
            encoding="utf-8",
        )
        self.manifest["sysbuild"] = True
        self.manifest["context"]["sysbuild"] = True
        self.manifest["artifacts"]["boot.hex"] = self.artifact_record(exported_boot)
        self.manifest["artifacts"]["update.bin"] = self.artifact_record(exported_update)
        self.write_manifest()

    def test_accepts_matching_sysbuild_artifacts_and_flash_order(self) -> None:
        """! @brief MCUboot 다음 signed application을 기록한 sysbuild를 승인합니다. """

        self.configure_sysbuild_fixture()
        result = MODULE.validate_flash_manifest(self.args)
        self.assertEqual(
            result["runner_builds"],
            [self.zephyr_build / "mcuboot", self.zephyr_build / "app"],
        )

    def test_loaderless_rejects_leftover_sysbuild_before_discovery(self) -> None:
        """! @brief 일반 빌드에 남은 도메인이 프로브 선택과 쓰기까지 도달하지 않습니다."""
        upload = MODULE.implementation.upload
        (self.zephyr_build / "domains.yaml").write_text(
            "flash_order: [mcuboot, matter_factory_data, app]\n", encoding="utf-8")
        with (
            mock.patch.object(upload, "tool_environment", return_value={}),
            mock.patch.object(upload, "flash_environment", return_value={}),
            mock.patch.object(upload, "load_context", return_value=self.manifest["context"]),
            mock.patch.object(upload, "validate_flash_tool_identity"),
            mock.patch.object(upload, "resolve_upload_targets") as targets,
            mock.patch.object(upload, "run_flash_process") as process,
        ):
            with self.assertRaisesRegex(MODULE.AdapterError, "E_FLASH_SYSBUILD_DOMAINS"):
                upload.flash(self.args)
            targets.assert_not_called()
            process.assert_not_called()

    def test_extra_factory_record_with_valid_manifest_is_rejected(self) -> None:
        """! @brief 양쪽 HEX 해시가 일치해도 앱 BIN에 없는 공장 데이터 레코드를 거부합니다."""
        extra = b":020000040016E4\n:0110000001EE\n"
        merged = self.hex_content.replace(b":00000001FF", extra + b":00000001FF")
        self.exported_hex.write_bytes(merged)
        (self.zephyr_build / "zephyr/zephyr.hex").write_bytes(merged)
        self.manifest["artifacts"]["hex"] = self.artifact_record(self.exported_hex)
        self.write_manifest()
        with self.assertRaisesRegex(MODULE.AdapterError, "E_FLASH_IMAGE_RANGE"):
            MODULE.validate_flash_manifest(self.args)

    def test_rejects_malformed_and_out_of_range_hex(self) -> None:
        """! @brief 주소 범위 초과, 잘못된 체크섬, 누락된 EOF, EOF 뒤 데이터를 거부합니다."""
        check = MODULE.implementation.artifacts.validate_hex_span
        for bad in (b":020000040016E4\n:01C00000013E\n:00000001FF\n",
                    self.hex_content.replace(b"01FE", b"01FF"),
                    self.hex_content[:-12], self.hex_content + b":0100000001FE\n"):
            with self.subTest(bad=bad):
                self.exported_hex.write_bytes(bad)
                with self.assertRaisesRegex(MODULE.AdapterError, "E_FLASH_IMAGE_RANGE"):
                    check(self.exported_hex, 0, 0x16c000)

    def test_sysbuild_boot_cannot_reach_factory_data(self) -> None:
        """! @brief 일치하는 부트로더 해시가 있어도 주소가 공장 영역이면 중단합니다."""
        self.configure_sysbuild_fixture()
        merged = b":0100000002FD\n:020000040016E4\n:0110000001EE\n:00000001FF\n"
        boot = self.build / "Blink.ino.boot.hex"
        boot.write_bytes(merged)
        (self.zephyr_build / "mcuboot/zephyr/zephyr.hex").write_bytes(merged)
        self.manifest["artifacts"]["boot.hex"] = self.artifact_record(boot)
        self.write_manifest()
        with self.assertRaisesRegex(MODULE.AdapterError, "E_FLASH_IMAGE_RANGE"):
            MODULE.validate_flash_manifest(self.args)

    def test_changed_profile_or_missing_profile_definition_is_rejected(self) -> None:
        """! @brief 캐시 생성 후 선택이 바뀌거나 프로필 근거가 없으면 쓰지 않습니다."""
        self.args.profile = "secure_ble_dfu"
        with self.assertRaisesRegex(MODULE.AdapterError, "E_FLASH_CONTEXT"):
            MODULE.validate_flash_manifest(self.args)
        self.args.profile = "standard"
        (self.platform / "variants/nu54dk/profiles/standard/profile.json").unlink()
        with self.assertRaises(MODULE.AdapterError):
            MODULE.validate_flash_manifest(self.args)

    def test_missing_layout_is_rejected_before_upload(self) -> None:
        """! @brief 도메인이 없어도 기존 배치가 확인되지 않으면 쓰기를 거부합니다."""
        (self.zephyr_build / "zephyr/zephyr.dts").unlink()
        with self.assertRaisesRegex(MODULE.AdapterError, "E_MEMORY_LAYOUT"):
            MODULE.validate_flash_manifest(self.args)

    def test_domain_cannot_redirect_to_factory_hex(self) -> None:
        """! @brief 도메인 이름과 해시가 맞아도 러너가 다른 HEX를 가리키면 거부합니다."""
        self.configure_sysbuild_fixture()
        path = self.zephyr_build / "app/zephyr/runners.yaml"
        path.write_text(path.read_text(encoding="utf-8").replace(
            "zephyr.signed.hex", "factory_data.hex"), encoding="utf-8")
        with self.assertRaisesRegex(MODULE.AdapterError, "E_FLASH_RUNNER_IMAGE"):
            MODULE.validate_flash_manifest(self.args)

    def test_factory_domain_cannot_be_the_application(self) -> None:
        """! @brief 도메인 수와 순서를 맞춘 공장 이미지도 일반 앱으로 인정하지 않습니다."""
        self.configure_sysbuild_fixture()
        domains = self.zephyr_build / "domains.yaml"
        (self.zephyr_build / "app").rename(self.zephyr_build / "matter_factory_data")
        domains.write_text(domains.read_text(encoding="utf-8").replace(
            "app", "matter_factory_data"), encoding="utf-8")
        with self.assertRaisesRegex(MODULE.AdapterError, "E_FLASH_SYSBUILD_DOMAINS"):
            MODULE.implementation.artifacts.validate_sysbuild_domains(self.zephyr_build)
        with self.assertRaisesRegex(MODULE.AdapterError, "E_FLASH_MATTER"):
            MODULE.validate_flash_manifest(self.args)

    def test_factory_settings_require_a_separate_upload_path(self) -> None:
        """! @brief 도메인 파일을 제거해도 앱과 보드 정의에 남은 Matter 설정을 거부합니다."""
        for name, value in ((".config", "CONFIG_CHIP_FACTORY_DATA=y"),
                            ("zephyr.dts", "factory_data_partition: partition@161000 { };")):
            with self.subTest(name=name):
                path = self.zephyr_build / "zephyr" / name
                path.write_text(value + "\n", encoding="utf-8")
                with self.assertRaisesRegex(MODULE.AdapterError, "E_FLASH_MATTER"):
                    MODULE.validate_flash_manifest(self.args)
                path.unlink()

    def test_runner_rejects_alternate_file_configuration(self) -> None:
        """! @brief J-Link에서 명시한 파일보다 먼저 선택될 수 있는 별도 설정을 거부합니다."""
        path = self.zephyr_build / "zephyr/runners.yaml"
        with path.open("a", encoding="utf-8") as settings:
            settings.write("config:\n  file: factory_data.hex\n")
        with self.assertRaisesRegex(MODULE.AdapterError, "E_FLASH_UNSAFE_OPTION"):
            MODULE.validate_runner_configuration(self.zephyr_build, "jlink")

    def test_runner_rejects_image_substitution(self) -> None:
        """! @brief 러너 옵션으로 일반 업로드의 검증된 파일을 바꾸지 못합니다."""
        path = self.zephyr_build / "zephyr/runners.yaml"
        original = path.read_text(encoding="utf-8")
        for option in ("--file=factory_data.hex", "--hex-file=merged.hex", "--file-type=hex",
                       "-ffactory.hex", "-t", "--flash-opt=-e=chip", "--tool-opt=-Ochip_erase=chip"):
            with self.subTest(option=option):
                path.write_text(original + "    - " + option + "\n", encoding="utf-8")
                with self.assertRaisesRegex(MODULE.AdapterError, "E_FLASH_UNSAFE_OPTION"):
                    MODULE.validate_runner_configuration(self.zephyr_build, "pyocd")

    def test_rejects_reversed_sysbuild_flash_order(self) -> None:
        """! @brief application을 bootloader보다 먼저 기록하는 sysbuild를 거부합니다. """

        self.configure_sysbuild_fixture()
        domains = self.zephyr_build / "domains.yaml"
        domains.write_text(
            domains.read_text(encoding="utf-8").replace(
                "  - mcuboot\n  - app\n", "  - app\n  - mcuboot\n"
            ),
            encoding="utf-8",
        )
        with self.assertRaisesRegex(MODULE.AdapterError, "E_FLASH_SYSBUILD_DOMAINS"):
            MODULE.validate_flash_manifest(self.args)

    def test_validates_both_runner_contracts(self) -> None:
        """! @brief pyOCD와 J-Link 고정 target argument를 YAML에서 확인합니다. """

        for runner in ("pyocd", "jlink"):
            path = MODULE.validate_runner_configuration(self.zephyr_build, runner)
            self.assertEqual(path.name, "runners.yaml")

    def test_rejects_missing_runner(self) -> None:
        """! @brief build에 등록되지 않은 runner를 거부합니다. """

        with self.assertRaisesRegex(MODULE.AdapterError, "E_RUNNER_UNAVAILABLE"):
            MODULE.validate_runner_configuration(self.zephyr_build, "openocd")

    def test_packaged_upload_checks_runner_in_isolated_sdk_python(self) -> None:
        """! @brief 격리 SDK child에서도 기존 YAML 검증과 오류 판정을 유지합니다. """
        upload = MODULE.implementation.upload
        tools = {"toolchain_root": self.root}
        builds = [self.zephyr_build]
        with mock.patch.object(upload, "resolve_toolchain_executable", return_value=Path(sys.executable)):
            self.assertEqual(upload.inspect_packaged_flash(tools, builds, "jlink", dict(os.environ)), [])
            with self.assertRaisesRegex(MODULE.AdapterError, "E_RUNNER_UNAVAILABLE"):
                upload.inspect_packaged_flash(tools, builds, "openocd", dict(os.environ))

    def test_development_dk_upload_uses_sdk_probe_discovery(self) -> None:
        """! @brief 개발 체크아웃의 DK 메뉴가 SDK에서 찾은 프로브를 업로드에 전달하는지 확인합니다. """

        upload = MODULE.implementation.upload
        serial = "123456789"
        self.args.require_jlink_backend = True
        self.assertFalse((self.platform / "release-manifest.json").exists())
        tools = {"toolchain_root": self.root / "sdk", "ncs_root": self.root,
                 "west": self.root / "west", "zephyr_base": self.root / "zephyr"}
        with (
            mock.patch.dict(os.environ, {"NUCODE_PROBE_UID": "000" + serial}),
            mock.patch.object(upload, "tool_environment", return_value=tools),
            mock.patch.object(upload, "flash_environment", return_value={}),
            mock.patch.object(upload, "load_context", return_value=self.manifest["context"]),
            mock.patch.object(upload, "validate_flash_tool_identity"),
            mock.patch.object(upload, "inspect_packaged_flash", return_value=["123456788", serial]) as sdk,
            mock.patch.object(upload, "discover_pyocd_probe_ids", side_effect=AssertionError("host pyOCD discovery")),
            mock.patch.object(upload, "probe_lock"),
            mock.patch.object(upload, "run_flash_process") as flash_process,
        ):
            upload.flash(self.args)

        sdk.assert_called_once_with(tools, [self.zephyr_build], "pyocd", mock.ANY)
        self.assertEqual(sdk.call_args.args[3]["NUCODE_REQUIRE_JLINK_BACKEND"], "1")
        flash_process.assert_called_once()
        self.assertEqual(flash_process.call_args.kwargs["probe_id"], serial)
        self.assertEqual(flash_process.call_args.args[0][-2:], ["--hex-file", self.exported_hex])

    def test_dk_selection_propagates_exact_serial_to_guarded_runner(self) -> None:
        upload = MODULE.implementation.upload
        serial_a, serial_b = "123456789", "123456790"
        self.args.require_jlink_backend = True
        tools = {"toolchain_root": self.root / "sdk", "ncs_root": self.root,
                 "west": self.root / "west", "zephyr_base": self.root / "zephyr"}

        def device(serial, port):
            return {"devkit": {"boardVersion": "PCA10156"}, "traits": {"usb": True, "devkit": True},
                    "serialNumber": serial, "usb": {"serialNumber": serial, "device": {"descriptor": {"idVendor": 4966}}},
                    "serialPorts": [{"comName": port}]}

        a, b = device(serial_a, "COM3"), device(serial_b, "COM9")
        for devices, probes, address, expected in [
            ([a], [serial_a], "", serial_a), ([a, b], [serial_a, serial_b], "COM9", serial_b),
            ([a, b], [serial_a, serial_b], "", None), ([a], [serial_a], "COM9", None),
        ]:
            self.args.port_address = address
            self.args.port_serial = serial_b if address else None
            with (
                self.subTest(address=address, expected=expected),
                mock.patch.dict(os.environ, {"NUCODE_PROBE_UID": ""}),
                mock.patch.object(upload, "tool_environment", return_value=tools),
                mock.patch.object(upload, "flash_environment", return_value={}),
                mock.patch.object(upload, "load_context", return_value=self.manifest["context"]),
                mock.patch.object(upload, "validate_flash_tool_identity"),
                mock.patch.object(upload, "inspect_packaged_flash", return_value=probes),
                mock.patch.object(upload, "read_dk_inventory", return_value=devices),
                mock.patch.object(upload, "probe_lock"),
                mock.patch.object(upload, "run_flash_process") as worker,
            ):
                if expected is None:
                    with self.assertRaises(MODULE.AdapterError):
                        upload.flash(self.args)
                    worker.assert_not_called()
                else:
                    upload.flash(self.args)
                    kwargs = worker.call_args.kwargs
                    self.assertEqual(kwargs["probe_id"], expected)
                    self.assertEqual(kwargs["environment"]["NUCODE_SELECTED_PROBE_SHA256"],
                                     upload.probe_id_sha256(expected))
                    self.assertEqual(kwargs["environment"]["NUCODE_REQUIRE_JLINK_BACKEND"], "1")
                    command = worker.call_args.args[0]
                    self.assertEqual(command[command.index("--dev-id") + 1], expected)

    def test_shared_secure_dfu_dispatches_to_sdk_with_mixed_menu(self):
        cli = MODULE.implementation.cli
        argv = ["flash", "--platform-root", str(self.platform), "--build-path", str(self.build),
                "--sketch-root", str(self.root), "--project-name", "Blink.ino", "--fqbn", self.args.fqbn,
                "--profile", "secure_ble_dfu", "--manifest", str(self.manifest_path), "--runner", "pyocd",
                "--choose-dks", "--require-jlink-backend"]
        sdk = self.root / "sdk-python"
        sdk.touch()
        with (mock.patch.object(cli, "tool_environment", return_value={"toolchain_root": self.root, "environment": {}}),
              mock.patch.object(cli, "resolve_toolchain_executable", return_value=sdk),
              mock.patch.object(cli.subprocess, "run") as launch, mock.patch.object(cli, "flash") as worker):
            launch.return_value.returncode = 0
            self.assertEqual(cli.main(argv), 0)
            self.assertEqual(launch.call_args.args[0][0], str(sdk))
            self.assertEqual(launch.call_args.args[0][-len(argv):], argv)
            worker.assert_not_called()

    def test_multi_dk_serial_writes_share_one_validated_manifest_and_stop_on_failure(self) -> None:
        import contextlib
        import io

        upload = MODULE.implementation.upload
        self.args.require_jlink_backend = self.args.choose_dks = True
        serials = ["123456781", "123456782", "123456783"]
        devices = [{"devkit": {"boardVersion": "PCA10156"}, "traits": {"usb": True, "devkit": True},
                    "serialNumber": s, "usb": {"serialNumber": s, "device": {"descriptor": {"idVendor": 4966}}}}
                   for s in serials]
        tools = {"toolchain_root": self.root / "sdk", "ncs_root": self.root,
                 "west": self.root / "west", "zephyr_base": self.root / "zephyr"}
        cmsis_uid = "5415" + "a" * 28
        mixed = [serials[0], cmsis_uid]
        for mode, called in [("success", serials), ("mixed", mixed), ("cmsis_only", [cmsis_uid]),
                             ("one", serials[1:2]), ("cancel", []), ("pinned", []),
                             ("failure", serials[:2]), ("missing_before_first", []), ("missing_midway", serials[:1]),
                             ("retry_all", [*serials[:2], *serials[1:]]),
                             ("retry_subset", [*serials[:2], serials[2]]),
                             ("retry_again", [*serials[:2], serials[1], serials[2], serials[2]]),
                             ("retry_invalid", serials[:2]), ("replaced", serials[:2]),
                             ("retry_mixed", [cmsis_uid, serials[0], serials[0]])]:
            menu_choice = {"one": serials[1:2], "cancel": [], "mixed": mixed}.get(mode, serials)
            if mode == "retry_mixed":
                menu_choice = [cmsis_uid, serials[0]]
            stdout, stderr = io.StringIO(), io.StringIO()
            with self.subTest(mode=mode), contextlib.ExitStack() as stack:
                def patch(name, **kwargs):
                    return stack.enter_context(mock.patch.object(upload, name, **kwargs))

                stack.enter_context(mock.patch.dict(os.environ, {"NUCODE_PROBE_UID": serials[0] if mode == "pinned" else ""}))
                stack.enter_context(contextlib.redirect_stdout(stdout))
                stack.enter_context(contextlib.redirect_stderr(stderr))
                patch("tool_environment", return_value=tools)
                patch("flash_environment", return_value={})
                patch("load_context", return_value=self.manifest["context"])
                patch("validate_flash_tool_identity")
                attached = serials
                nordic_devices = devices
                dap_boards = []
                if mode in ("mixed", "cmsis_only", "retry_mixed"):
                    attached = mixed if mode == "retry_mixed" else called
                    nordic_devices = devices[:1] if mode != "cmsis_only" else []
                    dap_boards = [{"identity": cmsis_uid, "ports": ["COM12"], "uart": "COM12"}]
                patch("inspect_packaged_flash", return_value=attached)
                patch("read_nu54vdks", return_value=dap_boards)
                device_list = patch("read_dk_inventory", return_value=nordic_devices)
                if mode == "missing_before_first":
                    device_list.side_effect = [devices, devices[:1]]
                if mode == "missing_midway":
                    device_list.side_effect = [devices, devices, devices, devices[:1]]
                choices = {
                    "retry_all": [serials[1:]], "retry_subset": [serials[2:]],
                    "retry_again": [serials[1:], serials[2:]], "retry_invalid": [serials[:1]],
                    "retry_mixed": [serials[:1]], "replaced": [serials[1:], []],
                }.get(mode, [[]])
                picker = stack.enter_context(mock.patch.object(upload.dk_picker, "show_dk_picker",
                                                              side_effect=[menu_choice, *choices]))
                if mode == "replaced":
                    # A different physical board takes over B's USB port after B fails.
                    from copy import deepcopy
                    changed = deepcopy(devices)
                    changed[1]["serialNumber"] = changed[1]["usb"]["serialNumber"] = "123456784"
                    for dev in [devices[1], changed[1]]:
                        dev["serialPorts"] = [{"vcom": 1, "comName": "COM7"}]
                    device_list.side_effect = [devices] * 4 + [changed]
                    upload.inspect_packaged_flash.side_effect = [attached] * 4 + [[serials[0], "123456784", serials[2]]]

                manifest = patch("validate_flash_manifest", wraps=upload.validate_flash_manifest)
                locks = patch("probe_lock")
                worker = patch("run_flash_process")
                if mode == "failure" or mode.startswith("retry_") or mode == "replaced":
                    error = MODULE.ChildCommandError("simulated write failure", 17)
                    worker.side_effect = [None, error, None, error, None] if mode == "retry_again" else [None, error, None, None]
                if mode in ("success", "one", "mixed", "cmsis_only", "retry_all", "retry_again", "retry_mixed"):
                    upload.flash(self.args)
                else:
                    with self.assertRaises(MODULE.AdapterError) as raised:
                        upload.flash(self.args)
                    if mode == "failure":
                        self.assertEqual(raised.exception.return_code, 17)
                        self.assertIn("미시도 1대", stderr.getvalue())
                    if mode == "retry_subset":
                        self.assertIn("E_UPLOAD_PARTIAL", str(raised.exception))
                    if mode == "retry_invalid":
                        self.assertIn("E_PROBE_BACKEND", str(raised.exception))
                if mode in ("mixed", "failure", "retry_all"):
                    for uid in called:
                        backend = "CMSIS-DAP" if uid == cmsis_uid else "J-Link"
                        target = upload.DkTarget(uid, "", backend)
                        if mode == "failure" and uid == called[-1]:
                            with self.assertRaisesRegex(MODULE.AdapterError, "E_DEBUG_IMAGE"):
                                upload.upload_receipt.uploaded_elf(target)
                        else:
                            self.assertEqual(self.elf_content, upload.upload_receipt.uploaded_elf(target).read_bytes())
                retries = [call for call in picker.call_args_list if "retry_status" in call.kwargs]
                if mode.startswith("retry_") or mode == "replaced":
                    expected = {serials[1]: "실패", serials[2]: "미시도"}
                    if mode == "retry_mixed":
                        expected = {serials[0]: "실패"}
                    self.assertEqual(retries[0].kwargs["retry_status"], expected)
                    self.assertEqual([board.identity for board in retries[0].args[0]], list(expected))
                    if mode == "retry_again":
                        self.assertEqual(retries[1].kwargs["retry_status"], {serials[2]: "실패"})
                manifest.assert_called_once()
                self.assertEqual([call.kwargs["probe_id"] for call in worker.call_args_list], called)
                self.assertEqual([call.args[0] for call in locks.call_args_list][:len(called)], called)
                for entry in worker.call_args_list:
                    kwargs = entry.kwargs
                    expected_jlink = "0" if kwargs["probe_id"] == cmsis_uid else "1"
                    for key in ("NUCODE_REQUIRE_JLINK_BACKEND", "NUCODE_ALLOW_JLINK_BACKEND"):
                        self.assertEqual(kwargs["environment"][key], expected_jlink)
                    self.assertTrue(kwargs["hex_path"].samefile(self.exported_hex))
                    self.assertEqual(kwargs["hex_sha256"], self.manifest["artifacts"]["hex"]["sha256"])
                    self.assertEqual(kwargs["environment"]["NUCODE_SELECTED_PROBE_SHA256"], upload.probe_id_sha256(kwargs["probe_id"]))
                    command = entry.args[0]
                    self.assertEqual(command[command.index("--dev-id") + 1], kwargs["probe_id"])
                    self.assertIn("--no-rebuild", command)

    def test_debug_elf_retained_per_board_even_after_cache_changes_and_partial_upload(self) -> None:
        upload = MODULE.implementation.upload
        receipts = upload.upload_receipt
        first = upload.DkTarget("123456789", "COM1", "J-Link")
        second = upload.DkTarget("123456789", "COM2", "CMSIS-DAP")
        inputs = MODULE.validate_flash_manifest(self.args)
        receipts.remember_upload(first, inputs)
        retained = receipts.uploaded_elf(first)
        sketch_elf = MODULE.implementation.debug_paths.sketch_debug_directory(
            self.root / "sketch", self.args.fqbn
        ) / "session.elf"
        self.assertFalse(sketch_elf.exists())
        sketch_elf.parent.mkdir(parents=True)
        receipts.seed_debug_symbols(sketch_elf, self.exported_elf, inputs["elf_sha256"])
        self.exported_elf.write_bytes(b"second sketch")
        with self.assertRaisesRegex(MODULE.AdapterError, "E_DEBUG_IMAGE"):
            receipts.uploaded_elf(second)
        self.assertEqual(self.elf_content, retained.read_bytes())
        inputs = dict(inputs, elf_sha256=MODULE.file_sha256(self.exported_elf))
        receipts.remember_upload(second, inputs)
        self.assertEqual(self.elf_content, sketch_elf.read_bytes())
        self.exported_elf.unlink()
        self.assertEqual(b"second sketch", receipts.uploaded_elf(second).read_bytes())
        receipts.invalidate_upload(second)
        with self.assertRaisesRegex(MODULE.AdapterError, "E_DEBUG_IMAGE"):
            receipts.uploaded_elf(second)
        self.assertEqual(self.elf_content, receipts.uploaded_elf(first).read_bytes())
        retained.write_bytes(b"invalid ELF")
        with self.assertRaisesRegex(MODULE.AdapterError, "E_DEBUG_IMAGE"):
            receipts.uploaded_elf(first)

    def test_receipt_disk_failure_after_programming_does_not_request_reflash(self) -> None:
        import contextlib
        import io
        upload = MODULE.implementation.upload
        receipts = upload.upload_receipt
        target = upload.DkTarget("123456789", "COM1")
        inputs = MODULE.validate_flash_manifest(self.args)
        receipts.remember_upload(target, inputs)
        receipts.invalidate_upload(target)
        diagnostics = io.StringIO()
        with contextlib.redirect_stderr(diagnostics), mock.patch.object(
            receipts, "atomic_write_json", side_effect=OSError("full disk")
        ):
            receipts.remember_upload(target, inputs)
        self.assertIn("업로드 완료", diagnostics.getvalue())
        with self.assertRaisesRegex(MODULE.AdapterError, "E_DEBUG_IMAGE"):
            receipts.uploaded_elf(target)

    def test_rejects_destructive_runner_metadata(self) -> None:
        """! @brief runners.yaml에 숨은 erase/recover option도 일반 upload에서 거부합니다. """

        runners = self.zephyr_build / "zephyr" / "runners.yaml"
        runners.write_text(
            runners.read_text(encoding="utf-8").replace(
                "    - --target=nrf54l\n", "    - --target=nrf54l\n    - --erase\n"
            ),
            encoding="utf-8",
        )
        with self.assertRaisesRegex(MODULE.AdapterError, "E_FLASH_UNSAFE_OPTION"):
            MODULE.validate_runner_configuration(self.zephyr_build, "pyocd")

    def test_selects_one_or_explicit_pyocd_probe(self) -> None:
        """! @brief 단일 probe 자동 선택과 명시 UID 선택을 검증합니다. """

        self.assertEqual(MODULE.select_pyocd_probe(None, ["ABC123"]), "ABC123")
        self.assertEqual(MODULE.select_pyocd_probe("   ", ["ABC123"]), "ABC123")
        self.assertEqual(MODULE.select_pyocd_probe("auto-single", ["ABC123"]), "ABC123")
        self.assertEqual(MODULE.select_pyocd_probe("abc123", ["ABC123"]), "ABC123")

    def test_resolves_recipe_sentinel_from_environment(self) -> None:
        """! @brief 고정 recipe sentinel보다 환경 변수의 exact UID를 우선합니다. """

        with mock.patch.dict(
            MODULE.implementation.upload.os.environ,
            {"NUCODE_PROBE_UID": "ABC123"},
            clear=False,
        ):
            self.assertEqual(
                MODULE.resolve_probe_request("auto-single", runner="pyocd"),
                "ABC123",
            )
            self.assertEqual(
                MODULE.resolve_probe_request("j-link-serial-required", runner="jlink"),
                "ABC123",
            )
            self.assertEqual(
                MODULE.resolve_probe_request("EXPLICIT456", runner="pyocd"),
                "EXPLICIT456",
            )

        with mock.patch.dict(
            MODULE.implementation.upload.os.environ,
            {},
            clear=True,
        ):
            self.assertIsNone(
                MODULE.resolve_probe_request("auto-single", runner="pyocd")
            )
            self.assertIsNone(
                MODULE.resolve_probe_request("j-link-serial-required", runner="jlink")
            )

    def test_selects_one_pyocd_upload_tool_for_auto_and_explicit_uid(self) -> None:
        """! @brief 자동 선택과 명시 UID가 같은 pyOCD 메뉴를 사용하는지 검증합니다. """

        self.assertEqual(HIL_MODULE.select_upload_probe_option("pyocd", ""), "pyocd")
        self.assertEqual(
            HIL_MODULE.select_upload_probe_option("pyocd", "ABC123"),
            "pyocd",
        )
        self.assertEqual(HIL_MODULE.select_upload_probe_option("jlink", "ABC123"), "jlink")

    def test_redacts_explicit_probe_identity_without_losing_selection_mode(self) -> None:
        """! @brief 결과 JSON이 UID를 숨기면서 선택 방식과 메뉴를 보존하는지 검증합니다. """

        explicit = HIL_MODULE.probe_selection_summary("pyocd", "ABC123")
        self.assertEqual(
            explicit,
            {
                "probe_id": "redacted",
                "probe_selection_mode": "explicit",
                "upload_probe": "pyocd",
            },
        )
        self.assertNotIn("ABC123", explicit.values())
        automatic = HIL_MODULE.probe_selection_summary("pyocd", "")
        self.assertEqual(automatic["probe_id"], "auto-single")
        self.assertEqual(automatic["probe_selection_mode"], "auto-single")
        self.assertEqual(automatic["upload_probe"], "pyocd")

    def test_rejects_missing_or_ambiguous_pyocd_probe(self) -> None:
        """! @brief probe 없음과 다중 probe 무지정 상태를 구분해 거부합니다. """

        with self.assertRaisesRegex(MODULE.AdapterError, "E_PROBE_NONE"):
            MODULE.select_pyocd_probe(None, [])
        with self.assertRaisesRegex(MODULE.AdapterError, "E_PROBE_AMBIGUOUS"):
            MODULE.select_pyocd_probe(None, ["A", "B"])

    def test_rejects_probe_placeholders_and_invalid_identifiers(self) -> None:
        """! @brief placeholder와 공백이 있는 식별자를 열거 전에 거부합니다. """

        with self.assertRaisesRegex(MODULE.AdapterError, "E_PROBE_UID_PLACEHOLDER"):
            MODULE.validate_probe_id("CMSIS-DAP unique ID", runner="pyocd")
        with self.assertRaisesRegex(MODULE.AdapterError, "E_PROBE_UID_INVALID"):
            MODULE.validate_probe_id("bad probe id", runner="pyocd")

    def test_reports_missing_external_jlink_without_fallback(self) -> None:
        """! @brief 외장 J-Link software가 없으면 pyOCD로 바꾸지 않고 구체적으로 거부합니다. """

        upload = MODULE.implementation.upload
        with (
            mock.patch.object(upload.shutil, "which", return_value=None),
            mock.patch.object(upload.Path, "is_dir", return_value=False),
            mock.patch.object(upload.os.environ, "get", return_value=None),
        ):
            with self.assertRaisesRegex(MODULE.AdapterError, "E_RUNNER_JLINK_UNAVAILABLE"):
                MODULE.discover_jlink_directory({"PATH": ""})

    def test_masks_probe_identity_and_classifies_first_cause(self) -> None:
        """! @brief UID 비공개와 대표 flash 최초 원인 분류를 검증합니다. """

        probe_id = "1234567890ABCDEF"
        masked = MODULE.mask_probe_id(probe_id)
        self.assertEqual(masked, "1234…CDEF")
        self.assertNotIn(probe_id, MODULE.redact_probe_identity(
            f"probe {probe_id} failed", probe_id
        ))
        no_ack = MODULE.classify_flash_failure(
            "Board ID warning followed by SWD No ACK", "pyocd", 1
        )
        self.assertIn("E_SWD_NO_ACK", str(no_ack))
        power = MODULE.classify_flash_failure("Target voltage: 0 V", "pyocd", 1)
        self.assertIn("E_TARGET_POWER", str(power))
        legacy = "대상 전원 오류".encode("cp949")
        self.assertEqual(MODULE.decode_child_output(legacy), "대상 전원 오류")

    def test_flash_command_has_no_destructive_option(self) -> None:
        """! @brief 일반 upload 명령에 erase 또는 recover가 없는지 검증합니다. """

        tools = {
            "west": Path("C:/toolchain/west.exe"),
            "zephyr_base": Path("C:/ncs/zephyr"),
        }
        command = [str(value) for value in MODULE.build_flash_command(
            tools, self.zephyr_build, "pyocd", "ABC123"
        )]
        self.assertIn("--no-rebuild", command)
        self.assertIn("--dt-flash=n", command)
        self.assertIn("--tool-opt=-Osmart_flash=false", command)
        self.assertIn("--tool-opt=-Oauto_unlock=false", command)
        probe_index = command.index("--dev-id")
        self.assertEqual(command[probe_index : probe_index + 2], ["--dev-id", "ABC123"])
        self.assertNotIn("--erase", command)
        self.assertNotIn("--recover", command)

    def test_flash_diagnostics_are_explicit_and_non_destructive(self) -> None:
        """! @brief 저속 SWD와 reset 연결이 명시될 때만 추가되는지 검증합니다. """

        tools = {
            "west": Path("C:/toolchain/west.exe"),
            "zephyr_base": Path("C:/ncs/zephyr"),
        }
        command = [str(value) for value in MODULE.build_flash_command(
            tools,
            self.zephyr_build,
            "pyocd",
            "ABC123",
            swd_frequency=1_000_000,
            connect_mode="under-reset",
        )]
        self.assertIn("--tool-opt=-Ofrequency=1000000", command)
        self.assertIn("--tool-opt=-Oconnect_mode=under-reset", command)
        self.assertNotIn("--erase", command)
        self.assertNotIn("--recover", command)


if __name__ == "__main__":
    unittest.main()
