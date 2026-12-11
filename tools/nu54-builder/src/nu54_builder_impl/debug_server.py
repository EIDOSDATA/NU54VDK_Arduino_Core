"""Arduino IDE의 GDB 연결을 선택한 온보드 프로브 하나에만 전달한다."""
from contextlib import contextmanager, redirect_stdout
import hashlib
import ipaddress
import json
import os
from pathlib import Path
import queue
import subprocess
import sys
import threading

WORKER = Path(__file__).resolve()
READY_TIMEOUT = 30
GUARDED_BACKEND = {"J-Link": "J-Link-via-pyOCD", "CMSIS-DAP": "CMSIS-DAP"}


class DebugServerError(RuntimeError):
    """원시 장치 식별자를 포함하지 않는 서버 진단."""


def selected_probe(probes, expected):
    matches = [probe for probe in probes if isinstance(probe.unique_id, str)
               and hashlib.sha256(probe.unique_id.encode()).hexdigest() == expected]
    if len(matches) != 1:
        raise DebugServerError("선택한 온보드 프로브를 확인할 수 없습니다. USB 연결을 확인하세요.")
    return matches[0]


def serve(probe, backend, session_type, server_type, guard_script, ready, lease, *, persist=False):
    expected = os.environ["NUCODE_SELECTED_PROBE_SHA256"]
    options = {
        "target_override": "nrf54l", "connect_mode": "attach", "auto_unlock": False, "chip_erase": "sector",
        "no_config": True, "user_script": str(guard_script), "serve_local_only": True, "gdbserver_port": 0,
        "persist": persist, "semihost_console_type": "off", "enable_swv": False, "resume_on_disconnect": True,
        "cache.read_code_from_elf": False, "cache.enable_memory": False, "cache.enable_register": False,
        "jlink.non_interactive": False, "jlink.power": False, "soft_bkpt_as_hard": True,
    }
    # SDK Session 생성자가 설치본 보호 스크립트를 실행한다. 실제 open은 아래 with에서 일어난다.
    session = session_type(probe, options=options)
    proof = getattr(probe, "_nu54_probe_guard", {})
    if proof.get("backend") != GUARDED_BACKEND[backend] or proof.get("probe_sha256") != expected:
        raise DebugServerError("프로브 보호 스크립트가 선택한 장치와 전송 방식을 확인하지 못했습니다.")
    with session:
        if backend == "J-Link" and proof.get("automatic_firmware_update") != "DISABLED_BEFORE_OPEN":
            raise DebugServerError("J-Link가 열린 시점의 펌웨어 갱신 금지를 확인하지 못했습니다.")
        server = server_type(session, core=0)
        endpoint = server.listen_socket.listener.getsockname()
        if not ipaddress.ip_address(endpoint[0]).is_loopback or endpoint[1] != server.port:
            server.listen_socket.close()
            raise DebugServerError("GDB 소켓의 로컬 주소와 바인딩된 포트를 확인하지 못했습니다.")
        session.gdbservers[0] = server
        server.start()

        def stop_on_eof():
            # IDE가 실행기를 강제 종료하면 OS가 파이프를 닫는다.
            lease.read(1)
            server.stop(wait=False)

        try:
            threading.Thread(target=stop_on_eof, daemon=True).start()
            # SDK 생성자가 listen()을 끝낸 소켓의 실제 바인딩 포트다.
            ready({"port": server.port, "backend": proof["backend"], "probe_sha256": expected})
            server.join()
        finally:
            server.stop()


