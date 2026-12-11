"""Stable Arduino debug paths for a build's SDK and sketch."""
from __future__ import annotations

import hashlib
import os
from pathlib import Path
import stat

from .common import AdapterError, is_within, path_key
from .host import core_application_root, resolve_toolchain_executable


def sketch_debug_root() -> Path:
    return core_application_root() / "debug-sketches"


def sketch_debug_directory(sketch: Path, fqbn: str) -> Path:
    # Upload probe and Feature set are menu choices on the same sketch/board.
    board = ":".join(fqbn.split(":")[:3])
    identity = os.path.normcase(path_key(sketch)) + "\0" + board
    return sketch_debug_root() / hashlib.sha256(identity.encode("utf-8")).hexdigest()


def _unbind_directory(alias: Path) -> None:
    """Remove only a link, never the directory it points to or unrelated contents."""
    try:
        info = alias.lstat()
    except FileNotFoundError:
        return
    if stat.S_ISLNK(info.st_mode):
        alias.unlink()
    elif os.name == "nt" and info.st_reparse_tag == stat.IO_REPARSE_TAG_MOUNT_POINT:
        alias.rmdir()
    else:
        raise AdapterError(f"[NU54:E_DEBUG_PATH] 디버그 경로에 다른 파일 또는 폴더가 있습니다: {alias}")


def _bind_directory(alias: Path, target: Path) -> None:
    """Called under the build session lock, including for a reusable SDK cache."""
    try:
        if alias.samefile(target):
            return
    except OSError:
        pass  # Missing, broken or circular links can be safely replaced below.
    _unbind_directory(alias)
    if os.name == "nt":
        # Directory junctions work on local NTFS without Developer Mode or elevation.
        import _winapi
        _winapi.CreateJunction(str(target), str(alias))
    else:
        alias.symlink_to(target, target_is_directory=True)


def prepare_debug_paths(state_root: Path, sketch: Path, fqbn: str, toolchain: Path, compiler: Path) -> None:
    """Expose exact tools on the static paths supported by Arduino's debug configuration."""
    tools_alias = state_root / "debug-tools"
    python_alias = state_root / "debug-python"
    sketch_alias = state_root / "debug-sketch"
    try:
        python = resolve_toolchain_executable(toolchain, "python")
        assert python is not None
        suffix = ".exe" if os.name == "nt" else ""
        paths = [compiler.parent / f"arm-zephyr-eabi-{name}{suffix}" for name in ("gdb", "objdump", "nm")]
        paths.append(python.parent / ("python.exe" if os.name == "nt" else "python3"))
        for executable in paths:
            if not executable.is_file() or not is_within(executable, toolchain) or not os.access(executable, os.X_OK):
                raise AdapterError(f"[NU54:E_DEBUG_TOOLS] 현재 SDK에서 디버그 도구를 확인할 수 없습니다: {executable.name}")
        sketch_directory = sketch_debug_directory(sketch, fqbn)
        sketch_directory.mkdir(parents=True, exist_ok=True)
        _bind_directory(tools_alias, compiler.parent.resolve())
        _bind_directory(python_alias, python.parent.resolve())
        _bind_directory(sketch_alias, sketch_directory.resolve())
    except (AdapterError, OSError):
        # A prior SDK's paths must not survive a failed refresh.
        for alias in (sketch_alias, tools_alias, python_alias):
            _unbind_directory(alias)
        raise
