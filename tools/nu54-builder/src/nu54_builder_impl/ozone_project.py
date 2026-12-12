"""Locate a user-installed SEGGER Ozone and open an attach-only project."""
from __future__ import annotations

import os
from pathlib import Path
import shutil
import subprocess
import sys

from .common import AdapterError, atomic_write_bytes
from .dk_upload import DkTarget
from .probe_guard import PREOPEN_COMMANDS, canonical_serial


def _install_candidates():
    if sys.platform == "darwin":
        for root in (Path("/Applications"), Path.home() / "Applications"):
            yield root / "Ozone.app"
            yield root / "SEGGER/Ozone.app"
            yield from sorted((root / "SEGGER").glob("Ozone*/Ozone.app"), reverse=True)
    elif sys.platform == "win32":
        for name in ("ProgramW6432", "ProgramFiles", "ProgramFiles(x86)"):
            if folder := os.environ.get(name):
                yield from sorted((Path(folder) / "SEGGER").glob("Ozone*/Ozone.exe"), reverse=True)
    else:
        for name in ("ozone", "Ozone"):
            if found := shutil.which(name):
                yield Path(found)
        root = Path("/opt/SEGGER")
        for pattern in ("ozone/*/Ozone", "ozone/*/ozone", "Ozone*/Ozone"):
            yield from sorted(root.glob(pattern), reverse=True)


def find_ozone() -> Path:
    """An explicit path is authoritative, even when a different version is installed."""
    override = os.environ.get("NUCODE_OZONE_PATH")
    candidates = [Path(override).expanduser()] if override else _install_candidates()
    for path in candidates:
        if not path.is_absolute():
            continue
        if path.suffix.lower() == ".app" and sys.platform == "darwin":
            path = path / "Contents/MacOS/Ozone"
        if sys.platform == "win32" and path.suffix.lower() != ".exe":
            continue
        if path.is_file() and os.access(path, os.X_OK):
            return path.resolve()
    raise AdapterError("[NU54:E_OZONE_MISSING] SEGGER Ozone 실행 파일을 찾을 수 없습니다. "
                       "Ozone을 설치하거나 NUCODE_OZONE_PATH에 실행 파일의 절대 경로를 지정하세요.")


def write_project(directory: Path, target: DkTarget, elf: Path, *, gdb_port: int | None = None) -> Path:
    """Write a fresh private project for a board whose upload receipt is under lock."""
    commands = ['Debug.SetConnectMode(CM_ATTACH)', 'Project.SetDevice("nRF54L15_M33")',
                'Project.SetBPType(BP_TYPE_HARD)']
    if target.backend == "J-Link" and gdb_port is None:
        try:
            serial = canonical_serial(target.identity)
        except ValueError as error:
            raise AdapterError("[NU54:E_OZONE_TARGET] 선택한 J-Link 일련번호가 올바르지 않습니다.") from error
        # UM08025: 1 queues a J-Link command before the library opens the probe.
        commands.extend(f'Exec.AddCommandOnOpen("{cmd}", 1)' for cmd in PREOPEN_COMMANDS)
        commands.extend(['Exec.AddCommandOnOpen("DisableFlashDL", 1)',
                         'Exec.AddCommandOnOpen("DisableFlashBPs", 1)',
                         f'Project.SetHostIF("USB", "{serial}")', 'Project.SetTargetIF("SWD")',
                         'Project.SetTIFSpeed("4 MHz")'])
    elif target.backend == "CMSIS-DAP" and type(gdb_port) is int and 0 < gdb_port < 65536:
        commands.extend([f'Project.SetHostIF("GDB_Server", "127.0.0.1:{gdb_port}")',
                         'Edit.SysVar(VAR_GDB_SERVER_TYPE, GDB_SERVER_TYPE_OTHER)'])
    else:
        raise AdapterError("[NU54:E_OZONE_TARGET] 보드와 Ozone 연결 방식이 일치하지 않습니다.")

    # Do not interpolate host paths or aliases into executable Ozone script. Staging
    # also keeps the DWARF snapshot independent of Ozone and subsequent uploads.
    commands.append('File.Open("$(ProjectDir)/uploaded.elf")')
    # Ozone 3.52a parses each API call as an assignment followed by a separate
    # condition. Latch any failure so Debug.Start cannot run with partial settings.
    script = ["static unsigned int _Ready;", "", "void OnProjectLoad (void) {",
              "  int Result;", "  _Ready = 1;"]
    for command in commands:
        script.extend(["  if (_Ready) {", f"    Result = {command};",
                       "    if (Result < 0) {", "      _Ready = 0;", "    }", "  }"])
    script.extend(["}", "", "void AfterProjectLoad (void) {",
                   "  if (_Ready) {", "    Debug.Start();", "  }", "}", ""])
    project = directory / "NU54.jdebug"
    try:
        atomic_write_bytes(directory / "uploaded.elf", elf.read_bytes())
        atomic_write_bytes(project, "\n".join(script).encode("utf-8"))
    except OSError as error:
        raise AdapterError("[NU54:E_OZONE_PROJECT] 디버그 프로젝트와 ELF를 준비하지 못했습니다. "
                           "임시 폴더의 권한과 여유 공간을 확인하세요.") from error
    return project


def launch_ozone(executable: Path, project: Path) -> subprocess.Popen:
    """The caller owns the actual GUI process and the lifetime of its private project."""
    try:
        return subprocess.Popen([str(executable), "-project", str(project)], cwd=project.parent,
                                stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except OSError as error:
        raise AdapterError("[NU54:E_OZONE_START] Ozone을 시작하지 못했습니다. 설치 및 실행 권한을 확인하세요.") from error
