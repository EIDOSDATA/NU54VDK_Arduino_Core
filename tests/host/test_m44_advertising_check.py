"""! @brief 합성 ADV1 입력으로 SDK 전환과 마지막 상태의 대조 조건을 확인합니다."""
import contextlib
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools/ci"))
import m44_advertising_check as adv
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "hil/nu54dk/m44"))
from advertising_trace import capture

APP = "a" * 64


def sample():
    """! @brief 한 번의 중간 정지와 재광고가 있는 합성 회차입니다."""
    rows = [(1, "open", 2, "1111000", 0, 0),
            (2, "start", 0, "1111100", 0, 1),
            (3, "stop", 0, "1111000", 0, 2),
            (4, "state", 0, "1111000", 0, 2),
            (5, "start", 0, "1111000", 0, 3),
            (6, "stop", 0, "1111000", 0, 4),
            (7, "state", 0, "1100011", 1, 4),
            (8, "complete", 0, "1100011", 1, 4),
            (10, "refresh", 3, "1100011", 1, 4)]
    events = [{"at_ms": tick * 10,
               "line": f"ADV1 {i} {tick} {kind} {req} {flags} {count} {changes} 0 0 0"}
              for i, (tick, kind, req, flags, count, changes) in enumerate(rows, 4)]
    return {"trial": 1, "signed_hex_sha256": APP, "baseline": "ADV1 3 4294967295 refresh 1 1100000 0 0 0 0 0",
            "events": events, "secure_read_ms": 90, "refresh_sent_ms": 95}


def change(data, index, column, value):
    """! @brief 행 내부의 한 필드만 바꿉니다."""
    event = data["events"][index]
    fields = event["line"].split()
    fields[column] = str(value)
    event["line"] = " ".join(fields)


