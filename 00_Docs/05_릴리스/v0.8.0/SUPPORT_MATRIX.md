# v0.8.0 공개 지원표

NCS 3.4.2와 Zephyr 4.4.2를 사용한다. 두 보드는 Arduino FQBN `nucode:zephyr:nu54dk`를 공유한다. 기본 Feature set은 **Standard peripherals**다. 메뉴 16개 중 10개는 두 보드의 공개 지원 범위에 포함하며, 2개는 실험용이다. TF-M 4개는 Nordic DK 개발용으로 제공한다. [메뉴 정의](../../../boards.txt) · [v0.7.0 지원표](../v0.7.0/SUPPORT_MATRIX.md)

| Feature set | Nordic nRF54L15 DK | NU54VDK | 공개 범위와 확인 조건 |
| --- | --- | --- | --- |
| `standard` | 기본 공개 | 기본 공개 | Arduino 업로드와 GPIO·UART·Analog·EEPROM·LittleFS. 스케치에서 라이브러리를 선택해 앱 설정 저장과 PSA 암호 기능을 추가한다. 새 저장소·보안 실기는 Nordic DK에서 수행했다. |
| `adaptive` | 실험용 | 실험용 | 라이브러리 기반 기능 해석. SettingsStorage·EEPROM·LittleFS 선택 빌드 근거가 있다. `NUCODE_Crypto`는 이 프로파일의 허용 목록 밖이다. |
| `ble` | 공개 지원 | 공개 지원 | 지정된 BLE 예제와 본딩. 앱 설정·PSA·KMU 공존의 새 실기는 Nordic DK에서 수행했다. |
| `secure_ble_dfu` | 공개 지원 | 공개 지원 | 기존 레이아웃의 서명 BLE 업데이트. Nordic DK에서 EEPROM과 본딩 유지를 확인했다. LittleFS 보존에는 별도 레이아웃이 필요하다. |
| `tfm_minimal` | 개발용 | 지원 제외 | TF-M `/ns`에서 Non-secure 장애 후 보안 서비스 복원을 확인했다. 호출자 분리 옵션을 켜고 두 스레드의 임시 HMAC 키 접근 제어를 검증했다. |
| `tfm_dfu_ble` | 개발용 | 지원 제외 | Nordic DK에서 공개 v0.7.0 `ble`에서 이 레이아웃으로의 최초 전환과 J-Link 복구를 확인했다. 비공개 RC1 설치본도 서명 BLE 전송·시험 부팅·롤백과 J-Link 복구를 통과했다. |
| `tfm_dfu_uart` | 개발용 | 지원 제외 | Nordic DK의 UART20/VCOM1과 MCUboot 보조 슬롯. 쓰기 제한, Non-secure 보호, 앱 데이터 이전은 M37 착수 원장을 따른다. |
| `tfm_dfu_spi_nor` | 개발용 | 지원 제외 | Nordic DK의 온보드 MX25R6435F와 검증용 유선 전송. 외장 부품과 연결 경로는 Nordic DK 기준이다. |
| `fabric` | 공개 지원 | 공개 지원 | 검증한 주변장치·핀 조합. 메뉴에 표시된 DAP UART 분리 조건을 따른다. |
| `ble_audio_io` | 공개 지원 | 공개 지원 | DAP UART를 분리한 외부 오디오 I/O 예제와 지정 결선. 실기 범위는 기능 동작까지다. |
| `radio_ieee802154` | 공개 지원 | 공개 지원 | 공개한 단독 802.15.4 예제와 고정 역할 범위. |
| `radio_esb` | 공개 지원 | 공개 지원 | 공개한 단독 ESB 예제와 고정 역할 범위. |
| `coexistence_ble_mesh` | 공개 지원 | 공개 지원 | 공개한 BLE·Mesh 예제의 역할과 동시 사용 조합. |
| `coexistence_ble_154` | 공개 지원 | 공개 지원 | 공개한 BLE·802.15.4 예제의 역할과 동시 사용 조합. |
| `coexistence_ble_esb` | 실험용 | 실험용 | 메뉴의 공존 후보 프로파일. 기존 Nordic DK 회귀는 시험에 쓴 역할 조합에 한정한다. |
| `external_coexistence` | 공개 지원 | 공개 지원 | 1-wire 결선과 보드별 핀 점유 조건을 따른다. 공식 `RadioCoexistenceOneWire` 예제는 빌드에 성공했다. 빈 스케치는 MPSL 헤더 누락으로 빌드에 실패한다. [M34 실측](<../../04_검증 기록/evidence/m34-closure.json>) |

