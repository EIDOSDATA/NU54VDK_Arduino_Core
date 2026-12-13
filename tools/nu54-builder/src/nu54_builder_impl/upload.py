"""! @brief 검증된 artifact의 runner·probe·flash 실행 경계를 소유합니다. """

from __future__ import annotations

from pathlib import Path
from typing import Any
from typing import Sequence
import argparse
import datetime as dt
import hashlib
import json
import locale
import os
import re
import shlex
import shutil
import subprocess
import sys
from .artifacts import validate_flash_manifest
from .build import load_context
from .common import AdapterError, CONTEXT_DIRECTORY, ChildCommandError, TFM_BOARD, canonical_path, path_key
from .environment import tool_environment
from .host import canonical_host_os, resolve_toolchain_executable
from .locking import build_lock, probe_lock
from .paths import adapter_paths, paths_from_context
from .probe_guard import canonical_serial
from . import dk_picker, upload_receipt
from .dk_upload import DkTarget, choose_upload_dks, connected_boards, port_property, read_dk_inventory, read_nu54vdks, select_dk
from .owned_process import finite_timeout, OwnedExecutionError, OwnedInterrupted, OwnedTimeout, run_owned


PROBE_ID_PATTERN = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:-]{3,127}$")
PROBE_ID_PLACEHOLDERS = {
    "cmsis-dap unique id",
    "j-link serial number",
    "probe unique id",
    "probe uid",
    "j-link-serial-required",
}


## @brief probe identity를 일반 console과 공유 log용으로 마스킹합니다.
def mask_probe_id(probe_id: str) -> str:
    value = probe_id.strip()
    if len(value) <= 8:
        return "*" * len(value)
    return f"{value[:4]}…{value[-4:]}"


## @brief 원시 probe identity 대신 공유 가능한 SHA-256을 반환합니다.
def probe_id_sha256(probe_id: str) -> str:
    return hashlib.sha256(probe_id.encode("utf-8")).hexdigest()


## @brief placeholder와 형식 오류를 probe 열거 전에 거부합니다.
def validate_probe_id(value: str | None, *, runner: str) -> str:
    requested = (value or "").strip()
    if not requested:
        return ""
    lowered = requested.casefold()
    if runner == "pyocd" and lowered == "auto-single":
        return ""
    if (
        lowered in PROBE_ID_PLACEHOLDERS
        or "{upload.field." in lowered
        or lowered.startswith("enter ")
        or lowered.endswith(" unique id")
        or lowered.endswith(" serial number")
    ):
        raise AdapterError(
            "[NU54:E_PROBE_UID_PLACEHOLDER] Probe identifier placeholder is not a target. "
            "Arduino IDE 2.x에서는 UID 입력 메뉴를 지원하지 않습니다. probe 한 대만 연결하거나 "
            "Arduino CLI 실행 전에 `NUCODE_PROBE_UID` 환경 변수로 exact UID를 지정하십시오."
        )
    if not PROBE_ID_PATTERN.fullmatch(requested):
        raise AdapterError(
            "[NU54:E_PROBE_UID_INVALID] Probe identifier format is invalid. "
            f"runner={runner}; 공백 없는 4~128자 영문자·숫자·`.`·`_`·`:`·`-` 값을 사용하십시오."
        )
    return requested


## @brief recipe sentinel을 환경 변수의 exact probe identity로 안전하게 치환합니다.
def resolve_probe_request(value: str | None, *, runner: str) -> str | None:
    argument = (value or "").strip()
    sentinel = "auto-single" if runner == "pyocd" else "j-link-serial-required"
    if argument.casefold() == sentinel:
        return os.environ.get("NUCODE_PROBE_UID") or None
    return argument or os.environ.get("NUCODE_PROBE_UID") or None


## @brief UTF-8을 우선하고 legacy Windows byte는 Unicode로 변환해 console UTF-8로 다시 출력합니다.
def decode_child_output(data: bytes) -> str:
    try:
        return data.decode("utf-8", errors="strict")
    except UnicodeDecodeError:
        ## @details 영어권 Windows의 cp1252가 한국어 byte를 mojibake로 확정하지 않도록
        ## 고정 지원 대상의 legacy encoding을 먼저 시도합니다.
        encodings = ["cp949", locale.getpreferredencoding(False), "mbcs"]
        for encoding in encodings:
            if not encoding:
                continue
            try:
                return data.decode(encoding, errors="strict")
            except (LookupError, UnicodeDecodeError):
                continue
        return data.decode("cp949", errors="replace")


## @brief child output과 command에서 exact probe identity를 제거합니다.
def redact_probe_identity(text: str, probe_id: str) -> str:
    if not probe_id:
        return text
    return re.sub(re.escape(probe_id), mask_probe_id(probe_id), text, flags=re.IGNORECASE)


