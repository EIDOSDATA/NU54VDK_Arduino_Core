# v0.8.0 보안·업데이트 개발 계획

2026년 12월 5일 `main`의 `31b0c6c177e2ee4782019958af4fa90b4d326190`에서 `Dev-0.8.0`을 만들었다. v0.7.0의 NCS 3.4.2와 Zephyr 4.4.2, 보드 서브모듈 `fe65f2f0880bd05b32e562d9bf1ee59142b4f4d3`을 개발 기준으로 삼는다. [현행 인계](HANDOFF.md) · [SDK 고정 정보](../tools/ci/ncs-3.4.2.lock.json) · [v0.7.0 검증 기록](05_릴리스/v0.7.0/TESTING.md)

**마감 결과** · M34 저장소·암호화와 M35·M36의 Nordic DK 개발용 TF-M 검증을 마쳤다. M37에서 v0.8.0을 공개하고 공개 다운로드 해시와 stable 인덱스 설치를 확인했다. [정식판 안내](05_릴리스/v0.8.0/README.md) · [공개 검증 기록](<04_검증 기록/evidence/m37-v0.8.0-publication.json>)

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

<a id="m35에서-할-일"></a>

## M35 Nordic DK 실기 결과

**착수 기준선** · NCS 3.4.2의 Nordic nRF54L15 DK `/ns`용 TF-M Hello World와 Secure Peripheral을 SDK 기본 설정으로 sysbuild하고 같은 DK에서 2/2 통과했다. Hello World는 CPUID와 PSA 난수, Secure Peripheral은 전송 및 TIMER IRQ를 확인했다. [영역·리소스 소유권과 합격 기준](<01_아두이노 코어 설계/24_M35_TF-M_보안_영역_및_리소스_소유권.md>) · [실기 원장](<04_검증 기록/evidence/m35-tfm-ns-nrf54l15dk-runtime.json>)

