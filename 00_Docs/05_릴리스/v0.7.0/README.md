# NU54VDK Arduino Core v0.7.0

v0.7.0 정식 후보는 NCS 3.4.2를 사용합니다. 공개 stable은 v0.6.0입니다. [후보 검증과 공개 승인](RELEASE_CHECKLIST.md), [현재 공개 버전](../v0.6.0/README.md)

이 후보는 NU54VDK와 Nordic nRF54L15 DK에서 nRF54L15 CPUAPP를 사용합니다. Arduino IDE 2에서 보드는 **NU54VDK (nRF54L15, Zephyr)**, 기본 Feature set은 **Standard peripherals**입니다. CLI 보드 식별자는 `nucode:zephyr:nu54dk`입니다. [지원표](SUPPORT_MATRIX.md)

| 보드 | Tools > Upload probe |
| --- | --- |
| NU54VDK | **CMSIS-DAP - one probe auto (multiple: CLI UID)** |
| Nordic nRF54L15 DK | **Nordic DK onboard J-Link (exact serial)**. IDE 또는 CLI를 시작하는 환경에 해당 J-Link의 전체 십진 일련번호를 `NUCODE_PROBE_UID`로 지정하세요. |

IDE의 `File > Examples > NUCODE NU54VDK`에서 Blink와 SerialEcho를 열 수 있습니다. SerialEcho는 보드와 같은 USB 장치의 UART20 VCOM을 115200 8N1, **Newline**으로 엽니다. Nordic DK에서는 VCOM1을 사용합니다. [예제 안내](../../../libraries/EXAMPLES.md), [업로드와 수동 GDB](<../../02_빌드 설계/05_업로드와_디버그.md>)

- [릴리스 변경 사항](RELEASE_NOTES.md)
- [v0.6.0 및 RC1에서 전환](MIGRATION.md)
- [검증 범위와 근거](TESTING.md)
- [알려진 문제와 복구](KNOWN_ISSUES.md)
