#!/usr/bin/env python3
"""! @brief M44-W01의 설치 후보 4에서 개발용 등록 자료와 서명 앱의 관계만 검사합니다.
@details 기기·컨트롤러 접근이나 주입 없이 고정 SDK에서 이미 생성한 시험 자료만 읽습니다.
"""
from __future__ import annotations

import contextlib
from datetime import datetime, timezone
import hmac
import io
import json
from pathlib import Path
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools/ci"))
from m42_matter_layout import config
from m42_matter_security import check_factory, digest, sdk_source
from m44_matter_observations import Invalid, LEDGERS, Parser, light_identity, load, require

VID = 0xFFF1
PID = 0x8000
LOCK = ROOT / "tools/ci/ncs-3.4.2.lock.json"
READY = LEDGERS["rc4"].with_name("m44-dk-readiness-windows11.json")
PAA = "development/paa-root-certs/Chip-Test-PAA-FFF1-Cert.der"
SIGNER = "development/cd-certs/Chip-Test-CD-Cert.der"


def sdk_helpers(workspace: Path):
    """! @brief 고정 Matter 커밋과 비교한 SDK의 등록·TLV 구현만 사용합니다."""
    lock = load(LOCK)
    project = workspace / "modules/lib/matter"
    revision = lock["west_projects"]["matter"]["revision"]
    head = subprocess.check_output(["git", "-C", project, "rev-parse", "HEAD"], text=True).strip()
    require(head == revision and lock["ncs"]["tag"] == "v3.4.2", "SDK 리비전")
    for name in ("scripts/tools/spake2p/spake2p.py", "src/setup_payload/python/Base38.py",
                 "src/setup_payload/python/SetupPayload.py", "src/controller/python/matter/__init__.py",
                 "src/controller/python/matter/tlv/__init__.py", "src/controller/python/matter/tlv/tlvlist.py"):
        sdk_source(project, name)
    for name in (PAA, SIGNER, "development/attestation/Matter-Development-DAC-FFF1-8000-Cert.der",
                 "development/attestation/Matter-Development-PAI-FFF1-noPID-Cert.der"):
        ref = subprocess.check_output(["git", "-C", project, "show", revision + ":credentials/" + name])
        require((project / "credentials" / name).read_bytes() == ref, "SDK 공개 인증서")
    header = sdk_source(project, "src/platform/nrfconnect/CHIPDevicePlatformConfig.h")
    paths = [str(project / item) for item in
             ("scripts/tools/spake2p", "src/setup_payload/python", "src/controller/python")]
    sys.path[:0] = paths
    try:
        import spake2p
        from SetupPayload import SetupPayload
        from matter.tlv import TLVReader
    finally:
        del sys.path[:len(paths)]
    return project / "credentials", header, spake2p, SetupPayload, TLVReader


def validate_codes(fields: dict, lines: str, spake, payload_type) -> None:
    """! @brief 범위를 검사한 후 검증자·수동 입력·BLE용 QR 문자열을 메모리 안에서 재생성합니다."""
    for name in ("version", "vendor_id", "product_id", "discriminator", "passcode", "spake2_it"):
        require(type(fields.get(name)) is int, "공장 데이터 정수 형식")
    require((fields["version"], fields["vendor_id"], fields["product_id"]) == (1, VID, PID),
            "공장 데이터 제품")
    code, disc = fields["passcode"], fields["discriminator"]
    require(0 < code <= 99999999 and code not in spake.INVALID_PASSCODES and 0 <= disc <= 4095,
            "등록 입력 범위")
    salt, count, value = fields["spake2_salt"], fields["spake2_it"], fields["spake2_verifier"]
    require(type(salt) is bytes and 16 <= len(salt) <= 32 and 1000 <= count <= 100000 and
            type(value) is bytes and len(value) == 97, "등록 검증자 형식")
    require(hmac.compare_digest(spake.generate_verifier(code, salt, count), value), "등록 검증자 불일치")
    payload = payload_type(disc, code, rendezvous=2, vid=VID, pid=PID)
    wanted = "Manualcode : " + payload.generate_manualcode() + "\nQRCode : " + payload.generate_qrcode()
    require(hmac.compare_digest(lines.removesuffix("\n").encode(), wanted.encode()), "등록 자료 불일치")


def certificate(raw: bytes, authority: bool):
    """! @brief 인증서 사용 기간과 발급 권한을 검사합니다."""
    from cryptography import x509

    cert = x509.load_der_x509_certificate(raw)
    now = datetime.now(timezone.utc)
    require(cert.not_valid_before_utc <= now <= cert.not_valid_after_utc and
            cert.extensions.get_extension_for_class(x509.BasicConstraints).value.ca is authority,
            "인증서 유효 기간 또는 용도")
    return cert


