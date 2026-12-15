#!/usr/bin/env python3
"""! @brief M44의 등록·조명 관측값과 설치본 빌드 지문을 오프라인에서 대조합니다.
@details 장치 접근, 등록, 쓰기, 이미지 확정과 실기 합격 판정은 수행하지 않습니다.
"""
from __future__ import annotations

import argparse
import json
import math
from pathlib import Path
import sys

LEDGER = Path(__file__).resolve().parents[2] / "00_Docs/04_검증 기록/evidence/m43-matter-examples-windows11.json"
LEDGERS = {"rc3": LEDGER, "rc4": LEDGER.with_name("m45-matter-regression-windows11.json")}


class Invalid(ValueError):
    """! @brief 원문 대신 점검할 단계와 순서만 알립니다."""


class Parser(argparse.ArgumentParser):
    """! @brief 인수 오류에 원문을 다시 출력하지 않습니다."""

    def error(self, message: str):
        """! @brief 자세한 사용법은 도움말로만 제공합니다."""
        self.exit(2, "인수를 확인하세요. --help로 사용법을 볼 수 있습니다.\n")


def require(condition: bool, label: str) -> None:
    """! @brief 비밀 입력과 원시 관측값을 오류에 포함하지 않습니다."""
    if not condition:
        raise Invalid(label)


def load(path: Path, *, measurements: bool = False) -> dict:
    """! @brief 중복 필드와 유한하지 않은 숫자를 거부합니다."""
    def unique(pairs):
        """! @brief 객체마다 각 필드를 한 번만 받습니다."""
        require(len(dict(pairs)) == len(pairs), "중복 필드")
        return dict(pairs)

    def invalid_number(_):
        """! @brief 관측 자료에는 정수만 사용합니다."""
        raise Invalid("숫자 형식")

    def decimal(text):
        """! @brief 기존 빌드 원장의 소수점 시간과 메모리 비율을 허용합니다."""
        value = float(text)
        require(not measurements and math.isfinite(value), "숫자 형식")
        return value

    with path.open("rb") as stream:
        data = stream.read(1024 * 1024 + 1)
    require(len(data) <= 1024 * 1024, "입력 크기")
    result = json.loads(data, object_pairs_hook=unique, parse_constant=invalid_number, parse_float=decimal)
    require(type(result) is dict, "최상위 형식")
    return result


def light_identity(ledger: dict, check: dict, candidate_name: str = "rc3") -> dict:
    """! @brief 같은 설치 후보의 한 행에서 서명 HEX와 BIN, 부트로더, 공장 데이터 지문을 검증합니다."""
    require(candidate_name in LEDGERS, "지원 대상 후보")
    candidate = ledger[candidate_name]
    rows = [item for item in candidate["successful_builds"]
            if item["model"] == "light_bulb" or item["sketch"] == "MatterLightBulb.ino"]
    require(len(rows) == 1 and rows[0]["model"] == "light_bulb" and rows[0]["sketch"] == "MatterLightBulb.ino",
            "원장 조명 모델")
    row = rows[0]
    archive = candidate["sha256"][candidate["archive"]]
    install = check["installation"]
    matter = check["matter"]
    app = matter["app_only"]
    files = matter["local_files"]
    require(check["result"] == row["result"] == "PASS_BUILD_ONLY" and check["hardware"] == "NOT_RUN"
            and install["git_checkout_used_as_installation"] is False
            and install["version"] == candidate["version"] and install["archive_sha256"] == archive
            and install["source_revision"] == candidate["commit"], "설치 후보")
    require(install["model"] == matter["model"] == check["sdk_inputs"]["selected_model"] == row["model"]
            and install["sketch"] == row["sketch"] and install["sketch_sha256"] == row["sketch_sha256"]
            and check["sdk_inputs"]["model"] == row["model_sha256"] and check["cache_key"] == row["cache_key"],
            "모델·스케치·캐시")
    require(matter["credentials"] == "sdk-development-only" and check["led1"]["pwm"] == "PWM20.0"
            and check["led1"]["gpio"] == "P1.10" and check["led1"]["pwm_driver"] is True, "개발용 증명과 조명 출력")
    require(check["signature_verification"] == ["hex", "bin"] and check["development_dac_challenge"] is True
            and {k: v["sha256"] for k, v in check["artifacts"].items()} == row["artifact_sha256"]
            and files["mcuboot/zephyr/zephyr.hex"]["sha256"] == row["mcuboot_hex_sha256"]
            and files["matter_factory_data/zephyr/factory_data.hex"]["sha256"] == row["factory_hex_sha256"],
            "서명과 이미지 조합")
    require(app["source"] == "zephyr.signed.hex" and app["domain"] == "app"
            and app["sha256"] == row["signed_app_sha256"] == row["artifact_sha256"]["hex"]
            and [app["first"], app["end_exclusive"]] == row["written_range_if_eligible"]
            and app["end_exclusive"] - app["first"] == app["bytes"] == row["memory_bytes"]["signed_bytes"]
            and app["bytes"] == check["artifacts"]["bin"]["bytes"], "앱 영역")
    require(app["upload_enabled"] is False and app["ota_enabled"] is False and matter["confirmation"] == "blocked"
            and matter["target_layout"] == matter["pending_update"] == "unknown", "보호 조건")
    return {"archive_sha256": archive, "signed_hex_sha256": app["sha256"],
            "signed_bin_sha256": row["artifact_sha256"]["bin"], "factory_hex_sha256": row["factory_hex_sha256"],
            "mcuboot_hex_sha256": row["mcuboot_hex_sha256"]}


