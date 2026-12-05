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

1. **고정 SDK의 TF-M 기준 빌드부터 재현한다.** NCS 3.4.2에서 Nordic의 `nrf54l15dk/nrf54l15/cpuapp/ns`로 TF-M Hello World와 secure peripheral sysbuild를 확인한다. Secure·non-secure 이미지의 영역, 부트 순서, 메모리 예산과 설정을 기록하고 Arduino용 별도 빌드 구성이 필요한지 판정한다. [고정 SDK의 Hello World](https://raw.githubusercontent.com/nrfconnect/sdk-nrf/f0b8ad4c737745efc407b294d99fbc2279ea09a1/samples/tfm/tfm_hello_world/sample.yaml) · [고정 SDK의 Secure Peripheral](https://raw.githubusercontent.com/nrfconnect/sdk-nrf/f0b8ad4c737745efc407b294d99fbc2279ea09a1/samples/tfm/tfm_secure_peripheral/sample.yaml)
2. **서비스와 리소스 소유자를 먼저 정한다.** Secure 측이 키 생성·사용·폐기와 보호 저장소를 맡는다. Non-secure Arduino 스케치는 승인된 PSA 호출과 키 식별자를 사용한다. KMU 슬롯 128과 부트 서명 키의 소유권, EEPROM·LittleFS·BLE Settings의 저장 위치, 주변장치·IRQ·DMA 권한을 설계표에 기록한다. 기존 loaderless 형식의 이전은 개별 정책이 승인될 때까지 현행 레이아웃을 기준으로 삼는다.
3. **격리와 복구를 실기에서 판정한다.** 같은 Nordic DK에서 허용된 보안 서비스 호출, 잘못된 길이·권한·키 식별자 거부, non-secure 시험 장애 후 재기동과 보안 서비스 복원을 확인한다. 정상 경로, 거부 응답, 보안 상태 복원, 기존 데이터에 대한 영향과 사용한 이미지 해시를 남긴다.
4. **M36에 업데이트 경계를 넘긴다.** Secure/non-secure 이미지와 서명·복구 정책, 스토리지 레이아웃 간 이전 조건을 전달한다. 새 레이아웃으로의 이전과 전송별 롤백·전원 차단은 M36에서 검증한다. [제품 로드맵](<01_아두이노 코어 설계/02_구현_로드맵.md#11-v080-제품선--m34m37-securityupdate>)