## @brief Zephyr runners.yaml을 YAML parser로 읽고 선택 runner의 고정 인자를 검증합니다.
def validate_runner_configuration(zephyr_build: Path, runner: str) -> Path:
    runners_path = zephyr_build / "zephyr" / "runners.yaml"
    if not runners_path.is_file():
        raise AdapterError(f"[NU54:E_RUNNER_UNAVAILABLE] runners.yaml이 없습니다: {runners_path}")
    try:
        import yaml

        document = yaml.safe_load(runners_path.read_text(encoding="utf-8"))
    except Exception as error:
        raise AdapterError(f"[NU54:E_RUNNER_UNAVAILABLE] runners.yaml을 읽지 못했습니다: {error}") from error
    if not isinstance(document, dict):
        raise AdapterError("[NU54:E_RUNNER_UNAVAILABLE] runners.yaml root가 object가 아닙니다.")
    available = document.get("runners")
    if not isinstance(available, list) or runner not in available:
        names = ", ".join(str(value) for value in available) if isinstance(available, list) else "없음"
        raise AdapterError(
            f"[NU54:E_RUNNER_UNAVAILABLE] 선택 runner가 build에 없습니다: {runner}; available: {names}"
        )
    config = document.get("config", {})
    if not isinstance(config, dict) or config.get("file") is not None:
        raise AdapterError("[NU54:E_FLASH_UNSAFE_OPTION] 별도 파일을 지정한 러너 설정을 거부합니다.")
    arguments = document.get("args", {})
    if not isinstance(arguments, dict):
        raise AdapterError("[NU54:E_RUNNER_UNAVAILABLE] 러너 인자 목록이 잘못되었습니다.")
    runner_arguments = arguments.get(runner, [])
    if not isinstance(runner_arguments, list):
        raise AdapterError(f"[NU54:E_RUNNER_UNAVAILABLE] {runner} runner argument 형식이 잘못되었습니다.")
    normalized_arguments = [str(value).casefold() for value in runner_arguments]
    unsafe_runner_arguments = [
        value
        for value in normalized_arguments
        if value in {"--erase", "--recover", "-e"}
        or value.startswith(("--erase=", "--recover="))
        or value.startswith(("-f", "-t"))
        or value.split("=", 1)[0] in {
            "--file", "--file-type", "--hex-file", "--elf-file", "--bin-file", "--mot-file",
            "--flash-opt", "--tool-opt",
        }
        or "mass-erase" in value
        or "chip-erase" in value
    ]
    if unsafe_runner_arguments:
        raise AdapterError(
            "[NU54:E_FLASH_UNSAFE_OPTION] runners.yaml에 지우기 또는 파일 변경 옵션이 있습니다. "
            + ", ".join(unsafe_runner_arguments)
        )
    if runner == "pyocd" and "--target=nrf54l" not in runner_arguments:
        raise AdapterError("[NU54:E_PYOCD_TARGET] pyOCD target이 nrf54l이 아닙니다.")
    if runner == "jlink" and not {
        "--device=nRF54L15_M33",
        "--speed=4000",
    }.issubset(set(runner_arguments)):
        raise AdapterError("[NU54:E_RUNNER_JLINK_UNAVAILABLE] J-Link device 또는 speed metadata가 다릅니다.")
    return runners_path


## @brief pyOCD API를 사용해 연결된 CMSIS-DAP probe UID를 열거합니다.
def discover_pyocd_probe_ids() -> list[str]:
    try:
        from pyocd.core.helpers import ConnectHelper

        probes = ConnectHelper.get_all_connected_probes(blocking=False, print_wait_message=False)
    except Exception as error:
        raise AdapterError(
            f"[NU54:E_PYOCD_EXEC] pyOCD probe enumeration failed. 고정 Nordic toolchain과 "
            f"USB driver를 확인하십시오: {error}"
        ) from error
    return sorted(
        {str(probe.unique_id) for probe in probes if getattr(probe, "unique_id", None)},
        key=str.casefold,
    )


## @brief 고정 SDK의 Python으로 업로드 설정과 연결된 프로브를 확인합니다.
def inspect_packaged_flash(
    tools: dict[str, Any], runner_builds: Sequence[Path], runner: str, environment: dict[str, str]
) -> list[str]:
    sdk_python = resolve_toolchain_executable(tools["toolchain_root"], "python")
    assert sdk_python is not None
    entry = Path(__file__).resolve().parents[1] / "nu54_builder.py"
    program = """\
import contextlib, json, runpy, sys
from pathlib import Path

with contextlib.redirect_stdout(sys.stderr):
    builder = runpy.run_path(sys.argv[1])
    runner = sys.argv[2]
    try:
        for build in sys.argv[3:]:
            builder["validate_runner_configuration"](Path(build), runner)
        probes = builder["discover_pyocd_probe_ids"]() if runner == "pyocd" else []
        result = {"probes": probes}
    except builder["AdapterError"] as error:
        result = {"error": str(error)}
print(json.dumps(result))
"""
    try:
        result = subprocess.run(
            [str(sdk_python), "-I", "-B", "-X", "utf8", "-c", program, str(entry), runner,
             *(str(build) for build in runner_builds)],
            env=environment, capture_output=True, check=True, timeout=30,
        )
        receipt = json.loads(result.stdout)
    except (OSError, subprocess.SubprocessError, ValueError) as error:
        raise AdapterError(
            "[NU54:E_UPLOAD_SDK_RUNTIME] 고정 Nordic SDK에서 runner·probe 사전 검사를 실행하지 못했습니다."
        ) from error
    if "error" in receipt:
        raise AdapterError(receipt["error"])
    return receipt["probes"]


