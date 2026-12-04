# NU54VDK Arduino Core

nRF54L15 애플리케이션 코어(CPUAPP)에서 Arduino 스케치를 빌드하고 실행합니다.

## 버전 선택

| 설치할 버전 | SDK | Arduino IDE에서 선택할 보드 | 설치 주소 |
| --- | --- | --- | --- |
| 정식 v0.6.0 | NCS 3.4.0 | `NU54DK (nRF54L15, Zephyr)` | [stable 인덱스](https://raw.githubusercontent.com/EIDOSDATA/NU54VDK_Arduino_Core/main/package_nucode_nu54dk_index.json), [설치 안내](00_Docs/05_릴리스/v0.6.0/README.md) |
| 공개 시험판 0.7.0-rc.1 | NCS 3.4.2 | `NU54VDK (nRF54L15, Zephyr)` | [RC 인덱스](https://github.com/EIDOSDATA/NU54VDK_Arduino_Core/releases/download/v0.7.0-rc.1/package_nucode_nu54dk_rc_index.json), [GitHub Release](https://github.com/EIDOSDATA/NU54VDK_Arduino_Core/releases/tag/v0.7.0-rc.1) |

**RC1은 NU54VDK와 Nordic nRF54L15 DK를 같은 보드 이름으로 지원합니다.** 보드 한 대를 USB로 연결하고 `Tools > Upload probe`에서 NU54VDK는 CMSIS-DAP, Nordic DK는 `Nordic DK onboard J-Link (exact serial)`을 선택하세요. Nordic DK는 IDE나 CLI를 시작하기 전에 `NUCODE_PROBE_UID`에 해당 J-Link의 전체 일련번호를 지정합니다. BQ25186과 배터리 전압 측정은 NU54VDK 전용입니다. [보드별 검증 범위](00_Docs/TODO_v0.7.0.md#sdk-w04-fixture)

<!-- sdk-w04-release-begin -->
Nordic DK 3대로 SDK-W04 실기 23개를 통과했습니다. 공개 RC1은 Windows 11, Ubuntu 26.04.1, macOS 27.2.1의 실물 호스트 3/3에서 설치, IDE 메뉴, Blink 업로드와 LED0 전이, SerialEcho, 하드웨어 중단점과 실행 재개를 확인했습니다. [Windows 실기 기록](<00_Docs/04_검증 기록/evidence/sdk-w05-windows-public-rc1-runtime.json>), [Linux 실기 기록](<00_Docs/04_검증 기록/evidence/sdk-w05-linux-public-rc1-runtime.json>), [macOS 실기 기록](<00_Docs/04_검증 기록/evidence/sdk-w05-macos-public-rc1-runtime.json>)
<!-- sdk-w04-release-end -->

정식 후보의 지원표, 버전 전환 안내와 배포 검증 결과를 확인할 수 있습니다. 현재 공개 stable은 v0.6.0입니다. [v0.7.0 릴리스 문서](00_Docs/05_릴리스/v0.7.0/README.md)

## 빠른 시작

아래 절차는 정식 v0.6.0 기준입니다. 라이브러리 24개, 예제 204개와 빌드 레시피 29개를 포함합니다. [OS별 지원표](00_Docs/05_릴리스/v0.6.0/SUPPORT_MATRIX.md)

1. Arduino IDE의 **Additional Boards Manager URLs**에 stable 인덱스를 추가합니다. Boards Manager에서 **NUCODE NU54DK Zephyr Boards 0.6.0**을 설치합니다. [stable 인덱스](https://raw.githubusercontent.com/EIDOSDATA/NU54VDK_Arduino_Core/main/package_nucode_nu54dk_index.json), [설치 안내](<00_Docs/05_릴리스/v0.6.0/README.md>)
2. 데이터 통신용 USB 케이블로 NU54VDK 한 대를 연결합니다. Arduino IDE에서 보드 `NU54DK (nRF54L15, Zephyr)`와 현재 보드의 직렬 포트를 선택합니다. `Tools > Feature set`은 `Standard peripherals`, `Upload probe`는 기본 CMSIS-DAP 설정을 사용합니다.
3. `File > Examples > NUCODE NU54DK > Blink`에서 **Verify**를 누른 뒤 **Upload**를 누릅니다. 출력 창에 `Done uploading.`이 표시되고 온보드 LED가 250 ms마다 바뀌면 동작을 확인한 것입니다. [Blink 소스](libraries/NUCODE_NU54DK/examples/Blink/Blink.ino)
4. UART를 확인하려면 같은 설정으로 `SerialEcho`를 업로드합니다. 보드의 DAP UART 포트를 115200 8N1로 열고 Serial Monitor의 줄 끝을 `Newline`으로 설정하세요. `test`를 보내면 `NUCODE_M6_ECHO:test`가 돌아옵니다. 여러 보드를 연결했다면 현재 열거한 probe와 포트의 대응을 확인합니다. [SerialEcho](libraries/NUCODE_NU54DK/examples/SerialEcho/SerialEcho.ino), [업로드와 디버그](<00_Docs/02_빌드 설계/05_업로드와_디버그.md>)

**Mac에서 업로드 중 YAML 오류가 뜨면** Boards Manager의 설치 버전을 먼저 확인하세요. [일반 Upload 문제 해결](<00_Docs/05_릴리스/v0.6.0/TROUBLESHOOTING.md>)

## 내 스케치에 맞는 예제 찾기

| 하고 싶은 일 | 어디서 시작하나요? |
| --- | --- |
| 보드 한 대로 LED를 켜고 PC와 문자 주고받기 | [Blink와 SerialEcho 코드 따라 하기](<00_Docs/05_릴리스/v0.6.0/EXAMPLE_WALKTHROUGH.md>) |
| 보드 두 대로 BLE 메시지 보내기 | [NUSPeripheral과 NUSCentral 연결하기](<00_Docs/05_릴리스/v0.6.0/EXAMPLE_WALKTHROUGH.md#3-보드-두-대로-ble-메시지-보내기>) |
| Tools 메뉴에서 내 기능에 맞는 설정 고르기 | [Feature set 12개 비교와 대표 예제](<00_Docs/05_릴리스/v0.6.0/FEATURE_SETS.md>) |
| Mesh, 센서, 오디오 등 다른 예제 찾기 | [204개 예제 색인](libraries/EXAMPLES.md), [커넥터 핀맵](<00_Docs/01_아두이노 코어 설계/13_NU54DK_P2_P4_커넥터_핀맵.md>), [알려진 제한](<00_Docs/05_릴리스/v0.6.0/KNOWN_ISSUES.md>) |

## 문서

- [v0.6.0 변경 사항](<00_Docs/05_릴리스/v0.6.0/RELEASE_NOTES.md>), [버전 전환 안내](<00_Docs/05_릴리스/v0.6.0/MIGRATION.md>)
- [검증한 소스와 결과](<00_Docs/05_릴리스/v0.6.0/TESTING.md>), [정식 배포 및 공개 설치 기록](<00_Docs/05_릴리스/v0.6.0/RELEASE_CHECKLIST.md>)
- [후속 개발 계획](<00_Docs/01_아두이노 코어 설계/02_구현_로드맵.md#후속-버전의-착수와-인계>), [개발 인계](00_Docs/HANDOFF.md)
- [문서 목차](00_Docs/README.md), [기여 및 검사 방법](CONTRIBUTING.md)

## 문제 보고와 기여

문제를 보고할 때는 OS와 아키텍처, IDE 또는 CLI 버전, 설치한 패키지의 버전과 소스 SHA, 예제와 Feature set, 첫 오류 로그를 함께 적어 주세요. 장치 문제는 보드 수와 연결 방식도 도움이 됩니다. 로그에서 인증 정보와 원시 probe UID를 제거한 뒤 제출해 주세요. [GitHub Issues](https://github.com/EIDOSDATA/NU54VDK_Arduino_Core/issues)

## 작성자와 라이선스

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Author: Quantum @ NUCODE](https://img.shields.io/badge/Author-Quantum%20%40%20NUCODE-blue.svg)](#작성자와-라이선스)

NUCODE의 Quantum이 개발합니다. NUCODE 작성 코드에는 MIT 라이선스를 적용합니다. [라이선스](LICENSE), [외부 구성요소 고지](third_party/THIRD_PARTY_NOTICES.md)
