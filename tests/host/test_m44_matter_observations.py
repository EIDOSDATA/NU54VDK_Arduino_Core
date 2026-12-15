"""! @brief M44의 모의 입력만 다루고 장비·키·컨트롤러에 접근하지 않습니다."""
import contextlib
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest import mock

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools/ci"))
import m44_matter_observations as m44


def simulated(identity):
    """! @brief 시간 상한과 논리값 경계를 검사하기 위한 합성 관측 자료입니다."""
    registration = {
        "trials": [{"n": i, "ble_closed_ms": 8000, "attached_ms": 10000, "discovered_ms": 13000,
                    "secure_read_ms": 180000, "attested": True, "new_fabric": True, "commissioned_ms": 14000} for i in range(1, 4)],
        "bad_code_denied": True, "bad_code_control_denied": True,
    }
    control = {
        "endpoint": 1, "max_interval_ms": 500, "initial_notice_ms": 999, "initial_on": False,
        "toggles": [{"n": i, "accepted": True, "read_on": bool(i % 2), "led_on": bool(i % 2)} for i in range(1, 21)],
        "levels": [{"n": i, "accepted": True, "read_on": level is not None, "read_level": level, "observed": observed}
                   for i, (level, observed) in enumerate(((1, "min"), (127, "mid"), (254, "max"), (None, "off")), 1)],
        "buttons": [{"n": i, "press_ms": i * 1000, "notice_ms": i * 1000 + 500,
                     "led_on": bool(i % 2), "notified_on": bool(i % 2)} for i in range(1, 11)],
    }
    return {"images": identity, "registration": registration, "control": control}


def detailed(identity):
    """! @brief 실물 시험과 무관한 W01 경계값 시험 자료입니다."""
    data = simulated(identity)
    data["registration"]["evidence"] = {
        "trials": [{"n": n, "initially_uncommissioned": True, "ble_started_ms": 10, "operational_dns_sd": True,
                    "thread_route_matched": True, "case_ms": 14000, "endpoint": 1, "read_on": False,
                    "events_complete": True} for n in range(1, 4)],
        "bad_code": {"same_target": True, "valid_format": True, "pase_key_mismatch": True, "no_new_fabric": True,
                     "thread_not_joined": True, "control_result": "NO_AUTHENTICATED_SESSION", "output_unchanged": True}}
    return data


