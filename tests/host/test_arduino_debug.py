"""Verify the native IDE debug session before connecting any physical probe."""
from contextlib import ExitStack, contextmanager
from pathlib import Path
import socket
import subprocess
import sys
import tempfile
import threading
import unittest
from unittest import mock

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools/nu54-builder/src"))
from nu54_builder_impl import arduino_debug as debug
from nu54_builder_impl import debug_paths, upload_receipt
from nu54_builder_impl.common import AdapterError
from nu54_builder_impl.dk_upload import DkTarget


class ArduinoDebugTests(unittest.TestCase):
    jlink = DkTarget("123456789", "COM5")
    dap = DkTarget("5415" + "f" * 28, "COM7", "CMSIS-DAP")

    def test_debug_launcher_uses_utf8_for_both_ide_pipes(self):
        """! @brief Windows 기본 인코딩에서도 두 디버거의 진행 안내와 오류가 UTF-8로 전달되는지 확인합니다. """
        launcher = ROOT / "tools/nu54-builder/gdbserver"
        script = """
import runpy
import sys

for stream in (sys.stdout, sys.stderr):
    stream.reconfigure(encoding="cp949", errors="backslashreplace")
sys.argv = sys.argv[1:]
try:
    runpy.run_path(sys.argv[0], run_name="__main__")
except SystemExit:
    print("확인(✓, Verify)")
    raise
"""
        for frontend, message in (("arduino", "GDB용 로컬 포트"), ("ozone", "IDE 디버그 포트")):
            with self.subTest(frontend=frontend):
                result = subprocess.run(
                    [sys.executable, "-I", "-B", "-c", script, str(launcher),
                     "--platform-root", str(ROOT), "--elf", "session.elf",
                     "--frontend", frontend, "--port", "0"],
                    capture_output=True, timeout=30, check=False,
                )
                self.assertEqual(result.returncode, 2, result.stderr)
                self.assertIn(f"[NU54:E_DEBUG_SERVER] {message}".encode("utf-8"), result.stderr)
                self.assertEqual(result.stdout.strip(), "확인(✓, Verify)".encode("utf-8"))

    def test_selection_requires_one_connected_target(self):
        boards = {b.identity: b for b in (self.jlink, self.dap)}
        with mock.patch.object(debug, "show_dk_picker") as picker:
            self.assertEqual(debug.select_target({self.dap.identity: self.dap}, None, ROOT), self.dap)
            self.assertEqual(debug.select_target(boards, debug.probe_id_sha256(self.jlink.identity), ROOT), self.jlink)
            for available, explicit in [({}, None), (boards, "f" * 64)]:
                with self.assertRaises(AdapterError):
                    debug.select_target(available, explicit, ROOT)
            picker.assert_not_called()
            picker.return_value = []
            self.assertIsNone(debug.select_target(boards, None, ROOT))
            picker.return_value = [self.dap.identity]
            self.assertEqual(debug.select_target(boards, None, ROOT), self.dap)
            self.assertTrue(picker.call_args.kwargs["debug"])
            picker.return_value = list(boards)
            with self.assertRaises(AdapterError):
                debug.select_target(boards, None, ROOT)

    def test_relay_starts_before_selection_and_holds_matching_probe(self):
        for board in (self.jlink, self.dap):
            with self.subTest(backend=board.backend), ExitStack() as st:
                root = Path(st.enter_context(tempfile.TemporaryDirectory()))
                elf = root / "snapshot.elf"
                elf.write_bytes(b"same ELF")
                retained = root / (debug.file_sha256(elf) + ".elf")
                retained.write_bytes(elf.read_bytes())
                tools = {"toolchain_root": root}
                port = self.front_port()
                active = []
                result = []
                errors = []
                def client():
                    try:
                        with socket.create_connection(("127.0.0.1", port), timeout=3) as conn:
                            conn.sendall(b"$qSupported#37")
                            result.append(conn.recv(128))
                    except Exception as error:
                        errors.append(error)

                def discover(*args, **kwargs):
                    if not clients:
                        clients.append(threading.Thread(target=client))
                        clients[0].start()
                    return {board.identity: board}

                @contextmanager
                def lock(uid):
                    active.append(uid)
                    try:
                        yield
                    finally:
                        active.pop()

                @contextmanager
                def backend(tools, env, selected):
                    self.assertEqual(selected, board)
                    self.assertEqual(active, [board.identity])
                    with socket.socket() as server:
                        server.bind(("127.0.0.1", 0))
                        server.listen(1)
                        def exchange():
                            with server.accept()[0] as peer:
                                result.append(peer.recv(128))
                                peer.sendall(b"+$OK#9a")
                        worker = threading.Thread(target=exchange)
                        worker.start()
                        try:
                            yield server.getsockname()[1]
                        finally:
                            worker.join(3)
                        self.assertFalse(worker.is_alive())

                clients = []
                st.enter_context(mock.patch.object(debug, "tool_environment", return_value=tools))
                st.enter_context(mock.patch.object(debug, "flash_environment", return_value={}))
                inventory = st.enter_context(mock.patch.object(debug, "discover_upload_boards", side_effect=discover))
                st.enter_context(mock.patch.object(debug, "probe_lock", side_effect=lock))
                st.enter_context(mock.patch.object(debug, "probe_server", side_effect=backend))
                receipt = st.enter_context(mock.patch.object(debug, "uploaded_elf", return_value=retained))
                st.enter_context(mock.patch.object(debug, "debug_attempt"))
                st.enter_context(mock.patch.object(debug, "read_debug_retry", return_value=None))
                st.enter_context(mock.patch.object(debug, "debug_symbols_session"))
                debug.debug_session(root, elf, port)
                clients[0].join(3)
                self.assertFalse(clients[0].is_alive())
                self.assertEqual(errors, [])
                self.assertEqual(result, [b"$qSupported#37", b"+$OK#9a"])
                self.assertEqual(inventory.call_count, 2)
                receipt.assert_called_once_with(board)
                self.assertFalse(active)

    @staticmethod
    def front_port():
        with socket.socket() as front:
            front.bind(("127.0.0.1", 0))
            return front.getsockname()[1]

    def test_different_images_on_two_boards_prepare_exact_target_for_next_ide_launch(self):
        for retry_case in ("same", "unplugged", "reflashed", "identical_reupload"):
            with self.subTest(retry=retry_case), tempfile.TemporaryDirectory() as tmp, ExitStack() as st:
                root = Path(tmp)
                for module in (upload_receipt, debug_paths):
                    st.enter_context(mock.patch.object(module, "core_application_root", return_value=root))
                sketch = root / "Blink"
                sketch.mkdir()
                fqbn = "nucode:zephyr:nu54dk:feature_set=standard"
                elf = debug_paths.sketch_debug_directory(sketch, fqbn) / "session.elf"
                built = root / "compiled.elf"
                def upload(board, data):
                    built.write_bytes(data)
                    upload_receipt.remember_upload(board, {"elf": built, "elf_sha256": debug.file_sha256(built),
                        "hex_sha256": "a" * 64, "manifest": {"context": {"sketch_root": str(sketch), "fqbn": fqbn}}})
                upload(self.jlink, b"image A")
                upload(self.dap, b"image B")
                elf.parent.mkdir(parents=True, exist_ok=True)
                upload_receipt.seed_debug_symbols(elf, built, debug.file_sha256(built))
                self.assertEqual(elf.read_bytes(), b"image B")
                boards = {t.identity: t for t in (self.jlink, self.dap)}
                st.enter_context(mock.patch.object(debug, "tool_environment", return_value={"toolchain_root": root}))
                st.enter_context(mock.patch.object(debug, "flash_environment", return_value={}))
                inventory = st.enter_context(mock.patch.object(debug, "discover_upload_boards", return_value=boards))
                picker = st.enter_context(mock.patch.object(debug, "show_dk_picker", return_value=[self.jlink.identity]))
                notify = st.enter_context(mock.patch.object(debug, "show_debug_retry"))
                serve = st.enter_context(mock.patch.object(debug, "serve_client"))
                with self.assertRaisesRegex(AdapterError, "I_DEBUG_RESTART"):
                    debug.debug_session(root, elf, self.front_port())
                self.assertEqual(elf.read_bytes(), b"image A")
                notify.assert_called_once_with(self.jlink, root)
                serve.assert_not_called()
                self.assertEqual(upload_receipt.uploaded_elf(self.dap).read_bytes(), b"image B")
                if retry_case == "unplugged":
                    inventory.return_value = {self.dap.identity: self.dap}
                elif retry_case == "reflashed":
                    upload(self.jlink, b"new firmware")
                elif retry_case == "identical_reupload":
                    upload(self.jlink, b"image A")
                if retry_case == "same":
                    debug.debug_session(root, elf, self.front_port())
                    self.assertEqual(serve.call_args.args[3], self.jlink)
                    self.assertEqual(serve.call_args.args[4], debug.file_sha256(upload_receipt.uploaded_elf(self.jlink)))
                else:
                    with self.assertRaises(AdapterError):
                        debug.debug_session(root, elf, self.front_port())
                    serve.assert_not_called()
                self.assertEqual(picker.call_count, 1)
                self.assertIsNone(upload_receipt.read_debug_retry(elf))
