#!/usr/bin/env python3
"""! @brief WSL2 안의 일회용 네트워크에서 IPv6·mDNS·TUN 데이터 경로만 시험합니다.
@details 기존 인터페이스, 방화벽, 라우팅과 USB를 변경하지 않습니다. 실제 BLE와 Thread는 대상이 아닙니다.
"""
from __future__ import annotations

import ctypes
import json
import os
from pathlib import Path
import select
import socket
import struct
import subprocess
import sys


def check(condition, stage):
    """! @brief 환경이 맞지 않거나 패킷이 다르면 즉시 중단합니다."""
    if not condition:
        raise ValueError(stage)


def command(*args):
    """! @brief 새 네트워크 네임스페이스에서만 고정된 도구를 호출합니다."""
    subprocess.run(args, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                   check=True, timeout=6, env={"PATH": "/usr/sbin:/usr/bin:/sbin:/bin", "LC_ALL": "C"})


def isolate():
    """! @brief 기존 망과 분리된 뒤 루프백 하나만 남았는지 확인합니다."""
    check(os.geteuid() == 0 and "microsoft" in os.uname().release.lower(), "WSL2 실행 환경")
    mapping = Path("/proc/self/uid_map").read_text().split()
    check(len(mapping) == 3 and mapping[0] == "0" and int(mapping[1]) != 0 and mapping[2] == "1",
          "일반 사용자 매핑")
    before = os.stat("/proc/self/ns/net").st_ino
    check(ctypes.CDLL(None).unshare(0x40000000) == 0, "새 네트워크 네임스페이스")
    check(before != os.stat("/proc/self/ns/net").st_ino and socket.if_nameindex() == [(1, "lo")],
          "네트워크 분리")
    command("ip", "link", "set", "lo", "up")


def multicast():
    """! @brief 서로 다른 가상 링크에서 Matter DNS-SD 질의와 모의 PTR 응답을 교환합니다."""
    command("ip", "link", "add", "left", "type", "veth", "peer", "name", "right")
    for index, link in enumerate(("left", "right"), 1):
        command("ip", "link", "set", link, "up")
        command("ip", "-6", "addr", "add", f"fe80::{index}/64", "dev", link, "nodad")
    service = b"\x07_matter\x04_tcp\x05local\x00"
    query = struct.pack("!6H", 0, 0, 1, 0, 0, 0) + service + struct.pack("!HH", 12, 1)
    target = b"\x04test" + service
    response = (struct.pack("!6H", 0, 0x8400, 0, 1, 0, 0) + service +
                struct.pack("!HHIH", 12, 1, 10, len(target)) + target)
    group = "ff02::fb"
    for source, dest, message in (("left", "right", query), ("right", "left", response)):
        src = socket.if_nametoindex(source)
        dst = socket.if_nametoindex(dest)
        with socket.socket(socket.AF_INET6, socket.SOCK_DGRAM) as rx, \
                socket.socket(socket.AF_INET6, socket.SOCK_DGRAM) as tx:
            for sock, link in ((rx, dest), (tx, source)):
                sock.setsockopt(socket.SOL_SOCKET, socket.SO_BINDTODEVICE, link.encode() + b"\x00")
                sock.bind(("::", 5353))
            rx.settimeout(3)
            rx.setsockopt(socket.IPPROTO_IPV6, socket.IPV6_JOIN_GROUP,
                          socket.inet_pton(socket.AF_INET6, group) + struct.pack("=I", dst))
            tx.setsockopt(socket.IPPROTO_IPV6, socket.IPV6_MULTICAST_IF, src)
            tx.setsockopt(socket.IPPROTO_IPV6, socket.IPV6_MULTICAST_LOOP, 0)
            tx.setsockopt(socket.IPPROTO_IPV6, socket.IPV6_MULTICAST_HOPS, 255)
            tx.sendto(message, (group, 5353, 0, src))
            data, peer = rx.recvfrom(1024)
            check(data == message and peer[1] == 5353 and peer[3] == dst, "mDNS 경로")


def tunnel():
    """! @brief 합성 IPv6 데이터가 지정한 TUN 경로로 실제 전달되는지 확인합니다."""
    import fcntl

    with open("/dev/net/tun", "r+b", buffering=0) as tun:
        fcntl.ioctl(tun, 0x400454CA, struct.pack("16sH", b"m44tun", 0x1001))
        command("ip", "link", "set", "m44tun", "up")
        command("ip", "-6", "addr", "add", "fd44::1/64", "dev", "m44tun", "nodad")
        data = os.urandom(32)
        with socket.socket(socket.AF_INET6, socket.SOCK_DGRAM) as tx:
            tx.sendto(data, ("fd44::2", 5540))
        for _ in range(16):
            if not select.select([tun], [], [], 2)[0]:
                break
            packet = tun.read(2048)
            if (len(packet) == 48 + len(data) and packet[6] == socket.IPPROTO_UDP and
                    packet[24:40] == socket.inet_pton(socket.AF_INET6, "fd44::2") and
                    packet[42:44] == struct.pack("!H", 5540) and packet[48:] == data):
                return
        raise ValueError("IPv6 TUN 전달")


def main():
    """! @brief 진단 종료와 함께 임시 망 전체를 커널이 회수합니다."""
    isolate()
    flag = Path("/proc/sys/net/ipv6/conf/all/forwarding")
    flag.write_text("1\n", encoding="ascii")
    check(flag.read_text().strip() == "1", "분리된 망의 IPv6 전달")
    command("ip6tables", "-t", "filter", "-S")
    multicast()
    tunnel()
    print(json.dumps({"result": "ISOLATED_ONLY", "ipv6_forwarding": True, "ip6tables_filter": True,
                      "mdns_query_reply": True, "tun_ipv6_udp": True, "hardware": "NOT_RUN"}))


if __name__ == "__main__":
    if sys.platform != "linux":
        raise SystemExit("WSL2에서 실행하세요.")
    try:
        main()
    except ValueError as error:
        raise SystemExit(str(error)) from None
    except (OSError, subprocess.SubprocessError) as error:
        raise SystemExit(type(error).__name__) from None
