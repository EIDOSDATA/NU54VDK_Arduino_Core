#!/usr/bin/env python3
"""! @brief M44-W01 두 DK의 보존 조건을 빌드 파일과 이력으로만 대조합니다.
@details 기기 접근·복구·업로드를 하지 않습니다. 과거 배치를 현재 배치로 간주하지 않습니다.
"""
from __future__ import annotations

from datetime import datetime
import hashlib
import io
import json
import re
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools/ci"))
import m42_matter_storage as storage
import m44_onboarding_check as onboarding
import m44_rcp_check as rcp
from m42_matter_layout import config
from m42_matter_security import digest
from m44_matter_observations import Parser, load, require

EVIDENCE = storage.EVIDENCE
M35 = {"ps": (0x80000, 0x84000), "its": (0x84000, 0x88000), "otp": (0x88000, 0x8A000)}
M36 = {"ps": (0x10000, 0x14000), "its": (0x14000, 0x18000), "otp": (0x18000, 0x1A000)}


def verified_hex(path, expected):
    """! @brief 실제로 해석하는 HEX 바이트가 원장의 지문과 일치해야 합니다."""
    from intelhex import IntelHex

    data = path.read_bytes()
    require(hashlib.sha256(data).hexdigest() == expected, "비교 원본")
    return IntelHex(io.StringIO(data.decode("ascii")))