Nordic DK는 온보드 J-Link와 UART20/VCOM1을 사용한다. NU54VDK는 온보드 CMSIS-DAP을 사용하며 BQ25186·VBAT_MON은 NU54VDK 회로에만 적용한다. 두 보드의 공통 빌드 매핑과 NU54VDK의 기존 업로드·주변장치 검증을 공개 범위의 근거로 삼는다. v0.8.0의 새 `standard`·`ble` 보안 기능과 TF-M 전송·보호 실기는 Nordic DK 한 대에서 수행했다. [SDK-W04 하드웨어 회귀](<../../04_검증 기록/evidence/sdk-w04-nrf54l15dk-runtime.json>) · [M34 저장소·PSA 범위](<../../01_아두이노 코어 설계/23_M34_저장소와_암호화_지원_및_검증.md>) · [M35 TF-M 범위](<../../01_아두이노 코어 설계/24_M35_TF-M_보안_영역_및_리소스_소유권.md>) · [M36 실기 마감](<../../04_검증 기록/evidence/m36-closure.json>)

TF-M 서명 업데이트에는 Nordic DK용 시험 키와 보안 카운터를 사용했다. 제품에 적용할 때는 대상 장치의 신뢰 키·카운터와 복구 이미지를 정해야 한다. [정식 패키지 검증](RELEASE_CANDIDATE.md) · [v0.8.0 RC1 실기](RC1.md)

## M37 착수 시험

| Nordic DK 시험 | 확인 결과 |
| --- | --- |
| UART 보조 슬롯 | 범위를 벗어난 쓰기, 기본 슬롯 지정·확정 등 잘못된 요청 7건을 거부했다. 허용 범위 638,976바이트 안에서 서명 이미지 177,416바이트를 수신하고 시험 부팅·롤백에 성공했다. |
| Non-secure 쓰기 보호 | 읽기 전용 코드와 Secure 이전 스테이징에 대한 쓰기 명령에서 각각 fault가 발생했다. 두 위치의 시험 바이트가 유지됐고 리셋 후 앱 데이터도 읽을 수 있었다. |
| 앱 데이터 | 같은 Settings/ZMS 주소의 16바이트 시험값을 기존판, TF-M 기준판, 시험판, 롤백한 기준판, 기존판 복귀까지 다섯 단계에서 대조했다. 값을 삭제하고 재부팅한 뒤 제거를 확인했다. |

주소와 바이트 대조 결과는 장치 원장에 기록했다. [M37 착수 원장](<../../04_검증 기록/evidence/m37-nrf54l15dk-release-boundaries-runtime.json>)

## 공개 v0.7.0 레이아웃 전환

Nordic DK 한 대에서 공개 설치본의 `ble`과 개발용 `tfm_dfu_ble`의 Settings/ZMS 시작 주소가 `0x174000`, 크기가 36 KiB로 같음을 확인했다. 서명 이미지 정상 설치와 불완전 설치 뒤 온보드 J-Link 복구에서 EEPROM, `nucode/` 시험 레코드, 같은 BLE L4 본딩이 유지됐다. [M37 전환·복구 원장](<../../04_검증 기록/evidence/m37-nrf54l15dk-public-070-relayout-runtime.json>)

전환 전 두 이미지의 BLE 본딩 형식 옵션을 대조한다. 첫 시험은 해당 옵션이 달라 기존 레코드 로드에 실패했으며, 원래 레코드를 복구하고 옵션을 맞춘 재시험은 통과했다. 저장 형식이나 주소가 달라지는 경로는 해당 조합에서 별도로 검증해야 한다. 승인 키·카운터와 복구 이미지 선택 절차는 별도 문서에 정리했다. [TF-M 출시 서명과 유선 복구](SIGNING_RECOVERY.md) · [M37 실행 계획](../../TODO_v0.8.0.md#m37에서-할-일)
