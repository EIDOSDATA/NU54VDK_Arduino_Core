"""Test Ozone project files and process arguments without launching the vendor software."""
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest import mock

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools/nu54-builder/src"))
from nu54_builder_impl import ozone_project as ozone
from nu54_builder_impl.common import AdapterError
from nu54_builder_impl.dk_upload import DkTarget


class OzoneProjectTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.elf = self.root / '한 글 $(ProjectDir) firmware.elf'
        self.elf.write_bytes(b"\x7fELF exact receipt bytes")
        self.session = self.root / "private session"
        self.session.mkdir(mode=0o700)
        self.jlink = DkTarget("000123456789", "COM7", "J-Link")
        self.dap = DkTarget("aa55" * 8, "COM6", "CMSIS-DAP")

    def test_native_attach_targets_exact_probe_and_does_not_request_programming(self):
        path = ozone.write_project(self.session, self.jlink, self.elf)
        script = path.read_text(encoding="utf-8")
        self.assertIn('Project.SetHostIF("USB", "123456789")', script)
        self.assertIn('Project.SetDevice("nRF54L15_M33")', script)
        self.assertIn('Exec.AddCommandOnOpen("DisableAutoUpdateFW", 1)', script)
        self.assertIn('Exec.AddCommandOnOpen("SuppressGUI = 1", 1)', script)
        self.assertIn('Exec.AddCommandOnOpen("DisableFlashDL", 1)', script)
        self.assertIn('Exec.AddCommandOnOpen("DisableFlashBPs", 1)', script)
        self.assertIn('Debug.SetConnectMode(CM_ATTACH)', script)
        self.assertIn('Project.SetBPType(BP_TYPE_HARD)', script)
        self.assertNotIn('Debug.Download', script)
        self.assertNotIn('Debug.Reset', script)
        self.assertNotIn('GDB_Server', script)
        self.assertNotIn(str(self.root), script)
        self.assertLess(script.index('File.Open("$(ProjectDir)/uploaded.elf")'), script.index('Debug.Start()'))
        self.assertIn("if (_Ready)", script)
        self.assertEqual((self.session / "uploaded.elf").read_bytes(), self.elf.read_bytes())
        if os.name != "nt":
            self.assertEqual(path.stat().st_mode & 0o077, 0)
            self.assertEqual((self.session / "uploaded.elf").stat().st_mode & 0o077, 0)

    def test_cmsis_dap_project_uses_only_worker_loopback_endpoint(self):
        path = ozone.write_project(self.session, self.dap, self.elf, gdb_port=37043)
        script = path.read_text(encoding="utf-8")
        self.assertIn('Project.SetHostIF("GDB_Server", "127.0.0.1:37043")', script)
        self.assertIn('GDB_SERVER_TYPE_OTHER', script)
        self.assertNotIn('Exec.AddCommandOnOpen', script)
        self.assertNotIn('"USB"', script)
        self.assertNotIn(self.dap.identity, script)
        self.assertIn('Debug.SetConnectMode(CM_ATTACH)', script)

    def test_rejects_invalid_transport_without_producing_a_project(self):
        cases = [(self.jlink, 1234), (DkTarget('0', ''), None), (DkTarget('a";', ''), None),
                 (self.dap, None), (self.dap, True), (self.dap, -1), (self.dap, 65536),
                 (DkTarget('123', '', 'unknown'), 5555)]
        for board, port in cases:
            with self.subTest(backend=board.backend, port=port), self.assertRaisesRegex(AdapterError, 'E_OZONE_TARGET'):
                ozone.write_project(self.session, board, self.elf, gdb_port=port)
        self.assertEqual(list(self.session.iterdir()), [])

    def test_ozone_352a_setup_checks_every_call_before_starting(self):
        for target, port in ((self.jlink, None), (self.dap, 37043)):
            with self.subTest(backend=target.backend):
                path = ozone.write_project(self.session, target, self.elf, gdb_port=port)
                script = path.read_text(encoding="utf-8")
                setup, after = script.split("void AfterProjectLoad (void) {")
                self.assertIn("  int Result;\n  _Ready = 1;\n", setup)
                self.assertEqual(setup.count("_Ready = 1;"), 1)
                self.assertNotIn("return;", setup)
                calls = [line.strip() for line in setup.splitlines() if "." in line]
                self.assertTrue(calls)
                for call in calls:
                    self.assertTrue(call.startswith("Result = "), call)
                    self.assertIn(f"  if (_Ready) {{\n    {call}\n    if (Result < 0) {{\n"
                                  "      _Ready = 0;\n    }\n  }", setup)
                self.assertEqual(after.strip(), "if (_Ready) {\n    Debug.Start();\n  }\n}")

    def test_macos_app_bundle_and_explicit_override(self):
        bundle = self.root / "Ozone.app"
        binary = bundle / "Contents/MacOS/Ozone"
        binary.parent.mkdir(parents=True)
        binary.touch(mode=0o700)
        with mock.patch.object(ozone.sys, 'platform', 'darwin'), mock.patch.dict(os.environ, {'NUCODE_OZONE_PATH': str(bundle)}):
            self.assertEqual(ozone.find_ozone(), binary.resolve())
        with (
            mock.patch.dict(os.environ, {'NUCODE_OZONE_PATH': str(self.root / "missing exe")}),
            mock.patch.object(ozone, '_install_candidates', return_value=[binary]) as fallback,
        ):
            with self.assertRaisesRegex(AdapterError, 'E_OZONE_MISSING'):
                ozone.find_ozone()
            fallback.assert_not_called()

    def test_windows_installer_and_linux_distribution_path(self):
        win = self.root / 'Program Files' / 'SEGGER' / 'Ozone_V352a' / 'Ozone.exe'
        win.parent.mkdir(parents=True)
        win.touch(mode=0o700)
        with (
            mock.patch.object(ozone.sys, 'platform', 'win32'),
            mock.patch.dict(os.environ, {'ProgramFiles': str(self.root / 'Program Files')}, clear=True),
        ):
            self.assertEqual(ozone.find_ozone(), win.resolve())
        with (
            mock.patch.object(ozone.sys, 'platform', 'linux'),
            mock.patch.dict(os.environ, {}, clear=True),
            mock.patch.object(ozone.shutil, 'which', side_effect=lambda name: str(win) if name == 'ozone' else None),
        ):
            self.assertEqual(ozone.find_ozone(), win.resolve())

    def test_launch_retains_real_gui_process_and_uses_separate_argv(self):
        exe = self.root / "user Ozone"
        project = self.session / "NU54.jdebug"
        with mock.patch.object(ozone.subprocess, "Popen") as popen:
            self.assertIs(ozone.launch_ozone(exe, project), popen.return_value)
            args, kwargs = popen.call_args
            self.assertEqual(args, ([str(exe), "-project", str(project)],))
            self.assertEqual(kwargs["cwd"], self.session)
            self.assertFalse(kwargs.get("shell", False))
            popen.side_effect = PermissionError("blocked")
            with self.assertRaisesRegex(AdapterError, "E_OZONE_START"):
                ozone.launch_ozone(exe, project)
