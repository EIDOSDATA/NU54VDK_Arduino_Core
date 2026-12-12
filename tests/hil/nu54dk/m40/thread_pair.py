#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Exercise two nRF54L15 DKs running the isolated M40 OpenThread CLI fixtures."""

import argparse
import hashlib
import ipaddress
import json
import re
import secrets
import subprocess
import sys
import time
from contextlib import ExitStack
from datetime import datetime, timezone
from pathlib import Path

import serial

ESCAPES = re.compile(rb"\x1b\[[0-?]*[ -/]*[@-~]")
DATAGRAM = re.compile(r"(\d+) bytes from ([0-9a-fA-F:]+) (\d+) (t40-[0-9a-f]+)$")
PORT = 39400


class CheckFailed(RuntimeError):
    pass


def require(condition, message):
    if not condition:
        raise CheckFailed(message)


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def utc():
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds")


class CommandError(CheckFailed):
    def __init__(self, role, verb, number, code):
        self.code = code
        super().__init__(f"{role} {verb}: OT error {number} {code}")


class Peer:
    def __init__(self, role, connection, report):
        self.role = role
        self.uart = connection
        self.report = report
        self.rx = bytearray()

    def send(self, command):
        # Keep long operational datasets within the UART shell receive buffer.
        data = ("ot " + command + "\r").encode("ascii")
        for start in range(0, len(data), 40):
            self.uart.write(data[start:start + 40])
            self.uart.flush()
            time.sleep(0.003)

    def line(self, deadline):
        while time.monotonic() < deadline:
            pos = self.rx.find(b"\n")
            if pos != -1:
                data = bytes(self.rx[:pos]).replace(b"\r", b"")
                del self.rx[:pos + 1]
                return ESCAPES.sub(b"", data).decode("ascii", errors="replace").strip()
            self.rx.extend(self.uart.read(max(1, self.uart.in_waiting)))
        return None

    def command(self, command, timeout=5):
        # Never log the wire transcript: datasets contain the network key and PSKc.
        self.uart.reset_input_buffer()
        self.rx.clear()
        self.send(command)
        prefix = command.split()[0]
        deadline = time.monotonic() + timeout
        lines = []
        while (line := self.line(deadline)) is not None:
            # CLI and Zephyr shell may both print a prompt without a newline.
            line = line.rsplit(">", 1)[-1].strip()
            if not line or line.startswith("ot "):
                continue
            if line == "Done":
                return lines
            error = re.fullmatch(r"Error (\d+): ([A-Za-z0-9]+)", line)
            if error:
                raise CommandError(self.role, prefix, *error.groups())
            lines.append(line)
        raise CheckFailed(f"{self.role} {prefix}: timed out before command completion")

    def value(self, command, pattern):
        values = [line for line in self.command(command) if re.fullmatch(pattern, line)]
        require(len(values) == 1, f"{self.role} {command}: expected one matching response")
        return values[0]

    def state(self):
        return self.value("state", r"disabled|detached|child|router|leader")

    def wait_state(self, expected, phase, timeout=90):
        changes = self.report["role_transitions"]
        last = None
        until = time.monotonic() + timeout
        while time.monotonic() < until:
            role = self.state()
            if role != last:
                changes.append({"utc": utc(), "phase": phase, "node": self.role, "state": role})
                last = role
            if role == expected:
                return
            time.sleep(0.45)
        raise CheckFailed(f"{self.role} {phase}: expected {expected}, last observed {last}")

    def wait_uptime_after_reset(self, previous):
        deadline = time.monotonic() + 15
        while time.monotonic() < deadline:
            try:
                value = int(self.value("uptime ms", r"\d+"))
                if value < previous:
                    return value
            except CheckFailed:
                pass
            time.sleep(0.35)
        raise CheckFailed(f"{self.role}: no smaller stack uptime observed after hardware reset")

    def active(self):
        try:
            return bytes.fromhex(self.value("dataset active -x", r"(?:[a-fA-F0-9]{2})+"))
        except CommandError as error:
            if error.code != "NotFound":
                raise
            return None

    def start(self):
        self.command("ifconfig up")
        self.command("thread start")

    def stop(self):
        self.command("thread stop")
        self.command("ifconfig down")
        require(self.state() == "disabled", f"{self.role}: Thread did not stop")

    def mesh_address(self):
        return ipaddress.IPv6Address(self.value("ipaddr mleid", r"[0-9a-fA-F:]+"))

    def bind(self, address):
        self.command("udp open")
        self.command(f"udp bind {address} {PORT}")

    def wait_payload(self, sender_address, payload):
        end = time.monotonic() + 8
        while (line := self.line(end)) is not None:
            match = DATAGRAM.search(line)
            if not match:
                continue
            count, source, port, received = match.groups()
            require((int(count), ipaddress.IPv6Address(source), int(port), received) ==
                    (len(payload), sender_address, PORT, payload),
                    f"{self.role}: UDP byte count, peer endpoint, or payload did not match")
            return received
        raise CheckFailed(f"{self.role}: UDP datagram not received")


