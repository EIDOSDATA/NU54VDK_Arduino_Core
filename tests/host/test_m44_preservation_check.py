"""! @brief M44-W01의 과거 복원 기록과 현재 보존 조건을 장치 없이 검증합니다."""
from copy import deepcopy
from pathlib import Path
import sys
import unittest
from unittest.mock import Mock, call, patch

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


class PreviousInstallationsTest(unittest.TestCase):
    """! @brief 과거 시험의 기기·시점·복구 근거를 하나씩 변경해 교차 대조합니다."""

    def setUp(self):
        """! @brief 보존된 공개 원장만 읽고 각 시험에서 독립된 사본을 사용합니다."""
        pair, blink, _, _ = history()
        self.boards = pair["boards"]
        self.upload = blink["upload"]
        self.standard, self.relayout, self.rotation, self.rc1, self.radio = check.previous_installations()
        self.profile = self.standard["profiles"]["standard"]
        self.cases = self.rc1["cases"]
        self.recovery = self.rotation["cases"]["approved_wired_recovery"]
        self.trial = self.cases["tfm_ble"]["receipt"]
        self.last = self.cases["wired_recovery"]

    def verify(self):
        """! @brief 변경한 메모리 안의 자료만 검사기에 전달합니다."""
        return check.verify_previous(self.boards, self.upload, self.standard, self.relayout,
                                     self.rotation, self.rc1, self.radio)

    def reject(self, changes):
        """! @brief 원문이나 식별값을 시험 이름에 남기지 않고 각 변형의 거부를 확인합니다."""
        for index, (record, field, value) in enumerate(changes):
            with self.subTest(index=index, field=field), patch.dict(record, {field: value}):
                with self.assertRaises(Invalid):
                    self.verify()

    def test_previous_installations(self):
        """! @brief 동일 HEX와 과거 확정·본딩 성공으로 현재 설치와 갱신 상태를 확정할 수 없습니다."""
        result = self.verify()
        self.assertEqual(result["B_blink_same_hex_before_recovery"], ["M36 standard", "M37 RC1"])
        self.assertEqual(result["B_historical_confirmed"], "RC1 tfm_dfu_ble")
        self.assertEqual(result["existing_bond_and_eeprom"], "HISTORICAL_ONLY")
        self.assertEqual(result["m39_restored_prefix_bytes_each"], 0x60000)
        self.assertIs(result["m39_m40_same_range"], False)
        self.assertEqual((result["B_current_installation"], result["current_pending"]), ("UNKNOWN", "UNKNOWN"))

    def test_role_binding(self):
        """! @brief 동일한 Blink를 썼더라도 A의 기록을 B 이력에 넣을 수 없습니다."""
        other = self.boards["A"]["probe_sha256"]
        self.reject((record, "probe_sha256", other)
                    for record in (self.profile["physical"], self.relayout, self.rotation, self.rc1))
        self.reject(((self.radio["B"], "probe_sha256", other),
                     (self.radio["B"]["restored_original_prefix"], "probe_sha256", other),
                     (self.radio["A"], "probe_sha256", self.boards["B"]["probe_sha256"])))

    def test_blink_provenance(self):
        """! @brief 세 기록의 HEX 일치, 서로 다른 ELF와 실제 기록·복구 결과를 함께 요구합니다."""
        blink = self.cases["blink"]["upload"]
        self.reject(((self.profile["physical"], "upload_pass", 1),
                     (self.standard["restore"], "restored_sha256", ""),
                     (self.standard["restore"], "firmware_and_slots_end_exclusive", "0x156000"),
                     (self.standard["restore"], "littlefs_range", ["0x16c000", "0x173fff"]),
                     (self.profile["artifact_sha256"]["hex"], "sha256", ""),
                     (blink, "hex_sha256", ""),
                     (blink, "elf_sha256", self.upload["elf_sha256"]),
                     (blink, "status", "FAIL")))

    def test_blink_models(self):
        """! @brief 각 원장의 종료 주소 직전까지만 채우고 결과를 현재 기기에 적용하지 않습니다."""
        image = Mock()
        image.segments.return_value = [(0, 0x47C), (0x480, 0x11A44), (0x11A50, 0x13FDC)]
        image.tobinstr.side_effect = lambda start, end: bytes([image.padding]) * (end - start + 1)
        with patch.object(check, "verified_hex", return_value=image):
            result = check.blink_models("local", "m41")
            self.assertEqual(image.padding, 255)
            self.assertEqual(image.tobinstr.call_args_list, [call(start=0, end=0x5FFFF),
                                                            call(start=0, end=0xAFFFF)] * 2)
            self.assertEqual(result["current_tail"], "UNKNOWN")
            for stages in result["history_only"].values():
                for stage in stages.values():
                    self.assertEqual(stage["matched"], {"A": False, "B": False})
            image.segments.return_value = [(0, 0x14000)]
            with self.assertRaises(Invalid):
                check.blink_models("local", "m41")

    def test_previous_order(self):
        """! @brief 복구와 다음 시험의 순서가 뒤집히거나 경계 시각이 같으면 거부합니다."""
        self.reject(((self.standard["restore"], "utc", self.profile["physical"]["completed_utc"]),
                     (self.relayout, "started_utc", self.standard["restore"]["utc"]),
                     (self.rotation, "started_utc", self.relayout["started_utc"]),
                     (self.rc1, "started_utc", self.rotation["completed_utc"]),
                     (self.rc1, "completed_utc", self.rc1["started_utc"])))
        for tag, board in self.boards.items():
            restored = self.radio[tag]["restored_original_prefix"]
            with self.subTest(role=tag):
                self.reject(((restored, "utc", self.rc1["completed_utc"]),
                             (restored, "utc", board["scratch_pretest"]["utc"]),
                             (restored, "range_end_exclusive", "0xb0000"),
                             (restored, "restored_sha256", "")))

    def test_signed_span_continuity(self):
        """! @brief 길이가 같아도 단계 사이에 다른 서명 구간을 끼워 넣을 수 없습니다."""
        pending = self.trial["trial_primary"]
        restored = self.trial["restored_primary"]
        self.assertEqual(pending["signed_span_bytes"], restored["signed_span_bytes"])
        self.assertTrue(pending["signed_span_sha256"] != restored["signed_span_sha256"])
        self.reject(((self.rotation["prior_state"]["primary"], "signed_span_sha256", "0" * 64),
                     (self.rc1["preflight"]["primary"], "signed_span_sha256", "0" * 64),
                     (self.recovery["primary_confirmed"], "primary_image_ok", "0xff"),
                     (pending, "primary_image_ok", "0x01"),
                     (pending, "signed_span_bytes", restored["signed_span_bytes"] + 1),
                     (pending, "signed_span_sha256", restored["signed_span_sha256"]),
                     (pending, "signed_span_sha256", "0" * 64),
                     (restored, "signed_span_sha256", pending["signed_span_sha256"]),
                     (self.last["primary_confirmed"], "signed_span_sha256", pending["signed_span_sha256"])))

    def test_trial_artifact(self):
        """! @brief 시험 부팅 지문이 복구본과 다르더라도 실제 서명된 시험 이미지와 일치해야 합니다."""
        artifact = self.cases["tfm_ble"]["trial_signed"]
        self.reject(((artifact, "signed_span_bytes", artifact["signed_span_bytes"] - 1),
                     (artifact, "signed_span_sha256", "0" * 64)))
        for index, value in enumerate(("", self.trial["restored_primary"]["signed_span_sha256"])):
            with self.subTest(case=index), patch.dict(artifact, signed_span_sha256=value):
                self.reject(((self.trial["trial_primary"], "signed_span_sha256", value),))

    def test_wired_recovery(self):
        """! @brief 유선 복구 실패나 부트 변경, 확정 실패를 다른 단계의 성공으로 덮지 않습니다."""
        for record in (self.recovery, self.last):
            self.reject(((record, "status", "FAIL"), (record, "bootloader_unchanged", False)))
        for record in (self.rotation, self.rc1):
            self.reject(((record["final"], "confirmed", False), (record["final"], "confirmed", 1)))

    def test_retained_security(self):
        """! @brief 등록 전후와 시험 부팅·복구 각 단계에서 EEPROM, 기존 본딩과 보안 등급을 확인합니다."""
        retained = (self.relayout["final"]["post_reset"], self.recovery["retained"],
                    self.rc1["preflight"]["retained"], self.cases["tfm_ble"]["baseline"]["retained"],
                    self.trial["trial_storage_and_bond"], self.trial["reverted_storage_and_bond"],
                    self.last["retained"])
        for index, record in enumerate(retained):
            with self.subTest(stage=index):
                self.reject(((record, "original_bond_record_bytes_equal", False),
                             (record["EEPROM"], "status", "FAIL"),
                             (record["existing_bond_gatt"], "status", "FAIL"),
                             (record["existing_bond_gatt"], "security_level", 3)))

    def test_trailer_exposure(self):
        """! @brief 두 예약 구간은 과거의 실행 코드·서명 여유와 LittleFS 사본에 걸칩니다."""
        geometry = load(check.EVIDENCE / "m36-nrf54l15dk-layout.json")["geometry"]
        result = check.trailer_exposure(geometry)
        self.assertEqual(result["matter_reserved_if_m36"], {
            "primary": {"primary_nonsecure": [0xB3000, 0xB5000], "primary_tlv_budget": [0xB5000, 0xB6000]},
            "secondary": {"staging_littlefs_copy": [0x15D000, 0x160000]},
        })
        self.assertIs(result["m40_prefix_covers_either_trailer"], False)
        self.assertEqual((result["read_without_layout"], result["migration_state"]), ("BLOCKED", "UNKNOWN"))

    def test_trailer_edges(self):
        """! @brief 한 바이트의 틈·추가 중첩과 이전 슬롯 끝의 변경을 각각 거부합니다."""
        geometry = load(check.EVIDENCE / "m36-nrf54l15dk-layout.json")["geometry"]
        for area, name, index, delta in (("primary", "nonsecure", 1, -1), ("primary", "tlv_budget", 0, -1),
                                         ("primary", "trailer", 0, -1), ("primary", "trailer", 1, 1),
                                         ("secondary", "trailer", 0, 1), ("secondary", "trailer", 1, -1)):
            region = geometry[area + "_components_end_exclusive"]
            bounds = region[name].copy()
            bounds[index] = hex(int(bounds[index], 16) + delta)
            with self.subTest(area=area, name=name, index=index), patch.dict(region, {name: bounds}):
                with self.assertRaises(Invalid):
                    check.trailer_exposure(geometry)
        geometry["staging_components_end_exclusive"]["littlefs_copy"][1] = "0x15ffff"
        with self.assertRaises(Invalid):
            check.trailer_exposure(geometry)


if __name__ == "__main__":
    unittest.main()