## @brief exact SHA-256과 유일한 실제 CMSIS-DAP UID를 결합합니다.
def select_pyocd_probe_digest(requested: str, discovered: Sequence[str] | None = None) -> str:
    if not re.fullmatch(r"[0-9a-f]{64}", requested or ""):
        raise AdapterError("[NU54:E_PROBE_SHA256] pyOCD probe의 SHA-256이 필요합니다.")
    values = list(discovered) if discovered is not None else discover_pyocd_probe_ids()
    matching = [value for value in values if probe_id_sha256(value) == requested]
    if len(matching) != 1:
        raise AdapterError("[NU54:E_PROBE_SHA256] exact probe hash의 일치 수가1이 아닙니다.")
    return matching[0]


## @brief 명시값과 발견 목록에서 잘못된 자동 선택 없이 pyOCD probe 하나를 결정합니다.
def select_pyocd_probe(requested: str | None, discovered: Sequence[str] | None = None) -> str:
    probe_ids = list(discovered) if discovered is not None else discover_pyocd_probe_ids()
    requested_id = validate_probe_id(requested, runner="pyocd")
    if requested_id:
        matches = [value for value in probe_ids if value.casefold() == requested_id.casefold()]
        if not matches:
            raise AdapterError(
                "[NU54:E_PROBE_NOT_FOUND] Requested CMSIS-DAP UID is not connected. "
                f"requested={mask_probe_id(requested_id)}; "
                f"detected={', '.join(mask_probe_id(value) for value in probe_ids) or 'none'}. "
                "USB/전원과 UID·COM·보드 역할 매핑을 다시 확인하십시오."
            )
        return matches[0]
    if not probe_ids:
        raise AdapterError(
            "[NU54:E_PROBE_NONE] No CMSIS-DAP probe detected. 데이터 USB cable, target 전원, "
            "CMSIS-DAP 열거와 USB 접근 권한을 확인하십시오. "
            "WSL2에서는 Windows의 usbipd 연결 상태와 Linux udev 권한을 확인하십시오."
        )
    if len(probe_ids) != 1:
        raise AdapterError(
            "[NU54:E_PROBE_AMBIGUOUS] Multiple CMSIS-DAP probes require an exact UID. detected="
            + ", ".join(mask_probe_id(value) for value in probe_ids)
            + ". Arduino CLI 실행 전에 `NUCODE_PROBE_UID`를 지정하고 COM·보드 역할을 대조하십시오."
        )
    return probe_ids[0]


## @brief 설치된 SEGGER J-Link 실행 directory를 찾습니다.
def discover_jlink_directory(environment: dict[str, str]) -> Path:
    host_os = canonical_host_os("windows" if os.name == "nt" else os.uname().sysname)
    executable_name = "JLink.exe" if host_os == "windows" else "JLinkExe"
    server_name = "JLinkGDBServerCL.exe" if host_os == "windows" else "JLinkGDBServerCLExe"
    candidates: list[Path] = []
    configured = os.environ.get("NUCODE_JLINK_ROOT")
    if configured:
        candidates.append(canonical_path(configured))
    executable = shutil.which(executable_name, path=environment.get("PATH"))
    if executable:
        candidates.append(canonical_path(executable).parent)
    roots = (
        (Path("C:/Program Files/SEGGER"), Path("C:/Program Files (x86)/SEGGER"))
        if host_os == "windows"
        else (Path("/opt/SEGGER"), Path("/Applications/SEGGER"))
    )
    for root in roots:
        if root.is_dir():
            candidates.extend(sorted(root.glob("JLink_*"), reverse=True))
    visited: set[str] = set()
    for candidate in candidates:
        key = path_key(candidate)
        if key in visited:
            continue
        visited.add(key)
        if (candidate / executable_name).is_file() and (candidate / server_name).is_file():
            return candidate.resolve()
    raise AdapterError(
        "[NU54:E_RUNNER_JLINK_UNAVAILABLE] SEGGER J-Link Software를 찾지 못했습니다. "
        "NUCODE_JLINK_ROOT를 설정하십시오."
    )


