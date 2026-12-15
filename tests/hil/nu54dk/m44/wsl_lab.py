#!/usr/bin/env python3
"""! @brief WSL2의 일반 사용자로 가상 Thread 경로와 Linux 조명 모델을 별도로 시험합니다.
@details 시험용 바이너리를 준비한 디렉터리에서 실행합니다. 모든 모드에서 외부망과 실제 직렬 장치를 쓰지 않습니다.
"""
from __future__ import annotations

import asyncio
import hashlib
import ipaddress
import json
import logging
import os
from pathlib import Path
import re
import socket
import subprocess
import sys
import threading
import time


def require(condition, stage):
    """! @brief 원문 로그나 설정값을 출력하지 않고 실패한 단계만 알립니다."""
    if not condition:
        raise RuntimeError(stage)


def run(*args, capture=False):
    """! @brief 제한 시간 안에 끝난 명령의 결과만 사용합니다."""
    return subprocess.run(args, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE if capture else subprocess.DEVNULL,
                          stderr=subprocess.DEVNULL, check=True, timeout=6).stdout


def start(*args, channel=subprocess.DEVNULL):
    """! @brief 분리된 PID 공간이 종료될 때 함께 회수할 자식 프로세스를 시작합니다."""
    return subprocess.Popen(args, stdin=channel, stdout=channel, stderr=subprocess.DEVNULL)


def prepare(mode):
    """! @brief 일회용 저장소와 가상 백본을 구성합니다."""
    require(os.getpid() == 1 and os.geteuid() == 0 and socket.if_nameindex() == [(1, "lo")], "격리 확인")
    mapping = Path("/proc/self/uid_map").read_text().split()
    require(len(mapping) == 3 and mapping[0] == "0" and int(mapping[1]) != 0 and mapping[2] == "1",
            "일반 사용자 매핑")
    for directory in ("/run", "/tmp", "/var/lib"):
        run("mount", "-t", "tmpfs", "-o", "mode=0700,size=64m", "tmpfs", directory)
    run("ip", "link", "add", "eth0", "type", "veth", "peer", "name", "peer0")
    for link in ("lo", "eth0", "peer0"):
        run("ip", "link", "set", link, "up")
    for address, link in (("fe80::a/64", "eth0"), ("fd52::1/64", "eth0"), ("fd52::2/64", "peer0")):
        run("ip", "-6", "addr", "add", address, "dev", link, "nodad")
    run("ip", "addr", "add", "192.0.2.1/24", "dev", "eth0")
    if mode in ("spinel", "thread", "routed"):
        Path("/proc/sys/net/ipv6/conf/all/forwarding").write_text("1\n", encoding="ascii")
    for path in ("/run/dbus", "/var/lib/thread", "/var/lib/dbus"):
        Path(path).mkdir()
    bus = Path("/run/dbus/system_bus_socket")
    os.environ["DBUS_SYSTEM_BUS_ADDRESS"] = "unix:path=" + str(bus)
    daemon = start("dbus-daemon", "--session", "--address=" + os.environ["DBUS_SYSTEM_BUS_ADDRESS"],
                   "--nofork", "--nopidfile")
    for _ in range(40):
        if bus.is_socket():
            break
        time.sleep(0.05)
    require(bus.is_socket() and daemon.poll() is None, "임시 D-Bus")
    return daemon


