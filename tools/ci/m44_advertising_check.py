#!/usr/bin/env python3
"""! @brief 전용 HIL 빌드 한 회차의 BLE 광고 전환 기록을 오프라인에서 대조합니다.
@details 포트나 기기에 접근하지 않습니다. 무선 송출 중단, 등록 성공이나 기록 권한을 판정하지 않습니다.
"""
from __future__ import annotations

import json
from pathlib import Path
import re
import sys
from typing import NamedTuple

sys.path.insert(0, str(Path(__file__).resolve().parent))
from m44_matter_observations import Invalid, LEDGER, Parser, load, milliseconds, require

LEDGER_PATH = LEDGER.with_name("m44-advertising-windows11.json")
LIMIT_MS = 180000
REFRESH_MS = 5000
MASK = (1 << 32) - 1


class Sample(NamedTuple):
    """! @brief 한 줄에서 대조에 쓸 값만 남깁니다."""
    seq: int
    tick: int
    kind: str
    request: int
    flags: str
    fabrics: int
    changes: int


def parse(line: str) -> Sample:
    """! @brief 원시 로그, 실패 통지, 유실과 지연을 정상 상태로 해석하지 않습니다."""
    require(type(line) is str and len(line) <= 128, "행 길이")
    cols = line.split(" ")
    require(len(cols) == 11 and cols[0] == "ADV1"
            and cols[3] in ("open", "start", "stop", "complete", "refresh", "state")
            and re.fullmatch("11[01]{5}", cols[5]) and cols[8:] == ["0", "0", "0"], "이벤트 형식·상태·유실")
    for i in (1, 2, 4, 6, 7):
        require(re.fullmatch("0|[1-9][0-9]{0,9}", cols[i]) and int(cols[i]) <= MASK, "정수 필드")
    item = Sample(int(cols[1]), int(cols[2]), cols[3], int(cols[4]), cols[5], int(cols[6]), int(cols[7]))
    require(item.seq > 0 and item.fabrics <= 1 and (item.flags[6] == "0" or item.flags[5] == "1")
            and (item.request > 0) == (item.kind in ("refresh", "open")), "순번·패브릭·명령")
    return item


def verify_build(ledger: dict, check: dict) -> str:
    """! @brief 같은 HIL 빌드의 앱·부트로더·공장 데이터·보호 조건을 함께 대조합니다."""
    row = ledger["diagnostic_build"]
    matter = check["matter"]
    app = matter["app_only"]
    files = matter["local_files"]
    require(row["sketch"] == "MatterAdvertising.ino" and "installation" not in check
            and check["result"] == row["result"] == "PASS_BUILD_ONLY" and check["hardware"] == "NOT_RUN"
            and matter["model"] == check["sdk_inputs"]["selected_model"] == "light_bulb"
            and matter["credentials"] == "sdk-development-only"
            and check["signature_verification"] == ["hex", "bin"] and check["development_dac_challenge"] is True
            and check["cache_key"] == row["cache_key"], "전용 계측 빌드")
    require(app["source"] == "zephyr.signed.hex" and app["domain"] == "app"
            and app["upload_enabled"] is False and app["ota_enabled"] is False
            and matter["target_layout"] == matter["pending_update"] == "unknown"
            and matter["confirmation"] == "blocked", "보호 조건")
    require({name: obj["sha256"] for name, obj in check["artifacts"].items()} == row["artifact_sha256"]
            and files["mcuboot/zephyr/zephyr.hex"]["sha256"] == row["mcuboot_hex_sha256"]
            and files["matter_factory_data/zephyr/factory_data.hex"]["sha256"] == row["factory_hex_sha256"]
            and {domain: files[domain + "/zephyr/.config"]["sha256"] for domain in ("app", "mcuboot")}
            == row["config_sha256"] and app["first"] == 0xD000
            and app["sha256"] == row["artifact_sha256"]["hex"]
            and app["end_exclusive"] - app["first"] == app["bytes"] == check["artifacts"]["bin"]["bytes"]
            == row["memory_bytes"]["signed_bytes"], "계측 이미지 조합")
    return app["sha256"]