def network_identity(tlvs):
    require(tlvs is not None and tlvs, "No active operational dataset")
    fields = {}
    offset = 0
    while offset < len(tlvs):
        require(offset + 2 <= len(tlvs), "Truncated operational dataset header")
        kind, length = tlvs[offset:offset + 2]
        end = offset + 2 + length
        require(end <= len(tlvs) and kind not in fields, "Invalid operational dataset TLV")
        fields[kind] = tlvs[offset + 2:end]
        offset = end
    # Channel, PAN ID, Extended PAN ID, network name, Network Key and Mesh Local Prefix.
    kinds = (0, 1, 2, 3, 5, 7)
    require(all(k in fields for k in kinds) and len(fields[5]) == 16, "Incomplete active dataset")
    return digest(b"".join(bytes([k, len(fields[k])]) + fields[k] for k in kinds))


def parse_integer(lines, label, base):
    for line in lines:
        key, separator, value = line.partition(":")
        if separator and key.strip().lower() == label.lower():
            return int(value.strip(), base)
    raise CheckFailed(f"Expected numeric field {label}")


def child_table_rlocs(router):
    return [int(x, 16) for x in re.findall(r"^\|\s*\d+\s*\|\s*(0x[0-9a-fA-F]+)\s*\|",
                                                   "\n".join(router.command("child table")), re.M)]


def topology(router, child, identity, phase, report):
    router.wait_state("leader", phase)
    child.wait_state("child", phase)
    parent_rloc = int(router.value("rloc16", r"(?:0x)?[a-f0-9A-F]+"), 16)
    child_rloc = int(child.value("rloc16", r"(?:0x)?[a-f0-9A-F]+"), 16)
    parent_info = child.command("parent")
    require(parse_integer(parent_info, "Rloc", 16) == parent_rloc, "Child reports another parent")
    child_rows = child_table_rlocs(router)
    require(child_rows == [child_rloc], "Parent child table does not match this MTD")
    leader_data = router.command("leaderdata")
    partition = parse_integer(leader_data, "Partition ID", 10)
    require(partition == parse_integer(child.command("leaderdata"), "Partition ID", 10),
            "Participants disagree about the active partition")
    router_id = parse_integer(leader_data, "Leader Router ID", 10)
    require(parent_rloc == router_id << 10 and child_rloc >> 10 == router_id,
            "The FTD's router ID does not match the parent and child RLOCs")
    require(network_identity(router.active()) == network_identity(child.active()) == identity,
            "Active network parameters changed")
    mode = child.value("mode", r"-|[rdn]+")
    require("d" not in mode and "r" not in mode, "Child is not a sleepy MTD")
    poll_ms = int(child.value("pollperiod", r"\d+"))
    require(0 < poll_ms <= 2000, "Expected a finite, short sleepy-device poll interval")
    a, b = router.mesh_address(), child.mesh_address()
    require(a != b and a.packed[:8] == b.packed[:8], "Expected distinct Mesh-Local EIDs on one prefix")
    report["topology"].append({
        "phase": phase, "utc": utc(), "parent_role": "leader", "child_role": "child",
        "child_table_count": len(child_rows), "child_table_rloc_matches_child": True,
        "parent_rloc_matches_ftd": True, "router_id_matches_parent_and_child_rlocs": True,
        "leader_partition_id_sha256": digest(partition.to_bytes(4, "big")), "child_mode": mode,
        "child_poll_ms": poll_ms, "active_network_sha256": identity,
        "ftd_mleid_sha256": digest(a.packed), "mtd_mleid_sha256": digest(b.packed),
    })
    return a, b, poll_ms


