# 0.9.0 RC1 보드·무선 역할·디버거 지원표

두 보드는 NCS 3.4.2와 Arduino 보드 메뉴 **NU54VDK (nRF54L15, Zephyr)**를 공유한다. **Tools → Feature set**의 기본값은 **Standard peripherals**다. RC1은 기존 16개 구성에 개발용 OpenThread 역할 2개를 더한다. 공개 Boards Manager의 현재 지원판은 0.8.1이다. [보드 메뉴](../../../boards.txt) · [SDK 고정 정보](../../../tools/ci/ncs-3.4.2.lock.json) · [0.8.1 공개판](../v0.8.1/README.md)

표의 **지원**은 지정한 예제·역할의 제공 범위다. **실기**는 해당 보드와 소프트웨어에서 직접 관측한 결과다. 무선 표는 M38의 두 보드 메뉴 빌드와 M39·M40의 Nordic DK 실기, RC1의 프로파일 전환과 대표 예제 빌드를 기준으로 한다. 디버거 표에는 RC1 이후 정식 번호 후보의 Ozone 평가 범위를 함께 적었다. [RC1 설치·회귀](RC1.md) · [정식 번호 후보](README.md)

## 무선 Feature set

| Feature set | Nordic nRF54L15 DK | NU54VDK | 사용 역할과 확인 범위 |
| --- | --- | --- | --- |
| `ble` | 지원 · M38 빌드 | 지원 · M38 빌드 | BLE 주변 장치 `NUSPeripheral`과 NUS 중앙 장치. 본딩·저장소·암호 공존은 0.8.0의 Nordic DK 실기다. |
| `radio_ieee802154` | 지원 · M39 실기 | 지원 · M38 빌드 | 송신·수신. 두 DK의 역할을 바꾸며 양방향 페이로드·ACK, 채널·PAN·단축 주소 불일치 필터, NO_ACK 후 정지·재시작을 확인했다. |
| `radio_esb` | 지원 · M39 실기 | 지원 · M38 빌드 | PTX 송신기와 PRX 수신기. DK 두 대에서 역할 교대, 파이프 0·1과 채널 필터, 최초 포함 4회 전송 실패 후 재시작·ACK 복원을 확인했다. |
| `coexistence_ble_154` | 지원 · M39 실기 | 지원 · M38 빌드 | 한 DK는 802.15.4 수신기 겸 BLE NUS 주변 장치, 다른 DK는 802.15.4 송신기, Mac은 BLE 중앙 장치다. |
| `coexistence_ble_esb` | 실험용 · M39 실기 | 실험용 · M38 빌드 | 한 DK는 ESB PRX 겸 BLE NUS 주변 장치, 다른 DK는 단독 PTX, Mac은 BLE 중앙 장치다. BLE와 PTX를 같은 보드에서 실행하는 역할은 미검증이다. |
| `coexistence_ble_mesh` | 지원 · M38 빌드 | 지원 · M38 빌드 | BLE NUS와 Mesh를 겸하는 노드, Mesh 프로비저너·상대 노드, BLE NUS 중앙 장치. 지정 조합의 이전 실기 범위는 SDK-W04를 따른다. |
| `external_coexistence` | 지원 · M38 빌드 | 지원 · M38 빌드 | `RadioCoexistenceOneWire`의 BLE 광고와 1-wire grant 모의 신호. 지정 핀·결선이 필요하며, M38은 이 예제를 링크했다. 외부 무선 장치와의 상호운용은 이번 실기 범위 밖이다. |
| `openthread_ftd` | 개발용 · M40 실기 | 개발용 · 실물 미실행 | FTD 부모가 새 망을 만들고 단일 라우터인 `leader`가 된다. 수면형 자식과 Mesh-Local IPv6/UDP를 교환한다. |
| `openthread_mtd` | 개발용 · M40 실기 | 개발용 · 실물 미실행 | 로컬 UART로 부모의 운영 데이터셋을 한 번 전달하고 `child` 가입, 유휴 시 데이터 폴, 하향 UDP 수신을 확인했다. |

