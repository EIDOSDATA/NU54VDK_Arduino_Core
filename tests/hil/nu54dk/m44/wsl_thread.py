"""! @brief 격리한 WSL2에서 가상 Thread 자식과 경계 라우터 사이의 경로를 검증합니다.
@details wsl_lab.py의 thread 모드 전용입니다. 실제 USB나 기존 데이터셋을 사용하지 않습니다.
"""
from __future__ import annotations

from contextlib import ExitStack
import ipaddress
import json
import os
from pathlib import Path
import re
import select
import socket
import struct
import subprocess
import sys
import time

SERVICE = "_matter._tcp"
INSTANCE = "m44sim"
HOST = "nu54sim"
PORT = 5540


def require(valid, stage):
    """! @brief 주소·명령·설정 원문을 제외하고 실패한 단계만 반환합니다."""
    if not valid:
        raise RuntimeError(stage)


def wait_for(query, target, stage):
    """! @brief 망의 합류와 서비스 준비를 각각 기다립니다."""
    deadline = time.monotonic() + 32
    while query() != target:
        require(time.monotonic() < deadline, stage)
        time.sleep(0.4)


def command(proc, data, stage):
    """! @brief CLI 명령 반향을 제외합니다. 임시 망 설정은 익명 파이프로만 넘깁니다."""
    require(proc.poll() is None and proc.stdin.write(data + b"\n") == len(data) + 1, stage)
    deadline = time.monotonic() + 8
    result = bytearray()
    while True:
        left = deadline - time.monotonic()
        require(left > 0 and select.select([proc.stdout], [], [], left)[0], stage + " 시간 초과")
        part = os.read(proc.stdout.fileno(), 2048)
        require(part and len(result) + len(part) < 8192, stage + " 응답 길이")
        result.extend(part)
        lines = [line.strip().removeprefix(b"> ") for line in result.splitlines()]
        require(not any(line.startswith(b"Error ") for line in lines), stage + " 응답")
        if b"Done" in lines:
            return [line for line in lines[:lines.index(b"Done")] if line and line not in (data, b"> " + data, b">")]


def addresses(prefix, peers, local):
    """! @brief 같은 OMR 접두사에서 두 노드의 서로 다른 IPv6 주소 하나씩을 찾습니다."""
    match = re.fullmatch(rb"([a-fA-F0-9:]+/64)(?:\s+.*)?", prefix)
    require(match, "OMR 접두사")
    net = ipaddress.IPv6Network(match[1].decode())
    require(net.subnet_of(ipaddress.IPv6Network("fc00::/7")), "가상 OMR 주소")
    child, router = ({ip for ip in map(ipaddress.IPv6Address, rows) if ip in net} for rows in (peers, local))
    require(len(child) == len(router) == 1 and child != router, "OMR 주소 일치 또는 누락")
    return child.pop(), router.pop()


def check_ping(lines, destination, linux):
    """! @brief 종료 코드가 성공이어도 실제 응답 주소나 순번이 다르면 거부합니다."""
    records = {}
    for line in lines:
        match = re.search(rb"bytes from ([0-9a-fA-F:]+?)[: ]+icmp_seq=(\d+)\b", line)
        if match:
            index = int(match[2])
            require(index not in records, "중복 ICMPv6 응답")
            records[index] = ipaddress.IPv6Address(match[1].decode())
    summary = b"2 packets transmitted, 2 " + (b"received, 0% packet loss" if linux else b"packets received.")
    require(records == {1: destination, 2: destination} and any(summary in line for line in lines), "ICMPv6 왕복")


def ping_child(child):
    """! @brief wpan0을 명시하고 응답 수를 검사합니다."""
    ping = subprocess.check_output(["ping", "-6", "-n", "-I", "wpan0", "-c", "2", "-W", "3", str(child)],
                                   stderr=subprocess.DEVNULL, timeout=9)
    check_ping(ping.splitlines(), child, True)


