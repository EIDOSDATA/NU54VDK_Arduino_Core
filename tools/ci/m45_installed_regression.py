#!/usr/bin/env python3
"""! @brief v0.10.0 Windows 설치본에서 기존 예제와 보완 프로필을 순차 빌드합니다.
@details 포트와 업로드 인자를 받지 않습니다. 원본 로그와 키는 배포·커밋 대상이 아닙니다.
"""
from __future__ import annotations

import argparse
from dataclasses import dataclass
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import time

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools/nu54-builder/src"))
sys.path.insert(0, str(ROOT / "tools/ci"))
from host_artifact_semantics import hex_semantics
from host_native_package_consumer import check_installed
from m33_w05_installed_examples import public_examples, read_json, tree_fingerprint
from nu54_builder_impl.artifacts import reject_matter_flash, validate_manifest_artifact
from nu54_builder_impl.cache import cache_key_for_manifest
from nu54_builder_impl.common import (
    DEFAULT_BOARD, SIGNED_UPDATE_PROFILES, TFM_BOARD, TFM_PROFILE, file_sha256, optional_file_sha256,
    tree_content_sha256,
)
from nu54_builder_impl.installed_platform import platform_build_root, platform_compiled_path
from nu54_builder_impl.source_graph import source_logical_identity

LOCK = ROOT / "tools/ci/ncs-3.4.2.lock.json"
TFM = {TFM_PROFILE, *SIGNED_UPDATE_PROFILES}
SIGNED = {"secure_ble_dfu", *SIGNED_UPDATE_PROFILES}
BLINK = "NUCODE_NU54DK/Blink"
BARE = "Arduino/BareMinimum"
EXTRA = {
    "adaptive": "NUCODE_BLE_ChannelSounding/RasInitiator",
    "openthread_ftd": BARE,
    "openthread_mtd": BARE,
    TFM_PROFILE: BLINK,
    **dict.fromkeys(SIGNED_UPDATE_PROFILES, BLINK),
}


@dataclass(frozen=True)
class Case:
    """! @brief 같은 스케치의 다른 프로필을 별도 시험으로 구분합니다."""

    identity: str
    profile: str
    directory: Path
    supplement: bool = False

    @property
    def fqbn(self) -> str:
        """! @brief 설치본의 보드와 프로필만 지정합니다."""
        return "nucode:zephyr:nu54dk:feature_set=" + self.profile


def require(condition: bool, reason: str) -> None:
    """! @brief 입력 파일의 경로나 비밀값을 출력하지 않습니다."""
    if not condition:
        raise ValueError(reason)


def plan(platform: Path, bare: Path) -> list[Case]:
    """! @brief 모델별 Matter 시험을 제외하고 프로필·라이브러리별 대표를 먼저 배치합니다."""
    metadata = read_json(platform / "libraries/example-metadata.json")
    records = metadata["examples"]
    found = public_examples(platform)
    require(metadata["example_count"] == len(records) == 215 and records.keys() == found.keys(),
            "설치 예제 목록 불일치")
    menus = (platform / "boards.txt").read_text(encoding="utf-8")
    profiles = set(re.findall(r"^nu54dk\.menu\.feature_set\.([a-z0-9_]+)=", menus, re.MULTILINE))
    legacy = []
    for name, directory in found.items():
        entry = records[name]
        profile = entry["recommended_profile"]
        require(profile in profiles and (platform / entry["path"]).resolve() == directory / (directory.name + ".ino"),
                "예제의 경로 또는 프로필 불일치")
        require((profile == "matter") == name.startswith("NUCODE_Matter/"), "Matter 분류 불일치")
        if profile != "matter":
            legacy.append(Case(name, profile, directory))
    require(len(legacy) == 205 and len({case.identity.split("/")[0] for case in legacy}) == 25,
            "기존 예제 또는 라이브러리 수 불일치")
    expected = {case.profile for case in legacy}
    require(len(profiles) == 19 and profiles - {"matter"} - expected == EXTRA.keys(), "보완 프로필 불일치")
    require(bare.name == "BareMinimum" and (bare / "BareMinimum.ino").is_file(), "Arduino 기본 예제 누락")
    supplement = [Case(name, profile, bare if name == BARE else found[name], True)
                  for profile, name in EXTRA.items()]
    first = {}
    libraries = {}
    for case in legacy:
        first.setdefault(case.profile, case)
        libraries.setdefault(case.identity.split("/")[0], case)
    return list(dict.fromkeys([*first.values(), *supplement, *libraries.values(), *legacy]))


