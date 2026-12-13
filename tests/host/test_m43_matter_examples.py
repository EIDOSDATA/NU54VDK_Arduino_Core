"""! @brief Matter 메뉴, 모델 입력, Arduino 경계와 모의 출력의 호스트 시험입니다."""

import json
import os
from pathlib import Path
import re
import subprocess
import tempfile
import unittest
from unittest import mock

from host_compiler import compiler_command, run_executable
from test_m43_matter import AdapterError, ROOT, TEMPLATE, configuration, matter_build


SOURCE = ROOT / "libraries/NUCODE_Matter/src"
BOARD = "nucode:zephyr:nu54dk"


class MatterExamplesTests(unittest.TestCase):
    """! @brief 고정 SDK나 실제 장치를 수정하지 않고 모델 선택과 실행을 대조합니다."""

    def setUp(self):
        """! @brief 작업마다 생성 파일과 모의 헤더를 격리합니다."""
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.profile = configuration.load_configuration_profile(ROOT, "matter")

    def test_menu(self):
        """! @brief 메뉴 순번, 모델 코드와 설치 예제 경로를 일대일로 비교합니다."""
        board = (ROOT / "boards.txt").read_text(encoding="utf-8")
        menu = re.findall(r"^nu54dk\.menu\.matter_model\.([a-z_]+)=", board, re.M)
        self.assertEqual(tuple(menu), matter_build.MODELS)
        self.assertEqual(matter_build.selected_model(BOARD), "template")
        self.assertEqual(matter_build.selected_model(BOARD + ":feature_set=matter"), "template")
        data = json.loads((ROOT / "libraries/example-metadata.json").read_text(encoding="utf-8"))
        entries = [item for key, item in data["examples"].items() if key.startswith("NUCODE_Matter/")]
        self.assertCountEqual(menu, [item["matter_model"] for item in entries])
        for item in entries:
            model = item["matter_model"]
            with self.subTest(model=model):
                source = (ROOT / item["path"]).read_text(encoding="utf-8")
                self.assertEqual(item["recommended_profile"], "matter")
                self.assertIn("Matter::begin<Model::" + ("basic" if model == "template" else model) + ">", source)
                self.assertIn("Matter::poll()", source)
                self.assertEqual("activeButton.begin(PIN_BUTTON2)" in source, model in matter_build.ICD_MODELS)
                self.assertEqual("Matter::request(Command::user_active)" in source, model in matter_build.ICD_MODELS)
                self.assertNotRegex(source, r"chip::|zephyr/|k_msgq|CHIP_ERROR")
                self.assertEqual(matter_build.selected_model(BOARD + ":feature_set=matter,matter_model=" + model), model)

    def test_reject_unknown(self):
        """! @brief 경로 치환과 빈 값 및 중복 모델 선택을 거부합니다."""
        for value in ("", "unknown", "../template", "light_bulb/../template", "template,matter_model=template"):
            with self.subTest(value=value), self.assertRaisesRegex(AdapterError, "Matter 모델"):
                matter_build.selected_model(BOARD + ":matter_model=" + value)
            with self.assertRaises(AdapterError):
                matter_build.zap_path(value)

    def test_profile(self):
        """! @brief 프로필 전환 뒤 남은 메뉴 선택은 다른 기능을 활성화하지 않습니다."""
        for profile, choice in (("matter", "standard"), ("standard", "matter"),
                                ("matter", "matter,feature_set=matter")):
            with self.subTest(profile=profile), self.assertRaisesRegex(AdapterError, "E_PROFILE_TARGET"):
                configuration.load_configuration_profile(ROOT, profile, fqbn=BOARD + ":feature_set=" + choice)
        standard = configuration.load_configuration_profile(
            ROOT, "standard", fqbn=BOARD + ":feature_set=standard,matter_model=light_bulb")
        self.assertNotIn("matter", standard["features"])
        self.assertIn("serial", self.profile["features"])

    def test_materialize(self):
        """! @brief 같은 출력 경로에서 모든 모델을 바꿔도 이전 역할과 PWM이 남지 않습니다."""
        for i, model in enumerate(matter_build.MODELS):
            with self.subTest(model=model):
                app = self.root / "app"
                matter_build.materialize(app, self.root / "sketch", TEMPLATE, self.profile, model)
                conf = (app / "prj.conf").read_text(encoding="utf-8")
                overlay = (app / "app.overlay").read_text(encoding="utf-8")
                self.assertIn(f"set(nu54_model_id {i})", (app / "CMakeLists.txt").read_text(encoding="utf-8"))
                self.assertEqual(conf.count("CONFIG_NCS_SAMPLE_MATTER_ZAP_FILE_PATH="), 1)
                self.assertIn(matter_build.zap_path(model), conf)
                icd = model in ("contact_sensor", "temperature_sensor", "smoke_co_alarm")
                self.assertEqual("CONFIG_CHIP_ENABLE_ICD_SUPPORT=y" in conf, icd)
                self.assertEqual("CONFIG_CHIP_ICD_LIT_SUPPORT=y" in conf, icd)
                self.assertEqual("CONFIG_PWM=y" in conf, model == "light_bulb")
                self.assertEqual("&arduino_p1_10" in overlay, model == "light_bulb")
                self.assertNotIn("&arduino_p1_10", (app / "boot.overlay").read_text(encoding="utf-8"))
                self.assertEqual("CONFIG_CHIP_APP_ZAP_DIR=" in conf, model == "manufacturer_specific")
                self.assertEqual("CONFIG_CHIP_ENABLE_READ_CLIENT=y" in conf, model == "light_switch")

    def test_windows_archive_path(self):
        """! @brief GNU ar의 제조사 모델 입력 길이가 259자에서 260자로 늘어날 때만 거부합니다."""
        sdk = Path("C:/Users/alice/ncs/v3.4.2")
        build = Path("v1/9f/9f4865414daff04b1a8f87c971e628de/build")
        matter_build.validate_windows_archive_path(Path("C:/123456789") / build, sdk, "manufacturer_specific")
        with self.assertRaisesRegex(AdapterError, "260자"):
            matter_build.validate_windows_archive_path(Path("C:/1234567890") / build, sdk, "manufacturer_specific")
        matter_build.validate_windows_archive_path(Path("C:/1234567890") / build, sdk, "template")

    def test_generated_inputs(self):
        """! @brief 입력을 하나씩 바꿀 때 선택한 모델의 생성 파일 지문만 바뀌어야 합니다."""
        lock = {"west_projects": {name: {"path": name, "revision": "pinned"} for name in ("matter", "mcuboot")}}
        model = "light_bulb"
        zap = Path("nrf") / matter_build.zap_path(model)
        callback = zap.parent / "zap-generated/callback-stub.cpp"
        files = [zap, zap.with_suffix(".matter"), callback]
        for name in files:
            path = self.root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(b"before")
        for paths in matter_build.sdk_input_groups(model).values():
            for name in paths:
                path = self.root / name
                if not path.exists():
                    path.parent.mkdir(parents=True, exist_ok=True)
                    path.touch()
        with mock.patch.object(matter_build, "exact_git_revision", return_value="pinned"):
            base = matter_build.sdk_inputs(self.root, lock, model=model)
            for name in files + [Path("modules/lib/matter/src/app/persistence/DeferredAttributePersistenceProvider.cpp")]:
                with self.subTest(name=name):
                    path = self.root / name
                    initial = path.read_bytes()
                    path.write_bytes(b"after")
                    new = matter_build.sdk_inputs(self.root, lock, model=model)
                    self.assertEqual([key for key in new if new[key] != base[key]],
                                     ["model" if name in files else "persistence"])
                    path.write_bytes(initial)
            (self.root / files[1]).unlink()
            with self.assertRaisesRegex(AdapterError, "IDL"):
                matter_build.sdk_inputs(self.root, lock, model=model)

    def compile_model(self, contact):
        """! @brief 장치와 SDK 호출만 대체해 실제 C++ 구현을 실행합니다."""
        compiler = compiler_command(optional=True)
        if not compiler:
            self.skipTest("호스트 C++ 컴파일러가 필요합니다.")
        for name in ("zephyr/drivers/pwm.h", "app/persistence/AttributePersistenceProviderInstance.h",
                     "app/persistence/DefaultAttributePersistenceProvider.h",
                     "app/persistence/DeferredAttributePersistenceProvider.h",
                     "app/clusters/boolean-state-server/CodegenIntegration.h"):
            header = self.root / name
            header.parent.mkdir(parents=True, exist_ok=True)
            header.write_text("#pragma once\n", encoding="utf-8")
        (self.root / "internal").mkdir()
        (self.root / "internal/pin_description.h").write_text(
            "#pragma once\nnamespace nucode::arduino::internal\n{\n    enum class GpioError\n"
            "    {\n        none,\n        failure\n    };\n    GpioError lastGpioError();\n}\n", encoding="utf-8")
        (self.root / "Arduino.h").write_text(
            "#pragma once\n#include <stdint.h>\n#define LOW 0\n#define HIGH 1\n#define INPUT_PULLUP 2\n"
            "int digitalRead(uint8_t);\nvoid pinMode(uint8_t, int);\nuint32_t millis();\n", encoding="utf-8")
        binary = self.root / ("endpoint.exe" if os.name == "nt" else "endpoint")
        env = dict(os.environ)
        env["PATH"] = str(Path(compiler[0]).parent) + os.pathsep + env["PATH"]
        flags = ["-DTEST_CONTACT=1"] if contact else []
        subprocess.run([*compiler, "-std=c++17", "-Wall", "-Wextra", "-Werror", "-pedantic", "-UNDEBUG",
                        *flags, "-I", self.root, "-I", SOURCE, SOURCE / "internal/MatterButton.cpp",
                        Path(__file__).with_name("m43_matter_endpoints.cpp"), "-o", binary],
                       check=True, env=env, timeout=120)
        run_executable([binary], check=True, env=env, timeout=15)

    def test_light(self):
        """! @brief 속성 반영, 최소·중간·최대 밝기의 PWM 요청과 GPIO 오류를 확인합니다."""
        self.compile_model(False)

    def test_contact(self):
        """! @brief 실제 속성이 바뀌고 이벤트 기록만 실패한 상태를 확인합니다."""
        self.compile_model(True)

    def test_wrong_sketch(self):
        """! @brief 잘못된 모델을 선택한 스케치가 컴파일 단계에서 한국어로 거부됩니다."""
        compiler = compiler_command(optional=True)
        if not compiler:
            self.skipTest("호스트 C++ 컴파일러가 필요합니다.")
        source = self.root / "wrong.cpp"
        source.write_text('#include "NUCODE_Matter.h"\nvoid setup()\n{\n'
                          '    nucode::Matter::begin<nucode::matter::Model::light_bulb>();\n}\n', encoding="utf-8")
        result = subprocess.run([*compiler, "-std=c++17", "-DNUCODE_MATTER_MODEL=0", "-I", SOURCE, "-fsyntax-only",
                                 source], capture_output=True, timeout=120)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("같은 모델".encode(), result.stderr)
