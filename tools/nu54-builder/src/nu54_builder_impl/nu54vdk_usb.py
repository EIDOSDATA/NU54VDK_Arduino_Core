"""Read NU54VDK onboard DAPLink descriptors and UARTs in the pinned SDK Python."""
import json
import re


def onboard_boards(probes, ports):
    """DAPLink board_id is available only on Arm's 0d28:0204 VID/PID in the pinned pyOCD."""
    boards = []
    for probe in probes:
        uid = probe.unique_id
        if (probe.product_name != "NU54DK_v2_Pre-release" or probe.board_id != "5415"
                or not isinstance(uid, str) or not re.fullmatch(r"5415[0-9a-fA-F]{28}", uid)):
            continue
        serial_ports = [p for p in ports if (p.vid, p.pid) == (0x0d28, 0x0204)
                        and (p.serial_number or "").casefold() == uid.casefold()]
        uart = next((p.device for p in serial_ports if (p.location or "").lower().endswith(":x.3")
                     or "mi_03" in (p.hwid or "").lower()), "")
        boards.append({"identity": uid, "ports": [p.device for p in serial_ports], "uart": uart})
    return boards


if __name__ == "__main__":
    from pyocd.probe.cmsis_dap_probe import CMSISDAPProbe
    from serial.tools.list_ports import comports

    print(json.dumps(onboard_boards(CMSISDAPProbe.get_all_connected_probes(), list(comports()))))
