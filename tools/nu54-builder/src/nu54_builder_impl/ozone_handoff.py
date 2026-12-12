"""Hand the IDE Debug action to an external Ozone without attaching IDE GDB to hardware."""
from __future__ import annotations

import os
from pathlib import Path
import socket
import subprocess
import sys

from .common import AdapterError
from .ozone_session import choose_ozone_target, open_ozone_session
from .upload import probe_id_sha256

_READY = "NU54_OZONE_STARTED"
_PACKET_LIMIT = 4096


def own_session(platform_root: Path, digest: str, backend: str) -> None:
    def confirm_launch():
        print(_READY, flush=True)
        # If the launching IDE exited during startup, unwind the newly opened session.
        if sys.stdin.readline() != "ok\n":
            raise AdapterError("[NU54:E_OZONE_START] IDE가 Ozone 실행 요청을 취소했습니다.")

    open_ozone_session(platform_root, digest, target_backend=backend, on_started=confirm_launch)


def launch_owner(platform_root: Path, target) -> None:
    entry = Path(__file__).resolve().parents[1] / "nu54_builder.py"
    args = [sys.executable, "-I", "-B", "-X", "utf8", str(entry), "ozone-owner",
            "--platform-root", str(platform_root), "--target-sha256", probe_id_sha256(target.identity),
            "--backend", target.backend]
    flags = subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0
    # Cortex-Debug terminates its own server as soon as IDE GDB exits. The owner
    # keeps the selected probe and temporary project until the external GUI exits.
    child = subprocess.Popen(args, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                             encoding="utf-8", errors="replace", start_new_session=os.name != "nt",
                             creationflags=flags)
    with child.stdin, child.stdout:
        for line in child.stdout:
            if line.rstrip("\r\n") == _READY:
                child.stdin.write("ok\n")
                child.stdin.flush()
                return
            print(line.rstrip(), flush=True)
    raise AdapterError(f"[NU54:E_OZONE_START] Ozone 실행 요청을 마치지 못했습니다 (종료 코드 {child.wait()}).")


def handoff_stream(stream, start) -> None:
    """Cortex-Debug requires extended-remote even for a handoff. It has no inferior.

    Only negotiate the local IDE session. No data from this stream ever goes to SWD.
    The board is selected once, before acknowledging that the handoff is complete.
    """
    last = b""
    launched = False
    while char := stream.read(1):
        if char == b"-" and last:
            stream.write(last)
            continue
        if char != b"$":
            continue
        packet = bytearray()
        while (char := stream.read(1)) and char != b"#":
            packet.extend(char)
            if len(packet) > _PACKET_LIMIT:
                raise AdapterError("[NU54:E_OZONE_HANDOFF] IDE 디버그 요청이 너무 큽니다.")
        if not char:
            return
        checksum = f"{sum(packet) & 255:02x}".encode()
        if stream.read(2).lower() != checksum:
            stream.write(b"-")
            continue
        stream.write(b"+")
        cmd = bytes(packet)
        if cmd.startswith(b"qSupported"):
            reply = b"PacketSize=1000"
        elif cmd in (b"!", b"Hg0", b"Hc0", b"Hg-1", b"Hc-1"):
            reply = b"OK"
        elif cmd == b"?":
            if not launched:
                start()
                launched = True
            reply = b"W00"
        elif cmd in (b"qfThreadInfo", b"qsThreadInfo"):
            reply = b"l"
        else:
            reply = b""
        last = b"$" + reply + b"#" + f"{sum(reply) & 255:02x}".encode()
        stream.write(last)


def handoff(platform_root: Path, port: int, target_sha256: str | None = None) -> None:
    def open_selected():
        target = choose_ozone_target(platform_root, target_sha256)
        launch_owner(platform_root, target)
        print("[NU54] Ozone 창에서 디버그하세요. 창을 닫으면 보드 연결을 해제합니다.", flush=True)

    if not 0 < port <= 65535:
        raise AdapterError("[NU54:E_DEBUG_SERVER] IDE 디버그 포트가 올바르지 않습니다.")
    try:
        with socket.socket() as listener:
            if os.name != "nt":
                listener.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            listener.bind(("127.0.0.1", port))
            listener.listen(1)
            listener.settimeout(30)
            print(f"GDB server started on port {port}", flush=True)
            client, _ = listener.accept()
            with client, client.makefile("rwb", buffering=0) as stream:
                client.settimeout(30)
                handoff_stream(stream, open_selected)
    except OSError as error:
        raise AdapterError(f"[NU54:E_OZONE_HANDOFF] IDE 연결을 마치지 못했습니다 ({type(error).__name__}).") from error