**Arduino 최소 구성** · Nordic DK의 `tfm_minimal`에서 Arduino CLI 빌드·J-Link 업로드, PSA 난수·HMAC, 정책 위반 거부, Non-secure panic 뒤 두 영역 재부팅과 PSA 복원을 확인했다. 이전 휘발성 키는 재부팅 직후 조회가 거부됐다. [Arduino 구성과 합격 기준](<01_아두이노 코어 설계/24_M35_TF-M_보안_영역_및_리소스_소유권.md#arduino-tfm_minimal-개발-구성>) · [Arduino 실기 원장](<04_검증 기록/evidence/m35-tfm-arduino-ns-runtime.json>)

**호출자별 키 소유권** · Nordic DK의 Arduino `/ns`에서 두 사용자 스레드가 같은 키 ID를 제출했다. 소유자는 HMAC을 두 번 성공했고 다른 호출자는 그 키의 HMAC과 삭제가 거부됐다. 각 호출자가 자기 키를 삭제했고, 삭제한 소유자 키의 재사용도 거부됐다. [실기 원장](<04_검증 기록/evidence/m35-tfm-arduino-key-owners-runtime.json>) · [동작과 합격 기준](<01_아두이노 코어 설계/24_M35_TF-M_보안_영역_및_리소스_소유권.md#arduino-psa-호출자별-키-소유권>)

**리소스 배정** · Nordic DK의 Secure Peripheral에서 GPIO·SPU·EasyDMA 보정, SCK·MOSI 디지털 실기 3/3, P1.13 전기적 입력의 Secure IRQ와 Non-secure 신호 처리 2/2를 확인했다. 물리 스위치 조작과 외부 파형 계측은 미실행이다. Arduino `tfm_minimal`의 리소스 배정과 KMU 슬롯 128, EEPROM·LittleFS·BLE Settings의 이전 조건을 정리했다. [실기 원장](<04_검증 기록/evidence/m35-tfm-peripheral-ownership-runtime.json>) · [보존·이전 정책](<01_아두이노 코어 설계/24_M35_TF-M_보안_영역_및_리소스_소유권.md#kmu와-저장소-이전-정책>)

<a id="m36에서-할-일"></a>

## M36 개발용 레이아웃 검증 결과

Nordic DK 한 대에서 TF-M Secure·Non-secure 결합 서명 이미지와 MCUboot의 시험 부팅·미확정 롤백을 검증했다. Standard를 기본값으로 유지하고 선택형 개발 프로파일에 필요한 BLE·UART·외장 SPI NOR 설정을 각각 연결했다. 같은 Blink의 Flash·RAM 사용량과 각 프로파일의 업로드 결과는 Feature set 원장에 있다. [메모리 레이아웃](<01_아두이노 코어 설계/25_M36_Nordic_DK_메모리_레이아웃과_롤백.md>) · [Feature set 실기](<04_검증 기록/evidence/m36-nrf54l15dk-feature-sets-runtime.json>)

| 확인 항목 | Nordic DK 판정 |
| --- | --- |
| 저장소·본딩 보존 | 시험 부팅과 롤백 뒤 기존 EEPROM, LittleFS 파일·볼륨 해시와 BLE L4 재연결을 확인했다. [LittleFS와 본딩](<04_검증 기록/evidence/m36-nrf54l15dk-littlefs-bond-runtime.json>) |
| KMU 슬롯 128 | 같은 AES-128 키로 복호화했고 태그·AAD 변조를 거부했다. 통합 업데이트 프로파일 세 개의 할당을 대조해 슬롯 재배정이 필요 없음을 확인했다. [KMU 실기](<04_검증 기록/evidence/m36-nrf54l15dk-kmu-rollback-runtime.json>) · [슬롯 배정](<04_검증 기록/evidence/m36-nrf54l15dk-feature-sets-kmu-slot-audit.json>) · [AAD 변조 판정](<04_검증 기록/evidence/m36-closure.json>) |
| 전원 차단 | 최초 레이아웃 전환 중 불완전한 이미지는 유선으로 복원했다. Settings/ZMS 유효 표식 기록 전후의 사본 판별과 MCUboot swap 재개, 미확정판 롤백, 확정판 재부팅을 확인했다. [전원 차단 지점별 원장](<04_검증 기록/README.md#v080-m36-메모리-레이아웃과-롤백>) |
| 서명 업데이트 | BLE·UART·외장 SPI NOR에서 서명 변조를 거부했고 전송 중단 뒤 정상 이미지를 다시 보내 부팅했다. 통합 프로파일 3/3에서 시험 부팅·롤백과 기존 EEPROM·본딩 레코드 보존을 확인했다. [세 경로 실기](<04_검증 기록/evidence/m36-nrf54l15dk-feature-sets-transfer-runtime.json>) |

개발용 프로파일의 마감 시험에서는 시험 키 불일치·낮은 보안 카운터 거부와 유선 업데이트 회귀를 확인했다. [M36 마감 판정](<01_아두이노 코어 설계/25_M36_Nordic_DK_메모리_레이아웃과_롤백.md#m36-마감-판정>) · [마감 원장](<04_검증 기록/evidence/m36-closure.json>)

<a id="m37에서-할-일"></a>

## M37 패키지 검증과 정식 공개

**착수 검증 통과** · NCS 3.4.2 기준으로 메뉴의 16개 Feature set과 두 보드 구성을 대조했다. Nordic DK에서 UART 거부 7건과 정상 서명 이미지의 시험 부팅·롤백을 확인했다. 두 보호 시험 주소에서 쓰기 fault가 발생했고 바이트가 유지됐다. 같은 ZMS 주소의 앱 레코드를 다섯 단계에서 읽었고 시험값 삭제도 확인했다. [M37 착수 원장](<04_검증 기록/evidence/m37-nrf54l15dk-release-boundaries-runtime.json>)

**공개 v0.7.0 전환·유선 복구 실기 통과** · Nordic DK에서 공개 설치본의 `ble` 펌웨어를 기준으로 개발용 `tfm_dfu_ble` 최초 설치와 확정 부팅을 확인했다. 불완전 설치는 MCUboot가 부팅을 거부했고, J-Link 복원 뒤 펌웨어 범위 전체가 기준선과 일치했다. 복원과 정상 전환 뒤 EEPROM·앱 시험값·기존 BLE L4 본딩이 유지됐다. 설치 실패는 펌웨어 일부가 빠진 상태에서 리셋해 재현했다. [M37 전환·복구 원장](<04_검증 기록/evidence/m37-nrf54l15dk-public-070-relayout-runtime.json>)

**키 교체·카운터·유선 복구 실기 통과** · Nordic DK의 `tfm_dfu_ble`에서 A/1에서 B/2로 키와 카운터를 올렸다. 이전 키와 미승인 키, 승인 키의 카운터 1 이미지가 거부됐다. B/2 시험 부팅과 미확정 롤백, B/2 기준판을 사용한 손상 기본 슬롯 유선 복구를 확인했다. 출시 카운터는 `NUCODE_DFU_SECURITY_COUNTER`로 지정하고, 서비스 원장의 승인 키·카운터·레이아웃과 복구 이미지 해시를 대조한다. [M37 서명·복구 실기 원장](<04_검증 기록/evidence/m37-nrf54l15dk-signing-rotation-recovery-runtime.json>) · [TF-M 출시 서명과 유선 복구](<05_릴리스/v0.8.0/SIGNING_RECOVERY.md>)

**비공개 RC1 후보 검증** · 고정한 소스에서 패키지와 부속 자산을 재현하고 실제 Mac에서 신규 설치와 공개 v0.7.0 갱신을 확인했다. Nordic DK에서 기본 예제, 저장소·PSA, 기존 BLE 본딩의 서명 전송·롤백과 유선 복구를 통과했다. 호스트별 결과는 후보 문서에 기록했다. [v0.8.0 RC1 후보 검증](<05_릴리스/v0.8.0/RC1.md>) · [RC1 패키지·실기 원장](<04_검증 기록/evidence/m37-v0.8.0-rc1-package-and-runtime.json>)

**공개 지원 범위 확정** · 두 보드에서 Standard를 기본으로 공개 지원 10개, 실험용 2개를 지정했다. TF-M 4개는 시험 키와 Nordic DK 실기 범위에 맞춰 DK 개발용으로 유지한다. [공개 지원표](<05_릴리스/v0.8.0/SUPPORT_MATRIX.md>)

**정식 배포 후보 검증 통과** · 검증한 RC1 소스에서 v0.8.0 ZIP, 인덱스, 매니페스트와 부속 자산을 재현했다. Windows·Ubuntu·macOS 러너와 실물 Mac에서 Boards Manager 신규 설치, 공개 v0.7.0 갱신과 예제 빌드를 확인했다. [정식 배포 후보](<05_릴리스/v0.8.0/RELEASE_CANDIDATE.md>)

**정식 공개** · 검증한 소스 `6b86f242`에 `v0.8.0` 태그를 지정하고 동봉 고지 정정과 함께 배포 자산을 게시했다. 공개 다운로드의 크기·해시를 확인한 뒤 stable 인덱스로 Boards Manager 설치를 확인했다. 후속 마일스톤은 v0.9.0 M38이다. [공개 원장](<04_검증 기록/evidence/m37-v0.8.0-publication.json>) · [개발 인계](HANDOFF.md#다음-개발-작업)
