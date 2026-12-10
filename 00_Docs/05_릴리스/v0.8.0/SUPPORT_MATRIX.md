# v0.8.0 공개 지원표

NCS 3.4.2와 Zephyr 4.4.2를 사용한다. 두 보드는 Arduino FQBN `nucode:zephyr:nu54dk`를 공유한다. 기본 Feature set은 **Standard peripherals**다. 메뉴 16개 중 10개는 두 보드의 공개 지원 범위에 포함하며, 2개는 실험용이다. TF-M 4개는 Nordic DK 개발용으로 제공한다. [메뉴 정의](../../../boards.txt) · [v0.7.0 지원표](../v0.7.0/SUPPORT_MATRIX.md)

| Feature set | Nordic nRF54L15 DK | NU54VDK | 공개 범위와 확인 조건 |
| --- | --- | --- | --- |
| `standard` | 기본 공개 | 기본 공개 | Arduino 업로드와 GPIO·UART·Analog·EEPROM·LittleFS. 앱 설정과 `NUCODE_Crypto`는 필요한 라이브러리를 선택한다. 새 저장소·보안 실기는 Nordic DK에서 수행했다. |
| `adaptive` | 실험용 | 실험용 | 라이브러리 기반 기능 해석. SettingsStorage·EEPROM·LittleFS 선택 빌드 근거가 있다. `NUCODE_Crypto`는 이 프로파일의 허용 목록 밖이다. |
| `ble` | 공개 지원 | 공개 지원 | 지정된 BLE 예제와 본딩. 앱 설정·PSA·KMU 공존의 새 실기는 Nordic DK에서 수행했다. |
| `secure_ble_dfu` | 공개 지원 | 공개 지원 | 기존 레이아웃의 서명 BLE 업데이트. Nordic DK에서 EEPROM과 본딩 유지를 확인했다. LittleFS 보존에는 별도 레이아웃이 필요하다. |
| `tfm_minimal` | 개발용 | 지원 제외 | TF-M `/ns`와 제한된 PSA 경로. Nordic DK의 키 접근 제어와 장애 후 복구 근거를 적용한다. |
| `tfm_dfu_ble` | 개발용 | 지원 제외 | Nordic DK에서 공개 v0.7.0 `ble` 최초 전환과 J-Link 복구를 확인했다. 비공개 RC1 설치본도 서명 BLE 전송·시험 부팅·롤백과 J-Link 복구를 통과했다. |
| `tfm_dfu_uart` | 개발용 | 지원 제외 | Nordic DK의 UART20/VCOM1과 MCUboot 보조 슬롯. 쓰기 제한, Non-secure 보호, 앱 데이터 이전은 M37 착수 원장을 따른다. |
| `tfm_dfu_spi_nor` | 개발용 | 지원 제외 | Nordic DK의 온보드 MX25R6435F와 검증용 유선 전송. 외장 부품과 연결 경로는 Nordic DK 기준이다. |
| `fabric` | 공개 지원 | 공개 지원 | 검증한 주변장치·핀 조합. 보드별 UART와 디버그 프로브의 핀 점유 조건을 따른다. |
| `ble_audio_io` | 공개 지원 | 공개 지원 | 지정 BLE Audio 외부 I/O 예제와 결선. RF·음질은 기존 검증 범위를 따른다. |
| `radio_ieee802154` | 공개 지원 | 공개 지원 | 공개한 단독 802.15.4 예제와 고정 역할 범위. |
| `radio_esb` | 공개 지원 | 공개 지원 | 공개한 단독 ESB 예제와 고정 역할 범위. |
| `coexistence_ble_mesh` | 공개 지원 | 공개 지원 | 공개한 BLE·Mesh 예제의 역할과 동시 사용 조합. |
| `coexistence_ble_154` | 공개 지원 | 공개 지원 | 공개한 BLE·802.15.4 예제의 역할과 동시 사용 조합. |
| `coexistence_ble_esb` | 실험용 | 실험용 | 메뉴의 공존 후보 프로파일. 기존 Nordic DK 회귀는 시험에 쓴 역할 조합에 한정한다. |
| `external_coexistence` | 공개 지원 | 공개 지원 | 1-wire 결선과 공식 예제 경로. 시험한 상대 장치와 보드별 핀 점유 조건을 따른다. |