## @brief runner에 필요한 실행 파일과 UTF-8 child process 환경을 구성합니다.
def flash_environment(tools: dict[str, Any], runner: str) -> dict[str, str]:
    environment = tools["environment"].copy()
    environment["PYTHONUTF8"] = "1"
    environment["PYTHONIOENCODING"] = "utf-8"
    if runner == "pyocd":
        resolve_toolchain_executable(tools["toolchain_root"], "pyocd")
    elif runner == "jlink":
        jlink_directory = discover_jlink_directory(environment)
        environment["PATH"] = str(jlink_directory) + os.pathsep + environment.get("PATH", "")
    return environment


## @brief 선택 runner와 probe로 erase 없는 west flash 명령을 만듭니다.
def build_flash_command(
    tools: dict[str, Any], zephyr_build: Path, runner: str, probe_id: str,
    *, swd_frequency: int | None = None, connect_mode: str = "normal",
) -> list[str | Path]:
    command: list[str | Path] = [
        tools["west"],
        "-z",
        tools["zephyr_base"],
        "flash",
        "-d",
        zephyr_build,
        "-r",
        runner,
        "--no-rebuild",
        "--dev-id",
        probe_id,
    ]
    if runner == "pyocd":
        guard_script=Path(__file__).resolve().parents[1]/"nu54_pyocd_guard.py"
        if not guard_script.is_file():
            raise AdapterError("[NU54:E_PROBE_BACKEND] 같은 설치본의 pyOCD 보호 진입점이 없습니다.")
        command.extend((
            "--dt-flash=n",
            "--tool-opt=-Osmart_flash=false",
            "--tool-opt=-Oauto_unlock=false",
            "--tool-opt=-Ojlink.non_interactive=false",
            "--tool-opt=-Ojlink.power=false",
            "--tool-opt=-Ouser_script="+str(guard_script),
        ))
        if swd_frequency is not None:
            if swd_frequency < 100_000 or swd_frequency > 4_000_000:
                raise AdapterError(
                    "[NU54:E_SWD_DIAGNOSTIC_OPTION] SWD frequency는 100000~4000000 Hz여야 합니다."
                )
            command.append(f"--tool-opt=-Ofrequency={swd_frequency}")
        if connect_mode == "under-reset":
            command.append("--tool-opt=-Oconnect_mode=under-reset")
        elif connect_mode != "normal":
            raise AdapterError(
                f"[NU54:E_SWD_DIAGNOSTIC_OPTION] 지원하지 않는 connect mode입니다: {connect_mode}"
            )
    forbidden = {"--erase", "--recover"}
    if forbidden.intersection(str(value) for value in command):
        raise AdapterError("[NU54:E_FLASH_UNSAFE_OPTION] 일반 upload에 destructive option이 포함됐습니다.")
    return command


## @brief runner 출력의 최초 원인을 사용자 조치가 있는 안정 오류로 분류합니다.
def classify_flash_failure(output: str, runner: str, return_code: int) -> ChildCommandError:
    lowered = output.casefold()
    if any(
        pattern in lowered
        for pattern in (
            "no ack",
            "swd fault",
            "cannot read ap",
            "failed to read ap",
            "unable to find a matching cortex-m",
        )
    ):
        return ChildCommandError(
            "[NU54:E_SWD_NO_ACK] SWD/JTAG access returned No ACK. target 전원·VTref·GND·SWDIO·"
            "SWDCLK, DISABLE_SWD와 다른 debugger 점유를 확인하십시오. 온보드 probe USB를 "
            "한 번 다시 연결한 뒤 재시도하십시오. 자동 recover·unlock·mass erase는 실행하지 "
            "않았습니다.",
            return_code,
        )
    if any(
        pattern in lowered
        for pattern in (
            "target voltage: 0",
            "target power is not detected",
            "no target power",
            "vtref = 0",
        )
    ):
        return ChildCommandError(
            "[NU54:E_TARGET_POWER] Target power or VTref is not detected. 보드 전원과 "
            "debugger VTref/GND 연결을 확인하십시오.",
            return_code,
        )
    if any(
        pattern in lowered
        for pattern in (
            "failed to connect to target",
            "cannot connect to target",
            "target is not responding",
            "unable to connect to target",
        )
    ):
        return ChildCommandError(
            "[NU54:E_TARGET_UNRESPONSIVE] Probe is present but the target did not respond. "
            "전원·SWD 배선·debug-control과 다른 debugger 점유를 확인하십시오.",
            return_code,
        )
    if any(
        pattern in lowered
        for pattern in (
            "programming failed",
            "failed to program",
            "verify failed",
            "flash operation failed",
            "erase failed",
        )
    ):
        return ChildCommandError(
            "[NU54:E_FLASH_WRITE] Flash program or verify failed after runner start. image와 "
            "target identity를 확인하고 sector upload를 안전하게 다시 시도하십시오.",
            return_code,
        )
    code = "E_PYOCD_EXEC" if runner == "pyocd" else "E_JLINK_EXEC"
    action = (
        "고정 Nordic toolchain의 pyOCD와 USB driver를 확인하십시오."
        if runner == "pyocd"
        else "SEGGER J-Link Software 설치와 외장 J-Link SWD/VTref/GND 연결을 확인하십시오."
    )
    return ChildCommandError(
        f"[NU54:{code}] {runner} runner exited with code {return_code}. {action}",
        return_code,
    )


