# 개발 인계

공개 stable은 **v0.7.0**입니다. `main`에는 `Dev-0.7.0`의 제품 소스와 개발 이력, 공개 Boards Manager 인덱스가 함께 있습니다. NCS 3.4.2와 보드별 업로드 설정은 설치 안내에서 확인하세요. [정식 설치 안내](05_릴리스/v0.7.0/README.md)

## 현재 상태

| 단계 | 확인한 결과 | 남은 작업 |
| --- | --- | --- |
| SDK-W01~W03 | SDK와 툴체인 고정, 공개 예제 204/204, 추가 빌드 8/8, Zephyr 시험 210/210, 대표 자원 비교. [빌드 기록](TODO_v0.7.0.md#sdk-w03--기존-전체-build자원-회귀) | 완료 |
| SDK-W04 | Nordic nRF54L15 DK 3대에서 기본 4개, 무선 16개, 서명 업데이트 3개 통과. [실기 원장](<04_검증 기록/evidence/sdk-w04-nrf54l15dk-runtime.json>), [시험별 UART 및 SWD 기록](https://github.com/EIDOSDATA/NU54VDK_Arduino_Core/blob/4c2400979576fc0d864fef2aabf47bb389c68e2a/00_Docs/04_%EA%B2%80%EC%A6%9D%20%EA%B8%B0%EB%A1%9D/evidence/sdk-w04-nrf54l15dk-evidence.zip) | 완료 |
| SDK-W05 | 공개 RC1의 세 OS 설치 CI 및 Windows 11·Ubuntu 26.04.1·macOS 27.2.1 실기 통과. [공개 자산과 CI](<04_검증 기록/evidence/sdk-w05-public-rc1.json>), [Windows 실기 기록](<04_검증 기록/evidence/sdk-w05-windows-public-rc1-runtime.json>), [Linux 실기 기록](<04_검증 기록/evidence/sdk-w05-linux-public-rc1-runtime.json>), [macOS 실기 기록](<04_검증 기록/evidence/sdk-w05-macos-public-rc1-runtime.json>) | 실물 호스트 3/3 완료 |
| SDK-W06 | 지원표와 릴리스 문서, 정식 후보 소스와 배포 자산 검증 및 세 OS 설치·Blink 빌드 통과. [정식 후보 검증 원장](<04_검증 기록/evidence/sdk-w06-v0.7.0-release-candidate.json>) | 정식 공개 및 Mac 설치 완료 |

## 다음 개발 작업

v0.7.0 태그는 `4c2400979576fc0d864fef2aabf47bb389c68e2a`를 가리킵니다. `Dev-0.8.0`의 M34에서 `standard`의 PSA 난수와 임시 HMAC 키 수명을 Nordic nRF54L15 DK 한 대로 검증했습니다. 키 삭제 뒤와 전원 재인가 뒤 모두 이전 키 사용을 거부했습니다. [M34 지원표](<01_아두이노 코어 설계/23_M34_저장소와_암호화_지원_및_검증.md>) · [실기 원장](<04_검증 기록/evidence/m34-standard-psa-volatile-runtime.json>) · [v0.8.0 작업 계획](TODO_v0.8.0.md) · [v0.7.0 배포 체크리스트](05_릴리스/v0.7.0/RELEASE_CHECKLIST.md)

같은 DK의 `standard`에서 AES-128-GCM과 ECDSA P-256은 30/30, KMU 영속 AES-128-GCM은 19/19 통과했습니다. KMU 키는 전원 재인가 뒤 기존 암호문을 복호화했고, 키 원본 내보내기와 삭제 후 사용을 거부했습니다. 시험 슬롯 128의 재사용과 정리도 마쳤습니다. [AES-GCM·ECDSA 실기 원장](<04_검증 기록/evidence/m34-standard-aes-gcm-ecdsa-runtime.json>) · [KMU 실기 원장](<04_검증 기록/evidence/m34-standard-kmu-aes-128-runtime.json>)

같은 DK의 `standard`에서 Settings/ZMS 앱 영속 데이터 시험도 **23/23 통과**했습니다. 전원을 모두 차단했다가 연결한 뒤 같은 값을 읽었고, 삭제한 값의 읽기는 `Error::not_found`로 거부됐습니다. 두 시험 키는 모두 정리했습니다. [영속 데이터 실기 원장](<04_검증 기록/evidence/m34-standard-storage-runtime.json>)

`ble`의 앱 영속 데이터와 본딩 공존 실기도 Nordic DK 한 대에서 완료했습니다. 전원 재인가 뒤 같은 값을 읽었고 Mac이 새 페어링 없이 암호화 연결을 복원했습니다. 앱 값은 삭제됐으며 같은 본딩은 재연결 뒤에도 유지됐습니다. [BLE 저장소·본딩 실기 원장](<04_검증 기록/evidence/m34-ble-storage-bond-runtime.json>)

같은 Nordic DK와 Mac의 기존 본딩으로 `ble`의 AES-128-GCM·ECDSA P-256 정상·변조 검사와 CRACEN 호출을 **25/25 통과**했습니다. Mac은 연산 전후 같은 연결과 다음 재연결에서 모두 암호화 GATT를 읽었습니다. [BLE PSA·CRACEN 실기 원장](<04_검증 기록/evidence/m34-ble-psa-cracen-runtime.json>)

`ble`의 KMU 영속 AES-128-GCM 키와 BLE 본딩 공존 검사도 **29/29 통과**했습니다. 전원 재인가 뒤 기존 본딩으로 재연결해 같은 키로 기존 암호문을 복호화했습니다. 키 내보내기와 삭제 후 사용이 거부됐고, 슬롯 128을 비운 뒤에도 같은 본딩으로 암호화 읽기를 확인했습니다. [BLE KMU·본딩 실기 원장](<04_검증 기록/evidence/m34-ble-kmu-bond-runtime.json>)

`secure_ble_dfu`의 서명 업데이트와 EEPROM·본딩 보존은 Nordic DK 한 대에서 **1/1 통과**했습니다. 같은 서명 이미지와 EEPROM 시험값으로 `1.0.0+1`에서 `1.0.1+1`로 BLE SMP 업데이트했습니다. 시험 부팅과 확정 후 재부팅에서 EEPROM 값과 전체 CRC-32가 같았고 Mac의 기존 L4 본딩은 새 페어링 없이 재연결했습니다. [서명 업데이트 실기 원장](<04_검증 기록/evidence/m34-secure-ble-dfu-storage-bond-runtime.json>)

v0.8.0 초기 검토에서는 NCS 3.4.2 lock과 세 OS 툴체인, 동일 보드 gitlink 및 기존 Arduino API·Feature set·저장 형식의 전환 근거를 사용한다. 설치와 업데이트 회귀, 실기 판정의 소스별 범위, 남은 제한은 각각 검증 문서에서 이어간다. [3.4.2 lock](https://github.com/EIDOSDATA/NU54VDK_Arduino_Core/blob/4c2400979576fc0d864fef2aabf47bb389c68e2a/tools/ci/ncs-3.4.2.lock.json), [검증 근거](05_릴리스/v0.7.0/TESTING.md), [알려진 문제](05_릴리스/v0.7.0/KNOWN_ISSUES.md)

## 개발 환경과 결과 기록

macOS에서는 SEGGER 라이브러리가 없거나 작업 폴더에서만 로드했을 때 Arduino CLI 업로드가 프로브 선택에서 중단됐다. 서명 확인을 마친 SEGGER 9.98 arm64 라이브러리를 `/Applications/SEGGER/JLink_V998`에 배치한 뒤 같은 공개 RC1과 Blink HEX로 업로드했다. 설치본의 보호 코드를 유지한 SDK `GDBServer` API로 중단점과 실행 재개를 확인했고, 같은 DK에서 SerialEcho 6/6을 통과했다. [macOS 실기 기록](<04_검증 기록/evidence/sdk-w05-macos-public-rc1-runtime.json>)

Ubuntu의 공개 RC1은 pyOCD `gdbserver` CLI와 프로브 보호 코드가 충돌했다. 같은 설치본의 보호 코드를 유지한 채 SDK `GDBServer` API로 중단점과 재개를 확인했다. 첫 UART 시험은 응답 앞에 두 바이트가 섞였으며, 같은 HEX를 다시 올리고 줄을 동기화한 뒤 6/6을 통과했다. [Linux 검증 절차](<02_빌드 설계/16_SDK-W05_Linux_실기_검증.md>), [Linux 실기 기록](<04_검증 기록/evidence/sdk-w05-linux-public-rc1-runtime.json>)

Windows 개발 검증에는 `NUCODE_NCS_ROOT=D:/n54v070/sdk/v3.4.2`와 `NUCODE_TOOLCHAIN_ROOT=D:/n54v070/sdk/toolchains/5f5ef0cea0`를 사용했다. 이전 환경에서 이어갈 때는 해당 경로와 실제 SDK 및 보드 리비전을 대조한다. [3.4.2 lock](https://github.com/EIDOSDATA/NU54VDK_Arduino_Core/blob/4c2400979576fc0d864fef2aabf47bb389c68e2a/tools/ci/ncs-3.4.2.lock.json), [기여 안내](../CONTRIBUTING.md)

실기 장치와 무거운 로컬 빌드는 한 작업씩 사용한다. 실패한 시도와 재실행 기록을 각각 보존하고, 물리 시험에는 실제로 사용한 이미지와 장비를 적는다. [HIL 안내](https://github.com/EIDOSDATA/NU54VDK_Arduino_Core/blob/4c2400979576fc0d864fef2aabf47bb389c68e2a/tests/hil/nu54dk/README.md)

## 과거 결과 찾기

| 필요한 근거 | 문서 |
| --- | --- |
| v0.5.0 공개·지원 경계 | [274번](<04_검증 기록/274_v0.5.0_정식_릴리스_승인과_공개.md>) · [v0.5.0 Testing](<05_릴리스/v0.5.0/TESTING.md>) |
| M29-W01~W08 8/8 완료와 M30 인계 | [ATT/GATT·L2CAP 계약](<01_아두이노 코어 설계/16_M29_ATT_GATT_L2CAP_착수_계약.md>) · [고정 readiness 원장](../variants/nu54dk/m29-ble-readiness.json) |
| M30-W01~W08 완료와 M30-POWER-01 원본 근거 | [Security·Profile·DFU 계약](<01_아두이노 코어 설계/17_M30_BLE_Security_Profile_DFU_착수_계약.md>) · [고정 readiness 원장](../variants/nu54dk/m30-ble-readiness.json) |
| M32 완료 | [M32 완료 TODO](TODO_M32.md) · [287번](<04_검증 기록/287_M32_W12_정합성_감사와_후속_인계.md>) |
| M33 W01-W05 완료 | [M33 TODO](TODO_M33.md)와 연결된 296·298-301번 기록 |
| M32 통합·이력 보관 | [295번](<04_검증 기록/295_M32_문서_전수_정비와_main_Squash_통합.md>) · [이력 보관](M33_HANDOFF.md#m32-원본-이력-보관) |
| 전체 문서 감사 | [문서 안내](README.md) · [감사 원장](https://github.com/EIDOSDATA/NU54VDK_Arduino_Core/blob/8e7632d5b979cec3d96426d09f4256ed51c5f658/00_Docs/document-review.json) |

v0.6.0의 M33-W06은 실기 PASS 46개와 사용자 수락 3개(#29, #40, #44)로 마감했고 #29 분석은 유예했다. HOST-W07의 다섯 환경 및 W08 공개 설치 결과, Ubuntu 26.04.1 native에서 프로브 인식과 잠금 획득까지 확인한 범위는 버전별 기록을 따른다. 이전 Windows 경로 `D:/w06`과 Mac 전달 자료는 당시 실행을 재현할 때 사용한다. [M33 인계](M33_HANDOFF.md), [Mac 인계](MAC_HANDOFF.md), [v0.6.0 검증 기록](05_릴리스/v0.6.0/TESTING.md)
