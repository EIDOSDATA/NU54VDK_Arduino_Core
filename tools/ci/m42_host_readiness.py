#!/usr/bin/env python3
"""! @brief Windows와 Ubuntu의 Matter 시험 준비 상태를 읽어 식별자와 자격 증명 없이 출력합니다.
@details 검색·등록·전원 전환·플래시를 실행하지 않습니다. 명령이 없거나 권한이 없으면 미확인으로 둡니다.
"""

from __future__ import annotations

import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys


def read_status(*command: str) -> str | None:
    """! @brief 읽기 전용 조회가 완료된 경우에만 그 결과를 프로세스 안에서 해석합니다."""
    if not shutil.which(command[0]):
        return None
    try:
        result = subprocess.run(command, capture_output=True, timeout=12, check=False,
                                text=True, errors="replace", env=dict(os.environ, LC_ALL="C"))
    except (OSError, subprocess.TimeoutExpired):
        return None
    return result.stdout if result.returncode == 0 else None


def network(text: str | None) -> dict | None:
    """! @brief IP와 인터페이스 이름을 남기지 않고 활성 비루프백 링크를 확인합니다."""
    if text is None:
        return None
    try:
        links = json.loads(text)
        active = [link for link in links
                  if "UP" in link["flags"] and "LOOPBACK" not in link["flags"] and
                  link.get("operstate") == "UP" and "MULTICAST" in link["flags"]]
        return {
            "up_multicast_links": len(active),
            "ipv6_on_any_of_these_links": any(
                address.get("family") == "inet6"
                for link in active for address in link.get("addr_info", [])
            ),
        }
    except (ValueError, TypeError, KeyError, AttributeError):
        return None


def linux_report() -> dict:
    """! @brief 실행 파일의 존재, 소프트웨어 상태, 실제 통신 검증을 구분합니다."""
    bluetooth = read_status("bluetoothctl", "show") or ""
    powered = re.search(r"^\s*Powered:\s*(yes|no)\s*$", bluetooth, re.M)
    le = re.search(r"^\s*Roles:\s*central\s*$", bluetooth, re.M)
    state = (read_status("ot-ctl", "state") or "").splitlines()
    allowed = {"disabled", "detached", "child", "router", "leader"}
    ports = list(Path("/dev").glob("ttyACM[0-9]*"))
    return {
        "scope": "Ubuntu read-only host inventory",
        "in_path": {name: bool(shutil.which(name)) for name in
                    ("chip-tool", "chip-ota-provider-app", "otbr-agent", "ot-ctl", "bluetoothctl", "ip")},
        "bluetooth_powered": powered[1] == "yes" if powered else None,
        "bluez_central_role_advertised": True if le else None,
        "network": network(read_status("ip", "-j", "-6", "address", "show", "up")),
        "tty_acm_count": len(ports),
        "tty_acm_rw_count": sum(os.access(p, os.R_OK | os.W_OK) for p in ports),
        "local_thread_role": next((line.strip() for line in state if line.strip() in allowed), None),
        "ble_pairing": "NOT_RUN", "thread_dataset_access": "NOT_RUN", "rcp_identity": "NOT_RUN",
        "mdns_discovery": "NOT_RUN", "ipv6_round_trip": "NOT_RUN", "ota_install": "NOT_RUN",
    }


def windows_report() -> dict:
    """! @brief Windows의 기본 어댑터 기능과 연결 상태를 식별자 없이 조회합니다."""
    radio = read_status("powershell.exe", "-NoProfile", "-NonInteractive", "-Command", r"""
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Runtime.WindowsRuntime
$type = [Windows.Devices.Bluetooth.BluetoothAdapter,Windows.Devices.Bluetooth,ContentType=WindowsRuntime]
$asTask = [System.WindowsRuntimeSystemExtensions].GetMethods() | Where-Object {
    $_.Name -eq 'AsTask' -and $_.GetParameters().Count -eq 1 -and
    $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncOperation`1'
} | Select-Object -First 1
$task = $asTask.MakeGenericMethod($type).Invoke($null, @($type::GetDefaultAsync()))
if (-not $task.Wait(6000) -or $null -eq $task.Result)
{
    throw 'BluetoothAdapter unavailable'
}
[ordered]@{
    low_energy = $task.Result.IsLowEnergySupported
    central_role = $task.Result.IsCentralRoleSupported
} | ConvertTo-Json -Compress
""")
    try:
        features = json.loads(radio or "{}")
    except ValueError:
        features = {}
    links = read_status("powershell.exe", "-NoProfile", "-NonInteractive", "-Command", r"""
$ErrorActionPreference = 'Stop'
$nic = Get-NetAdapter -Physical | Where-Object Status -eq 'Up'
@(Get-NetIPInterface -AddressFamily IPv6 -ConnectionState Connected |
    Where-Object { $_.InterfaceIndex -in $nic.InterfaceIndex }).Count
""")
    report = {
        "scope": "Windows read-only host inventory",
        "in_path": {name: bool(shutil.which(name)) for name in
                    ("chip-tool", "chip-ota-provider-app", "otbr-agent", "ot-ctl")},
        "connected_ipv6_physical_interfaces": int(links) if links and links.strip().isdecimal() else None,
        "ble_pairing": "NOT_RUN", "thread_dataset_access": "NOT_RUN", "rcp_identity": "NOT_RUN",
        "mdns_discovery": "NOT_RUN", "ipv6_round_trip": "NOT_RUN", "ota_install": "NOT_RUN",
    }
    for name in ("low_energy", "central_role"):
        value = features.get(name) if isinstance(features, dict) else None
        report[name + "_supported"] = value if isinstance(value, bool) else None
    return report


if __name__ == "__main__":
    if sys.platform == "win32":
        inventory = windows_report()
    elif sys.platform.startswith("linux"):
        inventory = linux_report()
    else:
        raise SystemExit("Windows 또는 Linux에서 실행하세요.")
    print(json.dumps(inventory, indent=2))
