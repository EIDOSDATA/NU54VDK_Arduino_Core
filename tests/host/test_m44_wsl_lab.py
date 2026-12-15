"""! @brief 실물과 네트워크 없이 가상 Thread 및 CASE 검사의 거부 조건을 확인합니다."""
import ipaddress
from pathlib import Path
import sys
from types import SimpleNamespace
import unittest
from unittest.mock import AsyncMock, Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "hil/nu54dk/m44"))
import wsl_lab as lab
import wsl_thread as thread

CHILD = ipaddress.IPv6Address("fd44::2")
ROUTER = ipaddress.IPv6Address("fd44::1")


class ThreadTests(unittest.TestCase):
    """! @brief 가상 망의 주소·경로·서비스 응답을 독립적으로 검사합니다."""

    def test_isolation(self):
        """! @brief 일반 실행으로는 프로세스나 소켓을 열지 않습니다."""
        with patch.object(thread.os, "getpid", return_value=2), patch.object(thread.subprocess, "Popen") as process:
            with self.assertRaises(RuntimeError):
                thread.verify(Mock())
            process.assert_not_called()

    def test_mode_separation(self):
        """! @brief 경로 단독, IP 단독, 결합 시험을 서로 대체할 수 없습니다."""
        cases = {"spinel": {"rcp": "simulation"},
                 "thread": {"rcp": "simulation", "child_roles": [], "backbone_mdns": []},
                 "matter": {"ip_to_case_ms": [1, 1]},
                 "routed": {"ip_to_case_ms": [1, 1], "rcp": "simulation", "child_roles": [],
                            "case_peer_on_wpan1": True}}
        for expected, data in cases.items():
            lab.check_mode(expected, data)
            for other in cases:
                if expected != other:
                    with self.subTest(expected=expected, other=other), self.assertRaises(RuntimeError):
                        lab.check_mode(other, data)

    def test_actual_peer(self):
        """! @brief 주소가 없거나 호스트·포트가 다르면 CASE 도달 증거로 인정하지 않습니다."""
        lab.verify_peer(("fd44:0::2", 5540), [str(CHILD)])
        for remote in (None, ("fd44::2", 5541), ("fd44::1", 5540), ("::1", 5540)):
            with self.assertRaises(RuntimeError):
                lab.verify_peer(remote, [str(CHILD)])

    def test_peer_namespace(self):
        """! @brief 부모와 같은 네트워크 공간 또는 이미 끝난 자식을 거부합니다."""
        proc = Mock(pid=123)
        proc.poll.return_value = None
        with patch.object(thread.os, "readlink", return_value="parent"), self.assertRaises(RuntimeError):
            thread.namespace(proc)
        with patch.object(thread.os, "readlink", side_effect=["child", "parent"]):
            self.assertEqual(thread.namespace(proc), ["nsenter", "-t", "123", "-n", "--"])
        proc.poll.return_value = 1
        with self.assertRaises(RuntimeError):
            thread.namespace(proc)

    def test_addresses(self):
        """! @brief 링크 로컬과 망 내부 주소는 OMR 주소로 인정하지 않습니다."""
        local = ["fe80::1", "fd44::1"]
        peer = ["fd44::2", "fd12::1"]
        self.assertEqual(thread.addresses(b"fd44::/64 prf:med", peer, local), (CHILD, ROUTER))
        for prefix, group in ((b"fd44::/64", local), (b"fd44::/64", ["fe80::1"]),
                              (b"fd44::/64", peer + ["fd44::3"]), (b"fd44::/48", peer),
                              (b"fe80::/64", ["fe80::2"])):
            with self.subTest(prefix=prefix, count=len(group)), self.assertRaises(RuntimeError):
                thread.addresses(prefix, group, local)

    def test_ping(self):
        """! @brief CLI 완료 문구와 수신 수만 같아도 순번·주소가 다르면 거부합니다."""
        for linux in (True, False):
            prefix = b"64 bytes from fd44::2: " if linux else b"32 bytes from fd44::2 "
            first, second = prefix + b"icmp_seq=1 hlim=64", prefix + b"icmp_seq=2 hlim=64"
            summary = (b"2 packets transmitted, 2 received, 0% packet loss" if linux
                       else b"2 packets transmitted, 2 packets received. Packet loss = 0.0%.")
            thread.check_ping([first, second, summary], CHILD, linux)
            for lines in ([b"Done"], [first, summary], [first, first, summary], [first, second],
                          [first, second.replace(b"::2", b"::3"), summary]):
                with self.assertRaises(RuntimeError):
                    thread.check_ping(lines, CHILD, linux)

    def test_service(self):
        """! @brief 삭제된 등록과 호스트·포트·주소 혼입을 차단합니다."""
        server = [b"m44sim._matter._tcp.default.service.arpa.", b"deleted: false", b"port: 5540",
                  b"host: nu54sim.default.service.arpa.", b"addresses: [fd44::2]"]
        resolved = [b"Host:nu54sim.default.service.arpa.", b"Port:5540, Priority:0", b"HostAddress:fd44::2 TTL:60"]
        rows = [server, [b"m44sim"], resolved]
        thread.check_registration(*rows, CHILD)
        for group in range(3):
            for index in range(len(rows[group])):
                changed = [values[:] for values in rows]
                changed[group][index] = b"other"
                with self.assertRaises(RuntimeError):
                    thread.check_registration(*changed, CHILD)
        with self.assertRaises(RuntimeError):
            thread.check_registration(*rows, ROUTER)

    def test_cli_pipe(self):
        """! @brief 분할 수신, 반향 제거와 오류 시 입력 비공개를 확인합니다."""
        proc = Mock()
        proc.poll.return_value = None
        request = b"mock input"
        proc.stdin.write.return_value = len(request) + 1
        with patch.object(thread.select, "select", return_value=([proc.stdout], [], [])):
            with patch.object(thread.os, "read", side_effect=[b"> mock input\r\nchild\r\nDo", b"ne\r\n"]):
                self.assertEqual(thread.command(proc, request, "모의"), [b"child"])
            with patch.object(thread.os, "read", return_value=b"Error 7: mock input\r\n"):
                with self.assertRaises(RuntimeError) as failed:
                    thread.command(proc, request, "모의")
                self.assertNotIn("mock input", str(failed.exception))

    def test_mdns_flags(self):
        """! @brief 질의, 비권한 응답과 오류 응답는 등록 근거가 될 수 없습니다."""
        for flags in (0, 0x8000, 0x8403):
            stream = Mock()
            stream.get_struct.return_value = (0, flags, 0, 1, 0, 0)
            self.assertFalse(thread.mdns_records(stream, CHILD))


