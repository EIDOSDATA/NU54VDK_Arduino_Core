"""! @brief 등록 준비 검사와 Ubuntu 상태 수집의 경계를 모의 자료로 시험합니다."""
import contextlib
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools/ci"))
import m44_onboarding_check as check
import m44_ubuntu_check as ubuntu


class Onboarding(unittest.TestCase):
    """! @brief 하드웨어와 SDK 키 없이 입력 형식과 검증 순서를 대조합니다."""

    def setUp(self):
        """! @brief 모의 검증자와 수동·QR 문자열을 준비합니다."""
        self.fields = dict(version=1, vendor_id=check.VID, product_id=check.PID, discriminator=1,
                           passcode=42, spake2_it=1000, spake2_salt=bytes(16), spake2_verifier=bytes(97))
        self.spake = Mock(INVALID_PASSCODES={1})
        self.spake.generate_verifier.return_value = bytes(97)
        self.payload = Mock()
        self.payload.return_value.generate_manualcode.return_value = "simulated"
        self.payload.return_value.generate_qrcode.return_value = "mock"
        self.lines = "Manualcode : simulated\nQRCode : mock\n"

    def test_ble_only(self):
        """! @brief 공개 VID/PID와 BLE 탐색만 허용합니다."""
        check.validate_codes(self.fields, self.lines, self.spake, self.payload)
        self.payload.assert_called_once_with(1, 42, rendezvous=2, vid=0xFFF1, pid=0x8000)

    def test_bounds_before_derivation(self):
        """! @brief 형식·반복수·길이와 금지된 입력은 유도 전에 거부합니다."""
        for key, values in {"version": [True, 0], "product_id": [1], "vendor_id": [0],
                            "discriminator": [-1, 4096], "passcode": [True, 1, 0, 100000000],
                            "spake2_it": [999, 100001, 1000.0], "spake2_salt": [bytes(15), bytes(33), "x"],
                            "spake2_verifier": [bytes(96), bytes(98)]}.items():
            for value in values:
                with self.subTest(key=key), self.assertRaises(check.Invalid):
                    check.validate_codes({**self.fields, key: value}, self.lines, self.spake, self.payload)
        self.spake.generate_verifier.assert_not_called()

    def test_mismatched_verifier(self):
        """! @brief 형식이 맞아도 계산된 검증자가 다르면 거부합니다."""
        self.spake.generate_verifier.return_value = b"x" * 97
        with self.assertRaises(check.Invalid):
            check.validate_codes(self.fields, self.lines, self.spake, self.payload)
        self.payload.assert_not_called()

    def test_wrong_or_extra_line(self):
        """! @brief 수동 입력·QR 값의 개별 오류와 추가 줄을 거부합니다."""
        for text in (self.lines.replace("mock", "other"), self.lines.replace("simulated", "other"),
                     self.lines + "unexpected", self.lines + "\n"):
            with self.assertRaises(check.Invalid):
                check.validate_codes(self.fields, text, self.spake, self.payload)

    def test_no_exception_contents(self):
        """! @brief 하위 도구의 출력과 예외 문구를 외부에 노출하지 않습니다."""
        def fail(*args):
            """! @brief 비공개 자료를 포함한 예외를 가정합니다."""
            print("mock-private")
            print("mock-private", file=sys.stderr)
            raise ValueError("mock-private")

        out = io.StringIO()
        argv = ["check", "--workspace", "w", "--build", "b", "--installed", "i", "--build-check", "c"]
        with patch.object(check, "inspect", fail), patch.object(sys, "argv", argv), \
                contextlib.redirect_stdout(out), contextlib.redirect_stderr(out), self.assertRaises(SystemExit):
            check.main()
        self.assertNotIn("mock-private", out.getvalue())