## @brief flash child process의 출력과 결과를 console 및 build log에 기록합니다.
def run_flash_process(
    command: Sequence[str | Path], *, cwd: Path, environment: dict[str, str], log_path: Path,
    runner: str, probe_id: str, hex_path: Path, hex_sha256: str, timeout_seconds: float = 180
) -> str | None:
    normalized = [str(value) for value in command]
    timeout_seconds = finite_timeout(timeout_seconds)
    started = dt.datetime.now(dt.timezone.utc)
    failure = None
    outcome = "EXITED"
    returncode = None
    cleanup = {}
    try:
        result = run_owned(
            normalized,
            cwd=cwd,
            environment=environment,
            capture_directory=log_path.parent,
            timeout=timeout_seconds,
        )
        raw_output = result.stdout
        returncode = result.returncode
        cleanup = result.cleanup
    except (OwnedTimeout, OwnedInterrupted, OwnedExecutionError) as error:
        failure = error
        outcome = ("TIMEOUT" if isinstance(error, OwnedTimeout) else
            "INTERRUPTED" if isinstance(error, OwnedInterrupted) else "START_OR_CLEANUP_FAILURE")
        raw_output = error.output
        cleanup = error.cleanup
    except (OSError, ValueError, RuntimeError) as error:
        failure = error
        outcome = "START_OR_CLEANUP_FAILURE"
        raw_output = redact_probe_identity(str(error), probe_id).encode("utf-8")
    decoded_output = decode_child_output(raw_output)
    output = redact_probe_identity(decoded_output, probe_id)
    if output:
        print(output, end="" if output.endswith("\n") else "\n")
    finished = dt.datetime.now(dt.timezone.utc)
    lines = [
        f"started_at_utc={started.isoformat()}",
        f"finished_at_utc={finished.isoformat()}",
        f"runner={runner}",
        f"probe_id={mask_probe_id(probe_id)}",
        f"probe_id_sha256={probe_id_sha256(probe_id)}",
        f"hex={hex_path.as_posix()}",
        f"hex_sha256={hex_sha256}",
        f"dt_flash={'false' if runner == 'pyocd' else 'runner-default'}",
        f"smart_flash={'false' if runner == 'pyocd' else 'runner-default'}",
        "mass_erase_requested=false",
        "recover_requested=false",
        f"process_outcome={outcome}",
        f"timeout_seconds={timeout_seconds}",
        "cleanup=" + json.dumps(cleanup, sort_keys=True),
        f"exit_code={returncode}",
        "command=" + redact_probe_identity(shlex.join(normalized), probe_id),
        "--- child output ---",
        output.rstrip(),
        "--- end ---",
        "",
    ]
    try:
        log_path.parent.mkdir(parents=True, exist_ok=True)
        with log_path.open("a", encoding="utf-8", newline="\n") as stream:
            stream.write("\n".join(lines))
            stream.flush()
            os.fsync(stream.fileno())
    except OSError:
        # A diagnostic write cannot change the completed runner's result.
        print("[NU54] flash.log 저장 실패 · 기록기 실행 결과는 IDE 출력에서 확인하세요.", file=sys.stderr)
    if isinstance(failure, OwnedInterrupted):
        raise failure
    if isinstance(failure, OwnedTimeout):
        raise AdapterError(
            f"[NU54:E_FLASH_TIMEOUT] {runner} upload가 {timeout_seconds}초를 초과했습니다. "
            "소유 process 정리와 부분 출력은 flash.log를 확인하십시오. 자동 재시도하지 않습니다."
        ) from None
    if failure is not None:
        code = "E_PYOCD_EXEC" if runner == "pyocd" else "E_JLINK_EXEC"
        raise AdapterError(f"[NU54:{code}] runner 시작 또는 자식 정리 실패. flash.log를 확인하십시오.") from None
    if returncode != 0:
        raise classify_flash_failure(output, runner, returncode)

    # The optional CLI backend may be either type. Use the guard's proof of the
    # actual connection so numerically named CMSIS-DAP probes remain distinct.
    if (runner == "pyocd" and environment.get("NUCODE_ALLOW_JLINK_BACKEND") == "1"
            and environment.get("NUCODE_REQUIRE_JLINK_BACKEND") != "1"):
        marker = "NU54_PROBE_GUARD="
        for line in decoded_output.splitlines():
            if marker not in line:
                continue
            try:
                proof = json.loads(line.partition(marker)[2])
                if isinstance(proof, dict) and proof.get("probe_sha256") == probe_id_sha256(probe_id):
                    return {"J-Link-via-pyOCD": "J-Link", "CMSIS-DAP": "CMSIS-DAP"}.get(proof.get("backend"))
            except ValueError:
                continue
    return None