def exchange(call, child, router):
    """! @brief 실제 wpan0 경로와 양방향 ICMPv6, UDP 5540 요청·응답을 확인합니다."""
    path = json.loads(subprocess.check_output(["ip", "-6", "-j", "route", "get", str(child)],
                                              stderr=subprocess.DEVNULL, timeout=3))
    require(len(path) == 1 and path[0]["dev"] == "wpan0", "자식 노드 경로")
    ping_child(child)
    check_ping(call(f"ping {router} 24 2 0.3"), router, False)
    call("udp open")
    call(f"udp bind :: {PORT}")
    with socket.socket(socket.AF_INET6, socket.SOCK_DGRAM) as sock:
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_BINDTODEVICE, b"wpan0\0")
        sock.bind((str(router), PORT))
        sock.settimeout(4)
        nonce = os.urandom(12).hex()
        sock.sendto(nonce.encode(), (str(child), PORT))
        deadline = time.monotonic() + 4
        while True:
            time.sleep(0.1)
            rows = call("state")
            require(b"child" in rows and time.monotonic() < deadline, "자식 UDP 수신")
            pattern = rb"24 bytes from ([a-fA-F0-9:]+) 5540 " + nonce.encode()
            matched = [re.fullmatch(pattern, row) for row in rows]
            if any(m and ipaddress.IPv6Address(m[1].decode()) == router for m in matched):
                break
        call(f"udp send {router} {PORT} {nonce[::-1]}")
        data, sender = sock.recvfrom(128)
        require(data == nonce[::-1].encode() and ipaddress.IPv6Address(sender[0]) == child
                and sender[1] == PORT, "경계 라우터 UDP 수신")
    call("udp close")


def check_registration(server, browse, resolved, child):
    """! @brief SRP 서버와 Thread DNS-SD의 서비스·이름·포트·주소가 일치해야 합니다."""
    suffix = ".default.service.arpa."
    require((INSTANCE + "." + SERVICE + suffix).encode() in server and b"deleted: false" in server
            and b"port: 5540" in server and ("host: " + HOST + suffix).encode() in server, "SRP 서버")
    advertised = [line[12:-1] for line in server if line.startswith(b"addresses: [") and line.endswith(b"]")]
    require(len(advertised) == 1 and ipaddress.IPv6Address(advertised[0].decode()) == child, "SRP 서버 주소")
    require(INSTANCE.encode() in browse and ("Host:" + HOST + suffix).encode() in resolved
            and any(row.startswith(b"Port:5540,") for row in resolved), "Thread DNS-SD")
    records = [row.split()[0].split(b":", 1)[1] for row in resolved if row.startswith(b"HostAddress:")]
    require(len(records) == 1 and ipaddress.IPv6Address(records[0].decode()) == child, "Thread DNS-SD 주소")


def mdns_records(stream, child):
    """! @brief mDNS 응답의 캐시 플러시 비트와 압축 이름을 해석하고 일치한 레코드 종류만 반환합니다."""
    zone = SERVICE + ".local."
    host = HOST + ".local."
    instance = INSTANCE + "." + zone
    result = set()
    ident, flags, questions, answers, authorities, extra = stream.get_struct("!6H")
    if ident != 0 or flags != 0x8400:
        return result
    for _ in range(questions):
        stream.get_name()
        stream.get_bytes(4)
    for number in range(answers + authorities + extra):
        name = str(stream.get_name()).lower()
        kind, cls, ttl, length = stream.get_struct("!2HIH")
        with stream.restrict_to(length):
            if ttl == 0 or cls & 0x7FFF != 1 or answers <= number < answers + authorities:
                stream.get_remaining()
            elif name == zone and kind == 12:
                require(str(stream.get_name()).lower() == instance, "mDNS PTR")
                result.add(kind)
            elif name == instance and kind == 33:
                require(stream.get_struct("!3H") == (0, 0, PORT) and str(stream.get_name()).lower() == host, "mDNS SRV")
                result.add(kind)
            elif name == host and kind == 28:
                require(stream.get_bytes(16) == child.packed, "mDNS AAAA")
                result.add(kind)
            else:
                stream.get_remaining()
    require(not stream.remaining(), "mDNS 응답 길이")
    return result


def mdns(child):
    """! @brief 백본의 반대편 peer0에서 질의하고 eth0에서 온 IPv6 mDNS 응답만 허용합니다."""
    sys.path.insert(0, str(Path.cwd() / "mdns/usr/lib/python3/dist-packages"))
    from dns.name import from_text
    from dns.wire import Parser

    zone = SERVICE + ".local."
    questions = ((zone, 12), (INSTANCE + "." + zone, 33), (HOST + ".local.", 28))
    seen = set()
    index = socket.if_nametoindex("peer0")
    group = "ff02::fb"
    with socket.socket(socket.AF_INET6, socket.SOCK_DGRAM) as sock:
        sock.setsockopt(socket.IPPROTO_IPV6, socket.IPV6_V6ONLY, 1)
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_BINDTODEVICE, b"peer0\0")
        sock.bind(("::", 5353))
        member = socket.inet_pton(socket.AF_INET6, group) + struct.pack("=I", index)
        sock.setsockopt(socket.IPPROTO_IPV6, socket.IPV6_JOIN_GROUP, member)
        sock.setsockopt(socket.IPPROTO_IPV6, socket.IPV6_MULTICAST_IF, index)
        sock.setsockopt(socket.IPPROTO_IPV6, socket.IPV6_MULTICAST_LOOP, 0)
        sock.setsockopt(socket.IPPROTO_IPV6, socket.IPV6_MULTICAST_HOPS, 255)
        sock.setsockopt(socket.IPPROTO_IPV6, socket.IPV6_RECVHOPLIMIT, 1)
        for _ in range(6):
            for name, kind in questions:
                header = struct.pack("!6H", 0, 0, 1, 0, 0, 0)
                sock.sendto(header + from_text(name).to_wire() + struct.pack("!2H", kind, 1), (group, 5353, 0, index))
            end = time.monotonic() + 1.5
            while time.monotonic() < end and select.select([sock], [], [], max(0, end - time.monotonic()))[0]:
                msg, meta, flags, source = sock.recvmsg(9000, 128)
                hop = (socket.IPPROTO_IPV6, socket.IPV6_HOPLIMIT, struct.pack("=i", 255))
                if flags or source != ("fe80::a", 5353, 0, index) or hop not in meta:
                    continue
                seen.update(mdns_records(Parser(msg), child))
                if seen == {12, 33, 28}:
                    return
    raise RuntimeError("백본 mDNS 재발견")


