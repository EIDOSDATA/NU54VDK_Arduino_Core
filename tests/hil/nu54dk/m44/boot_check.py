#!/usr/bin/env python3
"""! @brief M40에서 식별한 두 Nordic DK 중 명시한 한 대의 코드 앞부분만 비교합니다.
@details 기본 실행은 파일만 확인합니다. SWD 사용 시에도 보드·코어 초기화, 정지·리셋,
잠금 해제, 플래시 작업, 저장소·KMU 접근과 메모리 원문 저장을 하지 않습니다.
"""
from __future__ import annotations

from contextlib import chdir, redirect_stdout
import gc
import hashlib
import io
import json
import logging
from pathlib import Path
import struct
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[4]
sys.path[:0] = [str(ROOT / "tools/ci"), str(ROOT / "tools/nu54-builder/src")]
from m44_matter_observations import Parser, load, require
from m44_preservation_check import EVIDENCE, verified_hex
from m42_matter_security import digest

LIMIT = 52 * 1024
CHUNK = 1024
LOCAL_BLINK = "0b2da5612356a64d334818ba39c1ec1eec8fc41a0d087512fdb89fb2c542ffbf"
DLL = "072979edf711d6c2e171e40017ae0218345aa224d20ef3424c62a2f83cd12e2f"


def retained_blink(target, path):
    """! @brief 해당 프로브의 마지막 성공 기록·보존 ELF·설치본 산출물을 대조합니다."""
    from nu54_builder_impl.upload_receipt import uploaded_elf

    retained = uploaded_elf(target)
    receipt = load(retained.parent / "upload.json")
    manifest = load(path.with_suffix(".nu54-build.json"))
    require(manifest["product_identity"] == {"package_version": "0.9.0", "source_version": "0.9.0"}
            and manifest["context"]["ncs_version"] == "v3.4.2"
            and manifest["context"]["toolchain_bundle_id"] == "5f5ef0cea0"
            and "feature_set=standard" in manifest["fqbn"].split(":")[-1].split(",")
            and path.name == "Blink.ino.hex", "로컬 설치본")
    for ext in ("hex", "elf", "bin", "map"):
        require(digest(path.with_suffix("." + ext)) == manifest["artifacts"][ext]["sha256"], "설치본 지문")
    require(receipt["hex_sha256"] == LOCAL_BLINK == manifest["artifacts"]["hex"]["sha256"]
            and receipt["elf_sha256"] == manifest["artifacts"]["elf"]["sha256"] == digest(retained),
            "업로드 기록")


def references(blink: Path, boot: Path, radio: Path, retained=None):
    """! @brief 지정한 지문과 일치하는 HEX에서 첫 52 KiB 안의 실제 적재 구간만 선택합니다."""
    ready = load(EVIDENCE / "m44-dk-readiness-windows11.json")
    old = load(EVIDENCE / "m41-v090-ozone-launcher-fix-windows11.json")
    pins = (("m41_blink", blink, old["upload"]["hex_sha256"]),
            ("rc4_mcuboot", boot, ready["dk_a"]["light_identity"]["mcuboot_hex_sha256"]),
            ("rcp_5", radio, ready["dk_b_rcp"]["candidate"]["files"]["zephyr.hex"]["sha256"]))
    if retained is not None:
        pins += (("local_blink", retained, LOCAL_BLINK),)
    result = {}
    for label, path, expected in pins:
        image = verified_hex(path, expected)
        spans = [(start, min(stop, LIMIT)) for start, stop in image.segments() if start < LIMIT]
        require(spans and spans[0][0] == 0, "비교 시작")
        result[label] = [(start, stop, hashlib.sha256(image.tobinstr(start=start, end=stop - 1)).digest())
                         for start, stop in spans]
    runtime = load(EVIDENCE / "m41-v090-ozone-fixed-runtime.json")["board_after"]
    vector = runtime["verified_flash_segments"][0]
    require(runtime["hex_sha256"] == old["upload"]["hex_sha256"]
            and vector["start_hex"] == "0x0" and vector["bytes"] == 1148, "M41 선두 구간")
    result["m41_first_segment"] = [(0, 1148, bytes.fromhex(vector["sha256"]))]
    require(result["m41_blink"][0] == result["m41_first_segment"][0], "M41 교차 대조")
    return result