def extensions(profile: str) -> set[str]:
    """! @brief TF-M 최소 구성과 서명 업데이트 구성의 산출물 차이를 반영합니다."""
    result = {"elf", "map", "bin", "hex"}
    if profile in TFM:
        result.update(("secure.elf", "secure.hex", "nonsecure.hex"))
    if profile in SIGNED:
        result.update(("boot.hex", "update.bin"))
    return result


def validate_sources(case: Case, data: dict, build: Path, platform: Path) -> None:
    """! @brief 스케치북의 동명 라이브러리나 변경된 헤더로 설치본 검사를 통과하지 못하게 합니다."""
    ctx = data["context"]
    cache = Path(data["cache"]["cache_dir"]).resolve()
    generated = cache / "app/generated-sources"
    zephyr = cache / "build"
    require(Path(ctx["build_path"]).resolve() == build and Path(ctx["zephyr_build_dir"]).resolve() == zephyr
            and Path(ctx["app_dir"]).resolve() == cache / "app", "빌드 경로 불일치")
    reject_matter_flash(zephyr, sysbuild=data["sysbuild"])
    application = zephyr / "app" if data["sysbuild"] else zephyr
    config = application / "zephyr/.config"
    reported = data["resource_audit"]["inputs"]["config"]
    require(Path(reported["path"]).resolve() == config and reported["sha256"] == file_sha256(config),
            "앱 설정 파일 불일치")
    flags = set(config.read_text(encoding="utf-8").splitlines())
    require("CONFIG_CHIP=y" not in flags and "CONFIG_CHIP_FACTORY_DATA=y" not in flags,
            "일반 앱에 Matter 활성화")
    if case.profile in ("openthread_ftd", "openthread_mtd"):
        mtd = case.profile == "openthread_mtd"
        require({"CONFIG_OPENTHREAD=y", "CONFIG_NUCODE_ARDUINO_OPENTHREAD=y", "CONFIG_OPENTHREAD_SHELL=y"} <= flags
                and ("CONFIG_OPENTHREAD_FTD=y" in flags) == (not mtd)
                and ("CONFIG_OPENTHREAD_MTD=y" in flags) == mtd
                and ("CONFIG_OPENTHREAD_MTD_SED=y" in flags) == mtd, "Thread 역할과 셸 불일치")
    paths = {"build_path": build, "workspace": cache, "sketch_root": case.directory, "platform_root": platform}
    staged = platform_build_root(paths)
    require(Path(ctx["platform_build_root"]).resolve() == staged, "설치본 복사 경로 불일치")
    roots = (case.directory, build, platform, staged, generated)
    inputs = data["source_inputs"]
    expected = "arduino-generated:sketch/" + case.directory.name + ".ino.cpp"
    require(sum(row["logical_identity"] == expected for row in inputs["sources"]) == 1, "스케치 변환 파일 불일치")
    for row in inputs["sources"] + inputs["excluded_sources"]:
        identity = source_logical_identity(Path(row["source_path"]).resolve(), paths)
        require(row["logical_identity"] == identity and not identity.startswith("external:"), "미설치 외부 소스 혼입")
        for field in ("source_path", "compiled_path") if "compiled_path" in row else ("source_path",):
            source = Path(row[field]).resolve()
            require(any(source.is_relative_to(root) for root in roots) and file_sha256(source) == row["sha256"],
                    "컴파일 소스 경로 또는 내용 불일치")
    require(all("compiled_path" in row for row in inputs["sources"]), "컴파일 경로 누락")
    headers = platform_compiled_path(case.directory, paths).resolve()
    require(any(Path(row["path"]).resolve() == headers for row in inputs["include_roots"]),
            "스케치 헤더 범위 누락")
    for row in inputs["include_roots"]:
        directory = Path(row["path"]).resolve()
        require(any(directory.is_relative_to(root) for root in roots)
                and tree_content_sha256(directory, (".",)) == row["content_sha256"], "헤더 경로 또는 내용 불일치")