## @brief build context와 현재 NCS/toolchain identity가 같은지 확인합니다.
def validate_flash_tool_identity(context: dict[str, Any], tools: dict[str, Any]) -> None:
    expected_paths = {
        "ncs_root": tools["ncs_root"],
        "toolchain_root": tools["toolchain_root"],
        "cxx_compiler": tools["compiler"],
    }
    for key, current in expected_paths.items():
        stored = context.get(key)
        if not isinstance(stored, str) or path_key(stored) != path_key(current):
            raise AdapterError(
                f"[NU54:E_FLASH_TOOLCHAIN_MISMATCH] build context의 {key}가 현재 환경과 다릅니다."
            )
    if context.get("toolchain_bundle_id") != tools["toolchain_root"].name:
        raise AdapterError(
            "[NU54:E_FLASH_TOOLCHAIN_MISMATCH] build와 현재 toolchain bundle이 다릅니다."
        )


def resolve_upload_targets(args: argparse.Namespace, tools: dict[str, Any], environment: dict[str, str],
                           discovered_probes: list[str] | None, requested: str | None,
                           digest_request: str | None, snapshot: dict[str, DkTarget] | None = None) -> list[str]:
    """Resolve a fixed ordered set before starting any programming session."""
    require_jlink = getattr(args, "require_jlink_backend", False)
    if require_jlink:
        assert discovered_probes is not None  # The DK runner always enumerates through the SDK.
        address = port_property(getattr(args, "port_address", None), "address")
        vid = port_property(getattr(args, "port_vid", None), "properties.vid")
        serial = port_property(getattr(args, "port_serial", None), "properties.serialNumber")
        if not address and (vid or serial):
            raise AdapterError("[NU54:E_PROBE_BACKEND] USB 포트 주소가 없습니다. 대상 DK의 포트를 다시 선택하십시오.")
        interactive = getattr(args, "choose_dks", False)
        if interactive or address or not (requested or digest_request):
            devices = read_dk_inventory(tools["toolchain_root"], environment)
            if interactive:
                if requested or digest_request:
                    raise AdapterError("[NU54:E_PROBE_PINNED] 여러 보드 선택에서는 프로브 고정값을 해제하거나 "
                                       "CMSIS-DAP 또는 단일 Nordic DK 메뉴로 고정한 보드에 업로드하십시오.")
                return choose_upload_dks(devices, discovered_probes, address=address, vid=vid, serial=serial,
                                         toolchain_root=tools["toolchain_root"],
                                         dap_boards=read_nu54vdks(tools["toolchain_root"], environment),
                                         nordic_only=args.board == TFM_BOARD, snapshot=snapshot)
            requested = select_dk(devices, discovered_probes, address=address, vid=vid, serial=serial,
                                  explicit=requested, digest=digest_request)
    if digest_request is not None:
        if args.runner != "pyocd" or not re.fullmatch(r"[0-9a-f]{64}", digest_request):
            raise AdapterError("[NU54:E_PROBE_SHA256] pyOCD probe의 SHA-256이 필요합니다.")
        probe_id = select_pyocd_probe_digest(digest_request, discovered_probes)
        if requested and requested != probe_id:
            raise AdapterError("[NU54:E_PROBE_SHA256] 환경 UID와 명시한 hash가 다릅니다.")
    elif args.runner == "pyocd":
        probe_id = select_pyocd_probe(requested, discovered_probes)
    else:
        probe_id = validate_probe_id(
            resolve_probe_request(args.probe_id, runner=args.runner), runner="jlink"
        )
        if not probe_id:
            raise AdapterError(
                "[NU54:E_PROBE_AMBIGUOUS] J-Link upload requires an exact serial. "
                "Arduino CLI 실행 전에 `NUCODE_PROBE_UID`를 지정하고 외장 J-Link의 "
                "SWD·VTref·GND 연결을 확인하십시오."
            )
    return [probe_id]


def discover_upload_boards(tools, environment, *, nordic_only: bool) -> dict[str, DkTarget]:
    probes = inspect_packaged_flash(tools, [], "pyocd", environment)
    root = tools["toolchain_root"]
    return connected_boards(read_dk_inventory(root, environment), probes, read_nu54vdks(root, environment),
                            nordic_only=nordic_only)


def manage_board_aliases(platform_root: Path) -> None:
    tools = tool_environment(platform_root)
    environment = flash_environment(tools, "pyocd")
    environment.update(NUCODE_ALLOW_JLINK_BACKEND="1", NUCODE_REQUIRE_JLINK_BACKEND="1")
    boards = discover_upload_boards(tools, environment, nordic_only=False)
    if not boards:
        raise AdapterError("[NU54:E_PROBE_NOT_FOUND] 별칭을 설정할 보드를 USB에 연결하세요.")
    options = sorted(boards.values(), key=lambda target: (target.display_port, target.identity))
    dk_picker.show_dk_picker(options, None, toolchain_root=tools["toolchain_root"], manage_aliases=True)


