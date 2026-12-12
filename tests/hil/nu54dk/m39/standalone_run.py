#!/usr/bin/env python3
"""Exercise two flashed M39 radio peers over their USB UARTs. Does not flash."""
# SPDX-License-Identifier: MIT
import argparse
import json
import secrets
import time
from contextlib import ExitStack
from datetime import datetime, timezone
from pathlib import Path

import serial


class HardwareCheckError(RuntimeError):
    pass


def check(ok, message):
    if not ok:
        raise HardwareCheckError(message)


class Peer:
    def __init__(self, uart, name, log, start):
        self.uart, self.name, self.log, self.start = uart, name, log, start

    def command(self, command, timeout=3):
        entry = {
            "ms": round((time.monotonic() - self.start) * 1000),
            "board": self.name, "command": command,
        }
        self.log.append(entry)
        self.uart.write((command + "\n").encode("ascii"))
        self.uart.flush()
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            reply = self.uart.readline().decode("ascii", errors="replace").strip()
            if reply.startswith("M39 "):
                entry["reply"] = reply
                return reply
        raise HardwareCheckError(f"{self.name} did not reply to {command}")

    def expect(self, command, wanted):
        reply = self.command(command)
        check(reply == wanted, f"{self.name} {command} returned {reply!r}, expected {wanted!r}")

    def stats(self):
        reply = self.command("STATS")
        check(reply.startswith("M39 STATS "), f"{self.name} unexpected statistics: {reply}")
        return {key: int(value) for key, value in (pair.split("=") for pair in reply.split()[2:])}

    def stop(self):
        self.expect("STOP", "M39 STOP 1")
        s = self.stats()
        check(s["busy"] == 0 and s["stops"] == 1, f"{self.name} did not finish stop: {s}")

    def begin(self, role, *, channel, pan, local, peer, pipe):
        self.expect(f"BEGIN {role} {channel} {pan} {local} {peer} {pipe}", "M39 BEGIN 1")


