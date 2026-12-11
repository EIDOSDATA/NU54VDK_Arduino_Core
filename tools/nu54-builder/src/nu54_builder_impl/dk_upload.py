"""! @brief Nordic DK의 Arduino 포트와 온보드 J-Link를 USB 장치 단위로 대조합니다. """
from __future__ import annotations

from dataclasses import dataclass
import json
import os
from pathlib import Path
import subprocess
import sys

from . import dk_picker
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


def is_nordic_dk(device: dict) -> bool:
    traits = device.get("traits") or {}
    usb = device.get("usb") or {}
    descriptor = (usb.get("device") or {}).get("descriptor") or {}
    return ((device.get("devkit") or {}).get("boardVersion") == "PCA10156"
            and traits.get("usb") is True and traits.get("devkit") is True
            and not traits.get("broken") and descriptor.get("idVendor") == 0x1366)


def dk_identity(device: dict) -> str:
    try:
        identity = canonical_serial(device.get("serialNumber"))
        if identity == canonical_serial(device["usb"].get("serialNumber")):
            return identity
    except ValueError:
        pass
    raise AdapterError("[NU54:E_PROBE_BACKEND] DK의 USB 일련번호를 확인할 수 없습니다.")


@dataclass(frozen=True)
class DkTarget:
    identity: str
    display_port: str
    backend: str = "J-Link"
    ports: tuple[str, ...] = ()


def read_nu54vdks(toolchain_root: Path, environment: dict[str, str]) -> list[dict]:
    python = resolve_toolchain_executable(toolchain_root, "python")
    script = Path(__file__).with_name("nu54vdk_usb.py")
    try:
        result = subprocess.run([str(python), "-I", "-B", str(script)], env=environment,
                                capture_output=True, check=True, timeout=20, encoding="utf-8")
        return json.loads(result.stdout)
    except (OSError, subprocess.SubprocessError, ValueError) as error:
        raise AdapterError("[NU54:E_DK_DISCOVERY] NU54VDK CMSIS-DAP 목록을 읽지 못했습니다. USB와 SDK를 확인하십시오.") from error


def arduino_port(address: str) -> str:
    if sys.platform == "darwin" and address.startswith("/dev/tty."):
        return "/dev/cu." + address[len("/dev/tty."):]
    return address


def connected_dks(devices: list[dict], probes: list[str]) -> dict[str, DkTarget]:
    """One entry per USB board, bound to exactly one discoverable hardware probe."""
    targets = {}
    for device in devices:
        if not is_nordic_dk(device):
            continue
        identity = dk_identity(device)
        if identity in targets or probes.count(identity) != 1:
            raise AdapterError("[NU54:E_PROBE_BACKEND] DK와 온보드 J-Link가 일대일로 대응하지 않습니다. USB 연결을 확인하십시오.")
        vcom1 = next((p.get("comName") or p.get("path") for p in device.get("serialPorts") or []
                      if p.get("vcom") == 1 and (p.get("comName") or p.get("path"))), "")
        targets[identity] = DkTarget(identity, arduino_port(vcom1))
    return targets


def connected_boards(devices: list[dict], probes: list[str], dap_boards, *,
                     nordic_only: bool = False) -> dict[str, DkTarget]:
    targets = connected_dks(devices, probes)
    if not nordic_only:
        for board in dap_boards:
            uid = board["identity"]
            if uid in targets or probes.count(uid) != 1:
                raise AdapterError("[NU54:E_PROBE_BACKEND] NU54VDK와 CMSIS-DAP가 일대일로 대응하지 않습니다.")
            ports = tuple(sorted(arduino_port(port) for port in board["ports"]))
            display = arduino_port(board["uart"]) or ", ".join(ports)
            targets[uid] = DkTarget(uid, display, "CMSIS-DAP", ports)
    return targets


def select_dk(devices: list[dict], probes: list[str], *, address: str, vid: str,
              serial: str, explicit: str | None, digest: str | None) -> str:
    """! @brief 선택 포트 또는 유일한 PCA10156을 실제 프로브에 결합하며 실패 시 다른 보드를 선택하지 않습니다. """
    if vid and vid.lower() not in {"0x1366", "1366"}:
        raise AdapterError("[NU54:E_PROBE_BACKEND] 선택한 포트는 SEGGER USB 포트가 아닙니다.")
    selected_port = port_key(address) if address else None
    matches = []
    for device in devices:
        if not is_nordic_dk(device):
            continue
        if selected_port and not any(
            selected_port == port_key(name)
            for port in device.get("serialPorts") or []
            for name in (port.get("comName"), port.get("path")) if name
        ):
            continue
        matches.append(dk_identity(device))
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

def choose_upload_dks(devices: list[dict], probes: list[str], *, address: str, vid: str,
                      serial: str, toolchain_root: Path | None = None, dap_boards=(),
                      nordic_only: bool = False, snapshot: dict[str, DkTarget] | None = None) -> list[str]:
    """Resolve the current port, then choose among compatible physical boards."""
    candidates = connected_boards(devices, probes, dap_boards, nordic_only=nordic_only)
    if snapshot is not None:
        snapshot.update(candidates)
    current = None
    if nordic_only and dap_boards:
        print("[NU54] 이 TF-M 프로파일은 Nordic nRF54L15 DK 전용입니다. NU54VDK는 선택 목록에서 제외했습니다.", flush=True)
    if address:
        if nordic_only and any(port_key(address) == port_key(port) for b in dap_boards for port in b["ports"]):
            raise AdapterError("[NU54:E_TFM_PROBE] 선택한 NU54VDK는 이 TF-M 프로파일을 지원하지 않습니다.")
        dap = [t for t in candidates.values() if any(port_key(address) == port_key(p) for p in t.ports)]
        if dap:
            if (len(dap) != 1 or vid.lower() not in {"", "0x0d28", "0d28"}
                    or serial.casefold() != dap[0].identity.casefold()):
                raise AdapterError("[NU54:E_PROBE_BACKEND] 선택한 NU54VDK 포트와 USB 식별값을 확인하십시오.")
            current = dap[0].identity
        else:
            current = select_dk(devices, probes, address=address, vid=vid, serial=serial,
                                explicit=None, digest=None)
    if not candidates:
        raise AdapterError("[NU54:E_PROBE_NOT_FOUND] 현재 프로파일에 사용할 NU54VDK 또는 Nordic nRF54L15 DK가 없습니다.")
    if len(candidates) == 1 and len(probes) == 1:
        return list(candidates)
    options = sorted(candidates.values(), key=lambda target: (target.display_port, target.identity))
    selected = dk_picker.show_dk_picker(options, current, toolchain_root=toolchain_root)
    if not selected:
        raise AdapterError("[NU54:E_UPLOAD_CANCELLED] 대상 선택을 취소했습니다. 펌웨어를 기록하지 않았습니다.")
    if len(selected) != len(set(selected)) or not set(selected) <= candidates.keys():
        raise AdapterError("[NU54:E_PROBE_BACKEND] 선택 목록이 변경되었습니다. 업로드 대상을 다시 선택하십시오.")
    return selected
