# 개발 인계

공개 stable은 **v0.7.0**이며 현재 개발은 **`Dev-0.8.0`**에서 진행합니다. `main`은 공개 Boards Manager 인덱스와 사용자 안내를 제공하고, `Release-0.7.0`은 0.7.0 배포 기준을 보관합니다. NCS 3.4.2와 보드별 업로드 설정은 설치 안내에서 확인하세요. [정식 설치 안내](05_릴리스/v0.7.0/README.md)

## 현재 상태

| 단계 | 확인한 결과 | 남은 작업 |
| --- | --- | --- |
| SDK-W01~W03 | SDK와 툴체인 고정, 공개 예제 204/204, 추가 빌드 8/8, Zephyr 시험 210/210, 대표 자원 비교. [빌드 기록](TODO_v0.7.0.md#sdk-w03--기존-전체-build자원-회귀) | 완료 |
| SDK-W04 | Nordic nRF54L15 DK 3대에서 기본 4개, 무선 16개, 서명 업데이트 3개 통과. [실기 원장](<04_검증 기록/evidence/sdk-w04-nrf54l15dk-runtime.json>), [시험별 UART 및 SWD 기록](https://github.com/EIDOSDATA/NU54VDK_Arduino_Core/blob/4c2400979576fc0d864fef2aabf47bb389c68e2a/00_Docs/04_%EA%B2%80%EC%A6%9D%20%EA%B8%B0%EB%A1%9D/evidence/sdk-w04-nrf54l15dk-evidence.zip) | 완료 |
| SDK-W05 | 공개 RC1의 세 OS 설치 CI 및 Windows 11·Ubuntu 26.04.1·macOS 27.2.1 실기 통과. [공개 자산과 CI](<04_검증 기록/evidence/sdk-w05-public-rc1.json>), [Windows 실기 기록](<04_검증 기록/evidence/sdk-w05-windows-public-rc1-runtime.json>), [Linux 실기 기록](<04_검증 기록/evidence/sdk-w05-linux-public-rc1-runtime.json>), [macOS 실기 기록](<04_검증 기록/evidence/sdk-w05-macos-public-rc1-runtime.json>) | 실물 호스트 3/3 완료 |
| SDK-W06 | 지원표와 릴리스 문서, 정식 후보 소스와 배포 자산 검증 및 세 OS 설치·Blink 빌드 통과. [정식 후보 검증 원장](<04_검증 기록/evidence/sdk-w06-v0.7.0-release-candidate.json>) | 정식 공개 및 Mac 설치 완료 |

## 다음 개발 작업

`Dev-0.8.0`의 M34는 NCS 3.4.2와 Nordic nRF54L15 DK 한 대의 검증 범위에서 완료했습니다. `standard`의 EEPROM·LittleFS 갱신 보존, 앱 저장소와 PSA·KMU, `ble`의 본딩과 저장소·PSA·KMU 공존, `secure_ble_dfu`의 서명 OTA 후 EEPROM·L4 본딩 보존을 확인했습니다. 두 보드의 구성 매핑과 물리 시험 범위는 지원표에서 확인할 수 있습니다. [M34 최종 지원표](<01_아두이노 코어 설계/23_M34_저장소와_암호화_지원_및_검증.md#m34-마감-판정>) · [마감 원장](<04_검증 기록/evidence/m34-closure.json>)

**M35 TF-M을 착수했습니다.** NCS 3.4.2의 Nordic DK `/ns` Hello World와 Secure Peripheral이 각각 sysbuild 및 실기에 통과했습니다. Hello World는 리셋 2회, Secure Peripheral은 전송 2회와 TIMER IRQ·신호 처리 4회를 확인했습니다. Secure와 Non-secure 이미지, 메모리·주변장치·IRQ 소유권 및 실기 기준은 설계 문서와 원장에 있습니다. [M35 설계](<01_아두이노 코어 설계/24_M35_TF-M_보안_영역_및_리소스_소유권.md>) · [실기 원장](<04_검증 기록/evidence/m35-tfm-ns-nrf54l15dk-runtime.json>)

Arduino 개발 Feature set `tfm_minimal`은 같은 Nordic DK에서 빌드·업로드, PSA 난수·HMAC 정상 호출, 키 정책 위반 거부 및 Non-secure panic 후 PSA 복원을 확인했습니다. 이전 휘발성 키는 재부팅 직후 조회가 거부됐습니다. [Arduino 실기 원장](<04_검증 기록/evidence/m35-tfm-arduino-ns-runtime.json>)

호출자 분리를 활성화한 Arduino `/ns`에서 두 사용자 스레드가 같은 PSA 키 ID를 제출했습니다. Nordic DK에서 소유자의 허용 연산과 타 호출자의 HMAC·삭제 거부를 확인했습니다. [호출자별 실기 원장](<04_검증 기록/evidence/m35-tfm-arduino-key-owners-runtime.json>)

Nordic DK의 Secure Peripheral에서 GPIO 마스크를 보정했습니다. Secure SPIM21·EasyDMA 소유권과 64바이트 SPI 디지털 신호 3/3을 확인했습니다. P1.13 전기적 입력에서는 Secure 버튼 IRQ와 Non-secure 신호 처리 2/2를 확인했습니다. 물리 스위치 조작과 외부 파형 계측은 미실행입니다. [주변장치 실기 원장](<04_검증 기록/evidence/m35-tfm-peripheral-ownership-runtime.json>)

**M36 결합 이미지와 미확정 롤백을 Nordic DK에서 검증했습니다.** 새 주소로 링크한 TF-M과 Non-secure 앱을 한 컨테이너로 서명했습니다. 기준판 `2.0.0+0`에서 시험판 `2.0.1+0`으로 올라간 뒤 확정 없이 리셋해 기준판으로 돌아왔습니다. 기존 Settings/ZMS 36 KiB의 Secure 스테이징 사본과 EEPROM·본딩 설정 레코드를 대조했습니다. [M36 설계](<01_아두이노 코어 설계/25_M36_Nordic_DK_메모리_레이아웃과_롤백.md>) · [실기 원장](<04_검증 기록/evidence/m36-nrf54l15dk-combined-runtime.json>)

**M36 시험 부팅과 롤백에서 LittleFS·기존 BLE 본딩을 확인했습니다.** 같은 DK에서 `2.1.0+0` → `2.1.1+0` → `2.1.0+0`을 부팅했습니다. 매 부팅에서 4,321바이트 파일과 32 KiB 볼륨의 해시가 일치했고, 기존 M34 본딩의 L4 암호화 연결에서 보호된 GATT 읽기가 성공했습니다. 시험 후 M34 펌웨어와 같은 본딩의 재연결도 확인했습니다. [LittleFS·본딩 실기 원장](<04_검증 기록/evidence/m36-nrf54l15dk-littlefs-bond-runtime.json>)

**M36 시험 부팅과 롤백에서 KMU 슬롯 128을 확인했습니다.** 같은 DK의 기존 `/cpuapp` 경로에서 한 번 만든 보호형 AES-128 키로 기준판 `2.2.0+0`, 시험판 `2.2.1+0`, 확정 전 롤백 후 기준판에서 같은 암호문을 복호화했습니다. 각 부팅에서 태그 변조를 거부했고 시험 키를 제거한 뒤 원래 펌웨어와 EEPROM을 복원했습니다. [KMU 실기 원장](<04_검증 기록/evidence/m36-nrf54l15dk-kmu-rollback-runtime.json>)

**M36 최초 레이아웃 전환의 전원 차단 복원을 확인했습니다.** 새 MCUboot와 새 이미지의 첫 두 섹터를 기록한 뒤 Nordic DK의 전원을 끊었습니다. 재인가 뒤 불완전한 이미지가 거부됐고, J-Link 복원 후 원래 M34 `1.0.1+1`의 확정 부팅, EEPROM과 기존 L4 본딩 재연결을 확인했습니다. [전원 차단과 복원 원장](<04_검증 기록/evidence/m36-nrf54l15dk-relayout-power-loss-runtime.json>)

**M36 Settings/ZMS 사본 기록 중 전원 차단 실기를 통과했습니다.** Nordic DK에서 첫 4 KiB를 쓴 뒤 전원을 끊었습니다. 재인가 후 MCUboot가 확정 기준판으로 자동 롤백했습니다. 유효 표식이 없는 부분 사본을 거부했고, 기존 EEPROM과 새 페어링 없는 L4 암호화 재연결을 확인했습니다. [사본 기록 실기 원장](<04_검증 기록/evidence/m36-nrf54l15dk-settings-copy-power-loss-runtime.json>)

**M36 Settings/ZMS 유효 표식 기록 직후 전원 차단 실기를 통과했습니다.** Nordic DK에서 전체 사본과 유효 표식을 쓴 뒤 전원을 끊었습니다. 재인가 후 기준판으로 자동 롤백해 완전한 사본을 인식했고, 기존 EEPROM과 같은 BLE L4 본딩을 확인했습니다. [유효 표식 기록 실기 원장](<04_검증 기록/evidence/m36-nrf54l15dk-settings-validity-power-loss-runtime.json>)

**M36 MCUboot offset swap 중 전원 차단 실기를 통과했습니다.** 섹터 8의 첫 복사와 상태 기록 뒤 전원을 끊었습니다. 재인가 후 MCUboot가 같은 섹터의 다음 단계에서 swap을 재개했고 서명 시험판을 정상 부팅했습니다. 기존 EEPROM과 BLE L4 본딩이 유지됐습니다. [MCUboot swap 전원 차단 원장](<04_검증 기록/evidence/m36-nrf54l15dk-mcuboot-swap-power-loss-runtime.json>)

**M36 MCUboot 시험판 부팅 확정 직후 전원 차단을 통과했습니다.** Secure 시험 서비스가 기본 슬롯의 `image_ok=0x01`을 기록한 뒤 DK 전원을 끊었습니다. 재인가 후 같은 `2.6.1+0`이 롤백 없이 부팅했고, 기존 EEPROM과 BLE L4 본딩을 확인했습니다. [부팅 확정 전원 차단 실기 원장](<04_검증 기록/evidence/m36-nrf54l15dk-mcuboot-confirm-power-loss-runtime.json>)

**M36 새 TF-M 레이아웃의 BLE 서명 업데이트 실기를 통과했습니다.** 기존 L4 본딩의 실기 GATT로 보조 슬롯에 전송한 서명 변조본을 MCUboot가 거부했습니다. 16 KiB 시점에 연결을 끊은 뒤 오프셋 0부터 정상 이미지를 다시 보내 시험판이 부팅했고, 기존 EEPROM과 BLE 본딩을 확인했습니다. [BLE 서명 업데이트 실기 원장](<04_검증 기록/evidence/m36-nrf54l15dk-ble-signed-update-runtime.json>)

**M36 새 TF-M 레이아웃의 UART 서명 업데이트 실기를 통과했습니다.** UART20/VCOM1로 전송한 서명 변조본의 시험 부팅 요청을 MCUboot가 거부했습니다. 16 KiB 시점에 UART를 닫은 뒤 오프셋 0부터 정상 이미지를 다시 보내 시험 부팅, 기존 EEPROM과 새 페어링 없는 BLE L4 재연결을 확인했습니다. [UART 서명 업데이트 실기 원장](<04_검증 기록/evidence/m36-nrf54l15dk-uart-signed-update-runtime.json>)

**M36 새 TF-M 레이아웃의 외장 SPI NOR 서명 업데이트 실기를 통과했습니다.** Nordic DK의 MX25R6435F 보조 슬롯에서 서명 변조본을 거부하고, J-Link 전송을 16 KiB에서 중단한 뒤 오프셋 0부터 정상 이미지를 다시 보내 시험 부팅과 확정 전 롤백을 확인했습니다. 기존 EEPROM과 L4 본딩도 유지됐습니다. [외장 SPI NOR 실기 원장](<04_검증 기록/evidence/m36-nrf54l15dk-external-signed-update-runtime.json>)

**M36 Arduino Feature set 통합.** Standard 기본값과 별도로 BLE·UART·외장 SPI NOR 개발용 프로파일을 선택할 수 있습니다. 동일 Blink의 Flash·RAM과 DK 설치·부팅을 대조했습니다. [Feature set 실기 원장](<04_검증 기록/evidence/m36-nrf54l15dk-feature-sets-runtime.json>)

**M36 통합 Feature set의 서명 전송 실기 3/3을 통과했습니다.** 같은 Nordic DK에서 BLE GATT, UART20 직렬 복구, 외장 SPI NOR를 통해 각 Feature set의 서명 시험판을 보냈습니다. 각 경로에서 MCUboot 시험 부팅과 미확정 롤백, 기존 EEPROM과 본딩 레코드 유지를 확인했습니다. BLE 프로파일은 세 부팅에서 기존 L4 본딩으로 보호된 GATT 읽기도 통과했습니다. [전송·롤백 실기 원장](<04_검증 기록/evidence/m36-nrf54l15dk-feature-sets-transfer-runtime.json>)

**통합 BLE Feature set의 MCUboot swap 전원 차단을 추가 검증했습니다.** Nordic DK에서 섹터 45의 두 번째 복사와 상태 기록 뒤 모든 전원을 끊었습니다. 재인가 뒤 섹터 45의 기준판 백업이 유지되고 섹터 46부터 교환이 진행돼 서명 시험판이 부팅했습니다. EEPROM과 같은 BLE L4 본딩을 확인했습니다. [추가 전원 차단 실기 원장](<04_검증 기록/evidence/m36-nrf54l15dk-feature-set-swap-second-phase-power-loss-runtime.json>)

**통합 Feature set의 기본 구성에서는 KMU 슬롯 128 재배정이 필요하지 않습니다.** BLE·UART·외장 SPI NOR의 Blink 빌드 3/3에서 이전 DK 실기 이미지와 같은 Secure KMU 접근 정책과 SICR 비중첩을 확인했습니다. DK에서 같은 보호형 AES-128 키의 복호화와 변조 태그 거부는 앞선 시험 부팅·롤백 실기에서 확인했습니다. 이번 배정 검토에서는 키 이전과 복호화를 다시 실행하지 않았습니다. [통합 프로파일 KMU 배정 원장](<04_검증 기록/evidence/m36-nrf54l15dk-feature-sets-kmu-slot-audit.json>)

**M36 개발 기준선과 공개 전 검증 범위를 대조했습니다.** Nordic DK에서 다른 서명 키와 낮은 보안 카운터를 거부했습니다. 통합 BLE 미확정 시험판을 실행한 상태에서 모든 전원을 끊었고, 재인가 뒤 확정 기준판으로 자동 롤백해 기존 EEPROM과 L4 본딩을 확인했습니다. 공개할 레이아웃의 저장소 전환, Non-secure 쓰기 보호, UART 쓰기 범위와 보안 카운터 운영은 후보 검증에 포함합니다. [M36 마감 원장](<04_검증 기록/evidence/m36-closure.json>)

카운터 설정 변경 뒤 UART와 외장 SPI NOR의 시험 부팅·롤백에서도 EEPROM과 본딩 레코드가 유지됐습니다. KMU 시험에서는 TF-M 기준판·시험판·롤백 후 기준판 모두 같은 슬롯 128 암호문을 복호화했고, AAD와 태그 변조를 각각 거부했습니다. 시험 키를 정리한 뒤 원래 펌웨어 영역의 해시와 EEPROM 응답을 대조하고 기존 본딩으로 재연결했습니다. [M36 마감 원장](<04_검증 기록/evidence/m36-closure.json>)

**M37 Nordic DK 착수 검증을 완료했습니다.** DK에서 UART 보조 슬롯 업로드와 시험 요청을 검증했고, Non-secure 코드와 Secure 스테이징의 시험값에 대한 쓰기 거부를 확인했습니다. `nucode/` 시험 레코드는 기존 ZMS 주소에서 TF-M 시험 부팅 및 롤백 뒤에도 읽었습니다. 시험 레코드를 정리한 뒤 원래 펌웨어와 EEPROM·기존 BLE 본딩을 확인했습니다. [M37 착수 원장](<04_검증 기록/evidence/m37-nrf54l15dk-release-boundaries-runtime.json>)

**공개 v0.7.0의 `ble`에서 개발용 `tfm_dfu_ble`로 처음 전환하는 경로를 Nordic DK에서 확인했습니다.** 불완전 설치에서 MCUboot가 부팅을 거부했습니다. 온보드 J-Link로 전환 전 펌웨어를 복원했고, 정상 서명 이미지도 설치해 확정 부팅을 확인했습니다. 두 경로에서 EEPROM 1 KiB와 앱 시험값, 같은 BLE L4 본딩을 확인했습니다. 시험값을 삭제하고 다시 부팅했으며, DK는 확정된 TF-M 시험 이미지를 실행 중입니다. [M37 전환·복구 원장](<04_검증 기록/evidence/m37-nrf54l15dk-public-070-relayout-runtime.json>)

**M37 키 교체와 카운터 검증을 통과했습니다.** Nordic DK에서 시험 키 A·카운터 1 기준판을 B·카운터 2로 교체했습니다. 미승인 키 C, 이전 키 A, 승인 키 B의 낮은 카운터 이미지는 모두 거부됐습니다. B의 같은 카운터 시험판은 부팅과 미확정 롤백을 통과했습니다. 기본 슬롯 손상 상태에서 같은 B 이미지로 J-Link 복구를 마쳤으며, DK는 B·카운터 2 확정판을 실행 중입니다. 이 DK의 후속 TF-M 서명 업데이트는 시험 승인 키와 현재 카운터를 대조하세요. [M37 서명·복구 실기 원장](<04_검증 기록/evidence/m37-nrf54l15dk-signing-rotation-recovery-runtime.json>) · [TF-M 출시 서명과 유선 복구](<05_릴리스/v0.8.0/SIGNING_RECOVERY.md>)

**v0.8.0 RC1 비공개 후보를 만들고 설치·실기 회귀를 확인했습니다.** 실제 Mac에서 신규 설치와 공개 v0.7.0 갱신, IDE와 205개 예제 발견, Nordic DK의 Blink·SerialEcho·Settings·PSA 및 TF-M BLE 전송·롤백·J-Link 복구를 확인했습니다. DK는 RC1의 시험 키 B·카운터 2 확정판을 실행 중입니다. 플랫폼별 호스트 검사와 공개 승인 범위는 후보 문서와 원장을 따릅니다. [v0.8.0 RC1 후보 검증](<05_릴리스/v0.8.0/RC1.md>) · [RC1 패키지·실기 원장](<04_검증 기록/evidence/m37-v0.8.0-rc1-package-and-runtime.json>)

**v0.8.0 지원 범위를 확정했습니다.** 공통 공개 지원은 10개이며 Standard가 기본값입니다. 실험용은 2개, Nordic DK 개발용 TF-M은 4개입니다. 새 보안 기능의 장치 실기는 Nordic DK에서 확인했습니다. [공개 지원표](<05_릴리스/v0.8.0/SUPPORT_MATRIX.md>)

정식 ZIP·인덱스·매니페스트는 RC1 소스 `6b86f242e8bf54d7641d8fdaee75775c1732502f`에서 생성했습니다. Windows·Ubuntu·macOS CI 3/3과 실제 Mac에서 신규 설치, 공개 v0.7.0 갱신, 대표 예제 빌드가 통과했습니다. 정식 공개 승인 뒤 Release 자산을 올리고 다운로드 해시를 대조한 다음 stable 인덱스를 반영합니다. [정식 배포 후보](<05_릴리스/v0.8.0/RELEASE_CANDIDATE.md>) · [M37 실행 계획](TODO_v0.8.0.md#m37에서-할-일)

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
