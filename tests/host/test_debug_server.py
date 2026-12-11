"""Arduino GDB 서버의 프로브 보호, 준비 신호, 연결 종료와 프로세스 정리를 확인한다."""
import hashlib
import io
import os
from pathlib import Path
import queue
import socket
import subprocess
import sys
import tempfile
import threading
import time
from types import SimpleNamespace
import unittest
from unittest import mock

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / "tools/nu54-builder/src"
sys.path.insert(0, str(SOURCE))
from nu54_builder_impl import debug_server, host
from nu54_builder_impl.common import AdapterError
from nu54_builder_impl.dk_upload import DkTarget


# SDK의 상태 프로토콜을 사용하는 실제 자식 프로세스와 TCP 리스너. USB 장치를 열지 않는다.
FAKE_WORKER = """
import json, os, socket, sys
from pathlib import Path
backend = sys.argv[1]
if os.environ.get('EXPECT_PERSIST'):
    assert sys.argv[2:] == ['--persist']
else:
    assert sys.argv[2:] == []
assert os.environ['NUCODE_REQUIRE_JLINK_BACKEND'] == ('1' if backend == 'J-Link' else '0')
assert os.environ['NUCODE_ALLOW_JLINK_BACKEND'] == os.environ['NUCODE_REQUIRE_JLINK_BACKEND']
with socket.socket() as sock:
    sock.bind(('127.0.0.1',0))
    sock.listen()
    selected = 'J-Link-via-pyOCD' if backend == 'J-Link' else 'CMSIS-DAP'
    print(json.dumps({'port':sock.getsockname()[1], 'backend':selected,'probe_sha256':os.environ['NUCODE_SELECTED_PROBE_SHA256']}),flush=True)
    if 'WAIT_FOR_PARENT' in os.environ:
        assert sys.stdin.buffer.read(1) == b''
    else:
        conn, _ = sock.accept()
        conn.close()
Path(__file__).with_suffix('.done').touch()
"""


