"""! @brief 실제 프로브 없이 M44 코드 판독기의 주소 제한과 실패 시 처리를 확인합니다."""
from pathlib import Path
import hashlib
import io
import json
import tempfile
import sys
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "hil/nu54dk/m44"))
import boot_check as boot
from m44_matter_observations import Invalid


AP = SimpleNamespace(AP_IDR=0xFC, AP_IDR_CLASS_MASK=0x1E000, AP_IDR_CLASS_SHIFT=13, AP_CLASS_MEM_AP=8,
                     AP_TYPE_AHB=1, AP_TYPE_AHB5=5, AP_TYPE_AHB5_HPROT=8, MEM_AP_CSW=0,
                     MEM_AP_TAR=4, MEM_AP_DRW=12, CSW_DEVICEEN=64, CSW_TINPROG=128,
                     CSW_SIZE=7, CSW_ADDRINC=48, CSW_SIZE32=2, CSW_SADDRINC=16)


class FakePort:
    """! @brief 전송 설정 외에는 쓰기를 허용하지 않는 모의 AP입니다."""

    def __init__(self):
        """! @brief 접근 가능한 모의 장치의 초기값입니다."""
        self.reg = {0: 64, 4: 0, 0xFC: 0x10005}
        self.target_id = 0xC0289
        self.count = 0
        self.short = False
        self.writes = []

    def read_dp(self, address):
        """! @brief 식별값만 반환합니다."""
        return {0x24: self.target_id}[address]

    def read_ap(self, address):
        """! @brief 접근 포트의 상태만 읽습니다."""
        return self.reg[address]

    def write_ap(self, address, value):
        """! @brief 데이터 레지스터, 다른 포트 및 범위 밖의 주소를 차단합니다."""
        if address not in (0, 4) or (address == 4 and not 0 <= value < 53248):
            raise AssertionError("AP 범위")
        self.writes.append(address)
        self.reg[address] = value

    def read_memory_block32(self, start, words):
        """! @brief 1 KiB 경계와 연속성을 확인합니다."""
        if words != 256 or start != self.count or self.count + words * 4 > 53248:
            raise AssertionError("읽기 범위")
        self.count += words * 4
        return [0x11223344] * (words - int(self.short))

    def flush(self):
        """! @brief 판독 후 전송 설정 복귀를 확인합니다."""
        if self.reg[0] != 64 or self.reg[4] != 0:
            raise AssertionError("설정 복귀")


def create_port(dp, index):
    """! @brief 대상 포트가 AP0인지 확인하고 전송 전의 설정을 기억합니다."""
    if index != 0:
        raise AssertionError("AP 번호")
    dp.original_csw = dp.reg[0]
    return dp


AP.AccessPort = SimpleNamespace(create=create_port)
AP.APv1Address = int
AP.AHB_AP = FakePort