def validate_build(case: Case, build: Path, platform: Path, revision: str, version: str, cache_root: Path) -> dict:
    """! @brief 설치본, SDK, 스케치 설정과 생성된 파일의 실제 바이트를 확인합니다."""
    manifests = list(build.glob("*.nu54-build.json"))
    require(len(manifests) == 1 and manifests[0].name == case.directory.name + ".ino.nu54-build.json",
            "매니페스트 이름 또는 개수 불일치")
    data = read_json(manifests[0])
    ctx, cache = data["context"], data["cache"]
    require(Path(ctx["cache_root"]).resolve() == cache_root and Path(cache["cache_dir"]).resolve().is_relative_to(cache_root),
            "별도 시험 캐시 불일치")
    inputs = cache["input_manifest"]
    target, sketch = inputs["target"], inputs["sketch"]
    pins = read_json(LOCK)
    profile = case.profile
    board = TFM_BOARD if profile in TFM else DEFAULT_BOARD
    sysbuild = profile in SIGNED or profile in TFM
    require(data["fqbn"] == ctx["fqbn"] == target["fqbn"] == case.fqbn
            and data["board"] == target["board"] == ctx["board"] == board
            and ctx["profile"] == target["profile"] == profile and ctx["state"] == "built"
            and data["sysbuild"] is ctx["sysbuild"] is target["sysbuild"] is sysbuild,
            "프로필·보드·sysbuild 불일치")
    require(Path(ctx["platform_root"]).resolve() == Path(inputs["adapter"]["platform_root"]).resolve() == platform
            and inputs["adapter"]["embedded_core_revision"] == revision
            and data["product_identity"]["package_version"] == version
            and Path(ctx["sketch_root"]).resolve() == Path(sketch["root"]).resolve() == case.directory
            and ctx["cache_key"] == cache["key"] == cache_key_for_manifest(inputs), "설치 경로·소스·캐시 불일치")
    require(inputs["host"]["os"] == "windows" and inputs["host"]["architecture"] == "x86_64"
            and inputs["host"]["native"] is True, "Windows x64 호스트 불일치")
    ncs = inputs["ncs"]
    require(ncs["declared_version"] == ctx["ncs_version"] == pins["ncs"]["tag"] == "v3.4.2"
            and ncs["nrf_revision"] == pins["ncs"]["revision"]
            and ncs["zephyr_revision"] == pins["zephyr"]["revision"]
            and ncs["transition_lock_sha256"] == ctx["sdk_lock_sha256"] == file_sha256(LOCK)
            and inputs["board_package"]["revision"] == pins["board"]["revision"]
            and inputs["toolchain"]["bundle_id"] == ctx["toolchain_bundle_id"] == pins["windows_toolchain"]["bundle_id"],
            "SDK·도구 모음·보드 고정값 불일치")
    for key, name in (("prj_conf", "prj.conf"), ("app_overlay", "app.overlay"),
                      ("build_declaration", "nucode-build.json")):
        require(sketch[key] == optional_file_sha256(case.directory / name), "스케치 설정 입력 불일치")
    require("matter" not in data and "matter" not in ncs and "NUCODE_Matter" not in ctx["selected_libraries"],
            "기존 프로필에 Matter 유입")
    validate_sources(case, data, build, platform)
    require(data["artifacts"].keys() == extensions(profile), "산출물 목록 불일치")
    for name, report in data["artifacts"].items():
        require(Path(report["path"]).resolve() == build / f"{case.directory.name}.ino.{name}", "산출물 이름 불일치")
    hashes = {name: validate_manifest_artifact(data, name, build)[1] for name in sorted(data["artifacts"])}
    if profile in SIGNED:
        require(hashes["bin"] == hashes["update.bin"], "서명 업데이트 파일 불일치")
    memory = {name: data["resource_audit"][name]["used_bytes"] for name in ("flash", "ram")}
    for name, used in memory.items():
        report = data["resource_audit"][name]
        require(type(used) is int and 0 < used <= report["region_bytes"]
                and used + report["headroom_bytes"] == report["region_bytes"], "메모리 실측 불일치")
    return {"bytes": memory, "sha256": hashes, "cache_key": cache["key"], "cache_reused": ctx["cache_reused"],
            "config_sha256": data["resource_audit"]["inputs"]["config"]["sha256"],
            "input_tree_sha256": tree_fingerprint(case.directory)[1], "sysbuild": sysbuild}


