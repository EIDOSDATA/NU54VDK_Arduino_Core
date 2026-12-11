"""! @brief Nordic DK의 Arduino 포트와 온보드 J-Link를 USB 장치 단위로 대조합니다. """
from __future__ import annotations

import json
import os
from pathlib import Path
import subprocess
import sys

from .common import AdapterError
from .host import resolve_toolchain_executable
from .probe_guard import canonical_serial, probe_digest


def port_property(value: str | None, name: str) -> str:
    """! @brief 포트를 지정하지 않은 Arduino CLI의 빈 값과 미치환 속성을 처리합니다. """
    return "" if not value or value == "{upload.port." + name + "}" else value


def read_dk_inventory(toolchain_root: Path, environment: dict[str, str]) -> list[dict]:
    """! @brief 번들 nRF Util이 열거한 USB 보드 모델·VCOM을 읽습니다. """
    executable = resolve_toolchain_executable(toolchain_root, "nrfutil")
    try:
        result = subprocess.run(
            [str(executable), "--json", "device", "list"], env=environment, capture_output=True,
            check=True, timeout=20, encoding="utf-8",
        )
        for line in result.stdout.splitlines():
            event = json.loads(line)
            if event.get("type") == "task_end" and event["data"].get("type") == "devices":
                report = event["data"]
                devices = report["data"]["devices"]
                if report["result"] == "success" and isinstance(devices, list) and all(isinstance(d, dict) for d in devices):
                    return devices
    except (OSError, subprocess.SubprocessError, ValueError, TypeError, KeyError, AttributeError):
        pass
    raise AdapterError("[NU54:E_DK_DISCOVERY] nRF Util에서 DK 목록을 읽지 못했습니다. USB 연결과 SDK 설치를 확인하십시오.")


def port_key(address: str) -> str:
    """! @brief 같은 VCOM의 macOS callout/dial-in 이름과 Windows COM 표기를 정규화합니다. """
    if sys.platform == "darwin" and address.startswith("/dev/cu."):
        return "/dev/tty." + address[len("/dev/cu."):]
    if os.name == "nt":
        return address.removeprefix("\\\\.\\").upper()
    return os.path.realpath(address)


def select_dk(devices: list[dict], probes: list[str], *, address: str, vid: str,
              serial: str, explicit: str | None, digest: str | None) -> str:
    """! @brief 선택 포트 또는 유일한 PCA10156을 실제 프로브에 결합하며 실패 시 다른 보드를 선택하지 않습니다. """
    if vid and vid.lower() not in {"0x1366", "1366"}:
        raise AdapterError("[NU54:E_PROBE_BACKEND] 선택한 포트는 SEGGER USB 포트가 아닙니다.")
    selected_port = port_key(address) if address else None
    matches = []
    for device in devices:
        traits = device.get("traits") or {}
        model = device.get("devkit") or {}
        usb = device.get("usb") or {}
        descriptor = (usb.get("device") or {}).get("descriptor") or {}
        if (model.get("boardVersion") != "PCA10156" or traits.get("usb") is not True
                or traits.get("devkit") is not True or traits.get("broken")
                or descriptor.get("idVendor") != 0x1366):
            continue
        if selected_port and not any(
            selected_port == port_key(name)
            for port in device.get("serialPorts") or []
            for name in (port.get("comName"), port.get("path")) if name
        ):
            continue
        try:
            identity = canonical_serial(device.get("serialNumber"))
            if identity != canonical_serial(usb.get("serialNumber")):
                raise ValueError()
        except ValueError:
            raise AdapterError("[NU54:E_PROBE_BACKEND] DK의 USB 일련번호를 확인할 수 없습니다.") from None
        matches.append(identity)
    if not matches:
        raise AdapterError("[NU54:E_PROBE_NOT_FOUND] 연결된 nRF54L15 DK와 포트를 확인하고 도구 > 포트에서 다시 선택하십시오.")
    if len(matches) != 1 or (not address and len(probes) > 1):
        raise AdapterError("[NU54:E_PROBE_AMBIGUOUS] 대상이 여러 개입니다. 도구 > 포트에서 사용할 DK의 VCOM1을 선택하십시오.")
    identity = matches[0]
    if address and not (serial or explicit or digest):
        raise AdapterError("[NU54:E_PROBE_BACKEND] 선택한 포트의 USB 일련번호가 없습니다. 포트를 다시 선택하거나 정확한 프로브를 지정하십시오.")
    try:
        if serial and canonical_serial(serial) != identity:
            raise ValueError()
    except ValueError:
        raise AdapterError("[NU54:E_PROBE_BACKEND] 선택한 포트의 USB 식별 정보가 달라졌습니다. 포트를 다시 선택하십시오.") from None
    if explicit and explicit != identity:
        raise AdapterError("[NU54:E_PROBE_BACKEND] 선택한 포트와 지정한 J-Link가 다릅니다.")
    if digest and probe_digest(identity) != digest:
        raise AdapterError("[NU54:E_PROBE_SHA256] 선택한 포트와 지정한 프로브 해시가 다릅니다.")
    if probes.count(identity) != 1:
        raise AdapterError("[NU54:E_PROBE_NOT_FOUND] 해당 DK의 온보드 J-Link를 찾지 못했습니다. USB와 SEGGER 설치를 확인하십시오.")
    return identity