def exchange(router, child, addresses, phase, report):
    parent_ip, child_ip, poll_ms = addresses
    router.bind(parent_ip)
    child.bind(child_ip)
    # Let a sleepy child return to idle before sending the first downlink.
    idle_s = max(2, 3 * poll_ms / 1000)
    poll_before = (parse_integer(child.command("counters mac"), "TxDataPoll", 10),
                   parse_integer(router.command("counters mac"), "RxDataPoll", 10))
    time.sleep(idle_s)
    poll_after = (parse_integer(child.command("counters mac"), "TxDataPoll", 10),
                  parse_integer(router.command("counters mac"), "RxDataPoll", 10))
    deltas = tuple(end - start for start, end in zip(poll_before, poll_after))
    report["sleepy_idle"].append({"phase": phase, "idle_s": idle_s,
                                  "child_tx_data_poll_delta": deltas[0],
                                  "parent_rx_data_poll_delta": deltas[1]})
    require(min(deltas) > 0, "MTD sent or FTD received no data polls while idle")
    for tx, rx, src, dst in ((router, child, parent_ip, child_ip), (child, router, child_ip, parent_ip)):
        payload = "t40-" + secrets.token_hex(10)
        item = {"phase": phase, "tx": tx.role, "rx": rx.role, "udp_port": PORT, "sent": payload,
                "source_mleid_sha256": digest(src.packed), "destination_mleid_sha256": digest(dst.packed),
                "utc": utc()}
        if tx is router:
            item["idle_before_downlink_s"] = idle_s
        report["datagrams"].append(item)
        start = time.monotonic()
        tx.command(f"udp send {dst} {PORT} {payload}")
        item["received"] = rx.wait_payload(src, payload)
        item["elapsed_ms"] = round((time.monotonic() - start) * 1000)
    child.command("udp close")
    router.command("udp close")


def clear_owned_dataset(peer, identity):
    # Only a dataset installed by this execution may be removed by the test.
    active = peer.active()
    require(active is not None and network_identity(active) == identity, "Cleanup dataset identity mismatch")
    peer.stop()
    peer.send("factoryreset")
    time.sleep(1)
    deadline = time.monotonic() + 15
    while time.monotonic() < deadline:
        try:
            if peer.state() == "disabled" and peer.active() is None:
                return
        except CheckFailed:
            pass
        time.sleep(0.5)
    raise CheckFailed(f"{peer.role}: test dataset still present after cleanup")