class ControllerInventory(unittest.TestCase):
    """! @brief 서비스 기동·주소 수집·포트 접근 없이 구성 확인만 허용합니다."""

    def test_same_powered_adapter(self):
        """! @brief 서로 다른 어댑터의 전원과 역할을 합산하지 않습니다."""
        answers = ['s ":1.2"', "b false", "b true", 'as 1 "peripheral"']
        with patch.object(ubuntu, "query", side_effect=answers) as query:
            self.assertEqual(ubuntu.adapter_state(["hci0", "hci1"]), "UNCONFIRMED")
            self.assertIn("GetNameOwner", query.call_args_list[0].args)
            for call in query.call_args_list[1:]:
                self.assertIn(":1.2", call.args)
                self.assertIn("--auto-start=no", call.args)
                self.assertIn("get-property", call.args)
                self.assertIn(call.args[-1], ("Powered", "Roles"))
        self.assertEqual(ubuntu.adapter_state(["not-an-adapter"]), "NO_ADAPTER")

    def test_inactive_bluez(self):
        """! @brief BlueZ가 실행 중이 아니면 속성을 요청하지 않습니다."""
        with patch.object(ubuntu, "query", return_value="") as query:
            self.assertEqual(ubuntu.adapter_state(["hci0"]), "UNCONFIRMED")
            query.assert_called_once()
            self.assertIn("GetNameOwner", query.call_args.args)

    def test_ble_roles(self):
        """! @brief 단독 및 동시 중앙 역할을 모두 허용합니다."""
        for role in ('as 1 "central"', 'as 1 "central-peripheral"', 'as 2 "peripheral" "central"'):
            with patch.object(ubuntu, "query", side_effect=['s ":1.2"', "b true", role]):
                self.assertEqual(ubuntu.adapter_state(["hci2"]), "POWERED_CENTRAL")

    def test_ipv6_link(self):
        """! @brief 검증 중이거나 중복된 주소와 멀티캐스트 비활성, 가상 인터페이스를 구별합니다."""
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            link = root / "sys/class/net/test0"
            (link / "device").mkdir(parents=True)
            (link / "operstate").write_text("up")
            (root / "proc/net").mkdir(parents=True)
            for flags, state, expected in (("0x1001", "80", True), ("0x1001", "40", False),
                                           ("0x1001", "08", False), ("0x1", "80", False)):
                (link / "flags").write_text(flags)
                (root / "proc/net/if_inet6").write_text("fe80" + "0" * 28 + " 01 40 20 " + state + " test0")
                self.assertEqual(ubuntu.multicast_link(root), expected)
            (link / "device").rmdir()
            (link / "flags").write_text("0x1001")
            self.assertFalse(ubuntu.multicast_link(root))

    def test_missing_commands(self):
        """! @brief 조회 실패를 설치 완료로 해석하지 않습니다."""
        with patch.object(subprocess, "run", side_effect=OSError):
            self.assertIsNone(ubuntu.missing_packages())
            self.assertEqual(ubuntu.adapter_state(["hci2"]), "UNCONFIRMED")
        with patch.object(ubuntu, "query", return_value="git installed\nbluez config-files"):
            missing = ubuntu.missing_packages()
            self.assertNotIn("git", missing)
            self.assertIn("bluez", missing)

    def test_inventory_only(self):
        """! @brief 로컬 경로·호스트명·기기 주소를 결과에 넣지 않습니다."""
        with tempfile.TemporaryDirectory() as temp, patch.object(ubuntu, "query", return_value=""), \
                patch.object(ubuntu.platform, "release", return_value="microsoft-mock-private"), \
                patch.object(ubuntu.platform, "machine", return_value="x86_64"):
            root = Path(temp)
            (root / "etc").mkdir()
            (root / "etc/os-release").write_text('ID=ubuntu\nVERSION_ID="24.04"\nNAME=mock-private')
            data = ubuntu.host(root)
            self.assertTrue(data["wsl"])
            self.assertEqual(data["ubuntu"], "24.04")
            self.assertEqual(data["result"], "INVENTORY_ONLY")
            self.assertEqual(data["dk_access"], "NOT_RUN")
            self.assertNotIn("mock-private", json.dumps(data))
            self.assertNotIn(temp, json.dumps(data))
