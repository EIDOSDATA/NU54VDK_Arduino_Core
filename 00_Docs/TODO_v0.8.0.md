# v0.8.0 보안·업데이트 개발 계획

2026년 12월 5일 `main`의 `31b0c6c177e2ee4782019958af4fa90b4d326190`에서 `Dev-0.8.0`을 만들고 M34의 지원 범위 검토에 착수했다. v0.7.0의 NCS 3.4.2와 Zephyr 4.4.2, 보드 서브모듈 `fe65f2f0880bd05b32e562d9bf1ee59142b4f4d3`을 개발 기준으로 삼는다. [현행 인계](HANDOFF.md) · [SDK 고정 정보](../tools/ci/ncs-3.4.2.lock.json) · [v0.7.0 검증 기록](05_릴리스/v0.7.0/TESTING.md)

## v0.8.0 목표

스케치가 승인된 암호 연산에 키를 사용하고, 지원하는 구성에서 서명된 펌웨어로 업데이트한 뒤 실패 시 정상 이미지로 복구할 수 있게 한다. 기존 Arduino 저장 데이터와 기본 업로드 경로의 호환성도 확인한다.

| 단계 | 작업 | 완료 기준 |
| --- | --- | --- |
| M34 | 저장소, PSA Crypto, CRACEN, KMU | 두 보드와 Feature set별 지원 범위, 키의 보관·사용·폐기 조건, 정상 및 오류 시험 결과 |
| M35 | TF-M과 secure/non-secure 영역 분리 | 보안 서비스 접근권과 리소스 소유권을 정의하고 실기에서 장애 격리와 복구 확인 |
| M36 | MCUboot, 메모리 레이아웃, 업데이트 전송 경로 | 기본 loaderless와 선택형 레이아웃의 호환성을 확인하고, 지원하는 BLE·시리얼·외부 전송 조합에서 서명 검증·롤백·전원 차단 복구·데이터 이전 확인 |
| M37 | Boards Manager 패키징과 정식 공개 | 지원 환경의 설치·갱신, 키와 레이아웃 이전, 실패 복구 절차 및 재현 검증 |

M36은 M30의 고정 레이아웃·서명 BLE DFU·롤백과 M32의 Mesh DFU 근거를 이어받는다. 새 레이아웃이나 전송 조합은 해당 구성에서 시험한다. [제품 로드맵](<01_아두이노 코어 설계/02_구현_로드맵.md>) · [M30 계약](<01_아두이노 코어 설계/17_M30_BLE_Security_Profile_DFU_착수_계약.md>) · [M32 완료 기록](TODO_M32.md)

## M34에서 할 일

