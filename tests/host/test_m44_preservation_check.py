"""! @brief M44-W01의 과거 복원 기록과 현재 보존 조건을 장치 없이 검증합니다."""
from copy import deepcopy
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools/ci"))
import m44_preservation_check as check
from m44_matter_observations import Invalid, load


def history():
    """! @brief 당시의 프로브별 원장만 읽습니다."""
    return (load(check.EVIDENCE / "m40-ncs342-thread-two-dk.json"),
            load(check.EVIDENCE / "m41-v090-ozone-launcher-fix-windows11.json"),
            load(check.EVIDENCE / "m41-v090-ozone-fixed-runtime.json")["board_after"],
            load(check.EVIDENCE / "m37-nrf54l15dk-release-boundaries-runtime.json"))


class PreservationTest(unittest.TestCase):
    """! @brief 파일 일치·페이지 비중첩과 실제 보존을 구분합니다."""

    def test_original(self):
        """! @brief 과거 복원이 성공해도 현재 백업은 미확인입니다."""
        result = check.verify_history(*history())
        self.assertEqual(result["m40_restored_prefix_bytes_each"], 720896)
        self.assertEqual(result["m41_a_verified_bytes"], 81868)
        self.assertEqual(result["m37_b_existing_bond"], "HISTORICAL_ONLY")
        self.assertEqual(result["usable_current_backup"], "UNVERIFIED")

    def test_binding(self):
        """! @brief 다른 기기의 복원·확인 근거를 혼합하면 거부합니다."""
        records = history()
        boards = records[0]["boards"]
        for part in ("scratch_pretest", "restore"):
            with self.subTest(part=part), self.assertRaises(Invalid):
                wrong = deepcopy(records)
                wrong[0]["boards"]["A"][part] = boards["B"][part]
                check.verify_history(*wrong)
        records[1]["target"]["probe_sha256"] = boards["B"]["probe_sha256"]
        with self.assertRaises(Invalid):
            check.verify_history(*records)

    def test_scratch_and_restore(self):
        """! @brief 임시 영역과 프로그램 영역의 전후 증거를 모두 요구합니다."""
        records = history()
        for part, field, value in (("scratch_pretest", "erased", False), ("scratch_pretest", "end", "0xd9000"),
                                   ("restore", "settings_scratch_returned_to_erased", False),
                                   ("restore", "restored_sha256", ""), ("restore", "range_end_exclusive", "0x90000")):
            with self.subTest(field=field), self.assertRaises(Invalid):
                wrong = deepcopy(records)
                wrong[0]["boards"]["B"][part][field] = value
                check.verify_history(*wrong)

    def test_order(self):
        """! @brief 조사 이전이나 후속 Blink 기록 이후의 복원 시각을 거부합니다."""
        records = history()
        row = records[0]["boards"]["A"]
        for date in (row["scratch_pretest"]["utc"], records[1]["upload"]["finished_at_utc"]):
            row["restore"]["utc"] = date
            with self.assertRaises(Invalid):
                check.verify_history(*records)

    def test_relocated_gap(self):
        """! @brief 총량과 페이지 범위가 같은 경우에도 HEX 빈 구간의 위치를 확인합니다."""
        records = history()
        group = records[2]["verified_flash_segments"]
        group[0].update(end_exclusive_hex="0x480", bytes=1152)
        group[1].update(start_hex="0x484", bytes=71104)
        with self.assertRaises(Invalid):
            check.verify_history(*records)

    def test_invalid_ranges(self):
        """! @brief 빈 구간, 중복, 역순, 주소 초과와 논리값을 거부합니다."""
        for ranges in ([], [(5, 5)], [(0, 8), (7, 10)], [(8, 10), (1, 2)], [(-1, 7)],
                       [(0, check.storage.END + 1)], [(False, 4)]):
            with self.subTest(ranges=ranges), self.assertRaises(Invalid):
                check.page_span(ranges)

    def test_edges(self):
        """! @brief 경계 직전의 한 바이트와 경계를 넘은 한 바이트를 구분합니다."""
        end = check.storage.FACTORY
        self.assertEqual(check.exposure([(end - 1, end)])["matter_tail_overlap"], {})
        self.assertEqual(check.exposure([(end - 1, end + 1)])["matter_tail_overlap"],
                         {"factory": [end, end + 4096]})
        self.assertEqual(check.exposure([(0, 4), (8192, 8196)])["page_bytes_outside_records"], 12280)

    def test_light(self):
        """! @brief 앱은 두 이전 배치의 보안 저장소와 겹칩니다."""
        a = check.light_exposure([(0xD000, 0x9F578)])
        self.assertEqual(a["page_count"], 147)
        self.assertEqual(a["page_bytes_outside_records"], 2696)
        self.assertEqual(a["if_m35"]["ps"], [0x80000, 0x84000])
        self.assertEqual(a["if_m36_boot"]["mcuboot"], [0xD000, 0xF800])
        self.assertEqual(a["programming"], "BLOCKED")
        for ranges in ([(0xD000, 0x9F579)], [(0xD001, 0x9F578)], [(0xD000, 0xE000), (0xF000, 0x9F578)]):
            with self.assertRaises(Invalid):
                check.light_exposure(ranges)

    def test_staged_settings(self):
        """! @brief 공장 데이터는 M36 Settings 사본과, ZMS는 그 사본과 메타데이터에 겹칩니다."""
        geometry = load(check.EVIDENCE / "m36-nrf54l15dk-layout.json")["geometry"]
        result = check.staging_exposure(geometry)
        self.assertEqual(result["factory"], {"settings_copy": [0x161000, 0x162000]})
        self.assertEqual(result["matter_zms"], {"settings_copy": [0x162000, 0x16A000],
                                               "manifest_and_metadata": [0x16A000, 0x16C000]})
        geometry["staging_components_end_exclusive"]["settings_copy"][1] = "0x16b000"
        with self.assertRaises(Invalid):
            check.staging_exposure(geometry)

    def test_radio(self):
        """! @brief RCP는 M36의 보안 저장소 끝까지 영향을 줍니다."""
        ready = load(check.onboarding.READY)["dk_b_rcp"]
        b = check.rcp_exposure(ready["candidate"], ready)
        self.assertEqual(b["page_count"], 26)
        self.assertEqual(b["page_bytes_outside_records"], 390)
        self.assertEqual(b["if_m35"], {})
        self.assertEqual(b["if_m36"], {"ps": [65536, 81920], "its": [81920, 98304], "otp": [98304, 106496]})
        self.assertEqual(b["matter_tail_overlap"], {})
        self.assertEqual((b["current_layout"], b["pending_update"], b["key_state"]), ("UNKNOWN",) * 3)
        self.assertEqual((b["preservation"], b["programming"]), ("NOT_PROVEN", "BLOCKED"))

    def test_radio_files(self):
        """! @brief RCP의 여섯 파일을 하나씩 바꿔 교차 입력을 거부합니다."""
        ready = load(check.onboarding.READY)["dk_b_rcp"]
        self.assertEqual(len(ready["candidate"]["files"]), 6)
        for name in ready["candidate"]["files"]:
            with self.subTest(name=name), self.assertRaises(Invalid):
                changed = deepcopy(ready["candidate"])
                changed["files"][name]["sha256"] = "0" * 64
                check.rcp_exposure(changed, ready)

    def test_security(self):
        """! @brief HUK 자동 쓰기가 꺼져도 보호 RAM 슬롯 초기화 가능성이 남습니다."""
        flags = {"CONFIG_CRACEN_IKG_SEED_LOAD": "y", "CONFIG_CRACEN_IKG_SEED_KMU_SLOT": "183",
                 "CONFIG_CRACEN_PROVISION_PROT_RAM_INV_SLOTS_ON_INIT": "y",
                 "CONFIG_CHIP_CRYPTO_PSA_DAC_PRIV_KEY_KMU_ENCRYPTED": "y",
                 "CONFIG_CHIP_CRYPTO_PSA_DAC_PRIV_KEY_KMU_SLOT_ID": "176"}
        for app in (False, True):
            result = check.risk_config(flags, app)
            self.assertTrue(result["automatic_invalidation_slot_setup"])
            self.assertEqual(result["diagnostic_boot"], "BLOCKED")
            with self.assertRaises(Invalid):
                check.risk_config({**flags, "CONFIG_HW_UNIQUE_KEY_WRITE_ON_CRYPTO_INIT": "y"}, app)
        for field in flags:
            if "PROVISION" not in field:
                with self.subTest(field=field), self.assertRaises(Invalid):
                    check.risk_config({**flags, field: "n"}, True)


if __name__ == "__main__":
    unittest.main()
