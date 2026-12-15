"""! @brief SDK 작업 예약만 대체해 Arduino에 링크할 실제 Matter 큐를 검증합니다."""

import os
from pathlib import Path
import subprocess
import tempfile
import unittest

from host_compiler import compiler_command, run_executable


ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / "libraries/NUCODE_Matter/src"
PROFILE = ROOT / "variants/nu54dk/profiles/matter"


class MatterRuntimeTests(unittest.TestCase):
    """! @brief 프로세스마다 부팅 상태와 요청 번호를 독립시킵니다."""

    @classmethod
    def setUpClass(cls):
        """! @brief 공개 헤더와 내부 수명주기는 보드용 소스를 그대로 사용합니다."""
        compiler = compiler_command(optional=True)
        if not compiler:
            raise unittest.SkipTest("호스트 C++ 컴파일러가 필요합니다.")
        directory = tempfile.TemporaryDirectory()
        cls.addClassCleanup(directory.cleanup)
        cls.binary = Path(directory.name) / ("runtime.exe" if os.name == "nt" else "runtime")
        cls.env = dict(os.environ)
        cls.env["PATH"] = str(Path(compiler[0]).parent) + os.pathsep + cls.env["PATH"]
        subprocess.run([*compiler, "-std=c++17", "-Wall", "-Wextra", "-Werror", "-pedantic", "-pthread",
                        "-DNUCODE_MATTER_LIGHT_SWITCH=1",
                        "-UNDEBUG", "-I", SOURCE, "-I", PROFILE, SOURCE / "NUCODE_Matter.cpp",
                        Path(__file__).with_name("m43_matter_runtime.cpp"), "-o", cls.binary],
                       check=True, env=cls.env, timeout=120)

    def scenario(self, name):
        """! @brief 교착 또는 무한 대기도 독립 실패로 판정합니다."""
        run_executable([self.binary, name], check=True, env=self.env, timeout=15)

    def test_boot_trailers(self):
        """! @brief 두 슬롯 판독 실패와 시험 부팅 시그니처의 각 필드를 검증합니다."""
        compiler = compiler_command("c", optional=True)
        if not compiler:
            self.skipTest("호스트 C 컴파일러가 필요합니다.")
        with tempfile.TemporaryDirectory() as directory:
            include = Path(directory)
            for header in ("zephyr/storage/flash_map.h", "bootutil/bootutil_public.h", "zephyr/dfu/mcuboot.h"):
                path = include / header
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text("#pragma once\n", encoding="utf-8")
            binary = include / ("boot.exe" if os.name == "nt" else "boot")
            subprocess.run([*compiler, "-std=c17", "-Wall", "-Wextra", "-Werror", "-UNDEBUG",
                            "-I", include, "-I", SOURCE, Path(__file__).with_name("m43_matter_boot.c"),
                            "-o", binary], check=True, env=self.env, timeout=120)
            run_executable([binary], check=True, env=self.env, timeout=15)

    def test_advertising(self):
        """! @brief 광고 방향과 망 상태가 달라도 지연된 콜백의 시각과 순서를 보존합니다."""
        self.scenario("advertising")

    def test_advertising_overflow(self):
        """! @brief 큐에 들어가지 못한 광고 전환도 누계와 유실 수에 반영합니다."""
        self.scenario("advertising_overflow")

    def test_advertising_detach(self):
        """! @brief 분리 중의 전환은 누계만 유지하고 다시 연결할 때 재생하지 않습니다."""
        self.scenario("advertising_detach")

    def test_advertising_guards(self):
        """! @brief 새 조회 없이 등록하거나 중복 명령을 예약하지 않습니다."""
        self.scenario("advertising_guards")

    def test_advertising_sketch(self):
        """! @brief 실제 계측 스케치의 상태 조회와 등록 창 요청 및 출력 전체를 검증합니다."""
        self.scenario("advertising_sketch")

    def test_endpoint(self):
        """! @brief 이벤트 포화 때의 상태 조회와 밝기, 결측값을 검증합니다."""
        self.scenario("endpoint")

    def test_bound(self):
        """! @brief 연결 중 만료와 분리 이후 도착한 명령 응답을 구별합니다."""
        self.scenario("bound")

    def test_saturation(self):
        """! @brief 명령과 이벤트 포화 시 수락한 결과를 유실하지 않습니다."""
        self.scenario("saturation")

    def test_timeout(self):
        """! @brief 32비트 시각 경계와 늦은 완료를 시험합니다."""
        self.scenario("timeout")

    def test_restart(self):
        """! @brief 재연결 전후의 예약과 콜백을 섞지 않습니다."""
        self.scenario("restart")

    def test_scheduling(self):
        """! @brief 잘못된 입력과 SDK 예약 거부 뒤에도 전체 슬롯을 회수합니다."""
        self.scenario("scheduling")

    def test_image(self):
        """! @brief 이미지 확인 시점의 일곱 조건 조합과 초기화를 시험합니다."""
        self.scenario("image")

    def test_callbacks(self):
        """! @brief 콜백 문맥과 재진입, 비소유자 요청 차단을 확인합니다."""
        self.scenario("callbacks")

    def test_concurrent(self):
        """! @brief 두 스레드에서 망 이벤트를 섞어 요청 1,000건의 순서와 중복을 검사합니다."""
        self.scenario("concurrent")

    def test_in_flight(self):
        """! @brief 실행 중의 분리와 등록 창 요청의 경합을 재현합니다."""
        self.scenario("in_flight")

    def test_credentials(self):
        """! @brief 기존 기기 키를 확인할 수 없으면 시작을 거부합니다."""
        self.scenario("credentials")

    def test_prepare_failure(self):
        """! @brief 서버 준비 실패 뒤 중복 초기화를 막습니다."""
        self.scenario("prepare_failed")

    def test_start_failure(self):
        """! @brief 서버 시작 실패 뒤 준비 이벤트를 무시합니다."""
        self.scenario("start_failed")

    def test_start_timeout(self):
        """! @brief 시작 기한이 지나면 재부팅 전까지 실패를 유지합니다."""
        self.scenario("startup_timeout")