class DebugServerTests(unittest.TestCase):
    def setUp(self):
        self.probe = SimpleNamespace(unique_id="5415" + "a" * 28)
        self.digest = hashlib.sha256(self.probe.unique_id.encode()).hexdigest()
        self.guard = debug_server.WORKER.parents[1] / "nu54_pyocd_guard.py"

    def test_exact_probe_and_duplicate_rejection(self):
        other = SimpleNamespace(unique_id=self.probe.unique_id[:-1] + "b")
        self.assertIs(debug_server.selected_probe([other, self.probe], self.digest), self.probe)
        for probes in ([other], [self.probe, self.probe], [SimpleNamespace(unique_id=None)]):
            with self.assertRaises(debug_server.DebugServerError):
                debug_server.selected_probe(probes, self.digest)

    def test_checks_backend_and_hash_before_open_and_jlink_guard_after_open(self):
        session = mock.MagicMock()
        session_type = mock.Mock(return_value=session)
        server_type = mock.Mock()
        with mock.patch.dict(os.environ, NUCODE_SELECTED_PROBE_SHA256=self.digest):
            for backend, proof in [("CMSIS-DAP", {}), ("CMSIS-DAP", {"backend": "J-Link-via-pyOCD", "probe_sha256": self.digest}),
                                   ("J-Link", {"backend": "J-Link-via-pyOCD", "probe_sha256": "0" * 64})]:
                self.probe._nu54_probe_guard = proof
                with self.assertRaises(debug_server.DebugServerError):
                    debug_server.serve(self.probe, backend, session_type, server_type, self.guard,
                                       mock.Mock(), io.BytesIO())
            session.__enter__.assert_not_called()
            self.probe._nu54_probe_guard = {"backend":"J-Link-via-pyOCD", "probe_sha256":self.digest}
            with self.assertRaisesRegex(debug_server.DebugServerError, "펌웨어"):
                debug_server.serve(self.probe, "J-Link", session_type, server_type, self.guard,
                                   mock.Mock(), io.BytesIO())
            session.__exit__.assert_called_once()
            server_type.assert_not_called()

    def test_attach_and_listen_options_for_both_backends(self):
        for backend, guarded in debug_server.GUARDED_BACKEND.items():
            with self.subTest(backend=backend), mock.patch.dict(os.environ, NUCODE_SELECTED_PROBE_SHA256=self.digest):
                session = mock.MagicMock()
                session_type = mock.Mock(return_value=session)
                server = mock.Mock(port=50000)
                server.listen_socket.listener.getsockname.return_value = ("127.0.0.1", 50000)
                server_type = mock.Mock(return_value=server)
                ready = mock.Mock()
                self.probe._nu54_probe_guard = {"backend": guarded, "probe_sha256": self.digest,
                                                "automatic_firmware_update": "DISABLED_BEFORE_OPEN"}
                debug_server.serve(self.probe, backend, session_type, server_type, self.guard, ready, io.BytesIO())
                opts = session_type.call_args.kwargs["options"]
                self.assertTrue(self.guard.is_file())
                self.assertEqual((opts["user_script"], opts["target_override"], opts["connect_mode"], opts["chip_erase"]),
                                 (str(self.guard), "nrf54l", "attach", "sector"))
                self.assertEqual((opts["serve_local_only"], opts["gdbserver_port"], opts["auto_unlock"]),
                                 (True, 0, False))
                self.assertEqual((opts["semihost_console_type"], opts["enable_swv"], opts["persist"]), ("off", False, False))
                server_type.assert_called_once_with(session, core=0)
                ready.assert_called_once_with({"port": 50000, "backend": guarded, "probe_sha256": self.digest})
                session.__exit__.assert_called_once()
                if backend == "CMSIS-DAP":
                    debug_server.serve(self.probe, backend, session_type, server_type, self.guard, ready,
                                       io.BytesIO(), persist=True)
                    self.assertIs(session_type.call_args.kwargs["options"]["persist"], True)

    def test_does_not_signal_readiness_until_endpoint_is_live(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "worker.py"
            path.write_text(FAKE_WORKER, encoding="utf-8")
            with (mock.patch.object(debug_server, "WORKER", path),
                  mock.patch.object(host, "resolve_toolchain_executable", return_value=Path(sys.executable))):
                for backend in debug_server.GUARDED_BACKEND:
                    target = DkTarget(self.probe.unique_id, "", backend)
                    with self.subTest(backend=backend):
                        with debug_server.probe_server({"toolchain_root": Path(tmp)}, os.environ, target) as port:
                            socket.create_connection(("127.0.0.1", port), timeout=2).close()
                    self.assertTrue(path.with_suffix(".done").is_file())
                    path.with_suffix(".done").unlink()
                path.write_text('print(\'{"error":"장치를 찾을 수 없습니다."}\')\n', encoding="utf-8")
                with self.assertRaisesRegex(AdapterError, "장치를 찾을 수 없습니다"):
                    with debug_server.probe_server({"toolchain_root": Path(tmp)}, os.environ, target):
                        self.fail("실패한 서버에 연결 시도")

    def test_dynamic_listener_and_cleanup_for_stopped_frontend(self):
        target = DkTarget(self.probe.unique_id, "", "CMSIS-DAP")
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "worker.py"
            path.write_text(FAKE_WORKER, encoding="utf-8")
            with (mock.patch.object(debug_server, "WORKER", path),
                  mock.patch.object(host, "resolve_toolchain_executable", return_value=Path(sys.executable))):
                with debug_server.probe_server({"toolchain_root": Path(tmp)}, dict(os.environ, WAIT_FOR_PARENT="1", EXPECT_PERSIST="1"),
                                              target, persist=True) as port:
                    self.assertGreater(port, 0)
                    socket.create_connection(("127.0.0.1", port), timeout=2).close()
                self.assertTrue(path.with_suffix(".done").is_file())

    def test_os_releases_worker_lease_when_server_process_is_killed(self):
        with tempfile.TemporaryDirectory() as tmp:
            worker = Path(tmp) / "worker.py"
            worker.write_text(FAKE_WORKER, encoding="utf-8")
            code = """
import os, sys
from pathlib import Path
sys.path.insert(0, sys.argv[1])
from nu54_builder_impl import debug_server, host
from nu54_builder_impl.dk_upload import DkTarget
debug_server.WORKER = Path(sys.argv[2])
host.resolve_toolchain_executable = lambda *args: Path(sys.executable)
with debug_server.probe_server({"toolchain_root":Path('.')}, os.environ, DkTarget("test-probe", "", "CMSIS-DAP")) as port:
    print(port, flush=True)
    import time
    time.sleep(30)
"""
            with subprocess.Popen([sys.executable, "-c", code, str(SOURCE), str(worker)],
                                  env=dict(os.environ, WAIT_FOR_PARENT="1"), stdout=subprocess.PIPE) as parent:
                line = queue.Queue()
                threading.Thread(target=lambda: line.put(parent.stdout.readline()), daemon=True).start()
                try:
                    self.assertGreater(int(line.get(timeout=8)), 0)
                finally:
                    parent.kill()
                    parent.wait(timeout=5)
            deadline = time.monotonic() + 5
            while not worker.with_suffix(".done").exists() and time.monotonic() < deadline:
                time.sleep(0.02)
            self.assertTrue(worker.with_suffix(".done").exists())


if __name__ == "__main__":
    unittest.main()