def verify_cd(header: str, binary: bytes, signer: bytes, reader) -> None:
    """! @brief 서명 앱에 포함된 시험 인증 선언의 CMS 서명과 제품 범위를 대조합니다."""
    from asn1crypto import cms
    from cryptography import x509
    from cryptography.hazmat.primitives import hashes
    from cryptography.hazmat.primitives.asymmetric import ec

    match = re.search(r"#define\s+CHIP_DEVICE_CONFIG_CERTIFICATION_DECLARATION\s+[^{]*\{([^}]+)\}", header)
    require(match is not None, "SDK 인증 선언")
    cd = bytes(int(x, 16) for x in re.findall(r"0x([0-9a-fA-F]{2})", match[1]))
    require(cd and binary.count(cd) == 1, "앱 내장 인증 선언")
    envelope = cms.ContentInfo.load(cd, strict=True)
    signed = envelope["content"]
    require(envelope["content_type"].native == "signed_data" and len(signed["signer_infos"]) == 1
            and signed["encap_content_info"]["content_type"].native == "data", "인증 선언 형식")
    info = signed["signer_infos"][0]
    payload = signed["encap_content_info"]["content"].native
    cert = certificate(signer, True)
    kid = cert.extensions.get_extension_for_class(x509.SubjectKeyIdentifier).value.digest
    require(info["sid"].name == "subject_key_identifier" and info["sid"].native == kid and
            info["digest_algorithm"]["algorithm"].native == "sha256" and
            info["signature_algorithm"]["algorithm"].native == "sha256_ecdsa" and
            not info["signed_attrs"].native, "인증 선언 서명자")
    cert.public_key().verify(info["signature"].native, payload, ec.ECDSA(hashes.SHA256()))
    tags = reader(payload).get()["Any"]
    require(tags[0] == 1 and tags[1] == VID and PID in tags[2] and tags[8] == 0, "시험 선언 제품")


def inspect(workspace: Path, build: Path, installed: Path, report: Path) -> dict:
    """! @brief 후보 원장과 파일 지문을 먼저 확인한 다음 개발용 자료만 검사합니다."""
    import cbor2
    from intelhex import IntelHex

    ready = load(READY)["dk_a"]
    identity = light_identity(load(LEDGERS["rc4"]), load(report), "rc4")
    require(identity == ready["light_identity"], "후보 4 지문")
    app = installed / "MatterLightBulb.ino.bin"
    factory = build / "matter_factory_data/zephyr/factory_data.hex"
    cfg = build / "app/zephyr/.config"
    for path, key in ((app, "signed_bin_sha256"), (installed / "MatterLightBulb.ino.hex", "signed_hex_sha256"),
                      (build / "mcuboot/zephyr/zephyr.hex", "mcuboot_hex_sha256"), (factory, "factory_hex_sha256")):
        require(digest(path) == identity[key], "후보 산출물")
    require(digest(cfg) == ready["configuration"]["app"]["sha256"], "앱 설정 지문")
    flags = config(cfg)
    require(flags.get("CONFIG_CHIP_CERTIFICATION_DECLARATION_STORAGE") != "y" and
            int(flags["CONFIG_CHIP_DEVICE_VENDOR_ID"], 0) == VID and
            int(flags["CONFIG_CHIP_DEVICE_PRODUCT_ID"], 0) == PID, "앱 제품 설정")
    credentials, header, spake, payload, reader = sdk_helpers(workspace)
    image = IntelHex(str(factory))
    require(len(image.segments()) == 1 and image.tobinstr() == factory.with_suffix(".bin").read_bytes(),
            "공장 HEX와 BIN")
    check_factory(factory, credentials, PID)
    fields = cbor2.loads(image.tobinstr())
    certificate(fields["dac_cert"], False)
    certificate(fields["pai_cert"], True)
    certificate((credentials / PAA).read_bytes(), True)
    validate_codes(fields, factory.with_suffix(".txt").read_text(encoding="ascii"), spake, payload)
    verify_cd(header, app.read_bytes(), (credentials / SIGNER).read_bytes(), reader)
    return {"result": "OFFLINE_MATCH_ONLY", "candidate": "rc4", "model": "light_bulb",
            "source_ledger": READY.name, "paa_der_sha256": digest(credentials / PAA),
            "verified": ["factory_hex_bin", "dac_pai_paa", "development_challenge", "certificate_validity",
                         "spake2p_verifier", "manual_code", "qr_text_ble", "embedded_cd_signature_and_product"],
            "device_attestation": "NOT_RUN", "pairing": "NOT_RUN", "programming": "BLOCKED"}


def main() -> None:
    """! @brief 예외 원문, 개인 키, 등록값과 파생값은 출력하지 않습니다."""
    parser = Parser(description="설치 후보 4의 개발용 등록 자료 오프라인 검사")
    for arg in ("workspace", "build", "installed", "build-check"):
        parser.add_argument("--" + arg, type=Path, required=True)
    args = parser.parse_args()
    try:
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            result = inspect(args.workspace, args.build, args.installed, args.build_check)
    except Invalid as error:
        parser.exit(1, f"등록 자료 검사 중단 ({error})\n")
    except Exception:
        parser.exit(1, "등록 자료 검사 중단 (파일·SDK 의존성·인증서 확인)\n")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