- **M38 빌드.** CMSIS-DAP과 DK J-Link 메뉴에서 각각 같은 11개 스케치·프로파일 조합을 빌드해 Flash·RAM과 HEX가 일치했다. 같은 Blink로 Standard → ESB → Standard 전환 시 캐시 분리와 복귀를 확인했다. [스케치별 빌드 원장](<../../04_검증 기록/evidence/m38-radio-builds-ncs342.json>)
- **M39 공존 실기.** 두 공존 구성에서 각각 DK 간 프레임·ACK 3개와 Mac의 NUS 쓰기·알림 7쌍을 대조했다. 무선 수신을 정지한 동안 BLE 응답이 왔고 재시작 뒤 다음 무선 프레임이 도착했다. NU54VDK는 이 시험에 연결하지 않았다. [4개 구성의 실제 송수신 기록](<../../04_검증 기록/evidence/m39-ncs342-radio-two-dk.json>) · [예제별 역할과 상대 장치](../../../libraries/EXAMPLES.md)
- **M40 Thread 실기.** Nordic DK 두 대에서 최초 가입, 링크 단절·복귀, 자식 재부팅, 부모 재부팅 후 각각 양방향 UDP 본문을 확인했다. 실기 이미지는 기존 데이터를 보호하도록 시험 전용 Settings 영역을 썼다. 일반 메뉴의 `BareMinimum`은 기본 Settings로 FTD·MTD 각각 빌드했다. 두 역할 모두 UART20을 Thread 셸에 사용하며 일반 설정의 PSA 영속 키 저장에는 준비된 장치 HUK가 필요하다. MeshCoP 무선 커미셔닝, Border Router 외부망, 소비 전류는 미검증이다. [이미지·역할·재가입 원장](<../../04_검증 기록/evidence/m40-ncs342-thread-two-dk.json>) · [실기 조건](../../../tests/hil/nu54dk/m40/README.md)

## 주변장치·저장소·서명 업데이트 Feature set

아래의 보안·업데이트 장치 결과는 0.8.0의 M34~M37에서 확인했다. 0.8.1은 기존 Feature set을 유지하면서 업로드 대상 선택을 개선했다. [0.8.0 보드별 증거와 제약](../v0.8.0/SUPPORT_MATRIX.md) · [0.8.1 변경 사항](../v0.8.1/RELEASE_NOTES.md)

| Feature set | Nordic nRF54L15 DK | NU54VDK | 사용 역할과 조건 |
| --- | --- | --- | --- |
| `standard` | 기본 지원 · M38 빌드, IDE 디버거 실기 | 기본 지원 · M38 Blink 빌드 | GPIO·UART·Analog·EEPROM·LittleFS. PSA·KMU·앱 저장소는 사용한 라이브러리에 따라 구성한다. 무선 기능은 기본 Blink에서 꺼져 있다. |
| `adaptive` | 실험용 | 실험용 | 스케치가 포함한 라이브러리에 따라 기능을 선택한다. SettingsStorage·EEPROM·LittleFS 빌드가 범위에 포함되며 `NUCODE_Crypto`는 지원 제외다. |
| `secure_ble_dfu` | 지원 | 지원 | 기존 MCUboot 레이아웃의 BLE 서명 업데이트 수신기. M34에서 Nordic DK의 업데이트 후 EEPROM과 기존 BLE 본딩 유지를 확인했다. |
| `tfm_minimal` | 개발용 | 지원 제외 | TF-M Secure 서비스와 Arduino Non-secure 호출자. M35에서 호출자 간 키 소유권, Non-secure 장애 후 보안 서비스 복원을 확인했다. |
| `tfm_dfu_ble` | 개발용 | 지원 제외 | 새 TF-M 레이아웃의 BLE 서명 이미지 수신기. Nordic DK에서 시험 부팅·확정 전 롤백과 유선 복구를 확인했다. |
| `tfm_dfu_uart` | 개발용 | 지원 제외 | UART20/VCOM1 서명 이미지 수신기. MCUboot 보조 슬롯 쓰기 범위, 시험 부팅·롤백을 확인했다. |
| `tfm_dfu_spi_nor` | 개발용 | 지원 제외 | DK의 MX25R6435F 외장 SPI NOR에 서명 이미지를 스테이징하는 수신기. 시험에 사용한 전송 경로와 부품을 전제로 한다. |
| `fabric` | 지원 | 지원 | 지정 주변장치·핀 조합. DAP UART를 분리하는 구성이다. |
| `ble_audio_io` | 지원 | 지원 | 지정 결선의 외부 오디오 I/O 예제. DAP UART 분리가 필요하며 외부 장비별 상호운용은 각각의 예제 기록을 따른다. |