def spinel(mode):
    """! @brief 가상 망의 생성·종료를 확인하고 필요하면 별도 자식을 가입시킵니다."""
    import termios
    import tty

    os.environ["LD_LIBRARY_PATH"] = str(Path.cwd() / "otbr/lib")
    mdns = start("./otbr/mdnsd", "-debug")
    for base in ("otbr-ingress-allow-dst", "otbr-ingress-deny-src"):
        for suffix in ("", "-swap"):
            run("ipset", "create", base + suffix, "hash:net", "family", "inet6")
    master, slave = os.openpty()
    tty.setraw(slave)
    port = os.ttyname(slave)
    require(port.startswith("/dev/pts/"), "가상 직렬 포트")
    rcp = subprocess.Popen([Path.cwd() / "otbuild/examples/apps/ncp/ot-rcp", "1"], cwd="/tmp",
                           stdin=master, stdout=master, stderr=subprocess.DEVNULL)
    url = f"spinel+hdlc+uart://{port}?uart-baudrate=1000000&uart-flow-control"
    agent = start("./otbr/otbr-agent", "-s", "-I", "wpan0", "-B", "eth0", "--auto-attach=0", url)
    time.sleep(2)

    def query(*args):
        """! @brief 임시 OTBR의 응답을 비공개 파이프로 받아 완료 여부를 검사합니다."""
        require(all(proc.poll() is None for proc in (rcp, agent, mdns)), "가상 RCP·OTBR·mDNS")
        lines = run("./otbr/ot-ctl", *args, capture=True).splitlines()
        require(lines and lines[-1].strip() == b"Done", "OTBR 제어")
        return [line.strip() for line in lines[:-1] if line.strip()]

    def ctl(*args):
        """! @brief 값이 없는 설정 명령도 처리합니다."""
        return next(iter(query(*args)), b"")

    require(ctl("state") == b"disabled", "초기 상태")
    require(ctl("rcp", "version").startswith(b"OPENTHREAD/0fe68ff; SIMULATION;"), "가상 RCP 버전")
    serial = termios.tcgetattr(slave)
    require(serial[4:6] == [termios.B1000000] * 2 and serial[2] & termios.CRTSCTS, "직렬 설정")
    ctl("dataset", "init", "new")
    ctl("dataset", "commit", "active")
    ctl("ifconfig", "up")
    ctl("thread", "start")
    deadline = time.monotonic() + 25
    while ctl("state") != b"leader":
        require(time.monotonic() < deadline, "가상 망 형성 시간 초과")
        time.sleep(1)
    routes = len(run("ip", "-6", "route", "show", "dev", "wpan0", capture=True).splitlines())
    require(routes > 0, "wpan0 경로")
    details = {}
    if mode != "spinel":
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        from wsl_thread import verify
        details = verify(query, trial if mode == "routed" else None)
    ctl("thread", "stop")
    ctl("ifconfig", "down")
    require(ctl("state") == b"disabled", "종료 상태")
    agent.terminate()
    require(agent.wait(timeout=5) == 0, "OTBR 종료")
    os.close(slave)
    os.close(master)
    return {"rcp": "0fe68ff SIMULATION", "pty_baud": 1000000, "pty_crtscts": True,
            "roles": ["disabled", "leader", "disabled"], "ipv6_routes": routes, **details}


def controller():
    """! @brief 시험 전용 인증서와 관리자별 임시 저장소를 사용합니다."""
    from matter import CertificateAuthority, native
    from matter.ChipStack import ChipStack
    from matter.storage import PersistentStorageJSON

    logging.disable(logging.CRITICAL)
    native.Init()
    phase = sys.argv[-1]
    index = {"negative": 3, "B": 2}.get(phase, 1)
    stack = ChipStack(PersistentStorageJSON(f"/tmp/ctrl{index}.json"))
    manager = CertificateAuthority.CertificateAuthorityManager(stack, stack.GetStorageManager())
    manager.LoadAuthoritiesFromStorage()
    try:
        if phase in ("resume", "restart"):
            admin = manager.activeCaList[0].adminList[0]
        else:
            ca = manager.NewCertificateAuthority()
            admin = ca.NewFabricAdmin(vendorId=0xFFF1, fabricId=index)
        ctrl = admin.NewController(nodeId=100 + index, paaTrustStorePath="/tmp/paa")
        require(callable(ctrl.CommissionBleThread), "BLE Thread API")
        return asyncio.run(exercise(ctrl, admin, phase))
    finally:
        manager.Shutdown()
        stack.Shutdown()


async def read_case(ctrl, node, cluster, attribute):
    """! @brief 등록용 PASE를 제외한 운영 세션을 선택하고 같은 프록시로 속성을 읽습니다."""
    from matter.clusters import Attribute

    loop = asyncio.get_running_loop()
    future = loop.create_future()
    device = await ctrl.GetConnectedDevice(node, allowPASE=False, timeoutMs=10000)
    require(device.isActiveSession, "CASE 세션")
    path = Attribute.AttributePath.from_attribute(1, attribute)
    request = Attribute.AsyncReadTransaction(future, loop, ctrl, False)
    Attribute.Read(request, device=device.deviceProxy, attributes=[path]).raise_on_error()
    await asyncio.wait_for(future, 10)
    value = request.GetReadResponse().attributes[1][cluster][attribute]
    require(device.isActiveSession and type(value) is bool, "CASE 읽기")
    peers = Path("/tmp/wpan1.addresses")
    if os.environ.get("NU54_WSL_ROUTED") == "1":
        verify_peer(ctrl.GetAddressAndPort(node), peers.read_text(encoding="ascii").splitlines())
    return value


def verify_peer(peer, addresses):
    """! @brief 가상 조명에 실제 할당한 주소와 운영 세션의 목적지를 대조합니다."""
    require(peer is not None and peer[1] == 5540 and str(ipaddress.IPv6Address(peer[0])) in addresses,
            "CASE 대상 주소 또는 포트")