def services(call, query, child, router):
    """! @brief 별도 서비스 등록과 UDP 시험은 Linux 조명이 없는 경우에만 진행합니다."""
    call("srp client autostart enable")
    call("srp client host name " + HOST)
    call("srp client host address auto")
    call(f"srp client service add {INSTANCE} {SERVICE} {PORT}")
    wait_for(lambda: call("srp client host state"), [b"Registered"], "SRP 호스트")
    service = call("srp client service")
    require(len(service) == 1 and b"state:Registered" in service[0], "SRP 서비스")
    zone = SERVICE + ".default.service.arpa."
    check_registration(query("srp", "server", "service"), call("dns browse " + zone),
                       call(f"dns servicehost {INSTANCE} {zone}"), child)
    mdns(child)
    exchange(call, child, router)
    return {"icmp6_from_child": 2, "udp_5540_roundtrip": True, "srp": "Registered",
            "thread_dns_sd": True, "backbone_mdns": ["PTR", "SRV", "AAAA"], "matter_commissioning": "NOT_RUN"}


def routed(proc, child, trial):
    """! @brief 별도 네트워크 공간의 조명에 루프백과 Thread 외의 인터페이스가 없음을 대조합니다."""
    def inspect():
        """! @brief 프로세스가 소유한 가상 인터페이스의 주소와 양방향 누계만 사용합니다."""
        links = json.loads(subprocess.check_output(namespace(proc) + ["ip", "-j", "-s", "link", "show"],
                                                   stderr=subprocess.DEVNULL, timeout=4))
        require({row["ifname"] for row in links} == {"lo", "wpan1"}, "조명 통신 경로")
        interface = next(row for row in links if row["ifname"] == "wpan1")
        counters = interface["stats64"]
        return interface["ifindex"], counters["rx"]["packets"], counters["tx"]["packets"]

    local = json.loads(subprocess.check_output(namespace(proc) + ["ip", "-6", "-j", "addr", "show", "dev", "wpan1"],
                                              stderr=subprocess.DEVNULL, timeout=4))
    known = {ipaddress.IPv6Address(row["local"]) for row in local[0]["addr_info"]}
    require(child in known and all(not ip.is_loopback and not ip.is_unspecified for ip in known), "조명 OMR")
    with Path("/tmp/wpan1.addresses").open("x", encoding="ascii") as stream:
        for address in known:
            stream.write(str(address) + "\n")
    ping_child(child)
    index, rx, tx = inspect()
    result = trial(namespace(proc) + ["./matter/out/linux-x64-light/chip-lighting-app", "--interface-id", str(index)])
    after, received, sent = inspect()
    require(after == index and received > rx and sent > tx, "조명 Thread 송수신")
    return dict(result, child_interfaces=["lo", "wpan1"], received_packets=received - rx, sent_packets=sent - tx,
                case_peer_on_wpan1=True, automatic_discovery=True, ble_commissioning="NOT_RUN")


def namespace(proc):
    """! @brief 이 시험에서 시작한 자식의 네트워크 공간만 사용합니다."""
    require(proc.poll() is None and os.readlink(f"/proc/{proc.pid}/ns/net") != os.readlink("/proc/self/ns/net"),
            "자식 네트워크 분리")
    return ["nsenter", "-t", str(proc.pid), "-n", "--"]


def stop(proc):
    """! @brief 종료 요청을 처리하지 못한 경우에도 가상 프로세스를 회수합니다."""
    if proc.poll() is None:
        proc.terminate()
        try:
            proc.wait(timeout=3)
        except subprocess.TimeoutExpired:
            proc.kill()
            proc.wait(timeout=3)


