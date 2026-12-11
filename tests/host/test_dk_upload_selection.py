"""! @brief 실제 장치에 쓰지 않고 DK 포트 선택과 모호한 대상 거부를 확인합니다. """
import copy
import json
from pathlib import Path
import subprocess
import sys
import unittest
from unittest import mock

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools/nu54-builder/src"))
from nu54_builder_impl import dk_upload as dk
from nu54_builder_impl.probe_guard import probe_digest


def device(serial, ports, model="PCA10156"):
    return {
        "traits": {"usb": True, "devkit": True, "broken": False},
        "devkit": {"boardVersion": model}, "serialNumber": serial,
        "usb": {"device": {"descriptor": {"idVendor": 0x1366}}, "serialNumber": serial},
        "serialPorts": [{"comName": port} for port in ports],
    }


class DkUploadSelectionTests(unittest.TestCase):
    def setUp(self):
        self.a = device("000123456789", ["COM5", "COM6"])
        self.b = device("000123456790", ["COM7", "COM8"])
        self.probes = ["123456789", "123456790"]

    def select(self, devices, probes, address="", vid="", serial="", explicit=None, digest=None):
        return dk.select_dk(devices, probes, address=address, vid=vid, serial=serial,
                            explicit=explicit, digest=digest)

    def test_single_physical_board_with_two_ports(self):
        self.assertEqual(self.select([self.a], self.probes[:1]), self.probes[0])

    def test_multiple_boards_require_port_and_select_exactly_b(self):
        with self.assertRaisesRegex(dk.AdapterError, "AMBIGUOUS"):
            self.select([self.a, self.b], self.probes)
        for port in ["COM7", "COM8"]:
            with self.subTest(port=port):
                self.assertEqual(self.select([self.a, self.b], self.probes, port, "0X1366",
                                             self.b["serialNumber"]), self.probes[1])

    def test_selected_board_missing_or_port_reassigned(self):
        for devices, port in [([self.a], "COM8"), ([device(self.a["serialNumber"], ["COM8"])], "COM8")]:
            with self.subTest(devices=devices), self.assertRaises(dk.AdapterError):
                self.select(devices, self.probes[:1], port, "0x1366", self.b["serialNumber"])

    def test_reused_port_without_usb_identity_does_not_select_new_board(self):
        with self.assertRaisesRegex(dk.AdapterError, "E_PROBE_BACKEND"):
            self.select([self.b], self.probes[1:], "COM8")

    def test_wrong_model_non_segger_duplicate_and_external_probe(self):
        wrong_vendor = copy.deepcopy(self.a)
        wrong_vendor["usb"]["device"]["descriptor"]["idVendor"] = 0x1915
        external = copy.deepcopy(self.b)
        external.pop("devkit")
        for devices, probes in [
            ([], []), ([device(self.a["serialNumber"], ["COM5"], "PCA10056")], self.probes[:1]),
            ([wrong_vendor], self.probes[:1]), ([self.a, self.a], self.probes[:1]),
            ([external], self.probes[1:]), ([self.a, external], self.probes),
            ([self.a], []),
        ]:
            with self.subTest(devices=devices), self.assertRaises(dk.AdapterError):
                self.select(devices, probes)

    def test_explicit_identity_compared_to_current_port(self):
        for args in [{"explicit": self.probes[1]}, {"digest": probe_digest(self.probes[1])},
                     {"vid": "0x1234"}, {"serial": "invalid"}, {"serial": "123456790"}]:
            with self.subTest(args=args), self.assertRaises(dk.AdapterError):
                self.select([self.a], self.probes[:1], "COM5", **args)
        self.assertEqual(self.select([self.a], self.probes[:1], "COM5",
                                     digest=probe_digest(self.probes[0])), self.probes[0])

    def test_batch_chooser_matches_each_physical_board_once(self):
        for board in (self.a, self.b):
            for vcom, port in enumerate(board["serialPorts"]):
                port["vcom"] = vcom
        with mock.patch("nu54_builder_impl.dk_picker.show_dk_picker", return_value=[self.probes[1]]) as picker:
            targets = dk.choose_upload_dks([self.a, self.b], self.probes, address="COM5", vid="0x1366",
                                           serial=self.a["serialNumber"])
            self.assertEqual(targets, self.probes[1:])
            options, current = picker.call_args.args
            self.assertEqual([(row.identity, row.vcom1) for row in options], list(zip(self.probes, ["COM6", "COM8"])))
            self.assertEqual(current, self.probes[0])

    def test_batch_single_stale_empty_and_invalid_selections(self):
        with mock.patch("nu54_builder_impl.dk_picker.show_dk_picker") as picker:
            self.assertEqual(dk.choose_upload_dks([self.a], self.probes[:1], address="", vid="", serial=""),
                             self.probes[:1])
            with self.assertRaisesRegex(dk.AdapterError, "NOT_FOUND"):
                dk.choose_upload_dks([self.a, self.b], self.probes, address="COM99", vid="", serial="")
            picker.assert_not_called()
            for selection, code in [([], "CANCELLED"), (["123456799"], "BACKEND"), (self.probes * 2, "BACKEND")]:
                picker.return_value = selection
                with self.subTest(selection=selection), self.assertRaisesRegex(dk.AdapterError, code):
                    dk.choose_upload_dks([self.a, self.b], self.probes, address="", vid="", serial="")
            with self.assertRaisesRegex(dk.AdapterError, "NOT_FOUND"):
                dk.choose_upload_dks([], [], address="", vid="", serial="")

    def test_host_port_names(self):
        if sys.platform == "darwin":
            self.assertEqual(dk.port_key("/dev/cu.usbmodem12303"), dk.port_key("/dev/tty.usbmodem12303"))
        elif sys.platform == "win32":
            self.assertEqual(dk.port_key(r"\\.\COM19"), dk.port_key("com19"))
        else:
            self.assertEqual(dk.port_key("/dev/ttyACM0"), "/dev/ttyACM0")

    def test_inventory_reports_only_successful_device_list(self):
        report = {"type": "task_end", "data": {"type": "devices", "result": "success", "data": {"devices": [self.a]}}}
        with mock.patch.object(dk, "resolve_toolchain_executable", return_value=Path("nrfutil")), \
             mock.patch.object(dk.subprocess, "run") as run:
            run.return_value = subprocess.CompletedProcess([], 0, json.dumps(report), "")
            self.assertEqual(dk.read_dk_inventory(Path("sdk"), {}), [self.a])
            for output in ("", "{}", "invalid", json.dumps({"type": "task_end", "data": {"result": "fail"}})):
                run.return_value = subprocess.CompletedProcess([], 0, output, "")
                with self.subTest(output=output), self.assertRaises(dk.AdapterError):
                    dk.read_dk_inventory(Path("sdk"), {})

    def test_only_unselected_dk_port_waits_for_ide_completion(self):
        lines = (ROOT / "boards.txt").read_text(encoding="utf-8").splitlines()
        prefix = "nu54dk.menu.upload_probe.dk_jlink.upload."
        self.assertIn(prefix + "default.wait_for_upload_port=true", lines)
        self.assertIn(prefix + "use_1200bps_touch=false", lines)
        self.assertNotIn(prefix + "wait_for_upload_port=true", lines)

    def test_arduino_upload_recipe_options(self):
        import shlex
        prefix = "tools.nu54_dk_jlink.upload.pattern="
        recipe, = [line for line in (ROOT/"platform.txt").read_text(encoding="utf-8").splitlines() if line.startswith(prefix)]
        for field, prop in [("address", "address"), ("vid", "properties.vid"), ("serial", "properties.serialNumber")]:
            placeholder = "{upload.port." + prop + "}"
            self.assertIn(f'"--port-{field}={placeholder}"', recipe)
            self.assertEqual(dk.port_property(placeholder, prop), "")
            self.assertIn(f"--port-{field}=test", shlex.split(recipe.replace(placeholder, "test")))