def samples(data: dict, field: str, count: int):
    """! @brief 누락과 중복, 건너뛴 순번을 구분합니다."""
    rows = data[field]
    require(type(rows) is list and len(rows) == count, field)
    for i, row in enumerate(rows, 1):
        label = f"{field} #{i}"
        require(type(row) is dict and type(row.get("n")) is int and row["n"] == i, label)
        yield label, row


def milliseconds(value) -> bool:
    """! @brief 참·거짓을 시각이나 소요 시간으로 처리하지 않습니다."""
    return type(value) is int and value >= 0


def registration_evidence(data: dict) -> None:
    """! @brief 가입 전 상태와 BLE 광고·운영 주소·CASE 읽기 및 오코드 거부 근거를 대조합니다."""
    evidence = data["evidence"]
    require(type(evidence) is dict and evidence.keys() == {"trials", "bad_code"}, "W01 추가 근거")
    denied = evidence["bad_code"]
    require(type(denied) is dict and denied.keys() == {
                "same_target", "valid_format", "pase_key_mismatch", "no_new_fabric",
                "thread_not_joined", "control_result", "output_unchanged"}
            and all(denied[key] is True for key in denied if key != "control_result")
            and denied["control_result"] in ("NO_AUTHENTICATED_SESSION", "ACCESS_DENIED"),
            "W01 오코드 근거")
    for label, proof in samples(evidence, "trials", 3):
        row = data["trials"][proof["n"] - 1]
        require(proof.keys() == {"n", "initially_uncommissioned", "ble_started_ms", "operational_dns_sd",
                                 "thread_route_matched", "case_ms", "endpoint", "read_on", "events_complete"}
                and proof["initially_uncommissioned"] is True and proof["events_complete"] is True
                and proof["operational_dns_sd"] is True and proof["thread_route_matched"] is True
                and type(proof["endpoint"]) is int and proof["endpoint"] == 1
                and type(proof["read_on"]) is bool, "W01 경로 " + label)
        require(milliseconds(proof["ble_started_ms"]) and milliseconds(proof["case_ms"])
                and 0 < proof["ble_started_ms"] <= row["ble_closed_ms"]
                and proof["ble_started_ms"] <= row["attached_ms"]
                and row["discovered_ms"] <= proof["case_ms"] <= row["commissioned_ms"] <= row["secure_read_ms"],
                "W01 순서 " + label)


def registrations(data: dict, *, require_evidence=False) -> None:
    """! @brief BLE 등록, Thread 재발견 후 보안 읽기, 잘못된 코드 거부를 분리합니다."""
    keys = {"trials", "bad_code_denied", "bad_code_control_denied"}
    require(data.keys() in (keys, keys | {"evidence"})
            and data["bad_code_denied"] is True and data["bad_code_control_denied"] is True, "W01 오코드 거부")
    fields = ("ble_closed_ms", "attached_ms", "discovered_ms", "commissioned_ms", "secure_read_ms")
    for label, row in samples(data, "trials", 3):
        require(row.keys() == {"n", "attested", "new_fabric", *fields} and row["attested"] is True and row["new_fabric"] is True
                and all(milliseconds(row[k]) for k in fields)
                and 0 < row["commissioned_ms"] <= row["secure_read_ms"]
                and 0 < row["ble_closed_ms"] <= row["secure_read_ms"]
                and 0 < row["attached_ms"] <= row["discovered_ms"] <= row["secure_read_ms"] <= 180000, label)
    if require_evidence or "evidence" in data:
        require("evidence" in data, "W01 추가 근거 누락")
        registration_evidence(data)


