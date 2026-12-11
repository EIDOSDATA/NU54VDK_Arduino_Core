"""Exercise the real checkbox window in a graphical session; never opens a probe."""
from pathlib import Path
import os
import sys
import tempfile
import unittest
from unittest import mock

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools/nu54-builder/src"))
from nu54_builder_impl import board_aliases
from nu54_builder_impl.dk_picker import show_dk_picker
from nu54_builder_impl.dk_upload import DkTarget


@unittest.skipUnless(os.environ.get("NU54_TEST_DESKTOP") == "1", "requires a graphical session")
class DkPickerWidgetTests(unittest.TestCase):
    def test_check_confirm_cancel_and_window_close(self):
        import tkinter as tk
        from tkinter import ttk

        boards = [DkTarget("123456781", "COM5"), DkTarget("5415" + "a" * 28, "COM7", "CMSIS-DAP")]
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        isolated = mock.patch.object(board_aliases, "core_application_root", return_value=Path(temporary.name))
        isolated.start()
        self.addCleanup(isolated.stop)
        board_aliases.save_aliases({board_aliases.alias_key(boards[1]): "수신기"})
        mainloop = tk.Tk.mainloop
        for action, expected in (("first", boards[:1]), ("second", boards[1:]), ("both", boards),
                                 ("cancel", []), ("escape", []), ("close", []),
                                 ("retry_one", boards[1:]), ("retry_cancel", []), ("debug", boards[1:]),
                                 ("debug_keys", boards[1:]), ("debug_key_cancel", [])):
            errors = []

            def drive(root):
                def check():
                    try:
                        def children(parent):
                            for widget in parent.winfo_children():
                                yield widget
                                yield from children(widget)
                        widgets = list(children(root))
                        debug = action.startswith("debug")
                        row_kind = ttk.Radiobutton if debug else ttk.Checkbutton
                        rows = [w for w in widgets if isinstance(w, row_kind)]
                        go, = [w for w in widgets if w.winfo_name() == "confirm"]
                        cancel, = [w for w in widgets if isinstance(w, ttk.Button) and w.cget("text") == "취소"]
                        self.assertTrue(root.winfo_viewable())
                        self.assertEqual(len(rows), 2)
                        self.assertIn("nRF54L15 DK", rows[0].cget("text"))
                        self.assertIn("NU54VDK", rows[1].cget("text"))
                        self.assertIn("CMSIS-DAP", rows[1].cget("text"))
                        retry = action.startswith("retry_")
                        self.assertIn("수신기", rows[1].cget("text"))
                        self.assertTrue(go.instate(["!disabled" if retry else "disabled"]))
                        if retry:
                            self.assertIn("실패", rows[0].cget("text"))
                            self.assertIn("미시도", rows[1].cget("text"))
                            self.assertTrue(all(row.instate(["selected"]) for row in rows))
                        self.assertIn("IDE 선택 포트", rows[1].cget("text"))
                        if action in ("debug_keys", "debug_key_cancel"):
                            root.focus_force()
                            root.event_generate("<KeyPress-Return>")
                            self.assertTrue(go.instate(["disabled"]))
                            self.assertFalse(any(row.instate(["selected"]) for row in rows))
                            root.event_generate("<KeyPress-Down>")
                            self.assertTrue(rows[0].instate(["selected"]))
                            rows[0].event_generate("<KeyPress-Down>")
                            self.assertTrue(rows[1].instate(["selected"]))
                            rows[1].event_generate("<KeyPress-Up>")
                            self.assertTrue(rows[0].instate(["selected"]))
                            rows[0].event_generate("<KeyPress-Down>")
                            rows[1].event_generate("<KeyPress-Escape>" if action.endswith("cancel") else "<KeyPress-Return>")
                        elif action == "debug":
                            self.assertIn("Arduino 디버그 대상", root.title())
                            rows[0].invoke()
                            rows[1].invoke()
                            self.assertTrue(rows[0].instate(["!selected"]))
                            self.assertTrue(rows[1].instate(["selected"]))
                            self.assertEqual(go.cget("text"), "디버그 시작")
                            go.invoke()
                        elif action == "retry_one":
                            rows[0].invoke()
                            go.invoke()
                        elif action in ("cancel", "retry_cancel"):
                            cancel.invoke()
                        elif action == "close":
                            root.tk.call(root.protocol("WM_DELETE_WINDOW"))
                        elif action == "escape":
                            root.focus_force()
                            root.event_generate("<KeyPress-Escape>")
                        else:
                            for index in {"first": [0], "second": [1], "both": [0, 1]}[action]:
                                rows[index].invoke()
                            self.assertTrue(go.instate(["!disabled"]))
                            self.assertIn(str(len(expected)), go.cget("text"))
                            go.invoke()
                    except BaseException as error:
                        errors.append(error)
                        root.quit()

                def timed_out():
                    errors.append(AssertionError("picker did not close"))
                    root.quit()
                watchdog = root.after(5000, timed_out)
                root.after(100, check)
                try:
                    mainloop(root)
                finally:
                    root.after_cancel(watchdog)

            with self.subTest(action=action), mock.patch.object(tk.Tk, "mainloop", drive):
                sdk = os.environ.get("NU54_TEST_TOOLCHAIN_ROOT")
                status = {boards[0].identity: "실패", boards[1].identity: "미시도"} if action.startswith("retry_") else None
                chosen = show_dk_picker(boards, boards[1].identity, toolchain_root=Path(sdk) if sdk else None,
                                        retry_status=status, debug=action.startswith("debug"))
                if errors:
                    raise errors[0]
                self.assertEqual(chosen, [board.identity for board in expected])
