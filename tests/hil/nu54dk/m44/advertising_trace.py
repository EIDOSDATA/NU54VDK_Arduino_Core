#!/usr/bin/env python3
"""! @brief 한 호스트에서 순서대로 전달한 명령 송신 표지·ADV1 행·보안 읽기 표지에 시각을 붙입니다.
@details 표준 입력만 사용합니다. 직렬 포트를 열거나 명령을 전송하지 않습니다.
"""
from __future__ import annotations

import json
from pathlib import Path
import sys
from time import monotonic_ns

sys.path.insert(0, str(Path(__file__).resolve().parents[4] / "tools/ci"))
from m44_advertising_check import LEDGER_PATH, REFRESH_MS, Invalid, Parser, load, measure, parse, require, verify_build


def capture(lines, trial: int, digest: str, clock=monotonic_ns) -> dict:
    """! @brief r, 미등록 응답, c, 이벤트, read-ok, r, 마지막 응답을 한 시계로 관측합니다."""
    phase = "first"
    events = []
    data = {"trial": trial, "signed_hex_sha256": digest, "events": events}
    for raw in lines:
        now = clock() // 1_000_000
        line = raw.removesuffix("\n").removesuffix("\r")
        if phase == "first":
            require(line == "r", "첫 조회 표지")
            requested = now
            phase = "baseline"
        elif phase == "baseline":
            require(parse(line).kind == "refresh" and 0 <= now - requested <= REFRESH_MS, "첫 조회 응답")
            data["baseline"] = line
            received = now
            phase = "open"
        elif phase == "open":
            require(line == "c" and 0 <= now - received <= REFRESH_MS, "등록 창 요청 표지")
            zero = now
            phase = "trial"
        elif line == "read-ok":
            require(phase == "trial", "보안 읽기 중복")
            data["secure_read_ms"] = now - zero
            phase = "read"
        elif line == "r":
            require(phase == "read", "마지막 조회 순서")
            data["refresh_sent_ms"] = now - zero
            phase = "sent"
        else:
            require(phase != "end" and len(events) < 4096, "후행 입력 또는 길이 초과")
            if parse(line).kind == "refresh":
                require(phase == "sent", "조회 표지 누락")
                phase = "end"
            events.append({"at_ms": now - zero, "line": line})
    require(phase == "end", "수집 중단")
    measure(data, digest)
    return data


def main() -> int:
    """! @brief 미리 대조한 전용 빌드의 완결된 단일 회차만 JSON으로 내보냅니다."""
    parser = Parser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--build-check", required=True, type=Path)
    parser.add_argument("--trial", required=True, type=int, choices=(1, 2, 3))
    args = parser.parse_args()
    try:
        digest = verify_build(load(LEDGER_PATH), load(args.build_check))
        data = capture(iter(lambda: sys.stdin.readline(132), ""), args.trial, digest)
    except Invalid as error:
        print(f"수집 중단 · {error}", file=sys.stderr)
        return 1
    except (OSError, ValueError, TypeError, AttributeError, KeyError, RecursionError):
        print("입력과 빌드 자료의 형식을 확인하세요.", file=sys.stderr)
        return 1
    print(json.dumps(data, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
