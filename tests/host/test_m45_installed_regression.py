"""! @brief 기존 프로필의 설치본 검증기를 SDK·보드 없이 시험합니다."""
from pathlib import Path
import subprocess
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest import mock

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools/ci"))
import m45_installed_regression as regression


class InstalledRegressionTests(unittest.TestCase):
    """! @brief 공개 예제의 분모와 잘못된 소스·기록의 거부를 확인합니다."""

    def setUp(self):
        """! @brief 공개 소스와 분리한 임시 빌드 및 캐시를 만듭니다."""
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.build = self.root / "build"
        self.cache = self.root / "cache"
        self.platform = self.root / "platform"
        self.sketch = self.root / "BareMinimum"
        self.case = regression.Case(regression.BARE, "openthread_mtd", self.sketch, True)
        self.config = self.cache / "build/zephyr/.config"
        self.source = self.build / "sketch/BareMinimum.ino.cpp"
        self.compiled = self.cache / "app/generated-sources/sketch/BareMinimum.ino.cpp"
        for path in (self.config, self.source, self.compiled, self.sketch / "BareMinimum.ino"):
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(b"\n")
        self.input = {
            "logical_identity": "arduino-generated:sketch/BareMinimum.ino.cpp",
            "source_path": str(self.source), "compiled_path": str(self.compiled),
            "sha256": regression.file_sha256(self.source),
        }
        self.header = {"path": str(self.sketch), "content_sha256": regression.tree_content_sha256(self.sketch, (".",))}
        self.data = {
            "context": {"platform_build_root": str(self.platform), "build_path": str(self.build),
                        "zephyr_build_dir": str(self.cache / "build"), "app_dir": str(self.cache / "app")},
            "cache": {"cache_dir": str(self.cache)}, "sysbuild": False,
            "source_inputs": {"sources": [self.input], "excluded_sources": [], "include_roots": [self.header]},
        }

    def check_sources(self):
        """! @brief 실제 설치본 검증기와 같은 입력 검사를 실행합니다."""
        regression.validate_sources(self.case, self.data, self.build, self.platform)

    def test_plan(self):
        """! @brief 205개 권장 예제와 추가 7건, 프로필 18종, 라이브러리 25개를 분리합니다."""
        cases = regression.plan(ROOT, self.sketch)
        self.assertEqual(len(cases), 212)
        self.assertEqual(len({case.profile for case in cases[:18]}), 18)
        self.assertEqual(len({(case.identity, case.profile) for case in cases}), 212)
        originals = [case for case in cases if not case.supplement]
        self.assertEqual(len(originals), 205)
        self.assertEqual(len({case.identity.split("/")[0] for case in originals}), 25)
        self.assertNotIn("matter", {case.profile for case in cases})
        self.assertEqual(sum(case.profile in regression.SIGNED for case in cases), 8)

    def test_roles(self):
        """! @brief 일반·TF-M·서명 구성에서만 필요한 파일 수를 대조합니다."""
        for profile, count in (("standard", 4), ("secure_ble_dfu", 6), ("tfm_minimal", 7), ("tfm_dfu_ble", 9)):
            with self.subTest(profile=profile):
                self.assertEqual(len(regression.extensions(profile)), count)
                self.assertEqual("boot.hex" in regression.extensions(profile), profile in regression.SIGNED)

    def test_modified_source(self):
        """! @brief 복사된 소스의 변경과 원본 변경을 각각 검출합니다."""
        self.check_sources()
        for path in (self.source, self.compiled):
            path.write_bytes(b"changed")
            with self.assertRaisesRegex(ValueError, "컴파일 소스"):
                self.check_sources()
            path.write_bytes(b"\n")

    def test_external_input(self):
        """! @brief 내용이 같은 스케치북 라이브러리와 외부 헤더도 거부합니다."""
        outside = self.root / "elsewhere"
        outside.mkdir()
        source = outside / self.source.name
        source.write_bytes(self.source.read_bytes())
        self.input["source_path"] = str(source)
        with self.assertRaisesRegex(ValueError, "외부 소스"):
            self.check_sources()
        self.input["source_path"] = str(self.source)
        self.data["source_inputs"]["include_roots"].append({
            "path": str(outside), "content_sha256": regression.tree_content_sha256(outside, (".",)),
        })
        with self.assertRaisesRegex(ValueError, "헤더 경로"):
            self.check_sources()

    def test_stale_header(self):
        """! @brief 빌드 뒤 스케치 헤더를 추가한 경우를 검출합니다."""
        (self.sketch / "device.hpp").write_bytes(b"changed")
        with self.assertRaisesRegex(ValueError, "헤더 경로"):
            self.check_sources()

    def test_matter_enabled(self):
        """! @brief 일반 프로필에서 Matter를 켠 최종 구성을 거부합니다."""
        self.config.write_bytes(b"CONFIG_CHIP=y\n")
        with self.assertRaisesRegex(ValueError, "Matter"):
            self.check_sources()

    def test_compile_failure(self):
        """! @brief 컴파일 실패와 기한 초과는 성공으로 기록하지 않고 첫 로그를 보존합니다."""
        args = SimpleNamespace(output=self.root, cli="arduino-cli", config="test.yaml", timeout=60)
        with mock.patch("builtins.print"), \
                mock.patch.object(subprocess, "run", return_value=subprocess.CompletedProcess([], 1)) as run:
            self.assertFalse(regression.run_case(args, self.case, 1, {}, self.root / "temp.pem"))
            self.assertEqual(run.call_args.args[0][1], "compile")
            self.assertNotIn("--port", run.call_args.args[0])
            self.assertNotIn("--upload", run.call_args.args[0])
            with self.assertRaises(FileExistsError):
                regression.run_case(args, self.case, 1, {}, self.root / "temp.pem")
            run.side_effect = subprocess.TimeoutExpired("compile", 60)
            with self.assertRaises(TimeoutError):
                regression.run_case(args, self.case, 2, {}, self.root / "temp.pem")
        first, second = (regression.read_json(self.root / name / "result.json") for name in ("001", "002"))
        self.assertEqual(first["exit_code"], 1)
        self.assertEqual(first["status"], "FAIL")
        self.assertEqual(second["failure"], "timeout")
        self.assertEqual(second["status"], "FAIL")
