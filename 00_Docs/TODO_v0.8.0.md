# v0.8.0 보안·업데이트 개발 계획

2026년 12월 5일 `main`의 `31b0c6c177e2ee4782019958af4fa90b4d326190`에서 `Dev-0.8.0`을 만들었다. v0.7.0의 NCS 3.4.2와 Zephyr 4.4.2, 보드 서브모듈 `fe65f2f0880bd05b32e562d9bf1ee59142b4f4d3`을 개발 기준으로 삼는다. [현행 인계](HANDOFF.md) · [SDK 고정 정보](../tools/ci/ncs-3.4.2.lock.json) · [v0.7.0 검증 기록](05_릴리스/v0.7.0/TESTING.md)

## v0.8.0 목표

스케치가 승인된 암호 연산에 키를 사용하고, 지원하는 구성에서 서명된 펌웨어로 업데이트한 뒤 실패 시 정상 이미지로 복구할 수 있게 한다. 기존 Arduino 저장 데이터와 기본 업로드 경로의 호환성도 확인한다.

| 단계 | 작업 | 완료 기준 |
| --- | --- | --- |
| M34 | 저장소, PSA Crypto, CRACEN, KMU | 두 보드와 Feature set별 지원 범위, 키의 보관·사용·폐기 조건, 정상 및 오류 시험 결과 |
| M35 | TF-M과 secure/non-secure 영역 분리 | 보안 서비스 접근권과 리소스 소유권을 정의하고 실기에서 장애 격리와 복구 확인 |
| M36 | MCUboot, 메모리 레이아웃, 업데이트 전송 경로 | 기본 loaderless와 선택형 레이아웃의 호환성을 확인하고, 지원하는 BLE·시리얼·외부 전송 조합에서 서명 검증·롤백·전원 차단 복구·데이터 이전 확인 |
| M37 | Boards Manager 패키징과 정식 공개 | 지원 환경의 설치·갱신, 키와 레이아웃 이전, 실패 복구 절차 및 재현 검증 |

M36은 M30의 고정 레이아웃·서명 BLE DFU·롤백과 M32의 Mesh DFU 근거를 이어받는다. 새 레이아웃이나 전송 조합은 해당 구성에서 시험한다. [제품 로드맵](<01_아두이노 코어 설계/02_구현_로드맵.md>) · [M30 계약](<01_아두이노 코어 설계/17_M30_BLE_Security_Profile_DFU_착수_계약.md>) · [M32 완료 기록](TODO_M32.md)

## M34 마감 결과

NCS 3.4.2와 Nordic nRF54L15 DK 한 대의 검증 범위에서 M34를 완료했다.

- **`standard`** · Nordic nRF54L15 DK 한 대에서 PSA 난수와 임시 HMAC 키의 전원 재인가 후 소멸, AES-128-GCM·ECDSA P-256 정상과 변조 거부, KMU 슬롯 128의 영속·내보내기 거부·삭제·재사용, Settings/ZMS 앱 데이터의 쓰기·읽기·삭제를 확인했다. 마감에서 CRACEN 계측 포함 34/34, 난수·키 생성 오류 주입 5/5, v0.7.0의 EEPROM·LittleFS 갱신 보존 및 시험값 정리를 확인했다.
- **`ble`** · 같은 DK에서 영속 데이터 및 KMU 키가 기존 본딩과 함께 복원됐다. AES-GCM·ECDSA는 본딩 링크에서 CRACEN 반환값과 연산 후 재연결을 확인했다.
- **`secure_ble_dfu`** · ECDSA P-256 서명 BLE OTA의 시험 부팅과 확정 후 재부팅에서 EEPROM과 기존 L4 본딩이 유지됐다.
- **빌드와 메뉴** · 두 보드의 Feature set 매핑 24/24와 Mac IDE의 공개 예제 4개를 확인했다. 프로필별 빌드, 오류 결과, 실기 분모와 미실행 항목은 마감 원장에 기록했다.