def check_connected_targets(targets: Sequence[str], tools: dict[str, Any], environment: dict[str, str], *, nordic_only: bool):
    available = discover_upload_boards(tools, environment, nordic_only=nordic_only)
    for target in targets:
        if target not in available:
            raise AdapterError(f"[NU54:E_PROBE_NOT_FOUND] 선택한 보드 {mask_probe_id(target)}를 찾지 못했습니다.")
    return available


def flash_target(args: argparse.Namespace, inputs: dict[str, Any], tools: dict[str, Any],
                 environment: dict[str, str], probe_id: str, timeout_seconds: float, *, recheck: bool) -> None:
    command = build_flash_command(
        tools,
        inputs.get("flash_build", inputs["zephyr_build"]),
        args.runner,
        probe_id,
        swd_frequency=args.swd_frequency,
        connect_mode=args.connect_mode,
    )
    if args.board == TFM_BOARD or inputs["manifest"].get("sysbuild") is False:
        ## @brief 단일 이미지 업로드는 검증된 HEX를 명시해 러너의 기본 파일 선택을 피합니다.
        option = "--file" if args.runner == "jlink" else "--hex-file"
        command += [option, inputs["hex"]]
    target_environment = dict(environment, NUCODE_SELECTED_PROBE_SHA256=probe_id_sha256(probe_id))
    with probe_lock(probe_id):
        if recheck:
            current = check_connected_targets([probe_id], tools, environment, nordic_only=args.board == TFM_BOARD)
            jlink = current[probe_id].backend == "J-Link"
            target_environment.update(NUCODE_ALLOW_JLINK_BACKEND="1" if jlink else "0",
                                      NUCODE_REQUIRE_JLINK_BACKEND="1" if jlink else "0")
        print(
            "NU54_UPLOAD_START "
            f"runner={args.runner} probe={mask_probe_id(probe_id)} board={args.board} "
            f"hex_sha256={inputs['hex_sha256']}"
        )
        if args.runner == "jlink" or target_environment.get("NUCODE_REQUIRE_JLINK_BACKEND") == "1":
            backends = ["J-Link"]
        elif target_environment.get("NUCODE_ALLOW_JLINK_BACKEND") == "1":
            backends = ["J-Link", "CMSIS-DAP"]
        else:
            backends = ["CMSIS-DAP"]
        for backend in backends:
            upload_receipt.invalidate_upload(DkTarget(probe_id, "", backend))
        observed_backend = run_flash_process(
            command,
            cwd=tools["ncs_root"],
            environment=target_environment,
            log_path=inputs["build_path"] / CONTEXT_DIRECTORY / "logs" / "flash.log",
            runner=args.runner,
            probe_id=probe_id,
            hex_path=inputs["hex"],
            hex_sha256=inputs["hex_sha256"],
            timeout_seconds=timeout_seconds,
        )
        backend = backends[0] if len(backends) == 1 else observed_backend
        if backend in backends:
            upload_receipt.remember_upload(DkTarget(probe_id, "", backend), inputs)
        else:
            print("[NU54:E_DEBUG_IMAGE] 업로드 완료. 프로브 종류를 확인할 수 없어 디버그 ELF 기록을 생략했습니다.", file=sys.stderr)
    print(f"NU54_UPLOAD_PASS runner={args.runner} probe={mask_probe_id(probe_id)}")


def flash_batch(args: argparse.Namespace, inputs: dict[str, Any], tools: dict[str, Any],
                environment: dict[str, str], targets: list[str], snapshot: dict[str, DkTarget],
                timeout_seconds: float) -> None:
    """Keep the original image and target identities under the existing session locks."""
    status = dict.fromkeys(targets, "미시도")
    queue = targets
    while True:
        try:
            # Check the entire selection before writing, then recheck each board under its probe lock.
            check_connected_targets(queue, tools, environment, nordic_only=args.board == TFM_BOARD)
            for index, uid in enumerate(queue, 1):
                print(f"[NU54] {index}/{len(queue)} · 보드 {mask_probe_id(uid)}", flush=True)
                status[uid] = "실패"
                flash_target(args, inputs, tools, environment, uid, timeout_seconds, recheck=True)
                status[uid] = "완료"
        except (AdapterError, OSError) as error:
            pending = {uid: state for uid, state in status.items() if state != "완료"}
            print(f"[NU54] {error} · 완료 {len(targets) - len(pending)}대 · "
                  f"실패 {list(status.values()).count('실패')}대 · 미시도 {list(status.values()).count('미시도')}대",
                  file=sys.stderr, flush=True)
            try:
                selected = dk_picker.show_dk_picker([snapshot[uid] for uid in pending], None,
                                                    toolchain_root=tools["toolchain_root"], retry_status=pending)
            except AdapterError as picker_error:
                print(picker_error, file=sys.stderr, flush=True)
                raise error
            if not selected:
                raise
            if len(set(selected)) != len(selected) or not set(selected) <= pending.keys():
                raise AdapterError("[NU54:E_PROBE_BACKEND] 재시도 대상이 원래의 미완료 보드와 다릅니다.")
            queue = [uid for uid in pending if uid in selected]
            continue
        break

    remaining = [uid for uid, state in status.items() if state != "완료"]
    if remaining:
        raise AdapterError(f"[NU54:E_UPLOAD_PARTIAL] 완료 {len(targets) - len(remaining)}/{len(targets)}대 · "
                           f"재시도에서 제외한 미완료 보드 {len(remaining)}대")
    print(f"[NU54] 선택한 보드 {len(targets)}대 업로드 완료", flush=True)