def compare(data, refs):
    """! @brief 지문과 메모리 내용을 출력하지 않고 원본별 일치 여부만 반환합니다."""
    require(len(data) == LIMIT, "코드 길이")
    result = {}
    for label, spans in refs.items():
        require(spans and all(0 <= start < end <= LIMIT for start, end, _ in spans), "비교 범위")
        result[label] = {"compared_bytes": sum(end - start for start, end, _ in spans),
                         "matched": all(hashlib.sha256(memoryview(data)[start:end]).digest() == expected
                                        for start, end, expected in spans)}
    return result


def read_prefix(dp, ap, refs):
    """! @brief SDK의 디버그 포트에서 AP0의 주소와 전송 단위만 설정하고 데이터는 읽기만 합니다."""
    target_id = dp.read_dp(0x24)
    require(target_id & 0xFFF == 0x289 and target_id & 0xF0000 == 0xC0000, "Nordic nRF54L")
    ident = dp.read_ap(ap.AP_IDR)
    require((ident & ap.AP_IDR_CLASS_MASK) >> ap.AP_IDR_CLASS_SHIFT == ap.AP_CLASS_MEM_AP
            and ident & 15 in (ap.AP_TYPE_AHB, ap.AP_TYPE_AHB5, ap.AP_TYPE_AHB5_HPROT), "AHB-AP")
    initial = dp.read_ap(ap.MEM_AP_CSW)
    require(initial & ap.CSW_DEVICEEN and not initial & ap.CSW_TINPROG, "접근 불가 또는 사용 중")
    address = dp.read_ap(ap.MEM_AP_TAR)
    data = bytearray()
    try:
        port = ap.AccessPort.create(dp, ap.APv1Address(0))
        require(isinstance(port, ap.AHB_AP) and port.original_csw == initial, "접근 포트 상태")
        for start in range(0, LIMIT, CHUNK):
            require(start == len(data) and start + CHUNK <= LIMIT, "코드 범위")
            block = port.read_memory_block32(start, CHUNK // 4)
            require(len(block) == CHUNK // 4, "전송 길이")
            data.extend(struct.pack("<256I", *block))
        require(any(data) and data.count(255) < LIMIT, "비어 있거나 읽기 불가")
        return compare(data, refs)
    finally:
        data[:] = bytes(len(data))
        try:
            dp.write_ap(ap.MEM_AP_TAR, address)
        finally:
            try:
                dp.write_ap(ap.MEM_AP_CSW, initial)
            finally:
                dp.flush()


def compare_on_port(dp, dap, ap, refs):
    """! @brief 기존 전원 요청을 거부하고 이번 연결에서 요청한 전원만 해제합니다."""
    seq = dp.create_connect_sequence()
    seq.remove_task("lock_probe")
    seq.remove_task("unlock_probe")
    requested = False

    def power_up():
        """! @brief 전원 요청 도중의 오류에도 해제를 시도할 수 있도록 표시합니다."""
        nonlocal requested
        require(dp.dpidr.version == 2, "디버그 포트 버전")
        mask = dap.CSYSPWRUPREQ | dap.CDBGPWRUPREQ
        require(not dp.read_reg(dap.DP_CTRL_STAT) & mask, "기존 디버그 전원 요청")
        requested = True
        require(dp.power_up_debug(), "디버그 전원 요청 실패")

    seq.replace_task("power_up_debug", power_up)
    dp.probe.lock()
    try:
        seq.invoke()
        require(requested, "디버그 연결 순서")
        return read_prefix(dp, ap, refs)
    finally:
        try:
            if requested:
                require(dp.power_down_debug(), "디버그 요청 종료")
        finally:
            dp.probe.unlock()


def check_selected(link, serial, digest_fn, expected):
    """! @brief 선택 요청과 실제로 열린 USB 프로브의 지문을 함께 확인합니다."""
    require(digest_fn(str(link.serial_number)) == digest_fn(serial) == expected, "실제 프로브 불일치")


def sample(role, refs, libraries, retained):
    """! @brief 고정 프로브 하나에 배타 잠금과 자동 업데이트 금지를 적용합니다."""
    from nu54_builder_impl.dk_upload import DkTarget
    from nu54_builder_impl.locking import probe_lock
    from nu54_builder_impl.probe_guard import guard_probe, probe_digest
    from pyocd.core.session import Session
    from pyocd.coresight import ap, dap
    from pyocd.probe.jlink_probe import JLinkProbe

    boards = load(EVIDENCE / "m40-ncs342-thread-two-dk.json")["boards"]
    ids = {tag: item["probe_sha256"] for tag, item in boards.items()}
    require(retained is None or role == "A", "설치본 기록 대상")
    probes = JLinkProbe.get_all_connected_probes()
    libraries.extend(probe._link._library for probe in probes)
    by_hash = {probe_digest(probe.unique_id): probe for probe in probes}
    require(set(ids) == {"A", "B"} and len(probes) == len(by_hash) == 2
            and set(by_hash) == set(ids.values()) and role in ids, "두 DK의 프로브 대응")
    probe = by_hash[ids[role]]
    with probe_lock(probe.unique_id, timeout_seconds=0), tempfile.TemporaryDirectory() as empty, chdir(empty):
        if retained is not None:
            retained_blink(DkTarget(probe.unique_id, "", "J-Link"), retained)
        proof = guard_probe(probe, expected_sha256=ids[role], allow_jlink_backend=True)
        require(proof["dll_sha256"] == DLL and not proof["events"], "J-Link DLL")
        session = Session(probe, auto_open=False, options={
            "project_dir": empty, "no_config": True, "target_override": "nrf54l",
            "dap_protocol": "swd", "connect_mode": "attach", "auto_unlock": False, "resume_on_disconnect": False,
            "jlink.power": False, "jlink.device": None, "jlink.non_interactive": False,
            "frequency": 1000000, "cache.enable_memory": False, "cache.enable_register": False})
        try:
            session.open(init_board=False)
            require(proof["automatic_firmware_update"] == "DISABLED_BEFORE_OPEN", "프로브 설정")
            check_selected(probe._link, probe.unique_id, probe_digest, ids[role])
            result = compare_on_port(session.target.dp, dap, ap, refs)
            check_selected(probe._link, probe.unique_id, probe_digest, ids[role])
        finally:
            session.close()
            require(not probe.is_open and proof["events"]
                    and proof["events"][-1].get("operation") == "native_close"
                    and proof["events"][-1].get("status") == "RETURNED"
                    and not probe._link._observer_warning_count[0], "프로브 종료 또는 경고")
    return {"role": role, "result": "PREFIX_COMPARISON_ONLY", "bytes": LIMIT, "matches": result,
            "write_authorized": False, "session_closed": True, "probe_verified_before_after": True,
            "current_layout": "UNKNOWN",
            "pending_update": "UNKNOWN", "key_state": "UNKNOWN"}


def main():
    """! @brief 명시적으로 선택한 기기 이외에는 디버그 연결을 열지 않습니다."""
    parser = Parser(description="M44-W01 고정 코드 영역의 제한된 대조")
    parser.add_argument("--blink", type=Path, required=True)
    parser.add_argument("--boot", type=Path, required=True)
    parser.add_argument("--radio", type=Path, required=True)
    parser.add_argument("--retained-blink", type=Path)
    parser.add_argument("--read-prefix", choices=("A", "B"))
    args = parser.parse_args()
    logging.disable(logging.CRITICAL)
    libraries = []
    failure = None
    try:
        with redirect_stdout(io.StringIO()):
            retained = args.retained_blink.resolve() if args.retained_blink else None
            refs = references(args.blink, args.boot, args.radio, retained)
            result = sample(args.read_prefix, refs, libraries, retained) if args.read_prefix else {"result": "FILES_ONLY"}
    except Exception as exc:
        tb = exc.__traceback__
        line = 0
        while tb:
            if tb.tb_frame.f_code.co_filename == __file__:
                line = tb.tb_lineno
            tb = tb.tb_next
        failure = f"코드 비교 중단 ({type(exc).__name__}, {line})\n"
    #! @brief J-Link 객체의 소멸자가 끝날 때까지 DLL을 유지합니다.
    gc.collect()
    if failure:
        parser.exit(1, failure)
    print(json.dumps(result))


if __name__ == "__main__":
    main()