[합격 기준 대조와 지원 범위](<01_아두이노 코어 설계/23_M34_저장소와_암호화_지원_및_검증.md#m34-마감-판정>) · [마감 원장](<04_검증 기록/evidence/m34-closure.json>)

## M35에서 할 일

**착수 기준선** · NCS 3.4.2의 Nordic nRF54L15 DK `/ns`용 TF-M Hello World와 Secure Peripheral을 SDK 기본 설정으로 sysbuild하고 같은 DK에서 2/2 통과했다. Hello World는 CPUID와 PSA 난수, Secure Peripheral은 전송 및 TIMER IRQ를 확인했다. [영역·리소스 소유권과 합격 기준](<01_아두이노 코어 설계/24_M35_TF-M_보안_영역_및_리소스_소유권.md>) · [실기 원장](<04_검증 기록/evidence/m35-tfm-ns-nrf54l15dk-runtime.json>)

**Arduino 최소 구성** · Nordic DK의 `tfm_minimal`에서 Arduino CLI 빌드·J-Link 업로드, PSA 난수·HMAC, 정책 위반 거부, Non-secure panic 뒤 두 영역 재부팅과 PSA 복원을 확인했다. 이전 휘발성 키는 재부팅 직후 조회가 거부됐다. [Arduino 구성과 합격 기준](<01_아두이노 코어 설계/24_M35_TF-M_보안_영역_및_리소스_소유권.md#arduino-tfm_minimal-개발-구성>) · [Arduino 실기 원장](<04_검증 기록/evidence/m35-tfm-arduino-ns-runtime.json>)

**호출자별 키 소유권** · Nordic DK의 Arduino `/ns`에서 두 사용자 스레드가 같은 키 ID를 제출했다. 소유자는 HMAC을 두 번 성공했고 다른 호출자는 그 키의 HMAC과 삭제가 거부됐다. 각 호출자가 자기 키를 삭제했고, 삭제한 소유자 키의 재사용도 거부됐다. [실기 원장](<04_검증 기록/evidence/m35-tfm-arduino-key-owners-runtime.json>) · [동작과 합격 기준](<01_아두이노 코어 설계/24_M35_TF-M_보안_영역_및_리소스_소유권.md#arduino-psa-호출자별-키-소유권>)

**리소스 배정** · Nordic DK의 Secure Peripheral에서 GPIO·SPU·EasyDMA 보정, SCK·MOSI 디지털 실기 3/3, P1.13 전기적 입력의 Secure IRQ와 Non-secure 신호 처리 2/2를 확인했다. 물리 스위치 조작과 외부 파형 계측은 미실행이다. Arduino `tfm_minimal`의 리소스 배정과 KMU 슬롯 128, EEPROM·LittleFS·BLE Settings의 이전 조건을 정리했다. [실기 원장](<04_검증 기록/evidence/m35-tfm-peripheral-ownership-runtime.json>) · [보존·이전 정책](<01_아두이노 코어 설계/24_M35_TF-M_보안_영역_및_리소스_소유권.md#kmu와-저장소-이전-정책>)

## M36에서 할 일

1. **레이아웃 검증 완료.** Nordic DK에 632/636 KiB MCUboot 슬롯, 각 8 KiB trailer와 84 KiB 이전 스테이징을 배정했다. LittleFS와 Settings/ZMS의 기존 주소를 유지했다. 후보 MCUboot 빌드와 합성 이미지 서명·변조·크기 검사를 통과했다. [레이아웃과 이전 합격 기준](<01_아두이노 코어 설계/25_M36_Nordic_DK_메모리_레이아웃과_롤백.md>) · [검증 원장](<04_검증 기록/evidence/m36-nrf54l15dk-layout.json>)
2. **결합 이미지와 롤백 실기 통과.** Nordic DK에서 Secure·Non-secure를 함께 서명한 기준판 `2.0.0+0`과 시험판 `2.0.1+0`을 부팅했다. 기존 Settings/ZMS 36 KiB를 Secure 스테이징으로 복사했다. 확정 없이 리셋해 기준판이 복원됐고 EEPROM·본딩 설정 레코드와 사본이 일치했다. [결합 이미지 실기 원장](<04_검증 기록/evidence/m36-nrf54l15dk-combined-runtime.json>)
3. **LittleFS와 기존 BLE 본딩 실기 통과.** 같은 DK의 기준판 `2.1.0+0`, 시험판 `2.1.1+0`, 미확정 롤백 뒤 기준판에서 4,321바이트 시험 파일과 LittleFS 전체 구간의 SHA-256이 각각 일치했다. 세 부팅에서 M34의 같은 본딩으로 L4·16바이트 키 암호화 연결을 열어 보호된 GATT 값을 읽었다. [LittleFS·본딩 실기 원장](<04_검증 기록/evidence/m36-nrf54l15dk-littlefs-bond-runtime.json>)
4. **KMU 슬롯 128의 기존 키 재사용 실기 통과.** 기준판 `2.2.0+0`, 시험판 `2.2.1+0`, 확정 전 롤백 후 기준판이 같은 AES-128-GCM 암호문을 같은 슬롯의 보호형 키로 복호화했다. 세 부팅에서 변조 태그는 `PSA_ERROR_INVALID_SIGNATURE`와 길이 0으로 거부됐다. [KMU 실기 원장](<04_검증 기록/evidence/m36-nrf54l15dk-kmu-rollback-runtime.json>)
5. **최초 레이아웃 전환의 전원 차단 복원 실기 통과.** 새 MCUboot와 첫 두 섹터를 기록한 뒤 Nordic DK 전원을 차단했다. 재인가 뒤 MCUboot가 불완전한 이미지를 거부했고, J-Link 복원 후 기존 서명 펌웨어·EEPROM과 같은 BLE L4 본딩의 재연결을 확인했다. [전원 차단과 복원 원장](<04_검증 기록/evidence/m36-nrf54l15dk-relayout-power-loss-runtime.json>)
6. **Settings/ZMS 사본 기록 중 전원 차단 실기 통과.** 36 KiB 중 첫 4 KiB를 쓴 뒤 DK 전원을 모두 끊었다. 재인가 후 기준판으로 자동 롤백했고, 유효 표식이 없는 부분 사본 거부와 기존 EEPROM 및 BLE L4 본딩 유지를 확인했다. [사본 기록 실기 원장](<04_검증 기록/evidence/m36-nrf54l15dk-settings-copy-power-loss-runtime.json>)
7. **Settings/ZMS 유효 표식 기록 직후 전원 차단 실기 통과.** 36 KiB 사본 전체와 유효 표식을 쓴 뒤 Nordic DK의 전원을 끊었다. 재인가 후 기준판으로 자동 롤백했고, 완전한 사본 인식과 기존 EEPROM 및 BLE L4 본딩 유지를 확인했다. [유효 표식 기록 실기 원장](<04_검증 기록/evidence/m36-nrf54l15dk-settings-validity-power-loss-runtime.json>)
8. **MCUboot offset swap 중 전원 차단 실기 통과.** 섹터 8의 첫 복사와 상태 기록을 마친 뒤 전원을 끊었다. MCUboot가 재인가 후 기록된 다음 단계부터 swap을 재개해 서명 시험판을 부팅했고, 기존 EEPROM과 BLE L4 본딩이 유지됐다. [MCUboot swap 전원 차단 원장](<04_검증 기록/evidence/m36-nrf54l15dk-mcuboot-swap-power-loss-runtime.json>)
9. **MCUboot 시험판 부팅 확정 직후 전원 차단 실기 통과.** 시험 부팅 중 Secure 시험 서비스가 기본 슬롯의 확정 표식을 기록한 뒤 전원을 끊었다. 재인가 후 같은 확정 이미지가 부팅했고 기존 EEPROM과 BLE L4 본딩이 유지됐다. [부팅 확정 전원 차단 실기 원장](<04_검증 기록/evidence/m36-nrf54l15dk-mcuboot-confirm-power-loss-runtime.json>)
10. **새 TF-M 레이아웃의 BLE 서명 업데이트 실기 통과.** 기존 L4 본딩의 실기 GATT로 서명 변조본 거부, 16 KiB 수신 후 연결 중단, 오프셋 0부터 정상 이미지 재전송과 시험 부팅을 확인했다. EEPROM과 기존 BLE 본딩이 유지됐다. [BLE 서명 업데이트 실기 원장](<04_검증 기록/evidence/m36-nrf54l15dk-ble-signed-update-runtime.json>)
11. **새 TF-M 레이아웃의 UART 서명 업데이트 실기 통과.** MCUboot의 UART20/VCOM1 복구 기능에서 서명 변조본의 시험 부팅 요청을 거부했다. 16 KiB 수신 뒤 UART를 닫았다가 오프셋 0부터 정상 이미지를 다시 보내 시험 부팅과 기존 EEPROM·BLE L4 본딩을 확인했다. [UART 서명 업데이트 실기 원장](<04_검증 기록/evidence/m36-nrf54l15dk-uart-signed-update-runtime.json>)
12. **새 TF-M 레이아웃의 외장 SPI NOR 서명 업데이트 실기 통과.** Nordic DK의 온보드 SPI NOR를 보조 슬롯으로 사용했다. 변조본 거부, 16 KiB 수신 후 J-Link 전송 중단, 오프셋 0부터 정상 이미지 재전송과 시험 부팅, 확정 전 롤백을 확인했다. 기존 EEPROM과 BLE L4 본딩이 유지됐다. [외장 SPI NOR 실기 원장](<04_검증 기록/evidence/m36-nrf54l15dk-external-signed-update-runtime.json>)
13. **Arduino Feature set 통합.** Standard를 기본값으로 두고 TF-M·MCUboot 공통 설정에 BLE·UART·외장 SPI NOR를 각각 연결했다. 동일 Blink 빌드 크기와 Nordic DK의 설치 결과를 기록한다. [Feature set 실기 원장](<04_검증 기록/evidence/m36-nrf54l15dk-feature-sets-runtime.json>)
14. **통합 Feature set의 서명 전송·롤백 실기 3/3 통과.** Nordic DK에서 새 BLE·UART·외장 SPI NOR 프로파일의 `update.bin`을 해당 전송으로 보냈다. MCUboot 시험 부팅과 미확정 롤백, 기존 EEPROM과 본딩 레코드 유지를 확인했다. BLE에서는 기존 L4 본딩을 통한 GATT 읽기도 세 부팅에서 확인했다. [전송·롤백 실기 원장](<04_검증 기록/evidence/m36-nrf54l15dk-feature-sets-transfer-runtime.json>)
15. **통합 BLE Feature set의 swap 두 번째 상태 기록 뒤 전원 차단 실기 통과.** Nordic DK에서 섹터 45의 두 복사와 상태 기록을 마친 뒤 전원을 차단했다. 재인가 뒤 섹터 45의 기준판 백업과 섹터 46의 교환, 서명 시험판의 정상 부팅을 확인했다. EEPROM과 기존 L4 본딩도 유지됐다. [두 번째 상태 기록 전원 차단 원장](<04_검증 기록/evidence/m36-nrf54l15dk-feature-set-swap-second-phase-power-loss-runtime.json>)
16. **통합 Feature set의 KMU 슬롯 128 재배정 불필요.** 기본 BLE·UART·외장 SPI NOR 빌드 3/3에서 앞선 실기와 같은 Secure KMU 정책과 CPUAPP·SPI NOR 업데이트 영역의 SICR 비중첩을 확인했다. 키 이전이 필요하지 않아 DK 복호화는 재시험하지 않았다. [통합 프로파일 KMU 배정 원장](<04_검증 기록/evidence/m36-nrf54l15dk-feature-sets-kmu-slot-audit.json>)
17. **M36 마감 검토.** NCS 3.4.2와 Nordic DK 한 대를 기준으로 합격 조건별 실기 근거를 연결했다. 통합 MCUboot의 카운터 검사를 켜고, 다른 키로 서명한 후보와 신뢰된 키로 서명한 낮은 카운터 후보를 DK에서 각각 거부했다. 두 경우 모두 확정 기준판과 기존 본딩이 유지됐다. 마감 재시험과 공개 전 검증 범위는 원장에 기록했다. [M36 마감 판정](<01_아두이노 코어 설계/25_M36_Nordic_DK_메모리_레이아웃과_롤백.md#m36-마감-판정>) · [마감 원장](<04_검증 기록/evidence/m36-closure.json>)
18. **통합 BLE 미확정 시험판 실행 중 전원 차단 통과.** 시험판의 기본 슬롯 확정 바이트는 `0xff`였다. DK의 모든 전원을 끊었다가 재인가했다. 추가 리셋이나 쓰기 전에 확정 기준판이 자동 부팅했고, 기본 슬롯 서명 이미지와 확정 바이트 `0x01`, 기존 EEPROM과 L4 본딩을 확인했다. [마감 원장](<04_검증 기록/evidence/m36-closure.json>)
19. **카운터 설정 변경 후 유선 업데이트 회귀 통과.** UART와 외장 SPI NOR의 정상 서명 업데이트가 시험 부팅과 미확정 롤백을 통과했다. 두 경로에서 EEPROM과 본딩 레코드가 유지됐다. 크기 초과 선언은 BLE·외장 SPI NOR의 payload 한도와 UART의 슬롯 전체 한도에서 각각 거부됐다. [마감 원장](<04_검증 기록/evidence/m36-closure.json>)
20. **KMU 슬롯 128의 AAD 변조 거부 통과.** TF-M 기준판·시험판·롤백 후 기준판에서 같은 AES-128-GCM 시험 암호문을 복호화했다. AAD와 태그를 각각 바꾼 요청은 세 부팅 모두 `PSA_ERROR_INVALID_SIGNATURE`와 길이 0으로 거부됐다. 시험 키를 삭제하고 리셋한 뒤 슬롯이 비어 있음을 확인했다. [마감 원장](<04_검증 기록/evidence/m36-closure.json>)

## M37에서 할 일

**착수 검증 통과** · NCS 3.4.2 기준으로 메뉴의 16개 Feature set과 두 보드 구성을 대조했다. Nordic DK에서 UART 거부 7건과 정상 서명 이미지의 시험 부팅·롤백을 확인했다. 두 보호 시험 주소에서 쓰기 fault가 발생했고 바이트가 유지됐다. 같은 ZMS 주소의 앱 레코드를 다섯 단계에서 읽었고 시험값 삭제도 확인했다. [공개 지원 후보표](<05_릴리스/v0.8.0/SUPPORT_MATRIX.md>) · [M37 착수 원장](<04_검증 기록/evidence/m37-nrf54l15dk-release-boundaries-runtime.json>)

**공개 v0.7.0 전환·유선 복구 실기 통과** · Nordic DK에서 공개 설치본의 `ble` 펌웨어를 기준으로 개발용 `tfm_dfu_ble` 최초 설치와 확정 부팅을 확인했다. 불완전 설치는 MCUboot가 부팅을 거부했고, J-Link 복원 뒤 펌웨어 범위 전체가 기준선과 일치했다. 복원과 정상 전환 뒤 EEPROM·앱 시험값·기존 BLE L4 본딩이 유지됐다. 설치 실패는 펌웨어 일부가 빠진 상태에서 리셋해 재현했다. [M37 전환·복구 원장](<04_검증 기록/evidence/m37-nrf54l15dk-public-070-relayout-runtime.json>)

**키 교체·카운터·유선 복구 실기 통과** · Nordic DK의 `tfm_dfu_ble`에서 A/1에서 B/2로 키와 카운터를 올렸다. 이전 키와 미승인 키, 승인 키의 카운터 1 이미지가 거부됐다. B/2 시험 부팅과 미확정 롤백, B/2 기준판을 사용한 손상 기본 슬롯 유선 복구를 확인했다. 출시 카운터는 `NUCODE_DFU_SECURITY_COUNTER`로 지정하고, 서비스 원장의 승인 키·카운터·레이아웃과 복구 이미지 해시를 대조한다. [M37 서명·복구 실기 원장](<04_검증 기록/evidence/m37-nrf54l15dk-signing-rotation-recovery-runtime.json>) · [TF-M 출시 서명과 유선 복구](<05_릴리스/v0.8.0/SIGNING_RECOVERY.md>)

**비공개 RC1 후보 검증** · exact source의 패키지와 부속 자산을 재현하고 실제 Mac에서 신규 설치와 공개 v0.7.0 갱신을 확인했다. Nordic DK에서 기본 예제, 저장소·PSA, 기존 BLE 본딩의 서명 전송·롤백과 유선 복구를 통과했다. 호스트별 결과는 후보 문서에 기록했다. [v0.8.0 RC1 후보 검증](<05_릴리스/v0.8.0/RC1.md>) · [RC1 패키지·실기 원장](<04_검증 기록/evidence/m37-v0.8.0-rc1-package-and-runtime.json>)

1. **공개 지원 범위 확정.** Nordic nRF54L15 DK와 NU54VDK를 구분하고 Feature set별 빌드·실기 근거를 지원표에 표시한다. 기본값은 Standard로 유지한다. 개발용 TF-M 업데이트 프로파일은 복구·키 운영·설치 검증을 충족한 조합만 공개 지원으로 올린다.
2. **복구와 운영 계약 확정.** Nordic DK의 공개 `0.7.0` `ble` 최초 전환과 J-Link 복구는 위 실기로 확인했다. 출고 상태와 나머지 공개 조합은 출시 후보의 지원 범위에 맞춰 확인한다. 공개하려는 구성에서 Non-secure 쓰기 보호, 앱의 `nucode/` 값, 이전 저널·재시도, UART 쓰기 범위를 확인한다. 지원 조합을 확정할 때 본딩 보존 범위를 명시하고, 출시 후보의 실제 공개키·카운터·복구 이미지 해시를 운영 기준과 대조한다.
3. **릴리스 후보 패키징.** 정확한 소스 SHA와 NCS·툴체인·보드 lock에서 Boards Manager ZIP, 인덱스, 매니페스트와 해시를 재현한다. 지원 OS에서 깨끗한 설치와 `0.7.0`에서의 갱신, IDE 메뉴와 예제 빌드·업로드를 검증한다.
4. **후보 검증과 공개.** 기본 경로, PSA·저장소, 선택한 서명 업데이트·복구의 후보 회귀 결과를 확인한다. 지원표·사용자 안내·검증 기록을 동결하고 공개 승인을 받은 뒤 태그·Release·stable 인덱스를 게시한다. 공개 URL의 해시와 Boards Manager 재설치를 대조한다.