async def exercise(ctrl, admin, phase):
    """! @brief 관리자별 등록·읽기와 가상 조명의 명령 및 구독을 점검합니다."""
    import matter.clusters as clusters
    from matter import discovery
    from matter.exceptions import ChipStackError
    from matter.interaction_model import InteractionModelError, Status

    node = 1234
    onoff = clusters.OnOff
    attr = onoff.Attributes.OnOff

    async def read():
        """! @brief 조명 상태를 보안 세션에서 다시 읽습니다."""
        return await read_case(ctrl, node, onoff, attr)

    async def fabrics(expected):
        """! @brief 관리자를 추가하거나 제거한 후 실제 패브릭 개수를 읽습니다."""
        cluster = clusters.OperationalCredentials
        count = cluster.Attributes.CommissionedFabrics
        response = await ctrl.ReadAttribute(node, [(0, count)])
        require(response[0][cluster][count] == expected, "패브릭 수")

    if phase in ("resume", "restart"):
        await fabrics(1)
    if phase == "resume":
        require(await read() is False, "A 재접속")
        await ctrl.SendCommand(node, 1, onoff.Commands.On())
        require(await read() is True, "B 제거 후 A 제어")
        return 0
    if phase == "restart":
        await subscribe_and_toggle(ctrl, node, read, 1)
        return 0
    if phase in ("A", "negative"):
        header = Path("matter/src/include/platform/CHIPDeviceConfig.h").read_text()
        code = int(re.search(r"(?m)^#define CHIP_DEVICE_CONFIG_USE_TEST_SETUP_PIN_CODE\s+(\d+)", header)[1])
        discriminator = 0xf00
    else:
        code = int(sys.stdin.buffer.readline())
        discriminator = 1200
    if phase == "negative":
        from matter import logging as native_log

        wrong = code + 1
        require(1 <= wrong <= 99999998 and len(set(f"{wrong:08d}")) > 1 and
                wrong not in (12_345_678, 87_654_321), "오류 시험 입력 형식")

        failed = threading.Event()

        class PaseLog(logging.Handler):
            """! @brief 원문을 보관하지 않고 키 확인 실패 여부만 구분합니다."""
            def emit(self, record):
                """! @brief PASE의 MAC 대조 실패만 관측합니다."""
                if "Failed to verify peer's MAC" in record.getMessage():
                    failed.set()

        logger = logging.getLogger("matter.native")
        logger.propagate = False
        logger.addHandler(PaseLog())
        logging.disable(logging.WARNING)
        native_log.RedirectToPythonLogging()
        try:
            await ctrl.CommissionOnNetwork(node, wrong, discovery.FilterType.LONG_DISCRIMINATOR,
                                          discriminator, discoveryTimeoutMsec=10000)
        except ChipStackError as error:
            require(error.code == 0x03 and failed.is_set(), "PASE 키 확인 실패 미관측")
        else:
            raise RuntimeError("오류 코드로 등록 성공")
        try:
            await ctrl.SendCommand(node, 1, onoff.Commands.Toggle(), interactionTimeoutMs=3000)
        except asyncio.TimeoutError:
            return 0
        raise RuntimeError("등록 실패 후 명령 성공")
    started = time.monotonic_ns()
    commissioned = await ctrl.CommissionOnNetwork(node, code, discovery.FilterType.LONG_DISCRIMINATOR,
                                                 discriminator, discoveryTimeoutMsec=10000)
    require(commissioned == node, "IP 등록")
    await read()
    duration = (time.monotonic_ns() - started + 999_999) // 1_000_000
    require(0 < duration <= 180000, "등록부터 CASE 읽기까지 소요 시간")
    with Path("/tmp/ip-" + phase + ".ms").open("x", encoding="ascii") as elapsed:
        elapsed.write(str(duration))
    if phase == "B":
        await fabrics(2)
        await ctrl.SendCommand(node, 1, onoff.Commands.Off())
        require(await read() is False, "B 제어")
        await ctrl.UnpairDevice(node)
        return 0
    await fabrics(1)
    await subscribe_and_toggle(ctrl, node, read, 10)
    level = clusters.LevelControl
    for value in (1, 127, 254):
        await ctrl.SendCommand(node, 1, level.Commands.MoveToLevelWithOnOff(level=value, transitionTime=0,
                                                                           optionsMask=0, optionsOverride=0))
        current = level.Attributes.CurrentLevel
        response = await ctrl.ReadAttribute(node, [(1, current)])
        require(response[1][level][current] == value, "밝기")
    restricted = admin.NewController(nodeId=103, paaTrustStorePath="/tmp/paa")
    try:
        await restricted.SendCommand(node, 1, onoff.Commands.Off())
    except InteractionModelError as error:
        require(error.status == Status.UnsupportedAccess, "권한 오류 코드")
    else:
        raise RuntimeError("제한 계정 쓰기 허용")
    require(await read() is True, "접근 거부 뒤 상태")
    window = await ctrl.OpenCommissioningWindow(node, 180, 1000, 1200, 1)
    return window.setupPinCode


