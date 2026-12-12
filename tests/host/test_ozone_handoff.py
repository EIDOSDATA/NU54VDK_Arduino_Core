"""Arduino's local GDB handoff cannot route any IDE packet to the external target."""
import io
from pathlib import Path
import sys
import unittest
from unittest import mock

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools/nu54-builder/src"))
from nu54_builder_impl import ozone_handoff as bridge
from nu54_builder_impl.common import AdapterError


def frame(payload):
    return b"$" + payload + b"#" + f"{sum(payload) & 255:02x}".encode()


class OzoneHandoffTests(unittest.TestCase):
    def run_stream(self, incoming, start):
        output = io.BytesIO()
        stream = mock.Mock(read=io.BytesIO(incoming).read, write=output.write)
        bridge.handoff_stream(stream, start)
        return output.getvalue()

    def test_local_gdb_has_no_inferior_and_opens_ozone_once(self):
        start = mock.Mock()
        packets = [b"qSupported", b"!", b"Hg0", b"?", b"?", b"qfThreadInfo", b"m20000000,4", b"c"]
        replies = [b"PacketSize=1000", b"OK", b"OK", b"W00", b"W00", b"l", b"", b""]
        incoming = b"".join(frame(packet) for packet in packets)
        self.assertEqual(self.run_stream(incoming, start), b"".join(b"+" + frame(reply) for reply in replies))
        start.assert_called_once_with()

    def test_incomplete_or_invalid_request_does_not_open_gui(self):
        start = mock.Mock()
        self.assertEqual(self.run_stream(b"$?#00$?", start), b"-")
        with self.assertRaises(AdapterError):
            self.run_stream(b"$" + b"x" * (bridge._PACKET_LIMIT + 1), start)
        start.assert_not_called()

    def test_owner_requires_acknowledgement_before_outliving_ide(self):
        def confirm(*args, on_started, **kwargs):
            on_started()
        for answer in ("ok\n", ""):
            with self.subTest(answer=answer), mock.patch.object(bridge, "open_ozone_session", side_effect=confirm), \
                    mock.patch.object(sys, "stdin", io.StringIO(answer)), mock.patch.object(sys, "stdout", io.StringIO()):
                if answer:
                    bridge.own_session(ROOT, "a" * 64, "J-Link")
                else:
                    with self.assertRaisesRegex(AdapterError, "취소"):
                        bridge.own_session(ROOT, "a" * 64, "J-Link")

    def test_ozone_requires_explicit_menu_selection(self):
        boards = (ROOT / "boards.txt").read_text(encoding="utf-8")
        platform = (ROOT / "platform.txt").read_text(encoding="utf-8")
        self.assertLess(boards.index("menu.debug_ui.arduino="), boards.index("menu.debug_ui.ozone="))
        self.assertIn("nu54.debug.frontend=arduino\n", platform)
        self.assertIn("menu.debug_ui.ozone.nu54.debug.frontend=ozone", boards)
        self.assertIn("menu.debug_ui.ozone.debug.cortex-debug.custom.postStartSessionCommands.0=-gdb-exit", boards)
        self.assertNotIn("postStartSessionCommands", platform)