def page_span(segments):
    """! @brief 정렬된 적재 구간의 바깥쪽 페이지 경계와 실제 레코드 크기를 구합니다."""
    require(segments, "빈 이미지")
    last = total = 0
    for start, end in segments:
        require(type(start) is int and type(end) is int and last <= start < end <= storage.END, "이미지 순서")
        total += end - start
        last = end
    page = storage.PAGE
    return (segments[0][0] // page * page, (last + page - 1) // page * page), total


def overlap(span, ranges):
    """! @brief 반열린 주소 규칙으로 지우기 페이지와 다른 배치의 겹치는 구간을 반환합니다."""
    lo, hi = span
    return {name: [max(lo, start), min(hi, end)] for name, (start, end) in ranges.items()
            if max(lo, start) < min(hi, end)}


def exposure(segments):
    """! @brief 뒤쪽 보호 영역과 이전 TF-M 저장소의 위험을 별도 보고합니다."""
    span, count = page_span(segments)
    return {"page_envelope": list(span), "page_count": (span[1] - span[0]) // storage.PAGE,
            "hex_record_bytes": count, "page_bytes_outside_records": span[1] - span[0] - count,
            "matter_tail_overlap": overlap(span, storage.PROTECTED),
            "if_m35": overlap(span, M35), "if_m36": overlap(span, M36),
            "if_m36_boot": overlap(span, {"mcuboot": (0, 0xF800)}),
            "current_layout": "UNKNOWN", "pending_update": "UNKNOWN", "key_state": "UNKNOWN",
            "preservation": "NOT_PROVEN", "programming": "BLOCKED"}


def staging_exposure(geometry):
    """! @brief 앱 기록과 구별하여 공장 자료·Matter 저장소 준비 시의 별도 위험을 표시합니다."""
    parts = geometry["partitions_end_exclusive"]
    require(tuple(int(x, 16) for x in parts["boot_partition"]) == (0, 0xF800)
            and tuple(int(x, 16) for x in parts["migration_partition"]) == (0x157000, storage.FS),
            "M36 부트와 이전 영역")
    staging = {name: tuple(int(x, 16) for x in bounds)
               for name, bounds in geometry["staging_components_end_exclusive"].items()}
    require(staging == {"journal_a": (0x157000, 0x158000), "journal_b": (0x158000, 0x159000),
                        "littlefs_copy": (0x159000, 0x161000), "settings_copy": (0x161000, 0x16A000),
                        "manifest_and_metadata": (0x16A000, 0x16C000)}, "M36 이전 사본")
    return {name: overlap(storage.PROTECTED[name], staging) for name in ("factory", "matter_zms")}


def verify_history(history, upload, blink, legacy):
    """! @brief M40 이전 상태 복원과 M41의 후속 기록, M37의 과거 본딩을 보드별로 구분합니다."""
    boards = history["boards"]
    require(history["final_status"] == "PASS" and set(boards) == {"A", "B"}, "M40 기기")
    a, b = (boards[tag]["probe_sha256"] for tag in ("A", "B"))
    require(a != b and a == upload["target"]["probe_sha256"] == blink["target_sha256"]
            and b == legacy["hardware"]["probe_sha256"], "기기 이력 혼입")
    item = upload["upload"]
    for board in boards.values():
        scratch = board["scratch_pretest"]
        restored = board["restore"]
        require(scratch["probe_sha256"] == board["probe_sha256"] and scratch["erased"] is True
                and (int(scratch["start"], 16), int(scratch["end"], 16)) == (0xD0000, 0xD8000),
                "M40 임시 영역")
        require(datetime.fromisoformat(scratch["utc"]) < datetime.fromisoformat(restored["utc"])
                < datetime.fromisoformat(item["finished_at_utc"].replace("Z", "+00:00")), "기록 순서")
        require(restored["probe_sha256"] == board["probe_sha256"]
                and board["prefix_size_bytes"] == int(restored["range_end_exclusive"], 16) == 0xB0000
                and restored["original_sha256"] == restored["restored_sha256"] == board["prefix_pretest_sha256"]
                and restored["settings_scratch_returned_to_erased"] is True, "M40 복원 근거")
    require(item["status"] == "PASS" and item["feature_set"] == "standard"
            and item["hex_sha256"] == blink["hex_sha256"] and blink["all_hex_segments_match"] is True
            and item["bytes_programmed"] == item["sectors_erased"] * storage.PAGE == 0x14000,
            "M41 기록 근거")
    old = [(int(s["start_hex"], 16), int(s["end_exclusive_hex"], 16)) for s in blink["verified_flash_segments"]]
    require(old == [(0, 0x47C), (0x480, 0x11A44), (0x11A50, 0x13FDC)]
            and all(s["bytes"] == end - start for s, (start, end) in zip(blink["verified_flash_segments"], old))
            and page_span(old) == ((0, 0x14000), 81868), "Blink 구간")
    require(legacy["restore"]["status"] == legacy["restore"]["existing_bond_gatt"]["status"] == "PASS",
            "M37 기존 본딩 근거")
    return {"m40_restored_prefix_bytes_each": 0xB0000, "m41_a_verified_bytes": 81868,
            "m41_a_page_bytes": 0x14000, "m37_b_existing_bond": "HISTORICAL_ONLY",
            "usable_current_backup": "UNVERIFIED"}


def previous_installations():
    """! @brief 교차 검증에 사용하는 기존 이력 파일만 엽니다."""
    return (load(EVIDENCE / "m36-nrf54l15dk-feature-sets-runtime.json"),
            load(EVIDENCE / "m37-nrf54l15dk-public-070-relayout-runtime.json"),
            load(EVIDENCE / "m37-nrf54l15dk-signing-rotation-recovery-runtime.json"),
            load(EVIDENCE / "m37-v0.8.0-rc1-package-and-runtime.json")["nordic_dk_runtime"],
            load(EVIDENCE / "m39-ncs342-radio-two-dk.json")["board_roles"])


def verify_previous(boards, upload, standard, relayout, rotation, rc1, radio):
    """! @brief B의 예전 Blink와 후속 복구, 두 기기의 서로 다른 복원 범위를 구분합니다."""
    require(set(boards) == set(radio) == {"A", "B"}, "두 DK의 역할")
    profile = standard["profiles"]["standard"]
    before = profile["physical"]
    recovery = standard["restore"]
    blink = rc1["cases"]["blink"]
    probe = boards["B"]["probe_sha256"]
    require(before["probe_sha256"] == relayout["probe_sha256"] == rotation["probe_sha256"]
            == rc1["probe_sha256"] == probe, "B의 이력 혼입")
    require(before["profile"] == "standard" and before["upload_pass"] is True
            and before["status"] == recovery["status"] == blink["status"] == blink["upload"]["status"] == "PASS"
            and int(recovery["firmware_and_slots_end_exclusive"], 16) == 0x157000
            and tuple(int(x, 16) for x in recovery["littlefs_range"]) == (0x16C000, 0x174000)
            and re.fullmatch("[0-9a-f]{64}", recovery["original_sha256"])
            and recovery["original_sha256"] == recovery["restored_sha256"]
            and profile["artifact_sha256"]["hex"]["sha256"] == blink["upload"]["hex_sha256"] == upload["hex_sha256"]
            and blink["upload"]["elf_sha256"] != upload["elf_sha256"], "Blink 교차 이력")

    def confirmed(image):
        """! @brief 보드별 서명 구간과 확인 표시를 동시에 비교합니다."""
        require(image["primary_image_ok"] == "0x01"
                and type(image["signed_span_bytes"]) is int and image["signed_span_bytes"] > 0
                and re.fullmatch("[0-9a-f]{64}", image["signed_span_sha256"]), "과거 확정 기록")
        return image["signed_span_bytes"], image["signed_span_sha256"]

    approved = rotation["cases"]["approved_wired_recovery"]
    cases = rc1["cases"]
    trial = cases["tfm_ble"]["receipt"]
    baseline = cases["tfm_ble"]["baseline"]
    last = cases["wired_recovery"]
    require(all(item["status"] == "PASS" for item in (relayout, relayout["final"], rotation, rotation["final"],
                approved, rc1, baseline, cases["tfm_ble"], last, rc1["final"]))
            and rotation["final"]["confirmed"] is True and rc1["final"]["confirmed"] is True
            and rc1["final"]["image"] == "RC1 tfm_dfu_ble"
            and approved["bootloader_unchanged"] is True and last["bootloader_unchanged"] is True, "과거 복구 결과")
    require(confirmed(relayout["final"]["image"]) == confirmed(rotation["prior_state"]["primary"])
            and confirmed(approved["primary_confirmed"]) == confirmed(rc1["preflight"]["primary"]),
            "이전 단계와 다음 단계의 이미지 불일치")
    final = confirmed(last["primary_confirmed"])
    pending = trial["trial_primary"]
    candidate = cases["tfm_ble"]["trial_signed"]
    require(confirmed(baseline["confirmed_primary"]) == confirmed(trial["restored_primary"]) == final
            and pending["primary_image_ok"] == "0xff"
            and type(pending["signed_span_bytes"]) is type(candidate["signed_span_bytes"]) is int
            and pending["signed_span_bytes"] == candidate["signed_span_bytes"] == final[0]
            and re.fullmatch("[0-9a-f]{64}", pending["signed_span_sha256"])
            and pending["signed_span_sha256"] == candidate["signed_span_sha256"]
            and pending["signed_span_sha256"] != final[1], "시험 부팅과 복구 이력")
    for retained in (relayout["final"]["post_reset"], approved["retained"], rc1["preflight"]["retained"],
                     baseline["retained"], trial["trial_storage_and_bond"], trial["reverted_storage_and_bond"],
                     last["retained"]):
        bond = retained["existing_bond_gatt"]
        require(retained["original_bond_record_bytes_equal"] is True
                and retained["EEPROM"]["status"] == bond["status"] == "PASS"
                and bond["security_level"] == 4, "과거 저장소·본딩 검증")

    times = [before["completed_utc"], recovery["utc"]]
    for record in (relayout, rotation, rc1):
        times.extend((record["started_utc"], record["completed_utc"]))
    stamps = [datetime.fromisoformat(t) for t in times]
    require(all(x < y for x, y in zip(stamps, stamps[1:])), "B의 기록 순서")
    for tag, board in boards.items():
        restored = radio[tag]["restored_original_prefix"]
        date = datetime.fromisoformat(restored["utc"])
        require(radio[tag]["probe_sha256"] == restored["probe_sha256"] == board["probe_sha256"]
                and int(restored["range_end_exclusive"], 16) == 0x60000
                and re.fullmatch("[0-9a-f]{64}", restored["original_sha256"])
                and restored["original_sha256"] == restored["restored_sha256"]
                and stamps[-1] < date < datetime.fromisoformat(board["scratch_pretest"]["utc"]), "M39 복원")
    return {"B_blink_same_hex_before_recovery": ["M36 standard", "M37 RC1"],
            "B_historical_confirmed": "RC1 tfm_dfu_ble", "B_current_installation": "UNKNOWN",
            "m39_restored_prefix_bytes_each": 0x60000, "m39_m40_same_range": False,
            "existing_bond_and_eeprom": "HISTORICAL_ONLY", "current_pending": "UNKNOWN"}


def blink_models(local, m41):
    """! @brief 두 Blink의 빈 부분을 0xFF로 채운 가설을 같은 길이의 과거 복원 지문과 비교합니다."""
    record = load(EVIDENCE / "m44-preservation-windows11.json")["code_comparison"]["references"]
    reference = load(EVIDENCE / "m41-v090-ozone-launcher-fix-windows11.json")["upload"]
    radio = previous_installations()[-1]
    boards = load(EVIDENCE / "m40-ncs342-thread-two-dk.json")["boards"]
    results = {}
    for name, path, sha in (("local_blink", local, record["local_blink"]["artifact_hex_sha256"]),
                            ("m41_blink", m41, reference["hex_sha256"])):
        image = verified_hex(path, sha)
        require(image.segments() == [(0, 0x47C), (0x480, 0x11A44), (0x11A50, 0x13FDC)], "Blink 모델 구간")
        image.padding = 0xFF
        results[name] = {}
        for stage, end, source, field in (("M39", 0x60000, radio, "restored_original_prefix"),
                                          ("M40", 0xB0000, boards, "restore")):
            model = hashlib.sha256(image.tobinstr(start=0, end=end - 1)).hexdigest()
            matches = {}
            for tag in ("A", "B"):
                row = source[tag][field]
                require(int(row["range_end_exclusive"], 16) == end
                        and row["original_sha256"] == row["restored_sha256"], "모델 비교 범위")
                matches[tag] = row["restored_sha256"] == model
            results[name][stage] = {"bytes": end, "matched": matches}
    return {"padding": "0xff", "history_only": results, "current_tail": "UNKNOWN"}


def trailer_exposure(geometry):
    """! @brief 상태용 예약 영역이 다른 배치의 코드나 이전 사본과 중첩되는지 확인합니다."""
    areas = {}
    for region in ("primary", "secondary", "staging"):
        for key, addr in geometry[region + "_components_end_exclusive"].items():
            areas[region + "_" + key] = tuple(int(x, 16) for x in addr)
    size = storage.TRAILER["off"]
    _, start, end = storage.SECONDARY["off"]
    require(start == storage.PRIMARY_END["off"], "Matter 슬롯 경계")
    slots = {"primary": (start - size, start), "secondary": (end - size, end)}
    collisions = {name: overlap(bounds, areas) for name, bounds in slots.items()}
    require(collisions["primary"] == {"primary_nonsecure": [0xB3000, 0xB5000],
                                      "primary_tlv_budget": [0xB5000, 0xB6000]}
            and collisions["secondary"] == {"staging_littlefs_copy": [0x15D000, 0x160000]},
            "Matter 상태 영역의 기존 용도")
    require(areas["primary_trailer"] == (0xB6000, 0xB8000)
            and areas["secondary_trailer"] == (0x155000, 0x157000), "M36 상태 영역")
    return {"matter_reserved_if_m36": collisions, "m40_prefix_covers_either_trailer": False,
            "read_without_layout": "BLOCKED", "migration_state": "UNKNOWN"}


def risk_config(flags, app):
    """! @brief 보안 초기화와 키 슬롯 선택을 확인합니다. 설정으로 실제 슬롯 상태를 추정하지 않습니다."""
    require(flags.get("CONFIG_HW_UNIQUE_KEY_WRITE_ON_CRYPTO_INIT") != "y"
            and flags.get("CONFIG_CRACEN_IKG_SEED_LOAD") == "y"
            and flags.get("CONFIG_CRACEN_IKG_SEED_KMU_SLOT") == "183", "HUK 설정")
    if app:
        require(flags.get("CONFIG_CHIP_CRYPTO_PSA_DAC_PRIV_KEY_KMU_ENCRYPTED") == "y"
                and flags.get("CONFIG_CHIP_CRYPTO_PSA_DAC_PRIV_KEY_KMU_SLOT_ID") == "176", "DAC 설정")
    return {"auto_huk": False, "ikg_first_slot": 183,
            "automatic_invalidation_slot_setup": flags.get("CONFIG_CRACEN_PROVISION_PROT_RAM_INV_SLOTS_ON_INIT") == "y",
            "diagnostic_boot": "BLOCKED"}


def light_exposure(segments):
    """! @brief 후보 4의 조명에 서명된 연속 구간 하나만 허용합니다."""
    require(segments == [(storage.BOOT_END, 0x9F578)], "서명 앱 범위")
    result = exposure(segments)
    require(result["page_envelope"] == [storage.BOOT_END, 0xA0000]
            and result["hex_record_bytes"] == 599416 and not result["matter_tail_overlap"], "조명 범위")
    return result


def rcp_exposure(candidate, expected):
    """! @brief 5차 RCP의 여섯 파일·적재 구간과 설정을 원장에 고정합니다."""
    checked = json.loads(json.dumps(candidate))
    require(expected["selected_attempt"] == 5 and checked == expected["candidate"], "RCP 5차 원본")
    result = exposure(checked["segments"])
    require(result["page_envelope"] == checked["page_envelope"] == [0, 0x1A000]
            and result["hex_record_bytes"] == 106106 and not result["matter_tail_overlap"], "RCP 페이지")
    return result


def inspect(workspace: Path, build: Path, installed: Path, report: Path, rcp_build: Path):
    """! @brief 두 후보와 복원 이력을 고정한 뒤 보호 조건만 반환합니다."""
    ready = load(onboarding.READY)
    early = load(EVIDENCE / "m35-tfm-ns-nrf54l15dk-runtime.json")["layout"]
    require(early["ranges_end_exclusive"] is True, "M35 종료 주소")
    names = {"ps": "protected_storage", "its": "internal_trusted_storage", "otp": "otp_reserved"}
    for label, name in names.items():
        require(tuple(int(x, 16) for x in early[f"secure_{name}_rram"]) == M35[label], "M35 저장소 주소")
    geometry = load(EVIDENCE / "m36-nrf54l15dk-layout.json")["geometry"]
    layout = geometry["partitions_end_exclusive"]
    for label, bounds in M36.items():
        require(tuple(int(x, 16) for x in layout[f"tfm_{label}_partition"]) == bounds, "M36 저장소 주소")
    two_dk = load(EVIDENCE / "m40-ncs342-thread-two-dk.json")
    blink = load(EVIDENCE / "m41-v090-ozone-launcher-fix-windows11.json")
    history = verify_history(two_dk, blink,
                             load(EVIDENCE / "m41-v090-ozone-fixed-runtime.json")["board_after"],
                             load(EVIDENCE / "m37-nrf54l15dk-release-boundaries-runtime.json"))
    history.update(verify_previous(two_dk["boards"], blink["upload"], *previous_installations()))
    history["trailer_check"] = trailer_exposure(geometry)
    onboarding.inspect(workspace, build, installed, report)
    app = verified_hex(installed / "MatterLightBulb.ino.hex", ready["dk_a"]["light_identity"]["signed_hex_sha256"])
    a = light_exposure(app.segments())
    a["if_factory_or_zms_initialized_on_m36"] = staging_exposure(geometry)
    a["m41_overlap"] = overlap(a["page_envelope"], {"blink_pages": (0, history["m41_a_page_bytes"])})
    for domain in ("app", "mcuboot"):
        cfg = build / domain / "zephyr/.config"
        require(digest(cfg) == ready["dk_a"]["configuration"][domain]["sha256"], "보안 설정 지문")
        a[domain] = risk_config(config(cfg), domain == "app")
    b = rcp_exposure(rcp.inspect(rcp_build), ready["dk_b_rcp"])
    return {"result": "OFFLINE_ONLY", "history": history, "A": a, "B": b,
            "device_access": False, "write_authorized": False, "key_provisioning": "BLOCKED"}


def main():
    """! @brief 입력 오류와 비공개 파일 내용을 분리합니다."""
    parser = Parser(description="조명 후보 4와 RCP 5차의 보존 조건 확인")
    for name in ("workspace", "build", "installed", "build-check", "rcp-build"):
        parser.add_argument("--" + name, type=Path, required=True)
    parser.add_argument("--blink-models", nargs=2, type=Path, metavar=("LOCAL_HEX", "M41_HEX"),
                        help="나머지를 빈 상태로 가정한 Blink 두 종과 과거 복원 구간을 대조합니다.")
    args = parser.parse_args()
    try:
        result = inspect(args.workspace, args.build, args.installed, args.build_check, args.rcp_build)
        if args.blink_models:
            result["blink_models"] = blink_models(*args.blink_models)
    except Exception as exc:
        parser.exit(1, f"보존 검사 중단 ({type(exc).__name__})\n")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