def run_pair(protocol, board_a, board_b, report):
    base = {"channel": 20 if protocol == "154" else 40, "pan": 0x4E55, "pipe": 0}
    tx_config = {**base, "local": 1, "peer": 2}
    rx_config = {**base, "local": 2, "peer": 1}
    sequence_base = secrets.randbelow(0x40000000) + 1
    token_prefix = secrets.token_hex(4)
    cases = report["cases"]

    def transfer(label, sender, receiver, *, success):
        sequence = sequence_base + len(cases)
        payload = f"m39-{token_prefix}-{len(cases)}"
        case = {
            "case": label, "tx": sender.name, "rx": receiver.name, "sequence": sequence,
            "payload": payload, "expected_ack": success, "status": "FAIL",
        }
        cases.append(case)
        previous = receiver.stats()
        before = sender.stats()
        start = time.monotonic()
        sender.expect(f"SEND {sequence} {payload}", "M39 SEND 1")
        deadline = start + 2
        while time.monotonic() < deadline:
            tx = sender.stats()
            if tx["busy"] == 0 and tx["ack"] + tx["failed"] > before["ack"] + before["failed"]:
                break
            time.sleep(0.01)
        else:
            raise HardwareCheckError(f"{label}: TX did not complete within 2 seconds")
        case["elapsed_ms_including_uart"] = round((time.monotonic() - start) * 1000)
        case["tx_before"], case["tx_after"] = before, tx
        check(tx["requested"] == before["requested"] + 1, f"{label}: send request count")
        check(tx["ack"] == before["ack"] + int(success), f"{label}: acknowledgment count")
        check(tx["failed"] == before["failed"] + int(not success), f"{label}: failure count")
        if success:
            limit = time.monotonic() + 1
            while True:
                line = receiver.command("READ")
                if line != "M39 EMPTY" or time.monotonic() >= limit:
                    break
                time.sleep(0.01)
            case["received"] = line
            check(line == f"M39 READ {sequence} 1 {len(payload)} {payload}",
                  f"{label}: receiver payload/sequence/hash mismatch: {line}")
        else:
            # Both stacks use three retries. NCS 3.4.2 records NO_ACK (5) or
            # reports ESB_EVENT_TX_FAILED after four total attempts.
            if protocol == "154":
                check(tx["retry"] - before["retry"] == 3 and tx["driver"] == 5,
                      f"{label}: expected three retries ending in NO_ACK")
            else:
                check(tx["attempts"] - before["attempts"] == 4 and tx["driver"] == -5,
                      f"{label}: expected four attempts ending in TX_FAILED")
            receiver.expect("READ", "M39 EMPTY")
        rx = receiver.stats()
        case["rx_before"], case["rx_after"] = previous, rx
        received = rx["rx"] - previous["rx"]
        check((received > 0) == success and received >= 0,
              f"{label}: receiver count {previous['rx']} -> {rx['rx']}")
        check(rx["dropped"] == previous["dropped"] and rx["corrupt"] == previous["corrupt"],
              f"{label}: dropped or corrupt RX packet")
        case["status"] = "PASS"

    for board in (board_a, board_b):
        board.expect("HELLO", f"M39 HELLO {protocol}")
        # A repeat run may follow a partial run with one role still active.
        reply = board.command("STOP")
        check(reply in {"M39 STOP 0", "M39 STOP 1"}, f"{board.name} startup cleanup: {reply}")
    board_b.begin("RX", **rx_config)
    board_a.begin("TX", **tx_config)
    transfer("A_to_B", board_a, board_b, success=True)
    board_a.stop()

    # On colocated DKs a 1 MHz ESB offset can still deliver and ACK a frame.
    other_channel = 70 if protocol == "ESB" else 21
    mismatches = [("wrong_channel", {"channel": other_channel})]
    if protocol == "154":
        mismatches += [("wrong_destination", {"peer": 3}), ("wrong_pan", {"pan": base["pan"] + 1})]
    else:
        mismatches += [("wrong_pipe", {"pipe": 1})]
    for label, override in mismatches:
        board_a.begin("TX", **{**tx_config, **override})
        transfer(label, board_a, board_b, success=False)
        board_a.stop()
    board_b.stop()

    board_a.begin("TX", **tx_config)
    transfer("absent_receiver_retry_timeout", board_a, board_b, success=False)
    board_a.stop()

    board_b.begin("RX", **rx_config)
    board_a.begin("TX", **tx_config)
    transfer("restart_after_timeout", board_a, board_b, success=True)
    board_a.stop()
    board_b.stop()

    # Also prove a non-default ESB pipe works when both peers select it.
    reverse_pipe = 1 if protocol == "ESB" else 0
    board_a.begin("RX", **{**tx_config, "pipe": reverse_pipe})
    board_b.begin("TX", **{**rx_config, "pipe": reverse_pipe})
    transfer("B_to_A", board_b, board_a, success=True)
    board_b.stop()
    board_a.stop()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--protocol", choices=("154", "ESB"), required=True)
    parser.add_argument("--port-a", required=True)
    parser.add_argument("--port-b", required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.port_a == args.port_b:
        parser.error("Choose distinct VCOM ports for A and B")
    if args.output.exists():
        parser.error("Use a new output path for each run to preserve prior evidence")
    args.output.parent.mkdir(parents=True, exist_ok=True)
    start = time.monotonic()
    report = {
        "protocol": args.protocol, "started_utc": datetime.now(timezone.utc).isoformat(),
        "retry_limit": 3, "status": "FAIL", "cases": [], "uart": [],
    }
    try:
        with ExitStack() as stack:
            boards = []
            for name, path in (("A", args.port_a), ("B", args.port_b)):
                uart = stack.enter_context(serial.Serial(path, 115200, timeout=0.12, write_timeout=1))
                uart.reset_input_buffer()
                boards.append(Peer(uart, name, report["uart"], start))
            run_pair(args.protocol, *boards, report)
            report["status"] = "PASS"
    except Exception as exc:
        report["error"] = str(exc).replace(args.port_a, "UART_A").replace(args.port_b, "UART_B")
    finally:
        report["elapsed_s"] = round(time.monotonic() - start, 3)
        args.output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n")
    print(report["status"], report.get("error", ""))
    return int(report["status"] != "PASS")


if __name__ == "__main__":
    raise SystemExit(main())
