"""! @brief 장치나 개발용 키 없이 RCP의 저장소·주소·전송 조건을 검사합니다."""
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools/ci"))
import m44_rcp_check as rcp

DTS = """
zephyr,ot-uart = &uart20;
uart20: uart@c6000 { status = "okay"; current-speed = < 0xf4240 >; hw-flow-control; };
boot_partition: partition@0 { reg = < 0x0 0xf800 >; };
slot0_partition: partition@10000 { reg = < 0x10000 0xb2000 >; };
"""


class RcpCheck(unittest.TestCase):
    """! @brief 보드 및 최종 산출물의 위험 조건을 한 항목씩 바꿉니다."""

    def setUp(self):
        """! @brief 저장 기능이 없는 RAM 설정의 DK B를 가정합니다."""
        self.cfg = {"CONFIG_" + name: "y" for name in rcp.REQUIRED}
        self.cfg["CONFIG_BOARD_TARGET"] = '"nrf54l15dk/nrf54l15/cpuapp"'

    def test_required(self):
        """! @brief 대상 보드와 RAM 전용 RCP 설정의 누락을 각각 거부합니다."""
        rcp.settings(self.cfg, DTS)
        for key in self.cfg:
            with self.subTest(key=key), self.assertRaises(ValueError):
                rcp.settings({**self.cfg, key: "n"}, DTS)

    def test_storage_and_console(self):
        """! @brief HUK와 별개인 CRACEN 슬롯 초기화, NVS와 UART 공유도 거부합니다."""
        for key in rcp.EXCLUDED:
            with self.subTest(key=key), self.assertRaises(ValueError):
                rcp.settings({**self.cfg, "CONFIG_" + key: "y"}, DTS)

    def test_uart_and_partitions(self):
        """! @brief 주석에만 남은 설정이나 사용자 영역과 겹치는 파티션은 허용하지 않습니다."""
        for dts in (DTS.replace("&uart20", "&uart21"), DTS.replace("okay", "disabled"),
                    DTS.replace("0xf4240", "0x1c200"), DTS.replace("hw-flow-control;", "/* hw-flow-control; */"),
                    DTS + "storage_partition: partition@174000 {};", DTS + "slot1_partition: partition@c2000 {};",
                    DTS.replace("0xb2000", "0x164000")):
            with self.subTest(dts=dts), self.assertRaises(ValueError):
                rcp.settings(self.cfg, dts)

    def test_linked_storage(self):
        """! @brief 무선 함수 누락과 비휘발성 저장 함수의 실제 링크를 거부합니다."""
        rcp.functions(rcp.FUNCTIONS)
        with self.assertRaises(ValueError):
            rcp.functions({"main"})
        for name in ("nvs_mount", "settings_subsys_init", "zms_write", "nrfx_rramc_write_enable_set",
                     "lib_kmu_provision_slot", "cracen_provision_prot_ram_inv_slots", "hw_unique_key_write_random"):
            with self.subTest(name=name), self.assertRaises(ValueError):
                rcp.functions(rcp.FUNCTIONS | {name})

    def test_page_rounding(self):
        """! @brief 페이지 올림 후에도 보호 영역 네 곳은 유지하며 기존 앱 교체와 쓰기 금지를 표시합니다."""
        data = b"A" * 4097
        spans = [(0, len(data))]
        result = rcp.compare(spans, spans, data, data, data)
        self.assertEqual(result["page_envelope"], [0, 8192])
        self.assertEqual(sum(result["simulated_preservation"].values()), 4)
        self.assertTrue(result["replaces_prior_application"])
        self.assertEqual(result["programming"], "BLOCKED")

    def test_segments_and_bytes(self):
        """! @brief 섹션 누락, 주소·시작점·내용 불일치와 보호 영역 침범을 거부합니다."""
        spans = [(0, 3)]
        for other, image in (([], b"abc"), ([(0, 1), (2, 3)], b"abc"), (spans, b"abd"), (spans, b"ab")):
            with self.subTest(other=other), self.assertRaises(ValueError):
                rcp.compare(spans, other, image, b"abc", b"abc")
        for spans, data in (([(1, 3)], b"abc"), ([(0, rcp.FACTORY + 1)], bytes(rcp.FACTORY + 1))):
            with self.assertRaises(ValueError):
                rcp.compare(spans, spans, data, data, data)
