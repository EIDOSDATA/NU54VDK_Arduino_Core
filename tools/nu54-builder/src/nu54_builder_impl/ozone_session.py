"""Open the selected board's last successful upload in the user's Ozone installation."""
from __future__ import annotations

from collections.abc import Callable
from contextlib import nullcontext
from pathlib import Path
import subprocess
import tempfile

from . import ozone_project
from .arduino_debug import select_target
from .common import AdapterError
from .debug_server import probe_server
from .dk_upload import DkTarget
from .environment import tool_environment
from .locking import probe_lock
from .upload import discover_upload_boards, flash_environment
from .upload_receipt import uploaded_elf


def _select_ozone_target(platform_root: Path, target_sha256: str | None):
    executable = ozone_project.find_ozone()
    tools = tool_environment(platform_root)
    environment = flash_environment(tools, "pyocd")
    environment["NUCODE_ALLOW_JLINK_BACKEND"] = "1"
    boards = discover_upload_boards(tools, environment, nordic_only=False)
    target = select_target(boards, target_sha256, tools["toolchain_root"])
    if target is None:
        raise AdapterError("[NU54:E_DEBUG_CANCELLED] Ozone에서 열 보드 선택을 취소했습니다.")

    return executable, tools, environment, target


def choose_ozone_target(platform_root: Path, target_sha256: str | None = None) -> DkTarget:
    """Complete install preflight and any interactive selection in the IDE-owned launcher."""
    _, _, _, target = _select_ozone_target(platform_root, target_sha256)
    return target


def open_ozone_session(
    platform_root: Path, target_sha256: str | None = None, *, target_backend: str | None = None,
    on_started: Callable[[], None] | None = None,
) -> None:
    """Own the project, exact probe lock and optional SDK server until this Ozone exits."""
    executable, tools, environment, target = _select_ozone_target(platform_root, target_sha256)
    if target_backend is not None and target.backend != target_backend:
        raise AdapterError("[NU54:E_PROBE_BACKEND] 준비한 보드의 프로브 종류가 바뀌었습니다. 다시 선택하세요.")
    with probe_lock(target.identity, timeout_seconds=0):
        current = discover_upload_boards(tools, environment, nordic_only=False).get(target.identity)
        if current is None or current.backend != target.backend:
            raise AdapterError("[NU54:E_PROBE_NOT_FOUND] 선택한 보드의 USB 연결이 바뀌었습니다. 다시 선택하세요.")
        # uploaded_elf verifies the receipt and the retained ELF under the same lock as upload.
        elf = uploaded_elf(current)
        if current.backend == "CMSIS-DAP":
            transport = probe_server(tools, environment, current, persist=True)
        elif current.backend == "J-Link":
            transport = nullcontext(None)  # Ozone owns this USB probe directly.
        else:
            raise AdapterError("[NU54:E_PROBE_BACKEND] Ozone에서 지원하는 온보드 프로브가 아닙니다.")

        with tempfile.TemporaryDirectory(prefix="nu54-ozone-") as folder, transport as port:
            project = ozone_project.write_project(Path(folder), current, elf, gdb_port=port)
            process = ozone_project.launch_ozone(executable, project)
            try:
                if on_started is not None:
                    on_started()
                code = process.wait()
            finally:
                # A failed handoff or interrupted owner must not leave Ozone holding a released probe.
                if process.poll() is None:
                    process.terminate()
                    try:
                        process.wait(timeout=5)
                    except subprocess.TimeoutExpired:
                        process.kill()
                        process.wait()
            if code != 0:
                raise AdapterError(f"[NU54:E_OZONE_EXIT] Ozone이 종료 코드 {code}로 끝났습니다.")