async def subscribe_and_toggle(ctrl, node, read, pairs):
    """! @brief 최초 보고 후 각 명령의 읽기와 후속 통지를 순서대로 대조합니다."""
    from matter.clusters import OnOff as onoff

    attr = onoff.Attributes.OnOff
    await ctrl.SendCommand(node, 1, onoff.Commands.Off())
    sub = await ctrl.ReadAttribute(node, [(1, attr)], reportInterval=(0, 5))
    try:
        require(sub.GetAttributes()[1][onoff][attr] is False, "최초 OFF")
        loop = asyncio.get_running_loop()
        reports = asyncio.Queue(maxsize=32)

        def update(path, transaction):
            """! @brief Matter 스레드에서 받은 값을 이벤트 루프로 전달합니다."""
            loop.call_soon_threadsafe(reports.put_nowait, transaction.GetAttribute(path))

        sub.SetAttributeUpdateCallback(update)
        for _ in range(pairs):
            for expected, command in ((True, onoff.Commands.On), (False, onoff.Commands.Off)):
                await ctrl.SendCommand(node, 1, command())
                require((await read()) is expected, "조명 재조회")
                require(await asyncio.wait_for(reports.get(), 6) is expected, "구독 통지")
    finally:
        sub.Shutdown()


def worker():
    """! @brief 라이브러리와 네이티브 계층의 원문 출력을 저장하지 않습니다."""
    require(os.getppid() == 1 and os.geteuid() == 0 and Path("/tmp/nu54-private").is_file(), "시험망 확인")
    require(os.readlink("/proc/self/fd/1").startswith("pipe:["), "전용 파이프")
    output = os.dup(1)
    with open(os.devnull, "wb") as null:
        os.dup2(null.fileno(), 1)
        os.dup2(null.fileno(), 2)
    try:
        result = controller()
        os.write(output, str(result).encode() + b"\n")
    except BaseException as exc:
        frame = exc.__traceback__
        lineno = frame.tb_lineno
        while frame:
            if frame.tb_frame.f_code.co_filename == __file__:
                lineno = frame.tb_lineno
            frame = frame.tb_next
        os.write(output, f"ERROR-{lineno}-{type(exc).__name__}".encode())
        raise SystemExit(1) from None