NU54VDK 회로의 BQ25186과 VBAT_MON은 Nordic DK의 지원 범위에서 제외한다. TF-M 서명 업데이트의 기존 실기는 Nordic DK용 시험 키와 보안 카운터를 사용했다. [SDK-W04 보드 회귀](<../../04_검증 기록/evidence/sdk-w04-nrf54l15dk-runtime.json>) · [서명·복구 운용 조건](../v0.8.0/SIGNING_RECOVERY.md)

## Tools → Debugger

**공개 RC3 시험 대상은 Nordic nRF54L15 DK다.** NU54VDK 실물 검증은 사용자 요청으로 보류했다. 정식 번호 후보 `47a0b54e`에서는 [설치·갱신과 Blink 빌드](README.md)를 확인했다. 아래 실기는 각 항목에 명시한 버전에서 수행했다. [RC3 설치 안내](RC3.md) · [공개 원장](<../../04_검증 기록/evidence/m41-v090-rc3-publication.json>)

| 디버거와 확인 항목 | Nordic nRF54L15 DK · 온보드 J-Link | NU54VDK · 온보드 CMSIS-DAP |
| --- | --- | --- |
| **Arduino IDE (default)** | Windows 11 공개 RC3에서 업로드한 원본 Blink의 86행(PC `0x0000BE32`), 변수·스택·한 줄 실행·재개·LED0 점멸과 프로브 반환을 확인했다. 다른 경로의 사본에 건 중단점은 적중하지 않았다. [Windows 실기](<../../04_검증 기록/evidence/m41-v090-rc3-arduino-debug-windows11.json>) macOS의 IDE 2.3.11, Standard Blink 실기. 연결된 DK 두 대 중 한 대를 골라 86행 `writeBuiltinLed(bool)`의 하드웨어 중단점(PC `0xbe32`), 변수·호출 스택, 한 줄 실행·재개, 종료 후 LED0 전환(중앙값 250.54 ms)과 프로브 반환을 확인했다. | SDK pyOCD 경로와 보드별 ELF 선택은 호스트 모의 시험. NU54VDK 실물 중단점·재개는 미실행이다. |
| **Open in Ozone** · IDE 실행기 | macOS IDE에서 별칭으로 DK를 골라 선택한 J-Link와 마지막 업로드 ELF를 전달한다. | 보드별 ELF 선택과 로컬 pyOCD GDB 서버 연결 설정은 호스트 모의 시험 통과. |
| **Ozone 3.52a** · 보드 연결과 하드웨어 중단점 | 이전 후보 `bd7805c0` 설치본의 도입 평가에서 프로젝트 편집·재플래싱 없이 연결했다. `writeBuiltinLed(bool)`의 하드웨어 중단점에서 PC·명령을 ELF와 대조했고, 재개 후 사용자가 LED0 점멸을 육안으로 확인했다. GPIO 출력 전환 간격의 중앙값은 250.515 ms였다. [실기 원장](<../../04_검증 기록/evidence/m41-v090-ozone-fixed-runtime.json>) | 실물 미실행 |

Windows 11의 공개 RC2에서 기본 런처가 `_socket` 모듈을 읽지 못했다. 디버그 빌드 경로를 Boards Manager의 Python으로 임시 연결한 뒤 Arduino에서 Ozone 3.50a를 열었다. Windows에서 한 번 업로드한 Standard Blink의 하드웨어 중단점(86행, PC `0xBE32`)과 재개를 확인했다. 사용자가 재개 후 LED0 점멸을 육안으로 확인했다. [Windows 11 실기 원장](<../../04_검증 기록/evidence/m41-v090-ozone-windows11-runtime.json>)

Ubuntu 26.04.1 LTS의 공개 RC2에서 SDK Python이 `libpython3.12.so.1.0`을 불러오지 못했다. 스케치의 임시 Python 실행기를 사용해 Arduino에서 창을 열었다. Ozone 3.40i는 대상 연결에 실패했고, Ozone 3.52a에서는 같은 업로드 ELF로 `Blink.ino` 86행 `writeBuiltinLed(bool)`의 하드웨어 중단점(PC `0x0000BE34`)과 재개를 확인했다. 사용자가 LED0 점멸을 육안으로 확인했다. [Ubuntu 실기 원장](<../../04_검증 기록/evidence/m41-v090-ozone-ubuntu-runtime.json>)