class MatterObservationsTests(unittest.TestCase):
    """! @brief 빌드 지문과 관측 항목의 불일치를 개별적으로 주입합니다."""

    def setUp(self):
        """! @brief 실제 원장의 조명 한 행에서 모의 빌드 검사 결과를 구성합니다."""
        self.ledger = m44.load(m44.LEDGER)
        candidate = self.ledger["rc3"]
        row = next(r for r in candidate["successful_builds"] if r["model"] == "light_bulb")
        first, end = row["written_range_if_eligible"]
        self.check = {
            "result": "PASS_BUILD_ONLY", "hardware": "NOT_RUN",
            "installation": {"version": candidate["version"], "archive_sha256": candidate["sha256"][candidate["archive"]],
                             "git_checkout_used_as_installation": False, "source_revision": candidate["commit"],
                             "model": row["model"], "sketch": row["sketch"], "sketch_sha256": row["sketch_sha256"]},
            "cache_key": row["cache_key"], "development_dac_challenge": True,
            "sdk_inputs": {"model": row["model_sha256"], "selected_model": row["model"]},
            "signature_verification": ["hex", "bin"],
            "artifacts": {k: {"sha256": v} for k, v in row["artifact_sha256"].items()},
            "led1": {"pwm": "PWM20.0", "gpio": "P1.10", "pwm_driver": True},
            "matter": {
                "credentials": "sdk-development-only",
                "model": row["model"], "target_layout": "unknown", "pending_update": "unknown", "confirmation": "blocked",
                "app_only": {"first": first, "end_exclusive": end, "bytes": end - first, "source": "zephyr.signed.hex",
                             "sha256": row["signed_app_sha256"], "domain": "app", "upload_enabled": False, "ota_enabled": False},
                "local_files": {"mcuboot/zephyr/zephyr.hex": {"sha256": row["mcuboot_hex_sha256"]},
                                "matter_factory_data/zephyr/factory_data.hex": {"sha256": row["factory_hex_sha256"]}},
            },
        }
        self.check["artifacts"]["bin"]["bytes"] = end - first
        self.identity = m44.light_identity(self.ledger, self.check)

    def test_detailed_compatibility(self):
        """! @brief 이전 자료는 유지하고 추가 근거 요청 시에만 누락을 거부합니다."""
        data = simulated(self.identity)
        m44.validate(data, self.identity)
        with self.assertRaises(m44.Invalid):
            m44.validate(data, self.identity, require_evidence=True)
        data = detailed(self.identity)
        m44.validate(data, self.identity, require_evidence=True)
        data["registration"]["evidence"]["bad_code"]["control_result"] = "ACCESS_DENIED"
        m44.validate(data, self.identity)
        data["registration"]["evidence"]["extra"] = "ignored"
        with self.assertRaises(m44.Invalid):
            m44.validate(data, self.identity)

    def test_detailed_route(self):
        """! @brief 미등록 상태·광고 구간·운영 주소와 CASE 및 읽기 형식을 확인합니다."""
        for key, value in (("n", 1), ("initially_uncommissioned", False), ("ble_started_ms", 0),
                           ("ble_started_ms", 8001), ("ble_started_ms", True), ("operational_dns_sd", 1),
                           ("thread_route_matched", False), ("case_ms", 12999), ("case_ms", 14001),
                           ("case_ms", 180001),
                           ("endpoint", True), ("endpoint", 2), ("read_on", 0), ("events_complete", False)):
            data = detailed(self.identity)
            data["registration"]["evidence"]["trials"][1][key] = value
            with self.subTest(key=key, value=value), self.assertRaises(m44.Invalid):
                m44.validate(data, self.identity)

    def test_bad_code_evidence(self):
        """! @brief 미발견·시간 초과와 실제 PASE 거부·접근 거부를 구별합니다."""
        data = detailed(self.identity)
        bad = data["registration"]["evidence"]["bad_code"]
        for key in bad:
            with self.subTest(key=key), mock.patch.dict(bad, {key: False}), self.assertRaises(m44.Invalid):
                m44.validate(data, self.identity)
        for result in ("TIMEOUT", "NOT_FOUND", "UNKNOWN", "SUCCESS"):
            with mock.patch.dict(bad, control_result=result), self.assertRaises(m44.Invalid):
                m44.validate(data, self.identity)
        bad["pin"] = "unaccepted"
        with self.assertRaises(m44.Invalid):
            m44.validate(data, self.identity)

    def test_mixed_builds(self):
        """! @brief 이전 후보·다른 모델·다른 서명 형식과 허용 플래그 조작을 거부합니다."""
        for target, field, value in (
            (self.check["installation"], "version", "0.10.0-rc.2"),
            (self.check["installation"], "model", "template"),
            (self.check["artifacts"]["bin"], "sha256", self.identity["signed_hex_sha256"]),
            (self.check["matter"]["app_only"], "upload_enabled", True),
            (self.check["matter"]["app_only"], "ota_enabled", True),
            (self.check["matter"]["app_only"], "first", 0),
            (self.check["matter"], "confirmation", "enabled"),
            (self.check, "development_dac_challenge", 1),
            (self.check["led1"], "pwm_driver", False),
            (self.check["led1"], "gpio", "P2.09"),
            (self.check["matter"], "credentials", "unknown"),
        ):
            with self.subTest(field=field), mock.patch.dict(target, {field: value}), self.assertRaises(m44.Invalid):
                m44.light_identity(self.ledger, self.check)

    def test_candidate_isolation(self):
        """! @brief 앱이 같아도 서로 다른 설치 후보의 ZIP과 캐시를 섞어 쓰지 않습니다."""
        ledger = m44.load(m44.LEDGERS["rc4"])
        candidate = ledger["rc4"]
        row = next(r for r in candidate["successful_builds"] if r["model"] == "light_bulb")
        with self.assertRaises(m44.Invalid):
            m44.light_identity(ledger, self.check, "rc4")
        self.check["installation"].update(version=candidate["version"], source_revision=candidate["commit"],
                                          archive_sha256=candidate["sha256"][candidate["archive"]])
        self.check["artifacts"] = {k: {"sha256": v} for k, v in row["artifact_sha256"].items()}
        self.check["artifacts"]["bin"]["bytes"] = row["memory_bytes"]["signed_bytes"]
        with self.assertRaises(m44.Invalid):
            m44.light_identity(ledger, self.check, "rc4")
        self.check["cache_key"] = row["cache_key"]
        identity = m44.light_identity(ledger, self.check, "rc4")
        self.assertNotEqual(identity["archive_sha256"], self.identity["archive_sha256"])
        with self.assertRaises(m44.Invalid):
            m44.validate(simulated(self.identity), identity)

    def test_unique_model(self):
        """! @brief 조명 후보가 둘이면 임의로 하나를 선택하지 않습니다."""
        rows = self.ledger["rc3"]["successful_builds"]
        rows.append(next(r for r in rows if r["model"] == "light_bulb"))
        with self.assertRaises(m44.Invalid):
            m44.light_identity(self.ledger, self.check)

    def test_boundary(self):
        """! @brief 180초와 협상된 구독 상한은 포함합니다."""
        data = simulated(self.identity)
        m44.validate(data, self.identity)
        del data["control"]
        m44.validate(data, self.identity)

    def test_registration(self):
        """! @brief 보안 읽기 누락, 증명 실패, 시간 순서 역전 및 잘못된 코드 사용을 확인합니다."""
        for field, value in (("secure_read_ms", 180001), ("attached_ms", 15000), ("attached_ms", 0),
                             ("ble_closed_ms", False), ("discovered_ms", -1), ("attested", False), ("n", 2),
                             ("new_fabric", False), ("commissioned_ms", 0), ("commissioned_ms", 180001)):
            data = simulated(self.identity)
            data["registration"]["trials"][0][field] = value
            with self.subTest(field=field), self.assertRaises(m44.Invalid):
                m44.validate(data, self.identity)
        data = simulated(self.identity)
        data["registration"]["bad_code_control_denied"] = False
        with self.assertRaises(m44.Invalid):
            m44.validate(data, self.identity)

    def test_initial_subscription(self):
        """! @brief 첫 누름 전 꺼진 상태의 초기 보고와 이후 통지를 구분합니다."""
        data = simulated(self.identity)
        del data["control"]["initial_notice_ms"]
        with self.assertRaises(m44.Invalid):
            m44.validate(data, self.identity)
        for when, on in ((False, False), (999, True), (999, 0), (1000, False), (1001, False)):
            data["control"].update(initial_notice_ms=when, initial_on=on)
            with self.subTest(when=when, on=on), self.assertRaises(m44.Invalid):
                m44.validate(data, self.identity)
        data["control"].update(initial_notice_ms=999, initial_on=False)
        m44.validate(data, self.identity)

    def test_control(self):
        """! @brief 출력·통지 누락, 누름 경합, 제한시간 초과와 bool·정수 혼동을 거부합니다."""
        for group, field, value in (
            ("toggles", "led_on", False), ("toggles", "read_on", 1), ("levels", "read_level", True),
            ("levels", "observed", "mid"), ("buttons", "notified_on", False), ("buttons", "notice_ms", 1501),
            ("buttons", "notice_ms", 999), ("buttons", "n", 2), ("levels", "accepted", False),
        ):
            data = simulated(self.identity)
            data["control"][group][0][field] = value
            with self.subTest(field=field), self.assertRaises(m44.Invalid):
                m44.validate(data, self.identity)
        data = simulated(self.identity)
        data["control"]["buttons"][1].update(press_ms=1500, notice_ms=1800)
        with self.assertRaises(m44.Invalid):
            m44.validate(data, self.identity)

    def test_missing_rows_and_injected_results(self):
        """! @brief 일부 표본과 수동 합격 표시를 완전한 자료로 받지 않습니다."""
        for group in ("toggles", "levels", "buttons"):
            data = simulated(self.identity)
            data["control"][group].pop()
            with self.subTest(group=group), self.assertRaises(m44.Invalid):
                m44.validate(data, self.identity)
        data = simulated(self.identity)
        data["result"] = "PASS"
        with self.assertRaises(m44.Invalid):
            m44.validate(data, self.identity)

    def test_measurement_numbers(self):
        """! @brief 최상위 자료 형식 검사보다 먼저 파서 자체의 동작을 확인합니다."""
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "numbers.json"
            for text in ('{"n":1,"n":2}', '{"n":NaN}', '{"n":1e400}', '{"n":0.5}'):
                path.write_text(text, encoding="utf-8")
                with self.assertRaises(m44.Invalid):
                    m44.load(path, measurements=True)
            self.assertEqual(m44.load(path), {"n": 0.5})

    def test_no_echo(self):
        """! @brief 중복 키, 임의 메모, 소수·NaN과 오류 원문 노출을 차단합니다."""
        with tempfile.TemporaryDirectory() as temp:
            build = Path(temp) / "check.json"
            build.write_text(json.dumps(self.check), encoding="utf-8")
            file = Path(temp) / "observations.json"
            for text in ('{"test":0,"test":1}', '{"comment":"EXAMPLE_SECRET"}', '{"n":NaN}', '{"n":0.1}'):
                file.write_text(text, encoding="utf-8")
                error = io.StringIO()
                with mock.patch.object(sys, "argv", ["check", "--build-check", str(build), "--observations", str(file)]), \
                        contextlib.redirect_stderr(error):
                    self.assertEqual(m44.main(), 1)
                self.assertNotIn("EXAMPLE_SECRET", error.getvalue())
                self.assertNotIn(str(file), error.getvalue())