def trial(light=None):
    """! @brief Linux 조명만 기동하고 등록용 값은 비공개 파이프로만 전달합니다."""
    worker_env = dict(os.environ, NU54_WSL_ROUTED="1" if light else "0")
    light = light or ["./matter/out/linux-x64-light/chip-lighting-app"]
    Path("/tmp/nu54-private").touch(exist_ok=False)
    paa = Path("matter/credentials/development/paa-root-certs/Chip-Test-PAA-FFF1-Cert.der").read_bytes()
    require(hashlib.sha256(paa).hexdigest() == "369eef40616645e5bd3e1bc9db70815d6cf93e9a611973ac20c9cd14c8d60c37",
            "시험 PAA 지문")
    Path("/tmp/paa").mkdir()
    Path("/tmp/paa/test.der").write_bytes(paa)
    payload = b""
    app = None
    drained = threading.Event()
    boundary = b"M44-END-NEGATIVE\n"
    rejected = threading.Event()
    added = threading.Event()
    toggled = threading.Event()

    def observe(stream):
        """! @brief 서버의 PASE 실패, 패브릭 추가 및 조명 변경 표식만 대조합니다."""
        with stream:
            for line in stream:
                if line == boundary:
                    drained.set()
                elif b"Received error (protocol code 2) during PASE process" in line:
                    rejected.set()
                elif b"Added new fabric at index:" in line:
                    added.set()
                elif b"Toggle ep1 on/off from state " in line:
                    toggled.set()

    for phase in ("negative", "A", "B", "resume", "restart"):
        if phase in ("negative", "restart"):
            if app is not None:
                require(app.poll() is None, "재시작 직전 상태")
                app.terminate()
                app.wait(timeout=5)
                app = start(*light)
            else:
                reader, writer = os.pipe()
                threading.Thread(target=observe, args=(os.fdopen(reader, "rb"),), daemon=True).start()
                app = subprocess.Popen(["/usr/bin/stdbuf", "-oL", *light],
                                       stdin=subprocess.DEVNULL, stdout=writer, stderr=subprocess.STDOUT)
            time.sleep(3)
        require(app.poll() is None, "가상 조명 기동")
        child = subprocess.run([sys.executable, "-I", "-B", __file__, phase], input=payload, timeout=90, env=worker_env,
                               stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
        if child.returncode != 0:
            if re.fullmatch(rb"ERROR-\d+-[A-Za-z0-9_]+", child.stdout):
                raise RuntimeError(phase + " " + child.stdout.decode())
            raise RuntimeError(phase)
        require(re.fullmatch(rb"\d+\n", child.stdout) and (int(child.stdout) > 0) == (phase == "A"), phase)
        if phase == "negative":
            #! @brief 같은 파이프에 경계를 넣고 앞서 출력된 로그의 처리가 끝날 때까지 기다립니다.
            with os.fdopen(writer, "wb", buffering=0) as pipe:
                require(pipe.write(b"\n" + boundary) == len(boundary) + 1, "서버 로그 경계")
            require(drained.wait(3) and rejected.is_set(), "서버 PASE 거부 미관측")
            require(not added.is_set() and not toggled.is_set(), "실패 후 패브릭 또는 조명 변경")
        elif phase == "A":
            require(added.wait(3) and toggled.wait(3), "정상 등록 또는 조명 변경 표식 누락")
        payload = child.stdout if phase == "A" else b""
    app.terminate()
    app.wait(timeout=5)
    durations = [int(Path("/tmp/ip-" + label + ".ms").read_text(encoding="ascii")) for label in ("A", "B")]
    return {"ip_to_case_ms": durations, "ip_fabrics": 2, "readback": 20, "reports": 20, "levels": 3, "admin_a_reopen": True,
            "restart_readback": 2, "restart_reports": 2, "restricted": "UnsupportedAccess",
            "fabric_counts": [1, 2, 1], "ip_pase_error_observed": True, "peer_mac_mismatch": True,
            "negative_toggle": "TIMEOUT", "negative_server_fabric_or_toggle_observed": False,
            "positive_server_fabric_and_toggle_observed": True}


def check_mode(mode, results):
    """! @brief 다른 모드의 성공 출력을 요청한 시험 결과로 받지 않습니다."""
    require((mode in ("matter", "routed")) == ("ip_to_case_ms" in results)
            and (mode in ("thread", "routed")) == ("child_roles" in results)
            and (mode == "thread") == ("backbone_mdns" in results)
            and (mode == "routed") == (results.get("case_peer_on_wpan1") is True)
            and (mode != "matter") == ("rcp" in results), "가상 시험 모드 불일치")


def main():
    """! @brief 사용자·네트워크·마운트·프로세스 공간을 분리한 뒤에만 가상 시험을 실행합니다."""
    require(sys.platform == "linux" and "microsoft" in os.uname().release.lower(), "WSL2")
    os.umask(0o077)
    if len(sys.argv) == 2 and sys.argv[1] in ("negative", "A", "B", "resume", "restart"):
        worker()
        return
    mode = sys.argv[-1]
    require(mode in ("spinel", "thread", "routed", "matter"), "spinel, thread, routed 또는 matter 인자를 지정하세요.")
    if sys.argv[1:] == ["--isolated", mode]:
        daemon = prepare(mode)
        results = trial() if mode == "matter" else spinel(mode)
        require(daemon.poll() is None, "D-Bus 종료 감지")
        check_mode(mode, results)
        print(json.dumps({"mode": mode, "result": "SIMULATION_ONLY", "hardware": "NOT_RUN", **results}))
        return
    require(os.geteuid() != 0 and len(sys.argv) == 2, "일반 사용자로 실행하세요.")
    args = ["/usr/bin/unshare", "--user", "--map-root-user", "--net", "--mount", "--pid", "--fork",
            "--kill-child", "--mount-proc", "--propagation", "private", sys.executable, "-I", "-B", __file__, "--isolated", mode]
    process = subprocess.run(args, timeout=300, check=False, stdin=subprocess.DEVNULL,
                             env={"HOME": "/tmp", "PATH": "/usr/sbin:/usr/bin:/sbin:/bin", "LC_ALL": "C.UTF-8"})
    raise SystemExit(process.returncode)


if __name__ == "__main__":
    try:
        main()
    except RuntimeError as error:
        raise SystemExit(str(error)) from None
    except (OSError, subprocess.SubprocessError) as error:
        raise SystemExit(type(error).__name__) from None
