"""Exercise the sketch and tool paths consumed by Arduino's static Debug properties."""
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest import mock

from test_m8_flash import MODULE


D = MODULE.implementation.debug_paths
ROOT = Path(__file__).resolve().parents[2]


class NativeDebugPathTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.state = self.root / "Arduino 빌드"
        self.state.mkdir()
        self.sketch = self.root / "user" / "Blink"
        self.sketch.mkdir(parents=True)
        self.sdk = self.root / "relocated SDK"
        self.bin = self.sdk / "gnu" / "arm-zephyr-eabi" / "bin"
        self.bin.mkdir(parents=True)
        self.suffix = ".exe" if os.name == "nt" else ""
        self.compiler = self.bin / ("arm-zephyr-eabi-g++" + self.suffix)
        self.gdb = self.bin / ("arm-zephyr-eabi-gdb" + self.suffix)
        for path in [self.compiler, self.gdb, self.bin / ("arm-zephyr-eabi-nm" + self.suffix),
                     self.bin / ("arm-zephyr-eabi-objdump" + self.suffix)]:
            path.touch()
            path.chmod(0o755)
        patch = mock.patch.object(D, "core_application_root", return_value=self.root / "user data")
        patch.start()
        self.addCleanup(patch.stop)

    def prepare(self, state, sketch=None, menu="standard"):
        D.prepare_debug_paths(state, sketch or self.sketch, "nucode:zephyr:nu54dk:feature_set=" + menu,
                              self.sdk, self.compiler)

    def test_cold_warm_and_new_build_share_exact_sketch_symbols_and_tools(self):
        self.prepare(self.state)
        self.assertFalse(os.path.lexists(self.state / "debug-python"))
        self.assertTrue((self.state / "debug-tools" / self.gdb.name).samefile(self.gdb))
        uploaded = self.state / "debug-sketch" / "session.elf"
        self.assertFalse(uploaded.exists())
        uploaded.write_bytes(b"last successful upload")
        self.prepare(self.state)   # Warm build.
        alternate = self.root / "second build"
        alternate.mkdir()
        self.prepare(alternate, menu="ble")
        self.assertTrue((alternate / "debug-sketch" / "session.elf").samefile(uploaded))
        other = self.root / "other" / self.sketch.name
        other.mkdir(parents=True)
        self.prepare(alternate, sketch=other)
        self.assertFalse((alternate / "debug-sketch" / "session.elf").exists())
        self.assertEqual(uploaded.read_bytes(), b"last successful upload")

    def test_missing_debugger_clears_stale_links_and_preserves_sketch_state(self):
        self.prepare(self.state)
        history = (self.state / "debug-sketch").resolve()
        self.gdb.unlink()
        with self.assertRaisesRegex(MODULE.AdapterError, "E_DEBUG_TOOLS"):
            self.prepare(self.state)
        for name in ("debug-tools", "debug-sketch"):
            self.assertFalse(os.path.lexists(self.state / name))
        self.assertTrue(history.is_dir())

    def test_debugger_python_matches_the_boards_manager_runtime_on_each_host(self):
        platform = dict(line.split("=", 1) for line in
                        (ROOT / "platform.txt").read_text(encoding="utf-8").splitlines()
                        if line.startswith(("nu54.debug.python", "debug.server.openocd.path=")))
        pins = json.loads((ROOT / "tools/nu54-prerequisites/bootstrap-pins.json").read_text(encoding="utf-8"))
        for host, package in pins["platforms"].items():
            with self.subTest(host=host):
                executable = platform.get("nu54.debug.python." + host.split("-", 1)[0],
                                          platform["nu54.debug.python"])
                self.assertEqual(platform["debug.server.openocd.path"].replace("{nu54.debug.python}", executable),
                                 "{runtime.tools." + pins["runtime"]["name"] + ".path}/" + package["executable"])

    def test_unrelated_directory_is_preserved(self):
        occupied = self.state / "debug-tools"
        occupied.mkdir()
        sentinel = occupied / "preserve"
        sentinel.write_text("unrelated")
        with self.assertRaisesRegex(MODULE.AdapterError, "E_DEBUG_PATH"):
            self.prepare(self.state)
        self.assertEqual(sentinel.read_text(), "unrelated")


