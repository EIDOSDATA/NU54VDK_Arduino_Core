"""Selected-board routing and the lifetime of the optional Ozone frontend."""
from contextlib import ExitStack, contextmanager
from pathlib import Path
import sys
import tempfile
import unittest
from unittest import mock

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools/nu54-builder/src"))

from nu54_builder_impl import ozone_session as session
from nu54_builder_impl import upload_receipt
from nu54_builder_impl.common import AdapterError, file_sha256
from nu54_builder_impl.dk_upload import DkTarget


class OzoneSessionTests(unittest.TestCase):
    def setUp(self):
        self.stack = ExitStack()
        self.addCleanup(self.stack.close)
        self.root = Path(self.stack.enter_context(tempfile.TemporaryDirectory()))
        self.jlink = DkTarget("123456789", "COM3", "J-Link")
        self.dap = DkTarget("TEST-DAP", "COM4", "CMSIS-DAP")
        self.boards = {board.identity: board for board in (self.jlink, self.dap)}
        self.tools = {"toolchain_root": self.root}
        self.patch(upload_receipt, "core_application_root", return_value=self.root)
        self.find = self.patch(session.ozone_project, "find_ozone", return_value=self.root / "fake-ozone")
        self.sdk = self.patch(session, "tool_environment", return_value=self.tools)
        self.patch(session, "flash_environment", return_value={})
        self.inventory = self.patch(session, "discover_upload_boards", return_value=self.boards)
        self.picker = self.patch(session, "select_target", return_value=self.jlink)
        self.server = self.patch(session, "probe_server", side_effect=lambda *args, **kwargs: self.lease("pyocd", 53913))
        self.lock = self.patch(session, "probe_lock", side_effect=lambda *args, **kw: self.lease("probe"))
        self.active = set()
        self.process = mock.Mock()
        self.process.poll.return_value = 0
        self.launch = self.patch(session.ozone_project, "launch_ozone", return_value=self.process)

    def patch(self, module, name, **kwargs):
        return self.stack.enter_context(mock.patch.object(module, name, **kwargs))

    @contextmanager
    def lease(self, name, value=None):
        self.assertNotIn(name, self.active)
        self.active.add(name)
        try:
            yield value
        finally:
            self.active.remove(name)

    def upload(self, target, data):
        elf = self.root / "sketch.elf"
        elf.write_bytes(data)
        upload_receipt.remember_upload(target, {
            "elf": elf, "elf_sha256": file_sha256(elf), "hex_sha256": "f" * 64,
        })
        return upload_receipt.uploaded_elf(target)

    def test_selected_boards_distinct_symbols_and_owned_frontend(self):
        images = {board: self.upload(board, board.backend.encode()) for board in self.boards.values()}
        for target, port in [(self.jlink, None), (self.dap, 53913)]:
            with self.subTest(backend=target.backend):
                self.picker.return_value = target
                expected = {"probe", "pyocd"} if port else {"probe"}
                def wait_for_ozone():
                    self.assertEqual(self.active, expected)
                    self.assertTrue(self.launch.call_args.args[1].is_file())
                    return 0

                self.process.wait.side_effect = wait_for_ozone
                started = mock.Mock()
                with mock.patch.object(session.ozone_project, "write_project",
                                       wraps=session.ozone_project.write_project) as writer:
                    session.open_ozone_session(self.root, on_started=started)
                    folder, chosen, elf = writer.call_args.args
                    self.assertEqual((chosen, elf, writer.call_args.kwargs["gdb_port"]), (target, images[target], port))
                    self.assertFalse(folder.exists())
                self.assertEqual(self.active, set())
                self.lock.assert_called_with(target.identity, timeout_seconds=0)
                self.assertEqual(self.inventory.call_args.kwargs, {"nordic_only": False})
                self.assertEqual(self.picker.call_args.args, (self.boards, None, self.root))
                started.assert_called_once_with()
                self.process.terminate.assert_not_called()
                if port:
                    self.server.assert_called_once_with(self.tools, {"NUCODE_ALLOW_JLINK_BACKEND": "1"}, target, persist=True)
                else:
                    self.server.assert_not_called()

    def test_handoff_selection_does_not_open_probe_and_worker_rejects_backend_change(self):
        self.assertEqual(session.choose_ozone_target(self.root), self.jlink)
        self.lock.assert_not_called()
        self.picker.return_value = DkTarget(self.jlink.identity, "COM4", "CMSIS-DAP")
        with self.assertRaisesRegex(AdapterError, "E_PROBE_BACKEND"):
            session.open_ozone_session(self.root, "a" * 64, target_backend=self.jlink.backend)
        self.lock.assert_not_called()
        self.server.assert_not_called()
        self.launch.assert_not_called()

    def test_cancel_disconnect_changed_transport_or_missing_receipt_never_opens(self):
        different = DkTarget(self.jlink.identity, self.jlink.display_port, "CMSIS-DAP")
        for selected, rediscovered, code in (
            (None, self.boards, "E_DEBUG_CANCELLED"), (self.jlink, {}, "E_PROBE_NOT_FOUND"),
            (self.jlink, {different.identity: different}, "E_PROBE_NOT_FOUND"),
            (self.jlink, self.boards, "E_DEBUG_IMAGE"),
        ):
            with self.subTest(code=code):
                self.picker.return_value = selected
                self.inventory.side_effect = [self.boards, rediscovered]
                with self.assertRaisesRegex(AdapterError, code):
                    session.open_ozone_session(self.root)
                self.launch.assert_not_called()
                self.server.assert_not_called()
                self.assertFalse(self.active)

    def test_failed_spawn_or_callback_releases_probe_and_server(self):
        self.picker.return_value = self.dap
        self.upload(self.dap, b"dap")
        self.launch.side_effect = AdapterError("launch failed")
        with self.assertRaisesRegex(AdapterError, "launch failed"):
            session.open_ozone_session(self.root)
        self.assertFalse(self.active)
        self.launch.side_effect = None
        self.process.poll.return_value = None
        self.process.wait.return_value = 0
        with self.assertRaises(BrokenPipeError):
            session.open_ozone_session(self.root, on_started=mock.Mock(side_effect=BrokenPipeError))
        self.process.terminate.assert_called_once_with()
        self.process.wait.assert_called_once_with(timeout=5)
        self.assertFalse(self.active)

    def test_absent_install_stops_before_discovery(self):
        self.find.side_effect = AdapterError("Ozone 미설치")
        with self.assertRaisesRegex(AdapterError, "Ozone"):
            session.open_ozone_session(self.root)
        self.sdk.assert_not_called()
        self.inventory.assert_not_called()
        self.launch.assert_not_called()