def reset_node(peer, executable, identity):
    require(network_identity(peer.active()) == identity, f"{peer.role}: reset target network changed")
    previous = int(peer.value("uptime ms", r"\d+"))
    before = utc()
    result = subprocess.run([str(executable)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=60)
    require(result.returncode == 0, f"{peer.role}: bound reset helper failed")
    time.sleep(0.6)
    current = peer.wait_uptime_after_reset(previous)
    return {"started_utc": before, "uptime_before_ms": previous, "uptime_after_ms": current,
            "reset_helper_exit": result.returncode}


def wait_recovered_parent(router, child, report):
    # The MTD may still report "child" before the rebooted FTD rebuilds its child table.
    previous = {}
    end = time.monotonic() + 90
    while time.monotonic() < end:
        roles = {peer.role: peer.state() for peer in (router, child)}
        for name, state in roles.items():
            if state != previous.get(name):
                report["role_transitions"].append({"utc": utc(), "phase": "parent_reboot",
                                                   "node": name, "state": state})
        previous = roles
        if roles == {router.role: "leader", child.role: "child"}:
            child_id = int(child.value("rloc16", r"(?:0x)?[a-f0-9A-F]+"), 16)
            if child_table_rlocs(router) == [child_id]:
                return
        time.sleep(0.5)
    raise CheckFailed("Parent did not restore its leader role and child table after hardware reset")


def campaign(router, child, reset_child, report, reset_parent=None):
    report["phase"] = "check isolated settings"
    require(router.active() is None and child.active() is None, "Expected empty isolated Thread settings on both boards")
    require(router.state() == child.state() == "disabled", "Both nodes must begin disabled")
    report["phase"] = "formation and provisioning"
    router.command("dataset init new")
    router.command("dataset networkname M40-" + secrets.token_hex(4))
    router.command("dataset channel 20")
    router.command("dataset commit active")
    tlvs = router.active()
    identity = network_identity(tlvs)
    owned = [router]
    try:
        child.command("dataset set active " + tlvs.hex())
        owned.append(child)
        require(network_identity(child.active()) == identity, "Child's provisioned dataset differs")
        report["provisioning"] = {"method": "create random active dataset on FTD; transfer once over local UART",
                                  "network_identity_sha256": identity, "channel": 20}
        router.start()
        router.wait_state("leader", "formation")
        child.command("mode -")
        child.command("pollperiod 400")
        child.command("childtimeout 12")
        report["child_timeout_s"] = int(child.value("childtimeout", r"\d+"))
        child.start()
        report["phase"] = "initial attachment and UDP"
        exchange(router, child, topology(router, child, identity, "initial", report), "initial", report)

        report["phase"] = "parent stopped, child loses link"
        router.stop()
        report["parent_stop_utc"] = utc()
        child.wait_state("detached", "parent_offline")
        report["phase"] = "parent returns, child reattaches"
        router.start()
        exchange(router, child, topology(router, child, identity, "parent_return", report), "parent_return", report)

        report["phase"] = "hardware reset and autonomous rejoin"
        report["child_reset"] = reset_node(child, reset_child, identity)
        exchange(router, child, topology(router, child, identity, "child_reboot", report), "child_reboot", report)
        if reset_parent is not None:
            report["phase"] = "parent hardware reset and autonomous recovery"
            report["parent_reset"] = reset_node(router, reset_parent, identity)
            wait_recovered_parent(router, child, report)
            exchange(router, child, topology(router, child, identity, "parent_reboot", report),
                     "parent_reboot", report)
    finally:
        failed = sys.exc_info()[0] is not None
        if not failed:
            report["phase"] = "leave and clear isolated dataset"
        errors = []
        for peer in reversed(owned):
            try:
                clear_owned_dataset(peer, identity)
                report["cleanup"][peer.role] = "disabled; isolated active dataset absent"
            except Exception as error:
                errors.append(peer.role)
                report["cleanup"][peer.role] = type(error).__name__
        if errors and not failed:
            raise CheckFailed("Cleanup incomplete on " + ", ".join(errors))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--parent-port", required=True)
    parser.add_argument("--child-port", required=True)
    parser.add_argument("--reset-child", required=True, type=Path,
                        help="Executable that resets only the designated MTD via its J-Link")
    parser.add_argument("--reset-parent", type=Path,
                        help="Also reset the designated FTD with this separate J-Link helper")
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    if args.parent_port == args.child_port or not args.reset_child.is_absolute() or not args.reset_child.is_file():
        parser.error("Select distinct VCOM1 ports and an absolute path to the child reset helper")
    if args.reset_parent is not None and (
        not args.reset_parent.is_absolute() or not args.reset_parent.is_file() or args.reset_parent == args.reset_child
    ):
        parser.error("Select a separate absolute path to the parent reset helper")
    report = {"started_utc": utc(), "status": "FAIL", "role_transitions": [],
              "topology": [], "datagrams": [], "sleepy_idle": [], "cleanup": {}}
    try:
        output = args.output.open("x", encoding="utf-8")
    except FileExistsError:
        parser.error("Use a new evidence file for each run")
    with output:
        try:
            with ExitStack() as stack:
                peers = []
                for role, path in (("ftd", args.parent_port), ("mtd", args.child_port)):
                    port = serial.Serial(port=None, baudrate=115200, timeout=0.10, write_timeout=2, exclusive=True)
                    port.dtr, port.rts, port.port = True, False, path
                    port.open()
                    stack.callback(port.close)
                    peers.append(Peer(role, port, report))
                campaign(*peers, args.reset_child, report, reset_parent=args.reset_parent)
                report["status"] = "PASS"
                report["phase"] = "complete"
        except CheckFailed as error:
            report["error"] = str(error)
        except Exception as error:
            # OS/UART/subprocess errors may embed private ports, addresses or argv.
            report["error"] = type(error).__name__
        report["finished_utc"] = utc()
        json.dump(report, output, indent=2)
        output.write("\n")
    print(report["status"], report.get("error", ""))
    return int(report["status"] != "PASS")


if __name__ == "__main__":
    raise SystemExit(main())
