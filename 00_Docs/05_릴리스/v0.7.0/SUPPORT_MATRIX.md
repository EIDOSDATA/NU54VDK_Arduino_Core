# v0.7.0 지원표

공개 `0.7.0-rc.1`의 실물 호스트 3/3을 통과했습니다. 각 행은 Nordic nRF54L15 DK 한 대를 USB로 연결하고 같은 공개 ZIP을 설치한 결과입니다. 정식 v0.7.0은 세 OS의 설치·빌드 CI와 macOS에서 공개 stable 인덱스로 설치한 결과를 제공합니다. [RC1 소스와 배포 자산](<../../04_검증 기록/evidence/sdk-w05-public-rc1.json>), [검증 근거](TESTING.md)

| 호스트와 툴체인 | 공개 RC1 실기 | 확인한 경로 |
| --- | --- | --- |
| Windows 11 x64 · `5f5ef0cea0` | PASS | Boards Manager 갱신, IDE 메뉴, Blink J-Link 업로드와 LED, GDB 하드웨어 중단점 및 재개, SerialEcho 6/6. [Windows 원장](<../../04_검증 기록/evidence/sdk-w05-windows-public-rc1-runtime.json>) |
| Ubuntu 26.04.1 LTS x86_64 · `197d1ad490` | PASS | 네이티브 호스트에서 Boards Manager 갱신, IDE 메뉴, J-Link 업로드와 LED, SDK GDBServer API로 중단점 및 재개, SerialEcho 6/6. [Ubuntu 원장](<../../04_검증 기록/evidence/sdk-w05-linux-public-rc1-runtime.json>) |
| macOS 27.2.1 Apple Silicon · `fa36dcc52a` | PASS | Boards Manager 갱신, IDE 메뉴, J-Link 업로드, LED0 핀 전이, SDK GDBServer API로 중단점 및 재개, SerialEcho 6/6. [macOS 원장](<../../04_검증 기록/evidence/sdk-w05-macos-public-rc1-runtime.json>) |

RC1의 네이티브 설치·Blink 빌드 CI는 Windows Server 2025, Ubuntu 24.04, macOS 26에서 실행했습니다. USB 실기 결과는 위 표의 실제 Windows 11, Ubuntu 26.04.1, macOS 27.2.1 환경에 해당합니다. WSL2와 v0.6.0의 기존 실기는 해당 버전 표에 남깁니다. [RC1 설치 CI](https://github.com/EIDOSDATA/NU54VDK_Arduino_Core/actions/runs/47162275088), [v0.6.0 지원표](../v0.6.0/SUPPORT_MATRIX.md)

## 보드와 기능 범위

| 장비 | 적용 범위 |
| --- | --- |
| Nordic nRF54L15 DK | 온보드 J-Link. 공통 GPIO, UART20, Analog, 내부 RRAM, 지정한 BLE·Mesh·무선 조합과 서명 업데이트는 DK 최대 3대로 실행했습니다. [SDK-W04 실기](<../../04_검증 기록/evidence/sdk-w04-nrf54l15dk-runtime.json>) |
| NU54VDK | 온보드 CMSIS-DAP. 업로드와 BQ25186 I2C는 이전 NU54VDK 실기 근거를 적용합니다. SDK-W04와 W05의 장치 실기에는 Nordic DK를 사용했습니다. [보드별 검증 범위](../../TODO_v0.7.0.md#sdk-w04-fixture) |
| 보드별 회로 | BQ25186과 VBAT_MON은 NU54VDK 전용입니다. Nordic DK의 외장 플래시와 확장 헤더는 Nordic DK 회로입니다. [두 보드의 차이](https://github.com/Nucode01/NU54DK_Zephyr_DTS/blob/fe65f2f0880bd05b32e562d9bf1ee59142b4f4d3/00_Docs/02_NRF54L15DK_DELTA.md) |

Arduino API, Feature set과 표준 예제의 지원 범위는 기존 공개 계약과 예제별 설정을 따릅니다. 외부 장치, RF·오디오 성능과 배터리 전기 측정은 [알려진 제한](KNOWN_ISSUES.md)에 있습니다. [Arduino API 지원 범위](<../../01_아두이노 코어 설계/04_Arduino_API_지원_범위.md>), [예제 메타데이터](https://github.com/EIDOSDATA/NU54VDK_Arduino_Core/blob/4c2400979576fc0d864fef2aabf47bb389c68e2a/libraries/example-metadata.json)