def peer(stack, with_light):
    """! @brief 조명 시험에서만 두 번째 가상 RCP와 분리된 POSIX Thread 인터페이스를 사용합니다."""
    if not with_light:
        args = [Path.cwd() / "otpeer/examples/apps/cli/ot-cli-ftd", "2"]
    else:
        import tty

        master, slave = os.openpty()
        stack.callback(os.close, master)
        stack.callback(os.close, slave)
        tty.setraw(slave)
        port = os.ttyname(slave)
        require(port.startswith("/dev/pts/"), "두 번째 가상 포트")
        rcp = subprocess.Popen([Path.cwd() / "otbuild/examples/apps/ncp/ot-rcp", "2"], cwd="/tmp",
                               stdin=master, stdout=master, stderr=subprocess.DEVNULL)
        stack.callback(stop, rcp)
        url = f"spinel+hdlc+uart://{port}?uart-baudrate=1000000&uart-flow-control"
        args = ["unshare", "--net", "stdbuf", "-o0", Path.cwd() / "otapp/src/posix/ot-cli", "-I", "wpan1", url]
    proc = stack.enter_context(subprocess.Popen(args, bufsize=0, cwd="/tmp", stdin=subprocess.PIPE,
                                                stdout=subprocess.PIPE, stderr=subprocess.DEVNULL))
    stack.callback(stop, proc)
    if with_light:
        require(command(proc, b"state", "POSIX 초기 상태") == [b"disabled"], "POSIX 초기 역할")
        subprocess.run(namespace(proc) + ["ip", "link", "set", "lo", "up"], check=True, timeout=4,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return proc


def join(proc, query, trial):
    """! @brief 새로 만든 시험 데이터셋을 파이프로 전달하고 연결과 재발견을 확인합니다."""
    def call(text):
        """! @brief 장치 식별 정보나 주소를 오류 문구에 포함하지 않습니다."""
        return command(proc, text.encode(), text.split()[0])

    require(any(line.startswith(b"OPENTHREAD/0fe68ff;") for line in call("version")), "가상 노드 버전")
    call("mode rn")
    dataset = query("dataset", "active", "-x")
    require(len(dataset) == 1 and re.fullmatch(rb"(?:[a-fA-F0-9]{2}){32,254}", dataset[0]), "시험망 설정")
    command(proc, b"dataset set active " + dataset.pop(), "자식 설정")
    call("ifconfig up")
    call("thread start")
    wait_for(lambda: call("state"), [b"child"], "가상 자식 가입")
    partition = call("partitionid")
    require(len(partition) == 1 and partition[0].isdigit() and partition == query("partitionid"), "망 파티션")
    wait_for(lambda: query("srp", "server", "state"), [b"running"], "SRP 서버 준비")
    prefix = query("br", "omrprefix", "favored")
    rows = json.loads(subprocess.check_output(["ip", "-6", "-j", "addr", "show", "dev", "wpan0"],
                                              stderr=subprocess.DEVNULL, timeout=3))
    require(len(prefix) == len(rows) == 1, "OMR 설정")
    child, router = addresses(prefix[0], [row.decode() for row in call("ipaddr")],
                              [row["local"] for row in rows[0]["addr_info"]])
    result = routed(proc, child, trial) if trial else services(call, query, child, router)
    require(call("state") == [b"child"] and query("state") == [b"leader"]
            and query("partitionid") == partition == call("partitionid"), "경로 확인 후 역할")
    call("thread stop")
    call("ifconfig down")
    require(call("state") == [b"disabled"], "자식 종료")
    return {"child_roles": ["child", "disabled"], "same_partition": True, "omr_route": "wpan0",
            "icmp6_to_child": 2, **result}


def verify(query, trial=None):
    """! @brief 격리된 시험망에만 두 번째 시뮬레이터를 추가하고 종료 시 회수합니다."""
    require(os.getpid() == 1 and os.geteuid() == 0 and
            {name for _, name in socket.if_nameindex()} == {"lo", "eth0", "peer0", "wpan0"}, "격리된 Thread 시험망")
    mapping = Path("/proc/self/uid_map").read_text().split()
    require(len(mapping) == 3 and mapping[0] == "0" and int(mapping[1]) != 0 and mapping[2] == "1",
            "일반 사용자 매핑")
    try:
        with ExitStack() as stack:
            return join(peer(stack, trial is not None), query, trial)
    except RuntimeError:
        raise
    except Exception as exc:
        raise RuntimeError("가상 Thread 검사 중단 " + type(exc).__name__) from None
