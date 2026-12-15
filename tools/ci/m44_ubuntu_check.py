#!/usr/bin/env python3
"""! @brief Ubuntu PC의 M44-W01 시험 준비 상태를 표준 라이브러리만 사용해 조회합니다.
@details DK·직렬 포트·Docker 데몬을 열거나 서비스·무선 탐색·설치·망 변경을 시작하지 않습니다.
"""
from __future__ import annotations

import json
import os
from pathlib import Path
import platform
import re
import shutil
import stat
import subprocess
import sys

PACKAGES = (
    "git", "gcc", "g++", "pkg-config", "libssl-dev", "libdbus-1-dev", "libglib2.0-dev",
    "libavahi-client-dev", "ninja-build", "python3-venv", "python3-dev", "python3-pip",
    "unzip", "libgirepository1.0-dev", "libcairo2-dev", "bluez",
)
TOOLS = ("chip-tool", "matter-repl", "otbr-agent", "ot-ctl", "docker", "avahi-browse", "busctl")


def read(path: Path) -> str:
    """! @brief 접근 불가·미지원 상태는 빈 문자열로 처리합니다."""
    try:
        return path.read_text(encoding="ascii").strip()
    except (OSError, UnicodeError):
        return ""


def query(program: str, *args: str) -> str:
    """! @brief 고정한 시스템 도구에서 필요한 속성만 요청하고 원시 출력은 보관하지 않습니다."""
    try:
        result = subprocess.run(["/usr/bin/" + program, *args], stdin=subprocess.DEVNULL,
                                stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                                timeout=5, check=True, text=True, encoding="utf-8",
                                env={"PATH": "/usr/bin:/bin", "LC_ALL": "C"})
        return result.stdout.strip()
    except (OSError, UnicodeError, subprocess.SubprocessError):
        return ""


def adapter_state(names: list[str]) -> str:
    """! @brief 같은 어댑터의 전원과 BLE 중앙 역할을 확인합니다. MAC 주소는 읽지 않습니다."""
    adapters = [name for name in names if re.fullmatch(r"hci[0-9]+", name)]
    if not adapters:
        return "NO_ADAPTER"
    options = ("--system", "--auto-start=no", "--timeout=3s")
    owner = query("busctl", *options, "call", "org.freedesktop.DBus", "/org/freedesktop/DBus",
                  "org.freedesktop.DBus", "GetNameOwner", "s", "org.bluez")
    active = re.fullmatch(r's "(:[0-9]+\.[0-9]+)"', owner)
    if not active:
        return "UNCONFIRMED"
    for name in adapters:
        args = (*options, "get-property", active[1], "/org/bluez/" + name, "org.bluez.Adapter1")
        if query("busctl", *args, "Powered") == "b true":
            roles = query("busctl", *args, "Roles")
            if re.fullmatch(r'as [0-9]+(?: "[a-z-]+")+', roles) and (
                    '"central"' in roles or '"central-peripheral"' in roles):
                return "POWERED_CENTRAL"
    return "UNCONFIRMED"


def multicast_link(root: Path) -> bool:
    """! @brief 사용 가능한 링크 로컬 IPv6 주소와 멀티캐스트가 같은 물리 인터페이스에 있는지 검사합니다."""
    for row in read(root / "proc/net/if_inet6").splitlines():
        fields = row.split()
        if len(fields) != 6 or not re.fullmatch(r"[a-zA-Z0-9_.-]+", fields[5]):
            continue
        address, _, _, scope, status, name = fields
        device = root / "sys/class/net" / name
        if name in (".", "..") or not (device / "device").exists():
            continue
        try:
            flags = int(read(device / "flags"), 16)
            if (scope == "20" and re.fullmatch(r"fe[89ab][a-f0-9]{29}", address)
                    and not int(status, 16) & 0x48 and flags & 0x1001 == 0x1001
                    and read(device / "operstate") == "up"):
                return True
        except ValueError:
            continue
    return False


def missing_packages():
    """! @brief SDK 문서의 패키지 목록과 대조하며 배포판별 대체 이름은 미확인으로 남깁니다."""
    result = query("dpkg-query", "-W", "-f=" + r"${Package} ${db:Status-Status}\n")
    if not result:
        return None
    found = {line.split()[0] for line in result.splitlines() if line.endswith(" installed")}
    return [name for name in PACKAGES if name not in found]


def host(root: Path) -> dict:
    """! @brief 식별자·주소·경로·키가 없는 장비 준비 보고서를 구성합니다."""
    release = read(root / "etc/os-release")
    version = re.search(r'^VERSION_ID="?([0-9]{2}\.[0-9]{2})"?$', release, re.M)
    ubuntu = re.search(r'^ID="?ubuntu"?$', release, re.M)
    machine = platform.machine()
    kernel = platform.release().lower()
    is_wsl = "microsoft" in kernel or "wsl" in kernel
    tun = root / "dev/net/tun"
    try:
        tun_available = stat.S_ISCHR(tun.stat().st_mode)
    except OSError:
        tun_available = False
    names = [p.name for p in (root / "sys/class/bluetooth").glob("hci*")]
    return {
        "schema": 1, "result": "INVENTORY_ONLY",
        "ubuntu": version[1] if ubuntu and version else None,
        "arch": machine if machine in ("x86_64", "aarch64") else "other", "wsl": is_wsl,
        "ble": adapter_state(names), "ipv6_multicast_link": multicast_link(root),
        "tun": tun_available, "ip6table_filter_loaded": (root / "sys/module/ip6table_filter").exists(),
        "ipv6_forwarding": read(root / "proc/sys/net/ipv6/conf/all/forwarding") == "1",
        "tools": {name: bool(shutil.which(name)) for name in TOOLS},
        "missing_reference_packages": missing_packages(),
        "dk_access": "NOT_RUN", "spinel": "NOT_RUN", "commissioning": "NOT_RUN",
    }


def main() -> None:
    """! @brief Ubuntu 사용자가 인자나 관리자 권한 없이 실행합니다."""
    if len(sys.argv) != 1 or sys.platform != "linux":
        raise SystemExit("Ubuntu PC에서 인자 없이 실행하세요.")
    if os.geteuid() == 0:
        raise SystemExit("일반 사용자 계정에서 실행하세요.")
    print(json.dumps(host(Path("/")), indent=2))


if __name__ == "__main__":
    main()