1. **기존 저장소 호환성을 고정한다.** EEPROM의 Settings/ZMS 기록, LittleFS 전용 파티션, BLE 설정 및 기존 Feature set을 확인한다. 서로 다른 기능의 저장 영역이 겹치지 않고 기존 스케치의 데이터가 재부팅과 일반 업로드 뒤에 읽히는지 검증한다. [Arduino Storage 계약](<03_펌웨어 설계/10_Arduino_Storage_API.md>) · [저장소 회귀 시험](../tests/zephyr/ac03_storage_contract)
2. **보드별 암호 기능을 확인한다.** NCS 3.4.2의 PSA 난수와 KMU/CRACEN 예제를 참조해 NU54VDK와 Nordic nRF54L15 DK에서 사용할 수 있는 키 유형·알고리즘·프로필을 확인한다. CRACEN은 하드웨어 암호 연산을 담당하고 KMU는 키 슬롯과 접근 정책을 관리한다. 공식 KMU 예제의 DK 대상과 sysbuild 설정을 확인했으며, Arduino 구성의 지원 여부는 해당 구성의 빌드와 실기로 판단한다. [고정 SDK의 KMU/CRACEN 예제](https://github.com/nrfconnect/sdk-nrf/tree/f0b8ad4c737745efc407b294d99fbc2279ea09a1/samples/crypto/kmu_cracen_usage) · [Nordic KMU 사양](https://docs.nordicsemi.com/r/bundle/ps_nrf54l15/page/kmu.html) · [현재 시스템 주변장치 지원 계약](<01_아두이노 코어 설계/11_M26_System_Peripheral_지원_경계.md>)
3. **Arduino API와 키 정책을 정한다.** 자주 쓰는 기능의 얇은 Arduino API와 검증된 전문가용 PSA 직접 사용 경로의 범위를 정한다. 키 생성·사용·삭제, 허용된 연산, 내보내기 권한, 임시 키와 영속 키의 보관 기간, 식별자 충돌, 난수 공급 실패의 결과를 정의한다. 기본 설계는 스케치에 키 식별자를 제공하고 영속 키의 원본 내보내기를 제한하는 방향으로 검토한다. [PSA 키 수명 명세](https://arm-software.github.io/psa-api/crypto/1.1/api/keys/lifetimes.html)
4. **정상·오류·실기 시험을 정의한다.** 생성·사용·삭제, 권한 밖 연산과 내보내기 거부, 삭제한 키 재사용 거부, 재부팅 뒤 임시 키 소멸과 지원하는 영속 키 유지, 키 슬롯 부족 및 난수 실패 처리를 확인한다. 기존 저장소 회귀와 Arduino IDE·CLI 예제 빌드를 확인하고, M35·M36에 키 소유권·식별자·저장 형식·복구·이전 정책을 넘긴다.

두 보드에 적용되는 12개 Feature set의 지원 범위와 합격 기준을 정리했다. 첫 구현은 `standard`에서 선택하는 `NUCODE Crypto`의 PSA 난수와 임시 HMAC-SHA-256 키다. 두 보드용 빌드의 HEX가 일치했다. 소유자가 정한 공통 MCU 실기 범위에서 Nordic nRF54L15 DK 한 대로 난수, 키 생성·사용·삭제, 삭제 후 거부와 전원 재인가 뒤 이전 키 거부를 모두 확인했다. 이 단계의 실기는 1/1 PASS다. `ble`은 후속 지원 후보이고 `adaptive`는 실험 검증 대상이다. [M34 지원표와 합격 기준](<01_아두이노 코어 설계/23_M34_저장소와_암호화_지원_및_검증.md>) · [실기 원장](<04_검증 기록/evidence/m34-standard-psa-volatile-runtime.json>)

착수 시 Mac의 NCS workspace를 3.4.2 lock과 대조했고, 기존 AC-03 호스트 저장소 계약 시험 6개가 모두 통과했다. [호스트 저장소 계약 시험](../tests/host/test_ac03_storage_contract.py)

`standard`의 AES-128-GCM과 ECDSA P-256을 구현했다. Nordic nRF54L15 DK에서 공개 벡터, 생성 키의 정상 사용 및 변조된 암호문·태그·AAD·nonce·메시지·서명 거부까지 **30/30 PASS**했다. 첫 시도의 CRACEN 공개키 내보내기 설정 오류도 원장에 기록했다. [AES-GCM·ECDSA 실기 원장](<04_검증 기록/evidence/m34-standard-aes-gcm-ecdsa-runtime.json>)

`standard`의 KMU 영속 AES-128-GCM은 Nordic nRF54L15 DK 한 대에서 **19/19 PASS**했다. 전원 재인가 뒤 기존 암호문을 복호화했고, 키 원본 내보내기와 삭제 후 조회·복호화를 거부했다. 슬롯 128의 재사용과 시험 키 정리까지 확인했다. [KMU 실기 원장](<04_검증 기록/evidence/m34-standard-kmu-aes-128-runtime.json>)

`standard`의 앱 영속 데이터 저장소는 Nordic nRF54L15 DK 한 대에서 **23/23 PASS**했다. 쓰기·읽기와 256바이트 값 교체, 전원 재인가 뒤 값 유지, 삭제 후 `Error::not_found`, 다른 키의 유지와 시험 키 정리를 확인했다. `SettingsStorage` 예제는 `standard`와 `ble`에서 빌드했다. 기존 stable의 앱 데이터 이전은 후속 검증으로 남아 있다. [영속 데이터 실기 원장](<04_검증 기록/evidence/m34-standard-storage-runtime.json>)

`ble`의 앱 영속 데이터와 BLE 본딩 공존은 Nordic nRF54L15 DK 한 대와 Mac에서 PASS했다. 전원 재인가 후 앱 값이 유지됐고 Mac이 기존 본딩으로 재연결했다. 앱 값을 삭제한 후에도 같은 본딩으로 다시 연결해 암호화 GATT 특성을 읽었다. 두 재연결의 새 페어링은 0건이었다. [BLE 저장소·본딩 실기 원장](<04_검증 기록/evidence/m34-ble-storage-bond-runtime.json>)

`ble`의 PSA Crypto는 같은 Nordic DK와 Mac의 기존 본딩 연결에서 **25/25 PASS**했다. AES-128-GCM의 왕복 암호화와 암호문·태그·AAD 변조 거부, ECDSA P-256 서명·공개키 검증과 메시지·서명 변조 거부를 확인했다. CRACEN 드라이버의 반환값을 측정했고, 연산 뒤에도 새 페어링 없이 같은 본딩으로 암호화 GATT 읽기를 마쳤다. [BLE PSA·CRACEN 실기 원장](<04_검증 기록/evidence/m34-ble-psa-cracen-runtime.json>)

`ble`의 KMU 영속 AES-128-GCM 키와 BLE 본딩 공존도 같은 Nordic DK와 Mac에서 **29/29 PASS**했다. 전원 재인가 후 같은 키로 기존 암호문을 복호화했고, 기존 본딩으로 재연결했다. 키 내보내기 및 삭제 후 조회·복호화는 거부됐다. 슬롯 128을 재사용하고 비운 뒤에도 기존 본딩과 암호화 GATT 읽기가 유지됐다. [BLE KMU·본딩 실기 원장](<04_검증 기록/evidence/m34-ble-kmu-bond-runtime.json>)

`secure_ble_dfu`의 EEPROM·본딩 보존 실기는 Nordic nRF54L15 DK 한 대에서 **1/1 PASS**했다. 서명된 `1.0.0+1`에서 `1.0.1+1`로 BLE SMP 업데이트를 완료했다. 시험 부팅과 확정 후 재부팅에서 EEPROM 시험값과 전체 CRC-32가 같았고, Mac의 기존 L4 본딩이 새 페어링 없이 두 번 복원됐다. [서명 업데이트 실기 원장](<04_검증 기록/evidence/m34-secure-ble-dfu-storage-bond-runtime.json>)
