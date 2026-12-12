"""Keep the last successfully uploaded sketch ELF for each physical debug probe."""
from __future__ import annotations

from contextlib import ExitStack, contextmanager
import hashlib
import json
import os
from pathlib import Path
import re
import sys
import uuid

from .board_aliases import alias_key
from .common import AdapterError, atomic_write_bytes, atomic_write_json, file_sha256
from .debug_paths import sketch_debug_root
from .dk_upload import DkTarget
from .host import core_application_root
from .locking import operating_system_lock


def _directory(target: DkTarget) -> Path:
    return core_application_root() / "debug-images" / alias_key(target)


def invalidate_upload(target: DkTarget) -> None:
    """A write may partially succeed. Invalidate the old receipt before invoking the runner."""
    try:
        (_directory(target) / "upload.json").unlink(missing_ok=True)
    except OSError as error:
        raise AdapterError("[NU54:E_DEBUG_IMAGE] 이전 업로드 기록을 해제할 수 없습니다. 사용자 폴더 권한을 확인하세요.") from error


def remember_upload(target: DkTarget, inputs: dict) -> None:
    """Publish only after runner success, while still holding the build and probe locks."""
    directory = _directory(target)
    expected = inputs["elf_sha256"]
    retained = directory / (expected + ".elf")
    try:
        if not retained.is_file() or file_sha256(retained) != expected:
            content = inputs["elf"].read_bytes()
            if hashlib.sha256(content).hexdigest() != expected:
                raise ValueError("업로드에 사용한 ELF가 빌드 기록과 다릅니다.")
            atomic_write_bytes(retained, content)
        atomic_write_json(directory / "upload.json", {
            "schema": 1, "target": alias_key(target), "hex_sha256": inputs["hex_sha256"], "elf_sha256": expected,
            "upload_id": uuid.uuid4().hex,
        })
    except (ValueError, OSError) as error:
        # The board was programmed. Retrying a whole batch would write it again.
        print(f"[NU54:E_DEBUG_IMAGE] 업로드 완료. 디버그 ELF 기록을 저장하지 못했습니다: {error}", file=sys.stderr)
        return
    try:
        for old in directory.glob("*.elf"):
            if old != retained and re.fullmatch(r"[0-9a-f]{64}\.elf", old.name):
                old.unlink()
    except OSError:
        pass  # Retired symbol cleanup cannot change a completed flash result.


def uploaded_elf(target: DkTarget) -> Path:
    """Resolve by exact backend/UID; the caller holds the probe lock for the debug session."""
    directory = _directory(target)
    try:
        record = json.loads((directory / "upload.json").read_text(encoding="utf-8"))
        if not isinstance(record, dict) or record.get("schema") != 1 or record.get("target") != alias_key(target):
            raise ValueError()
        for field in ("elf_sha256", "hex_sha256"):
            digest = record.get(field)
            if not isinstance(digest, str) or not re.fullmatch(r"[0-9a-f]{64}", digest):
                raise ValueError()
        candidate = directory / (record["elf_sha256"] + ".elf")
        if not candidate.is_file() or file_sha256(candidate) != record["elf_sha256"]:
            raise ValueError()
        return candidate
    except (OSError, ValueError) as error:
        raise AdapterError("[NU54:E_DEBUG_IMAGE] 선택한 보드의 업로드 ELF를 확인할 수 없습니다. "
                           "이 코어로 스케치를 해당 보드에 업로드한 뒤 다시 실행하세요.") from error


_DIGEST = re.compile(r"[0-9a-f]{64}")


def _session_path(elf: Path) -> Path:
    # Accept the build's directory junction/symlink, but never use a caller-supplied
    # filename or external directory as a write target for an IDE retry.
    root = sketch_debug_root()
    actual_root = root.parent.resolve() / root.name
    directory = elf.parent.resolve()
    if (elf.name != "session.elf" or elf.is_symlink() or directory.parent != actual_root
            or not _DIGEST.fullmatch(directory.name) or not directory.is_dir()):
        raise AdapterError("[NU54:E_DEBUG_IMAGE] 이 코어가 관리하는 스케치 디버그 심볼 경로가 아닙니다.")
    return directory / "session.elf"


@contextmanager
def _state_lock(directory: Path):
    with ExitStack() as stack:
        try:
            stack.enter_context(operating_system_lock(directory, timeout_seconds=0))
        except TimeoutError as error:
            raise AdapterError("[NU54:E_DEBUG_IMAGE] 다른 디버그 작업이 이 스케치의 심볼을 사용 중입니다.") from error
        yield


@contextmanager
def debug_attempt(elf: Path):
    """Only one native debug session may choose or consume a board for the current sketch."""
    directory = _session_path(elf).parent
    with _state_lock(directory / "debug-attempt"):
        yield


def _publish_symbols(elf: Path, source: Path, expected: str) -> None:
    try:
        content = source.read_bytes()
        if hashlib.sha256(content).hexdigest() != expected:
            raise AdapterError("[NU54:E_DEBUG_IMAGE] 원본 ELF가 변경되었습니다. 다시 디버그를 시작하세요.")
        atomic_write_bytes(elf, content)
    except OSError as error:
        raise AdapterError("[NU54:E_DEBUG_IMAGE] 스케치 심볼 파일을 준비할 수 없습니다. "
                           "이 스케치를 사용 중인 디버거를 종료하고 디스크 권한·여유 공간을 확인하세요.") from error