## @brief 검증된 Full Zephyr image를 선택 runner로 일반 upload합니다.
def flash(args: argparse.Namespace) -> None:
    if getattr(args, "profile", None) == "matter":
        raise AdapterError("[NU54:E_FLASH_MATTER] Matter는 빌드 전용입니다. 확인되지 않은 장치에는 쓸 수 없습니다.")
    try:
        timeout_seconds = finite_timeout(getattr(args, "timeout_seconds", 180))
    except ValueError as error:
        raise AdapterError(f"[NU54:E_FLASH_TIMEOUT_OPTION] {error}") from None
    if args.runner not in {"pyocd", "jlink"}:
        raise AdapterError(f"[NU54:E_RUNNER_UNAVAILABLE] 지원하지 않는 runner입니다: {args.runner}")
    require_jlink = getattr(args, "require_jlink_backend", False)
    allow_jlink = require_jlink or getattr(args, "allow_jlink_backend", False)
    if getattr(args, "choose_dks", False) and not require_jlink:
        raise AdapterError("[NU54:E_PROBE_BACKEND] 여러 보드 선택에는 NU54VDK + Nordic nRF54L15 DK 업로드 메뉴가 필요합니다.")
    if args.board == TFM_BOARD and not require_jlink:
        raise AdapterError("[NU54:E_TFM_PROBE] Upload probe에서 Nordic DK onboard J-Link를 선택하십시오.")
    requested = resolve_probe_request(getattr(args, "probe_id", None), runner=args.runner)
    digest_request = getattr(args, "probe_sha256", None)
    if require_jlink and requested and not getattr(args, "choose_dks", False):
        try:
            requested = canonical_serial(requested)
        except ValueError as error:
            raise AdapterError(str(error)) from error
    if allow_jlink and args.runner != "pyocd":
        raise AdapterError("[NU54:E_PROBE_BACKEND] DK 온보드 J-Link 메뉴는 pyOCD를 사용합니다.")
    if allow_jlink and not require_jlink and not (digest_request or validate_probe_id(requested, runner="pyocd")):
        raise AdapterError("[NU54:E_PROBE_BACKEND] J-Link 일련번호 또는 프로브 해시를 지정하십시오.")
    platform_root = canonical_path(args.platform_root)
    tools = tool_environment(platform_root)
    environment = flash_environment(tools, args.runner)
    environment["NUCODE_ALLOW_JLINK_BACKEND"] = "1" if allow_jlink else "0"
    environment["NUCODE_REQUIRE_JLINK_BACKEND"] = "1" if require_jlink else "0"
    session_paths = adapter_paths(args)
    with build_lock(session_paths["state_root"], operation="flash-session"):
        session_context = load_context(args, create=False)
        contextual_paths = paths_from_context(session_paths, session_context)
        with build_lock(contextual_paths["workspace"], operation="flash-cache"):
            validate_flash_tool_identity(session_context, tools)
            inputs = validate_flash_manifest(args)
            if inputs["manifest"].get("context") != session_context:
                raise AdapterError(
                    "[NU54:E_FLASH_CONTEXT] session context가 artifact manifest와 다릅니다."
                )
            runner_builds = inputs.get("runner_builds", [inputs["zephyr_build"]])
            discovered_probes = None
            if require_jlink or (platform_root / "release-manifest.json").is_file():
                discovered_probes = inspect_packaged_flash(tools, runner_builds, args.runner, environment)
            else:
                for runner_build in runner_builds:
                    validate_runner_configuration(runner_build, args.runner)
            snapshot: dict[str, DkTarget] = {}
            targets = resolve_upload_targets(args, tools, environment, discovered_probes, requested, digest_request, snapshot)
            if getattr(args, "choose_dks", False):
                flash_batch(args, inputs, tools, environment, targets, snapshot, timeout_seconds)
            else:
                flash_target(args, inputs, tools, environment, targets[0], timeout_seconds, recheck=False)
