"""! @brief 보드 없이 Matter 시험 배치와 서명 이미지 검사의 경계를 검증합니다."""

import importlib.util
import lzma
from pathlib import Path
import struct
import unittest


SOURCE = Path(__file__).resolve().parents[2] / "tools/ci/m42_matter_layout.py"
SPEC = importlib.util.spec_from_file_location("matter_layout", SOURCE)
assert SPEC is not None and SPEC.loader is not None
M = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(M)


class LayoutTests(unittest.TestCase):
    """! @brief NCS 3.4.2의 4 KiB 페이지와 16바이트 쓰기 기준을 검사합니다."""

    def test_offset_reserves_exchange_and_status(self):
        """! @brief 한 페이지가 더 있는 보조 슬롯에서 상태 영역을 이중 차감하지 않습니다."""
        result = M.capacity("off", 676 * 1024, 680 * 1024, 170, 664 * 1024, 664 * 1024)
        self.assertEqual(result["remaining_bytes"], [0, 0])
        self.assertEqual(result["primary_footer_budget"], 12 * 1024)
        self.assertTrue(result["fits"])
        over = M.capacity("off", 676 * 1024, 680 * 1024, 170, 664 * 1024 + 1, 664 * 1024)
        self.assertEqual(over["remaining_bytes"], [-16, 0])
        self.assertFalse(over["fits"])

    def test_move_reserves_one_sector_in_primary(self):
        """! @brief 외장 교환에서 340개 섹터에 필요한 상태 기록과 이동 공간을 확인합니다."""
        result = M.capacity("ext", 1360 * 1024, 1360 * 1024, 340, 10, 10)
        self.assertEqual(result["trailer_budget_per_slot"], 5 * 4096)
        self.assertEqual(result["primary_footer_budget"], 0x6000)
        self.assertEqual(result["usable_bytes"], [1336 * 1024] * 2)

    def test_compression_checks_both_image_lengths(self):
        """! @brief 압축본이 들어가도 실행용 서명본이 넘치면 거부합니다."""
        result = M.capacity("zip", 864 * 1024, 496 * 1024, 216, 860 * 1024 + 1, 100)
        self.assertEqual(result["exchange_page_bytes"], 0)
        self.assertFalse(result["fits"])

    def test_rejects_invalid_geometry(self):
        """! @brief 섹터 상한 부족과 잘못된 슬롯 크기 차이를 거부합니다."""
        for first, second, count in ((676, 680, 169), (676, 684, 171), (676, 679, 170)):
            with self.subTest(second=second, count=count), self.assertRaises(ValueError):
                M.capacity("off", first * 1024, second * 1024, count, 100, 100)

    def test_signed_length_includes_protected_tlv(self):
        """! @brief 서명본 길이와 압축 플래그를 확인하고 잘린 TLV를 거부합니다."""
        header = struct.pack("<IIHHII", 0x96f3b83d, 0, 32, 4, 8, 0x400)
        data = header.ljust(40, b"\0") + struct.pack("<HHHH", 0x6908, 4, 0x6907, 4)
        self.assertTrue(M.image_fields(data)["lzma2"])
        with self.assertRaises(ValueError):
            M.image_fields(data[:-1])

    def test_template_and_light_share_partition_layout(self):
        """! @brief 내부 배치 두 종류가 외장 플래시 없이 같은 보드에서 같은 배치를 사용합니다."""
        for mode in ("off", "zip"):
            template = M.overlays("t" + mode, Path())
            light = M.overlays("l" + mode, Path())
            self.assertEqual(template["boot.overlay"], light["boot.overlay"])
            self.assertNotIn("mx25r64", light["app.overlay"])
            self.assertIn("pwm-led1 = &pwm_led1;", light["app.overlay"])
            self.assertNotIn("pwm-led1", template["app.overlay"])

    def test_dts_rejects_geometry_from_other_device_and_storage_overlap(self):
        """! @brief 다른 장치의 단위나 사용자 저장소에 걸치는 배치를 허용하지 않습니다."""
        geometry = """cpuapp_rram: rram@0 {
            erase-block-size = < 0x1000 >;
            write-block-size = < 0x10 >;
            reg = < 0x0 0x17d000 >;
        };
        zephyr,code-partition = &slot0_partition;
        """
        text = geometry + M.layout("off", Path())
        self.assertEqual(M.parse_dts(text, "slot0", "off")["slot1"]["offset"], 0xb6000)
        for invalid in (text.replace("0x162000", "0x163000"),
                        text.replace("0x1000 >", "0x2000 >") + "erase-block-size = < 0x1000 >;",
                        text.replace("&slot0_partition", "&boot_partition")):
            with self.assertRaises(ValueError):
                M.parse_dts(invalid, "slot0", "off")

    def test_compressed_pair_and_recovery_identity(self):
        """! @brief 압축본에 다른 실행 이미지나 다른 복원 서명을 연결하면 거부합니다."""
        def tlv(tag, value):
            """! @brief 테스트에 사용하는 단일 TLV 항목을 만듭니다."""
            return struct.pack("<HH", tag, len(value)) + value

        def section(magic, data):
            """! @brief TLV 묶음의 길이에 공통 헤더를 포함합니다."""
            return struct.pack("<HH", magic, 4 + len(data)) + data

        def image(body, flags=0, protected=b""):
            """! @brief 복원 대조용 이미지에 시험 헤더를 붙입니다."""
            header = struct.pack("<IIHHII", 0x96f3b83d, 0, 32, len(protected), len(body), flags)
            return header.ljust(32, b"\0") + body + protected + signature

        body = b"firmware" * 32
        signature = section(0x6907, tlv(0x12, b"h" * 64) + tlv(0x24, b"s" * 64))
        metadata = section(0x6908, tlv(0x70, struct.pack("<I", len(body))) +
                           tlv(0x71, b"h" * 64) + tlv(0x72, b"s" * 64))
        filters = [{"id": lzma.FILTER_ARMTHUMB}, {"id": lzma.FILTER_LZMA2, "dict_size": 131072}]
        binary = b"\x0a\x5d" + lzma.compress(body, format=lzma.FORMAT_RAW, filters=filters)
        raw, payload = image(body), image(binary, 0xc00, metadata)
        run, update = M.image_fields(raw), M.image_fields(payload)
        M.check_compression(raw, payload, run, update)
        with self.assertRaises(ValueError):
            M.check_compression(image(b"x" * len(body)), payload, run, update)
        with self.assertRaises(ValueError):
            M.check_compression(raw, image(binary, 0xc00, metadata[:-1] + b"!"), run, update)

    def test_duplicate_tlv_and_truncated_value_are_rejected(self):
        """! @brief 복원 메타데이터의 모호한 항목과 범위 초과를 거부합니다."""
        one = struct.pack("<HHI", 0x70, 4, 64)
        for bad in (one * 2, one[:-1], one[:2]):
            with self.assertRaises(ValueError):
                M.tlv_items(bytes(4) + bad, 0, 4 + len(bad))

    def test_light_bulb_omits_nfc_onboarding_on_nu54dk(self):
        """! @brief NFCT가 꺼진 보드의 조명 빌드에서 NFC 등록 정보 라이브러리를 제외합니다."""
        for mode in M.SLOTS_KIB:
            args = M.arguments("l" + mode, Path("sdk"), Path("build"))
            self.assertIn("-Dlight_bulb_CONFIG_CHIP_NFC_ONBOARDING_PAYLOAD=n", args)

    def test_no_upload_or_programmer_selection(self):
        """! @brief 여섯 빌드 모두 같은 보드 정의로만 빌드합니다."""
        for case in M.CASES:
            args = M.arguments(case, Path("sdk"), Path("build"))
            self.assertEqual(args[:3], ["build", "-b", M.TARGET])
            self.assertNotIn("flash", args)
            self.assertNotIn("--runner", args)
