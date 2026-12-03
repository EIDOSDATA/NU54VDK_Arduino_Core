# 개발 인계

공개 stable 버전은 **v0.6.0**, 개발 브랜치는 **`Dev-0.7.0`**이다. v0.7.0에서는 기존 기능을 NCS 3.4.2로 옮기고 패키지, 보드, 예제 메뉴에 `NU54VDK`를 표시한다. 공개 v0.6.0의 `NU54DK` 메뉴와 stable 설치 주소는 [공개 설치 안내](05_릴리스/v0.6.0/README.md)에서 확인한다.

## 현재 상태

| 단계 | 확인한 결과 | 남은 작업 |
| --- | --- | --- |
| SDK-W01~W03 | SDK와 툴체인 고정, 공개 예제 204/204, 추가 빌드 8/8, Zephyr 시험 210/210, 대표 자원 비교. [빌드 기록](TODO_v0.7.0.md#sdk-w03--기존-전체-build자원-회귀) | 완료 |
| SDK-W04 | Nordic nRF54L15 DK 3대에서 기본 4개, 무선 16개, 서명 업데이트 3개 통과. [실기 원장](<04_검증 기록/evidence/sdk-w04-nrf54l15dk-runtime.json>), [시험별 UART 및 SWD 기록](<04_검증 기록/evidence/sdk-w04-nrf54l15dk-evidence.zip>) | 완료 |
| SDK-W05 | 초기 비공개 후보 `48df0b25`로 세 OS 각각 예제 204개와 잘못된 조합 9개 및 이미지 비교 확인. [초기 후보 CI](<04_검증 기록/evidence/sdk-w05-ncs-3.4.2-installed-examples-ci.json>). RC1 공개, 세 OS CI와 Windows CLI의 패키지 설치 확인. [공개 검증 기록](<04_검증 기록/evidence/sdk-w05-public-rc1.json>) | 공개 RC1을 실물 Windows, Linux, macOS에서 설치하고 IDE와 장치 검증 |
| SDK-W06 | 마감 전 | W05 결과 및 지원표 정리, v0.7.0 정식 소스와 자산의 별도 공개 승인 |

**전체 진행률은 4/6이다.** SDK-W05의 세 실물 호스트 검증과 SDK-W06의 정식 릴리스 마감이 남았다.

## v0.7.0 재개 순서

1. 실제 Windows, Linux, macOS 호스트 각각에서 GitHub의 RC1 인덱스를 등록하고 `0.7.0-rc.1`을 설치한다. IDE 메뉴와 패키지 소스를 기록한다. [W05용 RC1](https://github.com/EIDOSDATA/NU54VDK_Arduino_Core/releases/tag/v0.7.0-rc.1), [Boards Manager RC 인덱스](https://github.com/EIDOSDATA/NU54VDK_Arduino_Core/releases/download/v0.7.0-rc.1/package_nucode_nu54dk_rc_index.json)
2. 각 설치본에서 Nordic DK 온보드 J-Link로 Blink를 업로드하고 LED 전이, SerialEcho 송수신, 지원하는 수동 디버그의 중단점 및 재개를 확인한다. [SDK-W05 시험 목록](TODO_v0.7.0.md#sdk-w05-package)
3. SDK-W06에서 지원표와 릴리스 문서를 정리한다. v0.7.0 정식 릴리스 및 stable 인덱스는 별도 공개 승인 후 게시한다.

## 개발 환경과 결과 기록

Windows 개발 검증에는 `NUCODE_NCS_ROOT=D:/n54v070/sdk/v3.4.2`와 `NUCODE_TOOLCHAIN_ROOT=D:/n54v070/sdk/toolchains/5f5ef0cea0`를 사용했다. 이전 환경에서 이어갈 때는 해당 경로와 실제 SDK 및 보드 리비전을 대조한다. [3.4.2 lock](../tools/ci/ncs-3.4.2.lock.json), [기여 안내](../CONTRIBUTING.md)

실기 장치와 무거운 로컬 빌드는 한 작업씩 사용한다. 실패한 시도와 재실행 기록을 각각 보존하고, 물리 시험에는 실제로 사용한 이미지와 장비를 적는다. [HIL 안내](../tests/hil/nu54dk/README.md)

## 과거 결과 찾기

| 필요한 근거 | 문서 |
| --- | --- |
| v0.5.0 공개·지원 경계 | [274번](<04_검증 기록/274_v0.5.0_정식_릴리스_승인과_공개.md>) · [v0.5.0 Testing](<05_릴리스/v0.5.0/TESTING.md>) |
| M29-W01~W08 8/8 완료와 M30 인계 | [ATT/GATT·L2CAP 계약](<01_아두이노 코어 설계/16_M29_ATT_GATT_L2CAP_착수_계약.md>) · [고정 readiness 원장](../variants/nu54dk/m29-ble-readiness.json) |
| M30-W01~W08 완료와 M30-POWER-01 원본 근거 | [Security·Profile·DFU 계약](<01_아두이노 코어 설계/17_M30_BLE_Security_Profile_DFU_착수_계약.md>) · [고정 readiness 원장](../variants/nu54dk/m30-ble-readiness.json) |
| M32 완료 | [M32 완료 TODO](TODO_M32.md) · [287번](<04_검증 기록/287_M32_W12_정합성_감사와_후속_인계.md>) |
| M33 W01-W05 완료 | [M33 TODO](TODO_M33.md)와 연결된 296·298-301번 기록 |
| M32 통합·이력 보관 | [295번](<04_검증 기록/295_M32_문서_전수_정비와_main_Squash_통합.md>) · [이력 보관](M33_HANDOFF.md#m32-원본-이력-보관) |
| 전체 문서 감사 | [문서 안내](README.md) · [감사 원장](document-review.json) |

v0.6.0의 M33-W06은 실기 PASS 46개와 사용자 수락 3개(#29, #40, #44)로 마감했고 #29 분석은 유예했다. HOST-W07의 다섯 환경 및 W08 공개 설치 결과, Ubuntu 26.04.1 native에서 프로브 인식과 잠금 획득까지 확인한 범위는 버전별 기록을 따른다. 이전 Windows 경로 `D:/w06`과 Mac 전달 자료는 당시 실행을 재현할 때 사용한다. [M33 인계](M33_HANDOFF.md), [Mac 인계](MAC_HANDOFF.md), [v0.6.0 검증 기록](05_릴리스/v0.6.0/TESTING.md)
