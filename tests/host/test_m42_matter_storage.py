"""! @brief 보드에 쓰지 않고 Matter 저장소의 허용 경계와 거부 조건을 확인합니다."""

import importlib.util
from pathlib import Path
import unittest


SOURCE = Path(__file__).resolve().parents[2] / "tools/ci/m42_matter_storage.py"
SPEC = importlib.util.spec_from_file_location("m42_matter_storage", SOURCE)
assert SPEC is not None and SPEC.loader is not None
M = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(M)


class StorageTests(unittest.TestCase):
    """! @brief 초기 기록, 일반 업로드, 초기화와 전환을 구별합니다."""

    def test_transitions_require_known_matching_layouts(self):
        """! @brief 같은 이름의 미지원 배치나 서로 다른 프로필 전환은 거부합니다."""
        for current in ("off", "ext", "zip", "standard", "unknown", "secure_ble_dfu", "tfm_minimal",
                        "tfm_dfu_ble", "tfm_dfu_uart", "tfm_dfu_spi_nor"):
            for target in ("off", "ext", "zip", "standard", "unknown"):
                if current == target and target != "unknown":
                    M.transition(current, target)
                else:
                    with self.subTest(current=current, target=target), self.assertRaises(ValueError):
                        M.transition(current, target)

    def test_first_write_needs_independent_proof(self):
        """! @brief 빈 공장 페이지, 미사용 시험 키 저장소, 단일 도메인이 모두 필요합니다."""
        part = M.Span("rram", M.FACTORY, M.FACTORY + 1024)
        factory = ("matter_factory_data",)
        for state, blank, domains in (("unknown", True, factory), ("post_migration", True, factory),
                                      ("verified_unused_test_kmu", False, factory),
                                      ("verified_unused_test_kmu", True, ("mcuboot", *factory, "app"))):
            with self.assertRaises(ValueError):
                M.plan("off", "off", "factory", domains, part, state=state, pending=False, blank=blank)

    def test_regular_upload_excludes_boot_factory_and_pending_updates(self):
        """! @brief 기본 전체 순서, 미확정 갱신, 초기 이전 미완료 상태를 거부합니다."""
        part = M.Span("rram", M.BOOT_END, M.BOOT_END + 123)
        for domains in ((), ("mcuboot", "matter_factory_data", "app"), ("app", "app"),
                        ("mcuboot", "app"), ("matter_factory_data",)):
            with self.assertRaises(ValueError):
                M.plan("zip", "zip", "app", domains, part, state="post_migration", pending=False)
        for state, pending in (("unknown", False), ("post_migration", True), ("post_migration", None)):
            with self.assertRaises(ValueError):
                M.plan("zip", "zip", "app", ("app",), part, state=state, pending=pending)

    def test_budgets_match_both_w03_slot_limits(self):
        """! @brief 헤더를 포함한 본문 한도와 교환용 페이지를 각각 한 번씩 반영합니다."""
        for mode, app, update in (("off", 664, 664), ("zip", 860, 492), ("ext", 1336, 1336)):
            for operation, kib in (("app", app), ("download", update)):
                area = M.budget(mode, operation)
                self.assertEqual(area.end - area.start, kib * 1024)
                domains = ("app",) if operation == "app" else ()
                self.assertEqual(M.plan(mode, mode, operation, domains, area,
                                        state="post_migration", pending=False), area)
                for invalid in (area._replace(end=area.end + 1), area._replace(start=area.start - 1),
                                area._replace(end=area.start), area._replace(device="unknown")):
                    with self.assertRaises(ValueError):
                        M.plan(mode, mode, operation, domains, invalid, state="post_migration", pending=False)

    def test_unaligned_end_reserves_whole_last_page(self):
        """! @brief 마지막 한 바이트가 들어 있는 페이지까지 변경 범위로 셉니다."""
        data = M.Span("rram", M.BOOT_END, M.BOOT_END + M.PAGE + 1)
        erase = M.plan("off", "off", "app", ("app",), data, state="post_migration", pending=False)
        self.assertEqual(erase.end, M.BOOT_END + 2 * M.PAGE)

    def test_offset_receiver_must_skip_exchange_page(self):
        """! @brief W03 비압축 수신 주소를 거부하고 올바른 비교 기준을 확인합니다."""
        self.assertEqual(M.budget("off", "download").start, 0xb7000)
        with self.assertRaises(ValueError):
            M.plan("off", "off", "download", (), M.Span("rram", 0xb6000, 0xb7000),
                   state="post_migration", pending=False)

    def test_external_address_zero_does_not_mean_internal_boot(self):
        """! @brief 외장 보조 슬롯과 같은 주소의 내부 부트 영역을 구별합니다."""
        with self.assertRaises(ValueError):
            M.plan("ext", "ext", "download", (), M.Span("rram", 0, 100),
                   state="post_migration", pending=False)

    def test_reset_only_accepts_matter_settings(self):
        """! @brief 공장 페이지 및 일반 Settings까지 포함하는 초기화를 거부합니다."""
        for lower, upper in ((M.FACTORY, M.FS), (M.ZMS, M.END), (M.SETTINGS, M.END)):
            with self.assertRaises(ValueError):
                M.plan("zip", "zip", "reset", (), M.Span("rram", lower, upper),
                       state="post_migration", pending=False)

    def test_changed_byte_outside_the_selected_pages_is_caught(self):
        """! @brief 보호 영역, 부트로더, 교환용 페이지와 비어 있는 영역도 비교합니다."""
        before = bytes(M.END)
        allowed = M.Span("rram", M.BOOT_END, M.BOOT_END + M.PAGE)
        for address in (0, M.BOOT_END - 1, allowed.end, 0xb6000, 0x160000, M.FACTORY, M.ZMS,
                        M.FS, M.SETTINGS, M.END - 1):
            after = bytearray(before)
            after[allowed.start] = 1
            after[address] = 1
            with self.subTest(address=address), self.assertRaises(ValueError):
                M.compare(before, after, allowed)

    def test_three_operations_have_distinct_protected_regions(self):
        """! @brief 가상 최초 기록과 초기화에서 다른 보존 영역에 변화가 없음을 확인합니다."""
        result = M.simulate("off", b"\x53" * 1024, M.FACTORY + 1024)
        self.assertTrue(all(result["app_unchanged"].values()))
        for action, name in (("factory_only", "factory"), ("reset", "matter_zms")):
            unchanged = result[f"synthetic_{action}_unchanged"]
            self.assertEqual([key for key, same in unchanged.items() if not same], [name])
