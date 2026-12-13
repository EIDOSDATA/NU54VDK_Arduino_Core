"""! @brief M43-W01의 전용 빌드, 기록 차단과 OTA 수신 정책을 장치 없이 검증합니다."""

from __future__ import annotations

import argparse
import contextlib
import io
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools/nu54-builder/src"))
try:
    from nu54_builder_impl import artifacts, cli, configuration, matter_build, progress, upload
    from nu54_builder_impl.common import AdapterError
finally:
    sys.path.pop(0)

PROFILE = ROOT / "variants/nu54dk/profiles/matter"
TEMPLATE = ROOT / "tools/nu54-builder/templates/zephyr-app"


class MatterBuildTests(unittest.TestCase):
    """! @brief 표준 프로필에서 전용 기능이 새어 나오지 않는지 확인합니다."""

    def setUp(self):
        """! @brief 시험마다 새 작업 디렉터리를 사용합니다."""
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.app = self.root / "app"
        self.app.mkdir()
        self.sketch = self.root / "sketch"
        self.sketch.mkdir()
        self.profile = configuration.load_configuration_profile(ROOT, "matter")

    def test_explicit_feature_set_and_board(self):
        """! @brief 메뉴의 기본 선택과 전용 프로필의 부트 방식 및 대상 보드를 확인합니다."""
        menu = [line for line in (ROOT / "boards.txt").read_text(encoding="utf-8").splitlines()
                if line.startswith("nu54dk.menu.feature_set.")]
        self.assertTrue(menu[0].startswith("nu54dk.menu.feature_set.standard="))
        self.assertIn("nu54dk.menu.feature_set.matter.build.sysbuild=true", menu)
        self.assertIn("nu54dk.menu.feature_set.matter.build.nu54_profile=matter", menu)
        self.assertIn("nu54dk.menu.feature_set.matter.upload.maximum_size=679936", menu)
        self.assertTrue(self.profile["sysbuild"])
        self.assertIsNone(self.profile["signing_key_env"])
        with self.assertRaisesRegex(AdapterError, "E_PROFILE_TARGET"):
            configuration.load_configuration_profile(ROOT, "matter", zephyr_board="nrf54l15dk/nrf54l15/cpuapp/ns")

    def test_library_isolation(self):
        """! @brief 표준 프로필과 전용 프로필이 상대 라이브러리를 선택하지 못하도록 합니다."""
        result = configuration.resolve_library_features(ROOT, self.profile, ["NUCODE_Matter"])
        self.assertEqual([item["id"] for item in result], ["nucode.matter"])
        for metadata in sorted((ROOT / "libraries").glob("*/library.properties")):
            name = metadata.parent.name
            if name == "NUCODE_Matter":
                continue
            with self.subTest(name=name), self.assertRaisesRegex(AdapterError, "E_FEATURE_PROFILE"):
                configuration.resolve_library_features(ROOT, self.profile, ["NUCODE_Matter", name])
        for path in PROFILE.parent.glob("*/profile.json"):
            if path.parent != PROFILE:
                values = json.loads(path.read_text(encoding="utf-8"))
                with self.subTest(profile=values["id"]), self.assertRaisesRegex(AdapterError, "E_FEATURE_PROFILE"):
                    configuration.resolve_library_features(ROOT, values, ["NUCODE_Matter"])

    def test_sources_and_header_only_libraries(self):
        """! @brief Arduino가 추가한 라이브러리의 원본 및 헤더 폴더 양쪽을 검사합니다."""
        paths = {"platform_root": ROOT, "sketch_root": self.sketch, "build_path": self.root / "build"}
        library = ROOT / "libraries/NUCODE_Matter/src"
        source = paths["build_path"] / "sketch/sketch.ino.cpp"
        allowed = [{"source": source, "include_dirs": [self.sketch, library, ROOT / "cores/arduino", PROFILE]},
                   {"source": library / "NUCODE_Matter.cpp", "include_dirs": [library]}]
        matter_build.validate_sources(paths, allowed)
        for path in (self.root / "foreign", ROOT / "libraries/Unknown", paths["build_path"] / "libraries/Foo"):
            for record in ({"source": path / "other.cpp", "include_dirs": []},
                           {"source": source, "include_dirs": [path]}):
                with self.subTest(path=path), self.assertRaisesRegex(AdapterError, "E_FEATURE_PROFILE"):
                    matter_build.validate_sources(paths, [*allowed, record])

    def test_factory_failure_log(self):
        """! @brief 실제 실패한 자식 프로세스의 로그와 IDE 오류 스트림에서 합성 인수를 찾습니다."""
        log = self.root / "failure.log"
        errors = io.StringIO()
        script = self.root / "example.py"
        script.write_text(
            "print('FAILED: factory_data.hex')\n"
            "print('python generate_factory_data.py --passcode PRIVATE1')\n"
            "print('--spake2_verifier PRIVATE2')\n"
            "print('CONFIG_CHIP_DEVICE_DISCRIMINATOR=PRIVATE3')\n"
            "print('discriminator: PRIVATE4')\n"
            "raise SystemExit(7)\n", encoding="utf-8",
        )
        with contextlib.redirect_stderr(errors), self.assertRaises(progress.ChildCommandError):
            progress.run_progress_command([sys.executable, script, "--dac_key", "PRIVATE5"], cwd=self.root,
                                          environment=dict(os.environ), log_path=log, stage="공장 데이터", worker_count=1)
        for text in (log.read_text(encoding="utf-8"), errors.getvalue()):
            self.assertNotIn("PRIVATE", text)
            self.assertIn("FAILED: factory_data.hex", text)
            self.assertIn("숨겼습니다", text)

    def test_separate_application_and_boot_overlays(self):
        """! @brief Arduino 핀과 부트로더가 같은 내부 영역을 공유하되 서로의 역할을 넘지 않습니다."""
        matter_build.materialize(self.app, self.sketch, TEMPLATE, self.profile)
        overlay = (self.app / "app.overlay").read_text(encoding="utf-8")
        boot = (self.app / "boot.overlay").read_text(encoding="utf-8")
        for text in (overlay, boot):
            self.assertIn("partition@b6000", text)
            self.assertIn("partition@161000", text)
            self.assertNotIn("nu54dk-arduino-storage", text)
        self.assertIn("arduino-pins.dtsi", overlay)
        self.assertNotIn("arduino-pins.dtsi", boot)
        self.assertIn("zephyr,code-partition = &boot_partition", boot)
        self.assertNotIn("zephyr,code-partition = &boot_partition", overlay)
        self.assertNotIn("matter.cmake", (TEMPLATE / "CMakeLists.txt").read_text(encoding="utf-8"))

    def test_sketch_cannot_override_boot_or_storage(self):
        """! @brief 빈 파일까지 포함해 사용자 설정을 합치기 전에 거부합니다."""
        for name in ("prj.conf", "app.overlay", "sysbuild.conf", "sysbuild", "nucode-build.json"):
            directory = self.sketch / name
            directory.mkdir()
            (directory / name).touch()
            with self.subTest(name=name), self.assertRaisesRegex(AdapterError, "E_MATTER_OVERRIDE"):
                matter_build.materialize(self.app, directory, TEMPLATE, self.profile)

    def test_upload_stops_before_manifest_or_probe(self):
        """! @brief 매니페스트를 찾거나 프로브를 선택하기 전에 거부해야 합니다."""
        args = argparse.Namespace(profile="matter")
        for operation in (artifacts.validate_flash_manifest, upload.flash):
            with self.subTest(operation=operation.__name__), self.assertRaisesRegex(AdapterError, "E_FLASH_MATTER"):
                operation(args)

    def test_changed_profile_cannot_reuse_matter_receipt(self):
        """! @brief CLI에서 프로필을 바꿔도 직전 Matter 산출물은 업로드할 수 없습니다."""
        record = self.root / "sample.nu54-build.json"
        args = argparse.Namespace(profile="standard", manifest=record, project_name="sample", build_path=self.root,
                                  board="board", fqbn="fqbn")
        body = {"schema_version": artifacts.ARTIFACT_MANIFEST_SCHEMA_VERSION, "adapter_version": artifacts.ADAPTER_VERSION,
                "fqbn": args.fqbn, "board": args.board, "sysbuild": True}
        for extra in ({"context": {"profile": "matter"}}, {"context": {}, "matter": {}}):
            record.write_text(json.dumps({**body, **extra}), encoding="utf-8")
            with self.assertRaisesRegex(AdapterError, "E_FLASH_MATTER"):
                artifacts.validate_flash_manifest(args)

    def test_debugger_cannot_open_old_session(self):
        """! @brief 이전 스케치의 세션을 공유하는 두 디버거 모두 시작 전 차단합니다."""
        for frontend in ("arduino", "ozone"):
            errors = io.StringIO()
            with self.subTest(frontend=frontend), contextlib.redirect_stderr(errors):
                result = cli.main(["gdbserver", "--platform-root", str(ROOT), "--elf", "unused.elf",
                                   "--profile", "matter", "--port", "50000", "--frontend", frontend])
                self.assertEqual(result, 2)
                self.assertIn("E_DEBUG_MATTER", errors.getvalue())

    def test_sysbuild_domains_cannot_escape_or_merge(self):
        """! @brief 동일 도메인 중복, 잘못된 루트와 공장 데이터 순서를 거부합니다."""
        names = ["mcuboot", "matter_factory_data", "app"]
        data = {"default": "app", "build_dir": str(self.root), "flash_order": names,
                "domains": [{"name": name, "build_dir": str(self.root / name)} for name in names]}
        target = self.root / "domains.yaml"
        target.write_text(json.dumps(data), encoding="utf-8")
        matter_build.validate_domains(self.root)
        for update in ({"default": "mcuboot"}, {"build_dir": str(self.root.parent)},
                       {"flash_order": ["mcuboot", "app"]}, {"domains": data["domains"][:1] * 3},
                       {"domains": data["domains"][:2] + [{"name": "app", "build_dir": str(self.root.parent)}]}):
            target.write_text(json.dumps({**data, **update}), encoding="utf-8")
            with self.subTest(update=update), self.assertRaisesRegex(AdapterError, "E_MATTER_BUILD"):
                matter_build.validate_domains(self.root)

    def test_wrong_sdk_revision_stops_before_generation(self):
        """! @brief 잘못된 SDK로 데이터 모델과 부트로더를 생성하지 않습니다."""
        lock = {"west_projects": {"matter": {"path": "modules/lib/matter", "revision": "pinned"}}}
        with mock.patch.object(matter_build, "exact_git_revision", return_value="other"):
            with self.assertRaisesRegex(AdapterError, "E_MATTER_BUILD"):
                matter_build.sdk_inputs(self.root, lock)

    def test_reject_replaced_development_dac(self):
        """! @brief SDK의 시험 인증서가 교체되면 펌웨어 검증용 헤더 생성을 거부합니다."""
        cert = self.root / matter_build.DEVELOPMENT_DAC
        cert.parent.mkdir(parents=True)
        cert.write_bytes(b"changed")
        with self.assertRaisesRegex(AdapterError, "E_MATTER_BUILD"):
            matter_build.attestation_header(self.root)

    def test_ota_bounds_and_confirmation(self):
        """! @brief 펌웨어에 적용하는 동일한 검사 코드를 모의 저장 장치와 연결합니다."""
        compiler = os.environ.get("CC") or shutil.which("gcc") or shutil.which("clang")
        if not compiler:
            self.skipTest("호스트 C 컴파일러가 필요합니다.")
        sdk = os.environ.get("NU54_TEST_NCS_342")
        flags = []
        headers = ["dfu/dfu_target_stream.h", "zephyr/dfu/mcuboot.h",
                   "zephyr/drivers/flash.h", "zephyr/storage/flash_map.h"]
        if sdk:
            nrf = Path(sdk) / "nrf"
            flags = ["-DCONFIG_DFU_TARGET_MCUBOOT", "-Wno-unused-parameter", "-I", nrf / "include",
                     nrf / "subsys/dfu/dfu_target/src/dfu_target.c"]
            headers.extend(["zephyr/types.h", "zephyr/kernel.h", "zephyr/logging/log.h"])
        else:
            headers.append("dfu/dfu_target_mcuboot.h")
        for name in headers:
            file = self.root / name
            file.parent.mkdir(exist_ok=True, parents=True)
            file.write_text("#pragma once\n", encoding="utf-8")
        if sdk:
            (self.root / "zephyr/types.h").write_text(
                "#include <stddef.h>\n#include <stdint.h>\n#include <errno.h>\n", encoding="utf-8")
            (self.root / "zephyr/logging/log.h").write_text(
                "#define LOG_MODULE_REGISTER(...)\n#define LOG_ERR(...)\n", encoding="utf-8")
        binary = self.root / ("transfer.exe" if os.name == "nt" else "transfer")
        env = dict(os.environ)
        env["PATH"] = str(Path(compiler).parent) + os.pathsep + env["PATH"]
        subprocess.run([compiler, "-std=c17", "-Wall", "-Wextra", "-Werror", "-UNDEBUG",
                        "-I", self.root, "-I", PROFILE, *flags, Path(__file__).with_name("m43_matter_stream.c"),
                        "-o", binary], check=True, env=env)
        subprocess.run([binary], check=True, timeout=15, env=env)