def fixture(runtime: Path, platform: Path, key: Path, env: dict, image: Path | None = None) -> dict:
    """! @brief 설치 도구의 일회성 시험 키를 준비하거나 서명된 이미지와 대조합니다."""
    cmd = [runtime, "-I", "-B", Path(__file__).with_name("host_native_runtime.py").resolve(),
           "--platform", platform, "--signing-key", key]
    if image is not None:
        cmd.extend(["--verify-image", image])
    process = subprocess.run(cmd, env=env, capture_output=True, timeout=120, check=True)
    report = json.loads(process.stdout)
    require(report["CI_fixture_only"] is True and report["SDK_environment_verified"] is True, "서명 환경 불일치")
    return report


def run_case(args, case: Case, number: int, environment: dict, key: Path) -> bool:
    """! @brief 한 예제의 로그와 성공·실패 판정을 독립 디렉터리에 보존합니다."""
    folder = args.output / f"{number:03d}"
    folder.mkdir()
    build = folder / "build"
    log = folder / "compile.log"
    env = dict(environment, PARSETAB_DIR=str(folder))
    record = {"number": number, "identity": case.identity, "profile": case.profile, "supplement": case.supplement,
              "fqbn": case.fqbn, "status": "FAIL", "exit_code": None}
    print(f"{number:03d} {case.profile} {case.identity}", flush=True)
    start = time.monotonic()
    try:
        if case.profile in SIGNED:
            public = fixture(args.runtime, args.platform, key, env)
            require(public["source_revision"] == args.revision, "서명 도구의 설치본 불일치")
            env["NUCODE_DFU_SIGNING_KEY"] = str(key)
        before = tree_fingerprint(case.directory)
        command = [args.cli, "compile", "--config-file", args.config, "--fqbn", case.fqbn,
                   "--build-path", build, case.directory]
        with log.open("xb") as stream:
            result = subprocess.run(command, env=env, stdout=stream, stderr=subprocess.STDOUT, timeout=args.timeout)
        record["exit_code"] = result.returncode
        require(result.returncode == 0, "Arduino CLI 빌드 실패")
        measured = validate_build(case, build, args.platform, args.revision, args.version, args.scratch / "c")
        require(before[1] == measured["input_tree_sha256"], "빌드 도중 예제 변경")
        if case.profile in SIGNED:
            image = build / (case.directory.name + ".ino.bin")
            checked = fixture(args.runtime, args.platform, key, env, image)
            require(checked.get("status") == "PASS" and checked["public_key_sha256"] == public["public_key_sha256"]
                    and file_sha256(image) == measured["sha256"]["bin"], "서명 검증 실패")
            boot = hex_semantics(build / (case.directory.name + ".ino.boot.hex"),
                                 bytes.fromhex(public["public_key_der_hex"]))
            require(boot["file_sha256"] == measured["sha256"]["boot.hex"], "검증한 부트로더 불일치")
            record["ci_public_key_sha256"] = public["public_key_sha256"]
        record.update(measured, status="PASS_BUILD_ONLY")
    except subprocess.TimeoutExpired:
        record["failure"] = "timeout"
    except Exception as exc:
        record["failure"] = type(exc).__name__
        (folder / "failure.txt").write_text(str(exc), encoding="utf-8")
    record["seconds"] = round(time.monotonic() - start, 1)
    if log.exists():
        record["log_sha256"] = file_sha256(log)
    (folder / "result.json").write_text(json.dumps(record, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"{number:03d} {record['status']} {record['seconds']}s", flush=True)
    if record.get("failure") == "timeout":
        raise TimeoutError("기한 초과로 다음 빌드를 보류합니다. 남은 자식 작업을 확인하세요.")
    return record["status"] == "PASS_BUILD_ONLY"


def main() -> int:
    """! @brief 최초 시도와 재시험은 각기 새 경로에 기록하고 실행하지 않은 행은 집계하지 않습니다."""
    parser = argparse.ArgumentParser(description=__doc__)
    for option in ("platform", "archive", "cli", "config", "runtime", "bare", "output", "scratch"):
        parser.add_argument("--" + option, type=lambda value: Path(value).resolve(), required=True)
    parser.add_argument("--revision", required=True)
    parser.add_argument("--version", required=True)
    parser.add_argument("--sha256", required=True)
    parser.add_argument("--first", type=int, default=1)
    parser.add_argument("--last", type=int, default=212)
    parser.add_argument("--timeout", type=int, default=3600)
    args = parser.parse_args()
    require(1 <= args.first <= args.last <= 212 and args.timeout >= 60, "범위 또는 기한 오류")
    for directory in (args.output, args.scratch):
        require(not directory.is_relative_to(ROOT) and not directory.is_relative_to(args.platform)
                and not directory.exists(), "저장소와 설치본 밖에 새 시험 경로를 지정하세요.")
    require(not args.output.is_relative_to(args.scratch) and not args.scratch.is_relative_to(args.output),
            "검증 원장과 임시 디렉터리를 분리하세요.")
    require(file_sha256(args.archive) == args.sha256, "설치 ZIP 지문 불일치")
    receipt = check_installed(args.platform, args.archive, args.version, args.revision)
    cases = plan(args.platform, args.bare)
    args.output.mkdir(parents=True, exist_ok=False)
    cli = subprocess.run([args.cli, "version"], check=True, capture_output=True, timeout=30)
    receipt.update(cli=cli.stdout.decode("utf-8").strip(), archive_sha256=args.sha256, first=args.first, last=args.last,
                   runner_sha256=file_sha256(Path(__file__)), hardware="NOT_RUN")
    (args.output / "input.json").write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")
    env = {k: v for k, v in os.environ.items() if not k.upper().startswith("NUCODE_DFU_")}
    args.scratch.mkdir(parents=True)
    env["NUCODE_BUILD_CACHE_ROOT"] = str(args.scratch / "c")
    failed = False
    for i, case in enumerate(cases, 1):
        if not args.first <= i <= args.last:
            continue
        for directory in (args.output, args.scratch):
            require(shutil.disk_usage(directory).free >= 4 * 1024**3, "빌드 공간 부족")
        with tempfile.TemporaryDirectory(dir=args.scratch) as temporary:
            key = Path(temporary) / "test.pem"
            if not run_case(args, case, i, env, key):
                failed = True
    require(file_sha256(args.archive) == args.sha256, "검사 중 설치 ZIP 변경")
    check_installed(args.platform, args.archive, args.version, args.revision)
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