개발 브랜치 `6d0881d3`의 디버거 실행기는 Boards Manager Python을 설치 위치에서 직접 호출한다. Ubuntu의 시험 설치본에서 임시 Python 설정 없이 **Start Debugging**으로 Ozone 3.52a를 열어 같은 시험 DK에서 86행의 하드웨어 중단점과 재개를 확인했다. [Ubuntu 수정본 실기 원장](<../../04_검증 기록/evidence/m41-v090-ozone-launcher-fix-ubuntu.json>)

**Windows 11 · Nordic DK · 로컬 `0.9.0-rc.3` · PASS.** 첫 **Start Debugging**에서 임시 Python 설정 없이 Boards Manager의 `python.exe`로 Ozone 3.50a를 열었다. Standard Blink를 한 번 업로드한 뒤 `Blink.ino` 86행의 하드웨어 중단점에서 두 차례 정지(PC `0x0000BE32`)하고 재개했다. 두 번째 재개 후 사용자가 LED0 재점멸을 육안으로 확인했고 Ozone을 종료했다. [Windows 11 수정본 실기 원장](<../../04_검증 기록/evidence/m41-v090-ozone-launcher-fix-windows11.json>)

Windows의 공개 RC3에서 `gdb-server` 탭의 한글이 깨졌다. `47a0b54e`에서 실행기의 UTF-8 초기화를 수정하고 두 디버거의 출력 바이트를 검증했다. Windows 11의 Arduino IDE 2.3.11에서 0.9.0 후보로 보드 선택 안내와 `E_DEBUG_IMAGE`의 한글·체크 표시(✓)를 확인했다. 이 시험에서는 업로드나 중단점 시험을 반복하지 않았다. [Windows IDE 한글 표시 검증](<../../04_검증 기록/evidence/m41-v090-47a0b54e-ide-utf8-windows11.json>) · [출력 바이트 검증](<../../04_검증 기록/evidence/m41-v090-debug-console-utf8-windows11.json>)

**Ubuntu 26.04.1 LTS · 공개 RC3.** 공개 인덱스에서 RC3를 신규 설치하고 Standard Blink를 Nordic DK(3094)에 한 번 업로드했다. Arduino IDE 기본 디버거에서 86행 하드웨어 중단점(PC `0x0000BE32`), 변수·호출 스택, Step Over와 재개를 확인했다. 같은 ELF를 Ozone 3.52a에서 열어 86행 중단점(PC `0x0000BE34`)부터 실행을 재개했고 사용자가 LED0 재점멸을 확인했다. 두 디버거는 Boards Manager Python을 설치 위치에서 직접 실행했고, 종료 후 각각 프로브 잠금 반환을 확인했다. [Ubuntu 공개 RC3 실기](<../../04_검증 기록/evidence/m41-v090-rc3-debug-ubuntu.json>)

**macOS 27.2.1 arm64 · 공개 RC3.** Nordic DK(3094)의 Standard Blink를 한 번 업로드했다. Arduino IDE 2.3.11은 원본 86행(PC `0x0000BE32`)에서 `high=true`와 `writeBuiltinLed → loop → main`을 표시했다. Step Over 후 `wiring_digital.cpp:1084`(PC `0x0000F10E`)에서 재개했다. Ozone 3.52a는 같은 ELF의 86행(PC `0x0000BE34`)에서 두 차례 정지했다. 사용자가 두 번째 재개 후 LED0 점멸을 확인했다. 두 디버거 모두 설치된 Python을 직접 실행했고 종료 후 각각 프로브 잠금을 반환했다. [macOS 공개 RC3 실기](<../../04_검증 기록/evidence/m41-v090-rc3-debug-macos.json>)

두 디버거는 선택한 보드에 마지막으로 업로드한 ELF를 사용한다. Ozone 자체는 사용자가 별도 설치한다. 학습·도입 평가와 회사 제품의 출시 검수에는 각 용도에 맞는 사용권 조건이 적용된다. [Arduino IDE 실기 원장](<../../04_검증 기록/evidence/v090-arduino-native-debug.json>) · [기존 Ozone 실행기 시험](<../../04_검증 기록/evidence/v090-ozone-optional.json>) · [설치·사용 조건](<../../02_빌드 설계/05_업로드와_디버그.md#ozone에서-열기>)
