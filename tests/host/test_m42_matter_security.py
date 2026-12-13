"""! @brief M42-W05의 개발 키·초기화 거부 조건과 PC 진단 결과의 공개 범위를 검증합니다."""

import importlib.util
import json
from pathlib import Path
import unittest
import tempfile
from unittest import mock


def load(name):
    """! @brief 시험할 호스트 검사 모듈을 독립적으로 불러옵니다."""
    path = Path(__file__).resolve().parents[2] / "tools/ci" / (name + ".py")
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


M = load("m42_matter_security")
U = load("m42_host_readiness")


class SecurityTests(unittest.TestCase):
    """! @brief 이전 시험과 신규 개발 장치의 허용 조건을 구별합니다."""

    def test_disabled_migration_allows_missing_dependent_kconfig(self):
        """! @brief 대상이 없어 비활성인 종속 기호를 허용합니다."""
        M.migration_policy({})
        M.migration_policy({M.MIGRATE: "n", M.RESET: "n"})

    def test_migration_requires_explicit_fault_test(self):
        """! @brief 기존 운영 키를 옮기는 경로는 오류 주입 시험에서만 허용합니다."""
        with self.assertRaises(ValueError):
            M.migration_policy({M.MIGRATE: "y", M.RESET: "n"})
        with self.assertRaises(ValueError):
            M.migration_policy({}, fault_test=True)
        M.migration_policy({M.MIGRATE: "y", M.RESET: "n"}, fault_test=True)

    def test_implicit_or_explicit_auto_reset_denied(self):
        """! @brief 이전을 켤 때 초기화 옵션을 생략하면 SDK 기본값이 활성화될 수 있습니다."""
        for settings in ({M.MIGRATE: "y"}, {M.MIGRATE: "y", M.RESET: "y"}, {M.RESET: "y"}):
            with self.subTest(settings=settings), self.assertRaises(ValueError):
                M.migration_policy(settings, fault_test=True)

    def test_modified_source_rejected_even_if_head_matches(self):
        """! @brief 개행만 다른 파일을 허용하고 작업 트리의 변경을 검사합니다."""
        with tempfile.TemporaryDirectory() as folder:
            project = Path(folder)
            test = project / "input.cpp"
            test.write_bytes(b"original\r\n")
            with mock.patch.object(M.subprocess, "check_output", return_value=b"original\n"):
                self.assertEqual(M.sdk_source(project, test.name), "original\n")
                test.write_bytes(b"changed\r\n")
                with self.assertRaises(ValueError):
                    M.sdk_source(project, test.name)

    def test_each_unproven_provisioning_condition_denies(self):
        """! @brief 키 슬롯이나 장치 상태가 미확인인 경우와 재주입을 모두 거부합니다."""
        sample = dict(matched=True, state="new_test_device", factory_empty=True, kmu_unused=True,
                      huk_provisioned=True, auto_huk=False, pending_update=False, authorized=True)
        M.device_gate(**sample)
        for key, value in sample.items():
            for bad in (None, not value if isinstance(value, bool) else "post_migration"):
                with self.subTest(key=key, value=bad), self.assertRaises(ValueError):
                    M.device_gate(**{**sample, key: bad})


class ReadinessTests(unittest.TestCase):
    """! @brief 실제 탐색 없이 읽기 전용 명령의 응답을 모사합니다."""

    def test_windows_discloses_only_capabilities_and_counts(self):
        """! @brief 어댑터 기능과 실기 결과를 구분하고 원문 속성을 제외합니다."""
        reply = json.dumps({"low_energy": True, "central_role": False, "device": "private-id"})
        with mock.patch.object(U, "read_status", side_effect=[reply, "2\n"]):
            result = U.windows_report()
        self.assertIs(result["low_energy_supported"], True)
        self.assertIs(result["central_role_supported"], False)
        self.assertEqual(result["connected_ipv6_physical_interfaces"], 2)
        self.assertNotIn("private-id", json.dumps(result))
        self.assertEqual(result["ble_pairing"], "NOT_RUN")

    def test_windows_unavailable_or_invalid_status_is_unknown(self):
        """! @brief 조회 실패·부정확한 형식은 기능 지원으로 판정하지 않습니다."""
        for reply in (None, "error", "[]", '{"central_role":"yes"}'):
            with self.subTest(reply=reply), mock.patch.object(U, "read_status", side_effect=[reply, None]):
                result = U.windows_report()
                self.assertIsNone(result["central_role_supported"])
                self.assertIsNone(result["connected_ipv6_physical_interfaces"])

    def test_unavailable_host_is_not_a_pass(self):
        """! @brief 실행 도구나 권한이 없으면 보드와 망 상태를 단정하지 않습니다."""
        with mock.patch.object(U, "read_status", return_value=None), mock.patch.object(U.shutil, "which", return_value=None):
            result = U.linux_report()
        self.assertIsNone(result["bluetooth_powered"])
        self.assertIsNone(result["local_thread_role"])
        self.assertIsNone(result["network"])
        self.assertFalse(any(result["in_path"].values()))

    def test_report_excludes_host_identifiers(self):
        """! @brief 주소와 이름은 제외하고 필요한 상태만 반환합니다."""
        samples = {
            "bluetoothctl": "Controller FA:00:00:00:00:11 test-host\n Powered: yes\n Roles: central\n",
            "ot-ctl": "router\nDone\n",
            "ip": json.dumps([{"flags": ["UP", "MULTICAST"], "operstate": "UP",
                               "addr_info": [{"family": "inet6", "local": "fd00::abcd"}]}]),
        }
        with mock.patch.object(U, "read_status", side_effect=lambda command, *args: samples[command]):
            result = U.linux_report()
        self.assertTrue(result["bluetooth_powered"])
        self.assertTrue(result["bluez_central_role_advertised"])
        self.assertTrue(result["network"]["ipv6_on_any_of_these_links"])
        self.assertEqual(result["local_thread_role"], "router")
        self.assertEqual(result["mdns_discovery"], "NOT_RUN")
        for token in ("test-host", "FA:00", "fd00::"):
            self.assertNotIn(token, json.dumps(result))

    def test_loopback_and_bad_json_are_not_connectivity(self):
        """! @brief 루프백과 비정상 응답을 활성 멀티캐스트 링크로 세지 않습니다."""
        self.assertIsNone(U.network("error"))
        self.assertEqual(U.network('[{"flags":["LOOPBACK","UP"]}]')["up_multicast_links"], 0)