def measure(data: dict, digest: str) -> dict:
    """! @brief 첫 r 응답부터 마지막 r 응답까지 하나의 연속 구간만 받습니다."""
    require(data.keys() == {"signed_hex_sha256", "trial", "baseline", "events", "secure_read_ms", "refresh_sent_ms"}
            and data["signed_hex_sha256"] == digest and type(data["trial"]) is int and 1 <= data["trial"] <= 3,
            "회차와 앱 지문")
    read, sent = data["secure_read_ms"], data["refresh_sent_ms"]
    require(milliseconds(read) and milliseconds(sent) and 0 < read <= LIMIT_MS
            and read <= sent <= read + REFRESH_MS, "보안 읽기·마지막 조회 요청 시각")
    first = parse(data["baseline"])
    require(first.kind == "refresh" and first.flags == "1100000" and first.fabrics == first.changes == 0
            and first.request <= 0x7FFFFFFD, "미등록 상태 조회")
    events = data["events"]
    require(type(events) is list and 5 <= len(events) <= 4096, "기록 길이")
    previous = first
    start = stop = opened = complete = elapsed = last = 0
    active = False
    for i, row in enumerate(events, 1):
        require(type(row) is dict and row.keys() == {"at_ms", "line"}, "수신 기록 형식")
        at = row["at_ms"]
        require(milliseconds(at) and 0 < at <= sent + REFRESH_MS and at >= last, "호스트 수신 순서")
        item = parse(row["line"])
        #! 기기 시계는 32비트에서 순환합니다. 호스트와 기준 시각을 공유하지 않습니다.
        elapsed += (item.tick - previous.tick) & MASK
        require(item.seq == previous.seq + 1 and elapsed <= LIMIT_MS + 3 * REFRESH_MS,
                "누락·중복·기기 시각")
        edge = item.kind in ("start", "stop")
        require(item.changes == previous.changes + int(edge), "전환 누계")
        if item.kind == "open":
            require(not opened and not complete and item.request == first.request + 1
                    and item.flags[2] == "1" and not item.fabrics, "등록 창 요청")
            opened = at
        elif item.kind == "start":
            require(not active and not complete and at <= read, "광고 시작 순서")
            start = start or at
            active = True
        elif item.kind == "stop":
            require(active and at <= read, "광고 종료 순서")
            stop = at
            active = False
        elif item.kind == "complete":
            require(opened and start and not complete and item.flags[5:] == "11"
                    and item.fabrics == 1 and at <= sent, "등록 완료 통지")
            complete = at
        elif item.kind == "refresh":
            require(i == len(events) and item.request == first.request + 2 and sent <= at
                    and item.flags == "1100011" and item.fabrics == 1, "마지막 상태 조회")
        if complete:
            require(item.fabrics == 1 and item.flags[5:] == "11", "등록 후 연결 손실")
        if stop and not active and item.flags[4] == "1":
            #! 방향과 스냅샷이 어긋난 경우 다음 시작·정지 쌍 없이는 종료로 확정하지 않습니다.
            stop = 0
        previous, last = item, at
    require(opened and start and stop and complete and not active and previous.kind == "refresh",
            "등록 창·전환·완료·최종 조회 누락")
    return {"trial": data["trial"], "first_start_received_ms": start, "last_stop_received_ms": stop,
            "restarts": previous.changes // 2 - 1, "last_refresh_received_ms": last,
            "device_elapsed_ms": elapsed}


def main() -> int:
    """! @brief 입력 원문과 예외의 사용자 문자열을 노출하지 않습니다."""
    parser = Parser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--build-check", type=Path, required=True)
    parser.add_argument("--trace", type=Path, required=True)
    args = parser.parse_args()
    try:
        digest = verify_build(load(LEDGER_PATH), load(args.build_check))
        result = measure(load(args.trace, measurements=True), digest)
    except Invalid as error:
        print(f"대조 실패 · {error}", file=sys.stderr)
        return 1
    except (OSError, ValueError, TypeError, AttributeError, KeyError, RecursionError):
        print("계측 빌드와 입력 자료의 형식을 확인하세요.", file=sys.stderr)
        return 1
    print(json.dumps({"result": "OFFLINE_MATCH_ONLY", "scope": "SDK_EVENTS", "observation": result,
                      "hardware": "NOT_RUN", "write_authorized": False}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