def worker(backend, *, persist=False):
    control = sys.stdout

    def report(message):
        print(json.dumps(message), file=control, flush=True)

    try:
        with redirect_stdout(sys.stderr):
            from pyocd.core.session import Session
            from pyocd.gdbserver.gdbserver import GDBServer
            expected = os.environ["NUCODE_SELECTED_PROBE_SHA256"]
            if backend == "CMSIS-DAP":
                from pyocd.probe.cmsis_dap_probe import CMSISDAPProbe
                sys.path.insert(0, str(WORKER.parent))
                from nu54vdk_usb import onboard_boards
                probe = selected_probe(CMSISDAPProbe.get_all_connected_probes(), expected)
                if not onboard_boards([probe], ()):
                    raise DebugServerError("NU54VDK 온보드 CMSIS-DAP의 USB 정보를 확인하지 못했습니다.")
            elif backend == "J-Link":
                from pyocd.probe.jlink_probe import JLinkProbe
                probe = selected_probe(JLinkProbe.get_all_connected_probes(), expected)
            else:
                raise DebugServerError("지원하지 않는 디버그 프로브입니다.")
            serve(probe, backend, Session, GDBServer, WORKER.parents[1] / "nu54_pyocd_guard.py",
                  report, sys.stdin.buffer.raw, persist=persist)
    except DebugServerError as error:
        report({"error": str(error)})
        return 1
    except OSError as error:
        report({"error": f"GDB 포트 또는 USB 장치를 열지 못했습니다 ({type(error).__name__}, errno={error.errno})."})
        return 1
    except Exception as error:
        report({"error": f"SDK pyOCD가 장치에 연결하지 못했습니다 ({type(error).__name__}). USB·드라이버를 확인하세요."})
        return 1
    return 0


@contextmanager
def probe_server(tools, environment, target, *, persist=False):
    """호출자가 잡은 probe_lock 안에서 해당 프로브의 검증된 로컬 포트를 제공한다."""
    from .common import AdapterError
    from .host import resolve_toolchain_executable

    if target.backend not in GUARDED_BACKEND:
        raise AdapterError("[NU54:E_DEBUG_SERVER] 지원하지 않는 디버그 프로브입니다.")
    python = resolve_toolchain_executable(tools["toolchain_root"], "python")
    digest = hashlib.sha256(target.identity.encode()).hexdigest()
    jlink = "1" if target.backend == "J-Link" else "0"
    env = dict(environment, NUCODE_SELECTED_PROBE_SHA256=digest,
               NUCODE_ALLOW_JLINK_BACKEND=jlink, NUCODE_REQUIRE_JLINK_BACKEND=jlink)
    command = [str(python), "-I", "-B", "-X", "utf8", str(WORKER), target.backend]
    if persist:
        command.append("--persist")  # Ozone can stop and start debugging inside one window.
    try:
        process = subprocess.Popen(command,
                                   env=env, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    except OSError as error:
        raise AdapterError("[NU54:E_DEBUG_SERVER] 고정 SDK Python을 실행할 수 없습니다.") from error
    try:
        # Windows 익명 파이프에는 select가 지원되지 않는다. 고정 SDK의 상태 한 줄만 읽는다.
        first_line = queue.Queue(maxsize=1)

        def read_ready():
            first_line.put(process.stdout.readline())

        threading.Thread(target=read_ready, daemon=True).start()
        try:
            reply = json.loads(first_line.get(timeout=READY_TIMEOUT))
        except (queue.Empty, ValueError) as error:
            raise AdapterError("[NU54:E_DEBUG_SERVER] SDK GDB 서버의 시작 응답이 없습니다.") from error
        assigned = reply.get("port") if isinstance(reply, dict) else None
        if (type(assigned) is not int or not 0 < assigned <= 65535
                or reply.get("backend") != GUARDED_BACKEND[target.backend] or reply.get("probe_sha256") != digest):
            detail = reply.get("error") if isinstance(reply, dict) else None
            raise AdapterError("[NU54:E_DEBUG_SERVER] " + (detail or "GDB 서버 연결 정보를 확인하지 못했습니다."))
        yield assigned
    finally:
        process.stdin.close()
        try:
            process.wait(timeout=6)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait()
        finally:
            process.stdout.close()


if __name__ == "__main__":
    raise SystemExit(worker(sys.argv[1], persist=sys.argv[2:] == ["--persist"]))