class NativeRetryTests(unittest.TestCase):
    def setUp(self):
        import hashlib
        self.digest = lambda content: hashlib.sha256(content).hexdigest()
        self.upload = MODULE.implementation.upload.upload_receipt
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name).resolve()
        for module in (self.upload, D):
            patch = mock.patch.object(module, "core_application_root", return_value=self.root / "state")
            patch.start()
            self.addCleanup(patch.stop)
        self.fqbn = "nucode:zephyr:nu54dk"
        self.sketch = self.root / "A"
        self.sketch.mkdir()
        d = D.sketch_debug_directory(self.sketch, self.fqbn)
        d.mkdir(parents=True)
        self.elf = d / "session.elf"
        self.a = self.upload.DkTarget("001", "", "J-Link")
        self.b = self.upload.DkTarget("002", "", "CMSIS-DAP")
        self.c = self.upload.DkTarget("003", "", "J-Link")

    def record(self, target, content):
        source = self.root / "build.elf"
        source.write_bytes(content)
        self.upload.seed_debug_symbols(self.elf, source, self.digest(content))
        self.upload.remember_upload(target, {"elf": source, "elf_sha256": self.digest(content),
                                           "hex_sha256": self.digest(b"hex:" + content),
                                           "manifest": {"context": {"sketch_root": str(self.sketch), "fqbn": self.fqbn}}})

    def test_provisional_compile_seeds_picker_without_fabricating_upload(self):
        seed = self.root / "verified.elf"
        seed.write_bytes(b"verify")
        self.upload.seed_debug_symbols(self.elf, seed, self.digest(b"verify"))
        with self.assertRaisesRegex(MODULE.AdapterError, "E_DEBUG_IMAGE"):
            self.upload.uploaded_elf(self.a)
        self.assertEqual(self.elf.read_bytes(), b"verify")
        self.record(self.b, b"b")
        self.upload.seed_debug_symbols(self.elf, seed, self.digest(b"verify"))
        self.assertEqual(self.elf.read_bytes(), b"verify")

    def test_selection_writes_no_board_history_and_can_be_consumed_only_once(self):
        self.record(self.b, b"b")
        self.record(self.a, b"a")
        receipts = list((self.root / "state" / "debug-images").glob("*/upload.json"))
        before = [p.read_bytes() for p in receipts]
        self.upload.prepare_selected_elf(self.a, self.elf, initial_digest=self.digest(b"b"))
        retry = self.upload.read_debug_retry(self.elf)
        self.assertEqual(retry["target"], self.upload.alias_key(self.a))
        self.assertEqual(self.elf.read_bytes(), b"a")
        self.assertEqual([p.read_bytes() for p in receipts], before)
        self.record(self.c, b"c")
        self.assertEqual(self.elf.read_bytes(), b"a")
        self.assertEqual(self.upload.read_debug_retry(self.elf), retry)
        self.upload.consume_debug_retry(self.a, self.elf, retry, self.digest(b"a"))
        self.assertIsNone(self.upload.read_debug_retry(self.elf))
        with self.assertRaisesRegex(MODULE.AdapterError, "E_DEBUG_IMAGE"):
            self.upload.consume_debug_retry(self.a, self.elf, retry, self.digest(b"a"))

    def test_same_bytes_reflashed_and_changed_choice_both_reject_stale_retry(self):
        self.record(self.b, b"b")
        self.record(self.a, b"a")
        self.upload.prepare_selected_elf(self.a, self.elf, initial_digest=self.digest(b"b"))
        first = self.upload.read_debug_retry(self.elf)
        self.record(self.a, b"a")
        with self.assertRaisesRegex(MODULE.AdapterError, "E_DEBUG_IMAGE"):
            self.upload.consume_debug_retry(self.a, self.elf, first, self.digest(b"a"))
        self.assertIsNone(self.upload.read_debug_retry(self.elf))
        self.upload.prepare_selected_elf(self.b, self.elf, initial_digest=self.digest(b"a"))
        second = self.upload.read_debug_retry(self.elf)
        self.upload.clear_debug_retry(self.elf, first)
        self.assertEqual(self.upload.read_debug_retry(self.elf), second)
        self.upload.clear_debug_retry(self.elf, second)
        self.assertIsNone(self.upload.read_debug_retry(self.elf))

    def test_active_session_holds_symbols_and_allows_unrelated_board_write_to_finish(self):
        from contextlib import redirect_stderr
        from concurrent.futures import ThreadPoolExecutor
        from io import StringIO
        self.record(self.a, b"a")
        with self.upload.debug_symbols_session(self.elf, self.digest(b"a")), ThreadPoolExecutor(1) as worker:
            with redirect_stderr(StringIO()):
                worker.submit(self.record, self.b, b"b").result(timeout=5)
            self.assertEqual(self.upload.uploaded_elf(self.b).read_bytes(), b"b")
            self.assertEqual(self.elf.read_bytes(), b"a")

    def test_bad_path_and_denied_atomic_replace_leave_no_retry(self):
        self.record(self.b, b"b")
        self.record(self.a, b"a")
        outside = self.root / "session.elf"
        outside.write_bytes(b"protected")
        for destination in (outside, self.elf.with_name("other.elf")):
            with self.assertRaisesRegex(MODULE.AdapterError, "E_DEBUG_IMAGE"):
                self.upload.prepare_selected_elf(self.a, destination, initial_digest=self.digest(b"protected"))
        self.assertEqual(outside.read_bytes(), b"protected")
        with mock.patch.object(self.upload, "atomic_write_bytes", side_effect=PermissionError()):
            with self.assertRaisesRegex(MODULE.AdapterError, "E_DEBUG_IMAGE"):
                self.upload.prepare_selected_elf(self.a, self.elf, initial_digest=self.digest(b"b"))
        self.assertIsNone(self.upload.read_debug_retry(self.elf))
        self.assertEqual(self.elf.read_bytes(), b"b")


    def test_windows_open_executable_finishes_on_verify_without_flashing(self):
        self.record(self.b, b"b")
        self.record(self.a, b"a")
        with mock.patch.object(self.upload, "_windows_open_file", return_value=True), mock.patch.object(
            self.upload, "atomic_write_bytes", side_effect=PermissionError()
        ):
            with self.assertRaisesRegex(MODULE.AdapterError, "Verify"):
                self.upload.prepare_selected_elf(self.a, self.elf, initial_digest=self.digest(b"b"))
        self.assertEqual(self.elf.read_bytes(), b"b")
        with self.assertRaisesRegex(MODULE.AdapterError, "Verify"):
            self.upload.read_debug_retry(self.elf)
        # Verify runs once the debugger releases the old file. The unrelated
        # compile artifact is deliberately different from the selected board's ELF.
        seed = self.root / "fresh.elf"
        seed.write_bytes(b"unrelated")
        self.upload.seed_debug_symbols(self.elf, seed, self.digest(b"unrelated"))
        self.assertEqual(self.elf.read_bytes(), b"a")
        retry = self.upload.read_debug_retry(self.elf)
        self.upload.consume_debug_retry(self.a, self.elf, retry, self.digest(b"a"))

    def test_concurrent_native_launches_for_one_sketch_fail_before_selecting(self):
        from concurrent.futures import ThreadPoolExecutor
        self.record(self.a, b"a")
        def second_click():
            with self.upload.debug_attempt(self.elf):
                self.fail("A concurrent broker must not select or attach a probe")
        with self.upload.debug_attempt(self.elf), ThreadPoolExecutor(1) as worker:
            with self.assertRaisesRegex(MODULE.AdapterError, "E_DEBUG_IMAGE"):
                worker.submit(second_click).result(timeout=5)
        with self.upload.debug_attempt(self.elf):
            self.assertIsNone(self.upload.read_debug_retry(self.elf))