def controls(data: dict) -> None:
    """! @brief endpoint 1의 읽기와 실제 출력 및 버튼별 구독 수신 시점을 대조합니다."""
    require(data.keys() == {"endpoint", "toggles", "levels", "buttons", "max_interval_ms",
                            "initial_notice_ms", "initial_on"}
            and type(data["endpoint"]) is int and data["endpoint"] == 1, "W02 입력")
    for label, row in samples(data, "toggles", 20):
        expected = row["n"] % 2 == 1
        require(row.keys() == {"n", "accepted", "read_on", "led_on"} and row["accepted"] is True
                and row["read_on"] is expected
                and row["led_on"] is expected, label)
    for label, row in samples(data, "levels", 4):
        target = (1, 127, 254, 0)[row["n"] - 1]
        require(row.keys() == {"n", "accepted", "read_on", "read_level", "observed"} and row["accepted"] is True
                and row["read_on"] is (target != 0) and row["observed"] == ("min", "mid", "max", "off")[row["n"] - 1],
                label)
        require((type(row["read_level"]) is int and row["read_level"] == target) if target
                else row["read_level"] is None, label)
    limit = data["max_interval_ms"]
    require(milliseconds(limit) and limit > 0, "W02 구독 간격")
    previous = data["initial_notice_ms"]
    require(milliseconds(previous) and data["initial_on"] is False, "W02 구독 초기 상태")
    for label, row in samples(data, "buttons", 10):
        expected = row["n"] % 2 == 1
        require(row.keys() == {"n", "press_ms", "notice_ms", "led_on", "notified_on"}
                and milliseconds(row["press_ms"]) and milliseconds(row["notice_ms"])
                and previous < row["press_ms"] <= row["notice_ms"] <= row["press_ms"] + limit
                and row["led_on"] is expected and row["notified_on"] is expected, label)
        previous = row["notice_ms"]


def validate(data: dict, identity: dict, *, require_evidence=False) -> None:
    """! @brief 한 번의 관측 묶음만 받으며 미등록 필드와 다른 이미지 조합을 거부합니다."""
    require(data.keys() in ({"images", "registration"}, {"images", "registration", "control"})
            and data["images"] == identity, "관측 입력과 설치본")
    registrations(data["registration"], require_evidence=require_evidence)
    if "control" in data:
        controls(data["control"])


def main() -> int:
    """! @brief 외부 파일의 내용이나 예외에 포함된 원문을 내보내지 않습니다."""
    parser = Parser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--candidate", choices=tuple(LEDGERS), default="rc3", help="설치본을 만든 로컬 후보입니다.")
    parser.add_argument("--build-check", required=True, type=Path)
    parser.add_argument("--observations", type=Path)
    parser.add_argument("--require-w01-evidence", action="store_true", help="광고·경로·오류 시험의 추가 근거를 요구합니다.")
    args = parser.parse_args()
    if args.require_w01_evidence and not args.observations:
        parser.error("관측 자료 누락")
    try:
        images = light_identity(load(LEDGERS[args.candidate]), load(args.build_check), args.candidate)
        checked = []
        if args.observations:
            data = load(args.observations, measurements=True)
            validate(data, images, require_evidence=args.require_w01_evidence)
            checked = ["W01", "W02"] if "control" in data else ["W01"]
    except Invalid as error:
        print(f"대조 실패 · {error}", file=sys.stderr)
        return 1
    except (OSError, ValueError, TypeError, AttributeError, KeyError, RecursionError):
        print("입력 형식과 필수 항목을 확인하세요.", file=sys.stderr)
        return 1
    summary = {"result": "OFFLINE_MATCH_ONLY", "images": images, "checked_observations": checked,
               "hardware": "NOT_RUN", "write_authorized": False}
    if args.observations and "evidence" in data["registration"]:
        summary["checked_w01_evidence"] = True
    print(json.dumps(summary, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