class BootCheckTest(unittest.TestCase):
    """! @brief 판독 범위와 지문 판정을 정상·오류 입력으로 대조합니다."""

    def test_default_offline(self):
        """! @brief 기본 실행은 파일을 대조하고 프로브 열거 전에 끝납니다."""
        args = ["boot_check", "--blink", "b", "--boot", "m", "--radio", "r"]
        with patch.object(sys, "argv", args), patch.object(boot, "references", return_value={}), \
                patch.object(boot, "sample") as sample, patch.object(boot.logging, "disable"), \
                patch.object(sys, "stdout", new_callable=io.StringIO) as report:
            boot.main()
            self.assertEqual(json.loads(report.getvalue()), {"result": "FILES_ONLY"})
            sample.assert_not_called()

    def test_local_reference(self):
        """! @brief 업로드 기록과 소스 버전, 지문이 모두 일치해야 합니다."""
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "Blink.ino.hex"
            files = {}
            for ext in ("hex", "elf", "map", "bin"):
                item = path.with_suffix("." + ext)
                item.write_bytes(ext.encode("ascii"))
                files[ext] = {"sha256": boot.digest(item)}
            manifest = {"product_identity": {"source_version": "0.9.0", "package_version": "0.9.0"},
                        "context": {"ncs_version": "v3.4.2", "toolchain_bundle_id": "5f5ef0cea0"},
                        "fqbn": "nucode:zephyr:nu54dk:feature_set=standard", "artifacts": files}
            path.with_suffix(".nu54-build.json").write_text(json.dumps(manifest), encoding="utf-8")
            receipt = path.parent / "upload.json"
            receipt.write_text(json.dumps({"hex_sha256": files["hex"]["sha256"],
                                           "elf_sha256": files["elf"]["sha256"]}), encoding="utf-8")
            with patch("nu54_builder_impl.upload_receipt.uploaded_elf", return_value=path.with_suffix(".elf")):
                with self.assertRaises(Invalid):
                    boot.retained_blink(None, path)
                with patch.object(boot, "LOCAL_BLINK", files["hex"]["sha256"]):
                    boot.retained_blink(None, path)
                    receipt.write_text(json.dumps({"hex_sha256": "other"}), encoding="utf-8")
                    with self.assertRaises(Invalid):
                        boot.retained_blink(None, path)
                    path.write_bytes(b"changed")
                    with self.assertRaises(Invalid):
                        boot.retained_blink(None, path)

    def test_power_request(self):
        """! @brief 다른 세션의 요청은 유지하고 이번 요청이 실패해도 정리를 시도합니다."""
        dap = SimpleNamespace(CSYSPWRUPREQ=1, CDBGPWRUPREQ=2, DP_CTRL_STAT=4)
        for state, powered in ((1, True), (2, True), (0, False), (0, True)):
            dp = Mock()
            seq = dp.create_connect_sequence.return_value
            seq.invoke.side_effect = lambda: seq.replace_task.call_args.args[1]()
            dp.dpidr.version = 2
            dp.read_reg.return_value = state
            dp.power_up_debug.return_value = powered
            dp.power_down_debug.return_value = True
            with patch.object(boot, "read_prefix", side_effect=Invalid("모의 판독 오류")) as read:
                with self.assertRaises(Invalid):
                    boot.compare_on_port(dp, dap, AP, {})
                self.assertEqual(read.call_count, int(state == 0 and powered))
                self.assertEqual(dp.power_up_debug.call_count, int(state == 0))
                self.assertEqual(dp.power_down_debug.call_count, int(state == 0))
                dp.probe.unlock.assert_called_once_with()

    def test_restore_failure(self):
        """! @brief 주소 복원에 실패해도 제어 설정 복원과 전송 마감을 시도합니다."""
        port = FakePort()
        port.write_ap = Mock(side_effect=[OSError(), None])
        port.flush = Mock()
        with self.assertRaises(OSError):
            boot.read_prefix(port, AP, {})
        self.assertEqual(port.write_ap.call_count, 2)
        port.write_ap.assert_called_with(AP.MEM_AP_CSW, 64)
        port.flush.assert_called_once_with()

    def test_identity(self):
        """! @brief 요청과 실제 연결 응답이 다르거나 다른 역할이면 거부합니다."""
        def digest(value):
            """! @brief 모의 프로브 지문입니다."""
            return hashlib.sha256(value.encode("ascii")).hexdigest()

        link = SimpleNamespace(serial_number=123)
        boot.check_selected(link, "123", digest, digest("123"))
        for selected, expected in (("456", "123"), ("123", "456"), ("456", "456")):
            with self.assertRaises(Invalid):
                boot.check_selected(link, selected, digest, digest(expected))

    def test_bound(self):
        """! @brief 마지막 허용 바이트까지 포함하고 비교 결과만 반환합니다."""
        port = FakePort()
        refs = {"expected": [(53244, 53248, hashlib.sha256(bytes.fromhex("44332211")).digest())],
                "wrong": [(0, 4, bytes(32))]}
        self.assertEqual(boot.read_prefix(port, AP, refs),
                         {"expected": {"compared_bytes": 4, "matched": True},
                          "wrong": {"compared_bytes": 4, "matched": False}})
        self.assertEqual(port.count, 53248)

    def test_bad_port(self):
        """! @brief 다른 칩·포트·잠금·진행 중 상태에서 접근 설정도 바꾸지 않습니다."""
        for key, value in ((None, 0), (0xFC, 0), (0xFC, 0x10002), (0, 0), (0, 192)):
            port = FakePort()
            if key is None:
                port.target_id = value
            else:
                port.reg[key] = value
            with self.assertRaises(Invalid):
                boot.read_prefix(port, AP, {})
            self.assertEqual((port.count, port.writes), (0, []))

    def test_short(self):
        """! @brief 불완전한 블록을 받으면 첫 블록에서 종료합니다."""
        port = FakePort()
        port.short = True
        with self.assertRaises(Invalid):
            boot.read_prefix(port, AP, {})
        self.assertEqual(port.count, 1024)
        port.flush()

    def test_compare_bounds(self):
        """! @brief 잘못된 길이와 음수 또는 끝을 넘는 참조를 차단합니다."""
        for size, start, end in ((53247, 0, 4), (53249, 0, 4), (53248, -1, 2), (53248, 4, 53249)):
            with self.assertRaises(Invalid):
                boot.compare(bytes(size), {"bad": [(start, end, bytes(32))]})


if __name__ == "__main__":
    unittest.main()