class AdvertisingTests(unittest.TestCase):
    """! @brief 자료가 불완전할 때 이전 정지 시각을 재사용하지 않습니다."""

    def reject(self, data):
        """! @brief 대조 실패를 확인합니다."""
        with self.assertRaises(adv.Invalid):
            adv.measure(data, APP)

    def test_last_stop_and_wrap(self):
        """! @brief 시계 순환과 첫 연결 후 광고 재개를 허용하고 마지막 정지만 계산합니다."""
        self.assertEqual(adv.measure(sample(), APP),
                         {"trial": 1, "first_start_received_ms": 20, "last_stop_received_ms": 60,
                          "restarts": 1, "last_refresh_received_ms": 100, "device_elapsed_ms": 11})

    def test_no_restart(self):
        """! @brief 중간 정지 없이 등록할 때 같은 밀리초의 이벤트를 허용합니다."""
        data = sample()
        del data["events"][2:5]
        for i, item in enumerate(data["events"][2:], 2):
            change(data, i, 1, i + 4)
            change(data, i, 7, 2)
        change(data, 2, 2, 2)
        data["events"][2]["at_ms"] = 20
        self.assertEqual(adv.measure(data, APP)["restarts"], 0)

    def test_initial_state(self):
        """! @brief 비어 있는 등록 창과 준비·증명·망 상태를 모두 요구합니다."""
        for value in ("0100000", "1000000", "1110000", "1101000", "1100100", "1100010", "1100011"):
            data = sample()
            data["baseline"] = data["baseline"].replace("1100000", value)
            self.reject(data)
        for value in ("ADV1 unavailable", "ADV1 rejected", "ADV1 3 0 refresh 1 1100000 0 2 0 0 0"):
            data = sample()
            data["baseline"] = value
            self.reject(data)

    def test_missing_any_line(self):
        """! @brief 수신 순번이 건너뛰거나 끝이 없으면 거부합니다."""
        for i in range(len(sample()["events"])):
            data = sample()
            del data["events"][i]
            self.reject(data)

    def test_transition_required(self):
        """! @brief 광고 비트나 연결 해제만 있고 마지막 정지 이벤트가 없으면 거부합니다."""
        data = sample()
        change(data, 5, 3, "state")
        for i in range(5, 9):
            change(data, i, 7, 3)
        self.reject(data)
        data = sample()
        change(data, 6, 3, "start")
        for i in range(6, 9):
            change(data, i, 7, 5)
        self.reject(data)

    def test_mismatch(self):
        """! @brief 명령 응답, 전환 누계, 유실, 지연, 실패 통지와 마지막 상태를 대조합니다."""
        for i, index, value in ((0, 3, "state"), (0, 4, 1), (0, 5, "1101000"), (1, 3, "stop"),
                                (1, 7, 0), (2, 3, "start"), (3, 3, "failed"), (3, 3, "error"),
                                (3, 3, "open"), (3, 8, 1), (4, 9, 1), (4, 10, 1), (4, 4, 4),
                                (5, 1, 8), (5, 7, 3), (5, 5, "1111100"), (6, 5, "1100111"),
                                (7, 3, "state"), (7, 6, 0), (7, 5, "1100010"),
                                (8, 4, 2), (8, 5, "1110011"), (8, 5, "1101011"),
                                (8, 5, "1100111"), (8, 5, "1100010"), (8, 6, 2)):
            with self.subTest(row=i, column=index, value=value):
                data = sample()
                change(data, i, index, value)
                self.reject(data)

    def test_no_trailing_data(self):
        """! @brief 마지막 조회 뒤의 행이나 재시작을 자르지 않습니다."""
        data = sample()
        data["events"].append({"at_ms": 101, "line": "ADV1 13 11 state 0 1100011 1 4 0 0 0"})
        self.reject(data)

    def test_fields(self):
        """! @brief 형식·범위·시각 역전과 기기 재시작을 검사합니다."""
        for index, value in ((0, "debug"), (1, "07"), (1, "-12"), (2, 0), (2, 4294967296),
                             (3, "ignored"), (5, "110000"), (5, "1120000"), (6, "٠"), (10, "0 ")):
            data = sample()
            change(data, 4, index, value)
            self.reject(data)
        for value in (False, -1, 1, 200000, "50"):
            data = sample()
            data["events"][4]["at_ms"] = value
            self.reject(data)

    def test_time_and_identity(self):
        """! @brief 마지막 정지, 보안 읽기와 그 다음 상태 확인 순서를 검사합니다."""
        for field, value in (("trial", True), ("trial", 4), ("signed_hex_sha256", "b" * 64),
                             ("secure_read_ms", 59), ("secure_read_ms", 180001), ("secure_read_ms", True),
                             ("refresh_sent_ms", 89), ("refresh_sent_ms", 101), ("raw", "extra")):
            data = sample()
            data[field] = value
            self.reject(data)
        data = sample()
        data["secure_read_ms"] = data["refresh_sent_ms"] = 180000
        data["events"][-1]["at_ms"] = 185000
        self.assertEqual(adv.measure(data, APP)["last_refresh_received_ms"], 185000)
        data["events"][-1]["at_ms"] += 1
        self.reject(data)

    def test_single_clock(self):
        """! @brief 표지와 원문이 같은 입력 경로에서 관측된 시각을 비교합니다."""
        expected = sample()
        events = expected["events"]
        lines = ["r", expected["baseline"], "c", *[e["line"] for e in events[:-1]],
                 "read-ok", "r", events[-1]["line"]]
        times = [-20, -10, 0, *[e["at_ms"] for e in events[:-1]], 90, 95, 100]

        def run(rows, stamps):
            """! @brief 기준점이 다른 합성 호스트 나노초 시계를 사용합니다."""
            clock = iter((n + 80000) * 1000000 for n in stamps)
            return capture((line + "\r\n" for line in rows), 1, APP, clock.__next__)

        self.assertEqual(run(lines, times), expected)
        for i in (0, 1, 2, -3, -2, -1):
            temporary = lines.copy()
            del temporary[i]
            with self.subTest(i=i), self.assertRaises(adv.Invalid):
                run(temporary, times)
        for i, value in ((-1, "read-ok"), (-1, "ADV1 rejected"), (-1, "r"), (0, "c")):
            temporary = lines.copy()
            temporary[i] = value
            with self.subTest(value=value), self.assertRaises(adv.Invalid):
                run(temporary, times)
        with self.assertRaises(adv.Invalid):
            run([*lines, "ADV1 unavailable"], [*times, 110])
        for i in (0, 1):
            stamps = times.copy()
            stamps[i] -= 5000
            with self.assertRaises(adv.Invalid):
                run(lines, stamps)

    def test_build_binding(self):
        """! @brief 서명된 전용 앱과 다른 빌드·설치본·쓰기 허용 설정을 배제합니다."""
        artifacts = {"hex": APP, "bin": "b" * 64, "map": "c" * 64, "elf": "d" * 64}
        row = {"sketch": "MatterAdvertising.ino", "result": "PASS_BUILD_ONLY", "cache_key": "cache",
               "artifact_sha256": artifacts, "mcuboot_hex_sha256": "boot", "factory_hex_sha256": "factory",
               "memory_bytes": {"signed_bytes": 123}}
        row["config_sha256"] = {"app": "app-config", "mcuboot": "boot-config"}
        ledger = {"diagnostic_build": row}
        app = {"source": "zephyr.signed.hex", "domain": "app", "sha256": APP, "upload_enabled": False,
               "ota_enabled": False, "first": 53248, "end_exclusive": 53371, "bytes": 123}
        files = {"app/zephyr/.config": {"sha256": "app-config"},
                 "mcuboot/zephyr/.config": {"sha256": "boot-config"},
                 "mcuboot/zephyr/zephyr.hex": {"sha256": "boot"},
                 "matter_factory_data/zephyr/factory_data.hex": {"sha256": "factory"}}
        matter = {"model": "light_bulb", "credentials": "sdk-development-only", "target_layout": "unknown",
                  "pending_update": "unknown", "confirmation": "blocked", "app_only": app, "local_files": files}
        report = {"result": "PASS_BUILD_ONLY", "hardware": "NOT_RUN", "cache_key": "cache", "matter": matter,
                  "sdk_inputs": {"selected_model": "light_bulb"}, "signature_verification": ["hex", "bin"],
                  "development_dac_challenge": True,
                  "artifacts": {k: {"sha256": v, "bytes": 123} for k, v in artifacts.items()}}
        self.assertEqual(adv.verify_build(ledger, report), APP)
        for obj, key, value in ((report, "installation", {}), (row, "sketch", "MatterLightBulb.ino"),
                                (report, "cache_key", "other"), (report, "development_dac_challenge", 1),
                                (row, "mcuboot_hex_sha256", "other"), (row, "factory_hex_sha256", "other"),
                                (files["mcuboot/zephyr/.config"], "sha256", "unsafe"), (app, "first", 0),
                                (report["artifacts"]["bin"], "sha256", APP), (app, "sha256", "other"),
                                (app, "upload_enabled", True), (app, "ota_enabled", 0),
                                (matter, "confirmation", "confirmed"), (app, "bytes", 124)):
            with self.subTest(key=key), mock.patch.dict(obj, {key: value}), self.assertRaises(adv.Invalid):
                adv.verify_build(ledger, report)

    def test_private_input(self):
        """! @brief 기본 형식 오류와 원문에 포함된 비공개 값을 구분합니다."""
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "trace.json"
            for value in ('{"x":1,"x":2}', '{"x":1.0}', "private-text", '{"private-text":0}'):
                path.write_text(value, encoding="utf-8")
                error = io.StringIO()
                with mock.patch.object(sys, "argv", ["check", "--trace", str(path), "--build-check", str(path)]), \
                        mock.patch.object(adv, "LEDGER_PATH", path), contextlib.redirect_stderr(error):
                    self.assertEqual(adv.main(), 1)
                    self.assertNotIn("private-text", error.getvalue())


if __name__ == "__main__":
    unittest.main()
