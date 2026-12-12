"""! @brief Arduino IDE의 Cortex-Debug를 마지막 업로드 ELF와 물리 보드 한 대에 연결합니다. """
from __future__ import annotations

from pathlib import Path
import select
import socket

from .board_aliases import alias_key
from .common import AdapterError, file_sha256
from .debug_server import probe_server
from .dk_picker import show_debug_retry, show_dk_picker
from .dk_upload import DkTarget
from .environment import tool_environment
from .locking import probe_lock
from .upload import discover_upload_boards, flash_environment, probe_id_sha256
from .upload_receipt import (
    clear_debug_retry, consume_debug_retry, debug_attempt, debug_symbols_session, prepare_selected_elf,
    read_debug_retry, uploaded_elf,
)


def select_target(boards: dict[str, DkTarget], digest: str | None, toolchain: Path) -> DkTarget | None:
    if not boards:
        raise AdapterError("[NU54:E_PROBE_NOT_FOUND] 디버그할 Nordic DK 또는 NU54VDK를 USB에 연결하세요.")
    if digest is not None:
        matches = [board for board in boards.values() if probe_id_sha256(board.identity) == digest.lower()]
        if len(matches) != 1:
            raise AdapterError("[NU54:E_PROBE_SHA256] 지정한 SHA-256과 일치하는 디버그 보드가 없습니다.")
        return matches[0]
    if len(boards) == 1:
        return next(iter(boards.values()))
    options = sorted(boards.values(), key=lambda board: (board.display_port, board.identity))
    chosen = show_dk_picker(options, None, toolchain_root=toolchain, debug=True)
    if not chosen:
        return None
    if len(chosen) != 1 or chosen[0] not in boards:
        raise AdapterError("[NU54:E_PROBE_AMBIGUOUS] 연결된 보드 한 대를 선택하세요.")
    return boards[chosen[0]]


def relay_session(client: socket.socket, backend: socket.socket) -> None:
    """Forward GDB remote packets and interrupts unchanged until either party closes."""
    peers = {client: backend, backend: client}
    while True:
        readable, _, _ = select.select(list(peers), [], [])
        for source in readable:
            payload = source.recv(65536)
            if not payload:
                return
            peers[source].sendall(payload)


def debug_session(platform_root: Path, elf: Path, port: int, target_sha256: str | None = None) -> None:
    if not 0 < port <= 65535:
        raise AdapterError("[NU54:E_DEBUG_SERVER] GDB용 로컬 포트가 올바르지 않습니다.")
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as listener, debug_attempt(elf):
        try:
            listener.bind(("127.0.0.1", port))
            listener.listen(1)
        except OSError as error:
            raise AdapterError("[NU54:E_DEBUG_SERVER] IDE가 지정한 로컬 GDB 포트를 열 수 없습니다.") from error
        # Cortex-Debug 1.5.1 gives its server 10 s to start. The loopback socket can
        # queue GDB immediately while the user chooses a board. No probe is open yet.
        print(f"GDB server started on port {port}", flush=True)
        try:
            initial_digest = file_sha256(elf)
        except OSError as error:
            raise AdapterError("[NU54:E_DEBUG_IMAGE] 이 스케치의 디버그 ELF가 없습니다. Arduino IDE에서 먼저 검증(Verify)하세요.") from error
        tools = tool_environment(platform_root)
        env = flash_environment(tools, "pyocd")
        env["NUCODE_ALLOW_JLINK_BACKEND"] = "1"
        boards = discover_upload_boards(tools, env, nordic_only=False)
        retry = read_debug_retry(elf)
        if retry is None:
            target = select_target(boards, target_sha256, tools["toolchain_root"])
            if target is None:
                raise AdapterError("[NU54:E_DEBUG_CANCELLED] 디버그 보드 선택을 취소했습니다.")
        else:
            target = next((item for item in boards.values() if alias_key(item) == retry["target"]), None)
            if target is None or (target_sha256 and probe_id_sha256(target.identity) != target_sha256.lower()):
                clear_debug_retry(elf, retry)
                raise AdapterError("[NU54:E_PROBE_NOT_FOUND] 준비한 심볼의 보드가 연결되지 않았습니다. "
                                   "다시 연결하거나 디버그를 다시 눌러 다른 보드를 선택하세요.")
        with probe_lock(target.identity):
            current = discover_upload_boards(tools, env, nordic_only=False).get(target.identity)
            if current is None or current.backend != target.backend:
                if retry is not None:
                    clear_debug_retry(elf, retry)
                raise AdapterError("[NU54:E_PROBE_NOT_FOUND] 선택한 보드의 USB 연결이 바뀌었습니다. 다시 선택하세요.")
            if retry is not None:
                consume_debug_retry(target, elf, retry, initial_digest)
            if retry is None and file_sha256(uploaded_elf(target)) != initial_digest:
                prepare_selected_elf(target, elf, initial_digest=initial_digest)
            else:
                with debug_symbols_session(elf, initial_digest):
                    serve_client(listener, tools, env, target, initial_digest)
                return
        # A fresh GDB and objdump must load the selected ELF. Release all locks
        # before showing the restart instruction. This launch never opened SWD.
        show_debug_retry(target, tools["toolchain_root"])
        raise AdapterError("[NU54:I_DEBUG_RESTART] 선택한 보드의 ELF를 열려면 디버그 버튼을 한 번 더 누르세요.")


def serve_client(listener, tools, environment, target, digest):
    try:
        # Do not attach to hardware until the IDE actually has a debug client.
        listener.settimeout(30)
        client, _ = listener.accept()
        with client, probe_server(tools, environment, target) as backend_port:
            print(f"[NU54] {target.backend} · ELF SHA-256 {digest}", flush=True)
            with socket.create_connection(("127.0.0.1", backend_port), timeout=5) as backend:
                backend.settimeout(None)
                relay_session(client, backend)
    except ConnectionResetError:
        return
    except OSError as error:
        raise AdapterError(f"[NU54:E_DEBUG_SERVER] GDB 연결이 끊겼습니다 ({type(error).__name__}).") from error