Nordic DK는 온보드 J-Link와 UART20/VCOM1을 사용한다. NU54VDK는 온보드 CMSIS-DAP을 사용하며 BQ25186·VBAT_MON은 NU54VDK 회로에만 적용한다. 두 보드의 공통 빌드 매핑과 NU54VDK의 기존 업로드·주변장치 검증을 공개 범위의 근거로 삼는다. v0.8.0의 새 `standard`·`ble` 보안 기능과 TF-M 전송·보호 실기는 Nordic DK 한 대에서 수행했다. [SDK-W04 하드웨어 회귀](<../../04_검증 기록/evidence/sdk-w04-nrf54l15dk-runtime.json>) · [M34 저장소·PSA 범위](<../../01_아두이노 코어 설계/23_M34_저장소와_암호화_지원_및_검증.md>) · [M35 TF-M 범위](<../../01_아두이노 코어 설계/24_M35_TF-M_보안_영역_및_리소스_소유권.md>) · [M36 실기 마감](<../../04_검증 기록/evidence/m36-closure.json>)

TF-M 실기는 시험 키·카운터를 사용하는 Nordic DK 장치에 한정했다. 운영 키와 카운터의 승인, 배포 장치별 전환·복구 근거가 확보될 때까지 TF-M 프로파일은 개발용으로 분류한다. 호스트별 설치·갱신 결과와 장치 실기는 각각의 원장에서 확인할 수 있다. [정식 패키지 검증](RELEASE_CANDIDATE.md) · [v0.8.0 RC1 실기](RC1.md)

## M37 착수 시험

| 항목 | Nordic DK 합격 기준 |
| --- | --- |
| UART 보조 슬롯 | 유선 복구는 보조 슬롯의 이미지 범위에만 업로드를 허용한다. 범위를 벗어난 선언, 기본 슬롯 업로드와 UART 부팅 확정 요청을 거부한다. 정상 서명 이미지는 시험 부팅과 미확정 롤백을 통과한다. |
| Non-secure 쓰기 보호 | 본래 코드 영역과 Secure 이전 스테이징에 배정한 시험값을 각각 확인한다. Non-secure 쓰기 시도 뒤 시험값이 동일하고, 리셋 뒤 앱의 허용된 저장소 읽기가 계속 동작해야 한다. |
| 앱 데이터 | 기존 레이아웃의 `nucode/` 시험 레코드를 TF-M 기준판, 시험판, 확정 전 롤백 뒤 기준판, 기존 레이아웃 복귀에서 같은 길이와 값으로 읽는다. 원본 주소와 ZMS 호환 형식을 사용한다. 시험값은 삭제하고 재부팅 뒤 제거를 확인한다. |

Nordic DK에서 UART 거부 시험 7건을 통과했다. 서명 이미지 177,416바이트를 638,976바이트 보조 이미지 범위에 전송했고, 시험 부팅과 롤백을 확인했다. 두 보호 시험은 모두 쓰기 명령에서 fault가 발생했으며 비교 바이트가 그대로였다. ZMS 시험 레코드는 기존 레이아웃에서 쓴 시점부터 복귀까지 다섯 단계에서 동일했다. 삭제 후 재부팅에서 값이 비어 있는 것도 확인했다. [M37 착수 원장](<../../04_검증 기록/evidence/m37-nrf54l15dk-release-boundaries-runtime.json>)

## 공개 v0.7.0 레이아웃 전환

Nordic DK 한 대에서 공개 설치본의 `ble`과 개발용 `tfm_dfu_ble`의 Settings/ZMS 주소가 `0x174000–0x17d000`으로 같음을 확인했다. 서명 이미지 정상 설치와 불완전 설치 뒤 온보드 J-Link 복구에서 EEPROM, `nucode/` 시험 레코드, 같은 BLE L4 본딩이 유지됐다. [M37 전환·복구 원장](<../../04_검증 기록/evidence/m37-nrf54l15dk-public-070-relayout-runtime.json>)

전환 전 두 이미지의 BLE 본딩 형식 옵션을 대조한다. 첫 시험은 해당 옵션이 달라 기존 레코드 로드에 실패했으며, 원래 레코드를 복구하고 옵션을 맞춘 재시험은 통과했다. 저장 형식이나 주소가 달라지는 경로는 해당 조합에서 별도로 검증해야 한다. 승인 키·카운터와 복구 이미지 선택 절차는 별도 문서에 정리했다. [TF-M 출시 서명과 유선 복구](SIGNING_RECOVERY.md) · [M37 실행 계획](../../TODO_v0.8.0.md#m37에서-할-일)