class CaseTests(unittest.IsolatedAsyncioTestCase):
    """! @brief 선택한 운영 세션에 읽기가 연결되고 결과가 논리값인지 검사합니다."""

    async def asyncSetUp(self):
        """! @brief 임시 모듈로 SDK 세션과 비동기 응답을 대체합니다."""
        self.ctrl = Mock()
        self.device = SimpleNamespace(deviceProxy=object(), isActiveSession=True)
        self.ctrl.GetConnectedDevice = AsyncMock(return_value=self.device)
        self.cluster, self.attr = object(), object()
        self.api = Mock()
        module = SimpleNamespace(Attribute=self.api)
        modules = patch.dict(sys.modules, {"matter": SimpleNamespace(clusters=module), "matter.clusters": module})
        modules.start()
        self.addCleanup(modules.stop)

    async def run_read(self, value):
        """! @brief 모의 콜백으로 요청을 완료합니다."""
        def create(future, loop, ctrl, as_object):
            """! @brief 반환 시점까지 응답 형태를 유지합니다."""
            request = Mock()
            request.GetReadResponse.return_value.attributes = {1: {self.cluster: {self.attr: value}}}
            loop.call_soon(future.set_result, None)
            return request

        self.api.AsyncReadTransaction.side_effect = create
        return await lab.read_case(self.ctrl, 42, self.cluster, self.attr)

    async def test_proxy(self):
        """! @brief PASE를 제외하고 확인된 프록시를 잇는지 검증합니다."""
        self.assertIs(await self.run_read(False), False)
        self.ctrl.GetConnectedDevice.assert_awaited_once_with(42, allowPASE=False, timeoutMs=10000)
        self.api.AttributePath.from_attribute.assert_called_once_with(1, self.attr)
        self.assertIs(self.api.Read.call_args.kwargs["device"], self.device.deviceProxy)
        self.api.Read.return_value.raise_on_error.assert_called_once()

    async def test_inactive(self):
        """! @brief 종료된 세션으로는 읽기를 시작하지 않습니다."""
        self.device.isActiveSession = False
        with self.assertRaises(RuntimeError):
            await self.run_read(True)
        self.api.Read.assert_not_called()

    async def test_non_boolean(self):
        """! @brief 1을 실제 OnOff 속성의 참으로 인정하지 않습니다."""
        with self.assertRaises(RuntimeError):
            await self.run_read(1)


if __name__ == "__main__":
    unittest.main()