def seed_debug_symbols(elf: Path, build_elf: Path, digest: str) -> None:
    """Make a verified sketch debuggable in the IDE even before its first upload.

    These initial symbols only let Cortex-Debug start. Device access still requires
    a verified matching record for the user's selected physical board.
    """
    elf = _session_path(elf)
    retry = _pending(elf)
    if elf.exists() and not (retry and retry.get("awaiting_verify")):
        return
    with _state_lock(elf.parent):
        retry = _pending(elf)
        if retry and retry.get("awaiting_verify"):
            # A Windows GDB held the previous file open. Verify runs after that
            # session exits and a later attach still verifies the exact board receipt.
            board_dir = core_application_root() / "debug-images" / retry["target"]
            receipt = board_dir / "upload.json"
            if not receipt.is_file() or file_sha256(receipt) != retry["receipt_sha256"]:
                elf.with_name("retry.json").unlink()
                raise AdapterError("[NU54:E_DEBUG_IMAGE] 선택한 보드의 업로드가 바뀌었습니다. 디버그에서 다시 선택하세요.")
            _publish_symbols(elf, board_dir / (retry["elf_sha256"] + ".elf"), retry["elf_sha256"])
            del retry["awaiting_verify"]
            atomic_write_json(elf.with_name("retry.json"), retry)
        elif not elf.exists():
            _publish_symbols(elf, build_elf, digest)


def _pending(elf: Path) -> dict | None:
    retry = elf.with_name("retry.json")
    if retry.is_symlink():
        raise AdapterError("[NU54:E_DEBUG_IMAGE] 스케치의 디버그 재시도 기록이 잘못되었습니다.")
    try:
        record = json.loads(retry.read_text(encoding="utf-8"))
        if not isinstance(record, dict) or not all(isinstance(record.get(k), str) and
            _DIGEST.fullmatch(record[k]) for k in ("target", "elf_sha256", "receipt_sha256")):
            raise ValueError()
        if not isinstance(record.get("selection"), str) or not re.fullmatch(r"[0-9a-f]{32}", record["selection"]):
            raise ValueError()
        return record
    except FileNotFoundError:
        return None
    except (ValueError, OSError) as error:
        raise AdapterError("[NU54:E_DEBUG_IMAGE] 스케치의 디버그 재시도 기록을 읽을 수 없습니다.") from error


def read_debug_retry(elf: Path) -> dict | None:
    # The marker is published atomically. The eventual consumer rechecks it under lock.
    retry = _pending(_session_path(elf))
    if retry and retry.get("awaiting_verify"):
        raise AdapterError("[NU54:E_DEBUG_IMAGE] 디버그를 종료하고 확인(✓, Verify)을 누른 다음 디버그를 다시 누르세요.")
    return retry


def _windows_open_file(error: OSError | None) -> bool:
    return os.name == "nt" and isinstance(error, PermissionError) and getattr(error, "winerror", None) in (5, 32, 33)


def prepare_selected_elf(target: DkTarget, elf: Path, *, initial_digest: str) -> None:
    """Prepare the selected board's symbols for one retry, without changing its upload history."""
    elf = _session_path(elf)
    with _state_lock(elf.parent):
        if _pending(elf) or file_sha256(elf) != initial_digest:
            raise AdapterError("[NU54:E_DEBUG_IMAGE] 보드 선택 중 세션 심볼이 변경되었습니다. 디버그를 다시 누르세요.")
        retained = uploaded_elf(target)
        retry = {"target": alias_key(target), "elf_sha256": retained.stem,
                 "receipt_sha256": file_sha256(_directory(target) / "upload.json"), "selection": uuid.uuid4().hex}
        try:
            _publish_symbols(elf, retained, retry["elf_sha256"])
        except AdapterError as error:
            if not _windows_open_file(error.__cause__):
                raise
            retry["awaiting_verify"] = True
        try:
            atomic_write_json(elf.with_name("retry.json"), retry)
        except OSError as error:
            raise AdapterError("[NU54:E_DEBUG_IMAGE] 디버그 보드 선택을 저장할 수 없습니다. 사용자 폴더 권한을 확인하세요.") from error
        if retry.get("awaiting_verify"):
            raise AdapterError("[NU54:E_DEBUG_IMAGE] Windows 디버거가 사용 중인 ELF입니다. "
                               "디버그를 종료하고 확인(✓, Verify)을 누른 다음 디버그를 다시 누르세요.")


def clear_debug_retry(elf: Path, retry: dict) -> None:
    elf = _session_path(elf)
    with _state_lock(elf.parent):
        if _pending(elf) == retry:
            elf.with_name("retry.json").unlink()


def consume_debug_retry(target: DkTarget, elf: Path, retry: dict, initial_digest: str) -> None:
    """Consume exactly this selection; reject even an identical image re-upload in between."""
    elf = _session_path(elf)
    with _state_lock(elf.parent):
        if not retry or _pending(elf) != retry:
            raise AdapterError("[NU54:E_DEBUG_IMAGE] 보드 선택 기록이 변경되었습니다. 새 세션을 시작하세요.")
        try:
            retained = uploaded_elf(target)
            if (alias_key(target) != retry["target"] or retained.stem != retry["elf_sha256"]
                    or retry["receipt_sha256"] != file_sha256(_directory(target) / "upload.json")
                    or file_sha256(elf) != initial_digest or initial_digest != retained.stem):
                raise AdapterError("[NU54:E_DEBUG_IMAGE] 보드나 업로드가 변경되었습니다. 디버그에서 다시 선택하세요.")
        finally:
            elf.with_name("retry.json").unlink()


@contextmanager
def debug_symbols_session(elf: Path, initial_digest: str):
    """Keep GDB's symbol generation stable while its selected probe is in use."""
    elf = _session_path(elf)
    with _state_lock(elf.parent):
        if _pending(elf) or file_sha256(elf) != initial_digest:
            raise AdapterError("[NU54:E_DEBUG_IMAGE] IDE 심볼이 변경되었습니다. 디버그를 다시 누르세요.")
        yield
