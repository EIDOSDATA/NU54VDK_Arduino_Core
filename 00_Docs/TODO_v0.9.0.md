# v0.9.0 무선·네트워크 개발 계획

**목표**는 기존 Arduino IEEE 802.15.4·ESB 예제의 사용 범위를 넓히고, OpenThread에서 실제 상대와 네트워크에 가입해 IPv6/UDP 데이터를 주고받을 수 있는 구성을 제공하는 것이다. 공개 지원판은 0.8.1이다. `Dev-0.9.0`에서 `main`의 `cb1e31d6`을 기준으로 M38의 예제·자원 대조와 두 보드의 대표 빌드를 시작했다. SDK는 NCS 3.4.2, 보드 정의는 `fe65f2f0`이다. [SDK 고정 정보](../tools/ci/ncs-3.4.2.lock.json) · [제품 로드맵](<01_아두이노 코어 설계/02_구현_로드맵.md#후속-버전의-착수와-인계>)

## v0.8.0에서 이어받는 기능

| 사용 경로 | 공개판에서 가능한 일 | v0.9.0에서 확인할 차이 |
| --- | --- | --- |
| BLE·Mesh | BLE 연결·본딩 및 지정한 BLE+Mesh 역할 | 변경한 무선 프로파일이 기존 연결과 서비스에 미치는 영향 |
| 단독 IEEE 802.15.4·ESB | `Radio154Transmitter`와 `Radio154Receiver`, `EsbPtx`와 `EsbPrx`로 짝을 이뤄 송수신 | 채널·주소·페이로드·ACK/재시도와 중단·재개 중 기존 API가 다루는 범위, 추가할 예제·진단과 실측 근거 |
| BLE와 다른 무선의 공존 | BLE+802.15.4는 지정 조합을 공개 지원한다. BLE+ESB는 실험용이다. 외부 1-wire는 지정 결선과 예제에 한한다. | 바뀐 역할·부하에서 양쪽 서비스 진행, 손실·지연과 종료 후 자원 반환 |
| OpenThread | 이전 NCS 3.4.0에서 CLI를 빌드한 기록이 있다. | NCS 3.4.2에서 두 Nordic DK의 역할, 가입, 실제 UDP, 재부팅 복구를 확인 |

기존 근거에는 역할·보드 수·SDK 버전이 붙어 있다. 0.8.0에서 확인한 두 보드의 기준선은 당시 지원표에서, 예제별 상대 장치는 예제 목록에서 확인한다. [v0.8.0 지원표](05_릴리스/v0.8.0/SUPPORT_MATRIX.md) · [공개 예제와 역할](../libraries/EXAMPLES.md) · [SDK 3.4.2 장치 회귀](<04_검증 기록/evidence/sdk-w04-nrf54l15dk-runtime.json>) · [M17 Thread 빌드 기록](../coverage/ncs-v3.4.0/records/nrf.openthread-cli.json)

## M38 착수 범위와 합격 기준

NCS 3.4.2 예제 9개를 Arduino 역할과 대조했고, 단독·BLE 공존 구성의 자원 소유권과 충돌 진단을 확인했다. 기본 Feature set은 **Standard peripherals**다. 기존 메뉴와 라이브러리 설정으로 대표 빌드와 메모리·캐시 합격 기준을 충족했다. [SDK 예제 대조](<02_빌드 설계/M38_무선_예제_대조.md>) · [무선 자원·반환·충돌 기준](<02_빌드 설계/M38_무선_자원과_공존.md>)

| 순서 | 작업 | 완료를 판정할 근거 |
| --- | --- | --- |
| 1. SDK 예제 대조 | 고정 SDK의 `nrf/samples` 아래 `esb/esb_ptx`·`esb/esb_prx`, 두 역할의 `_ble` 변형, `esb/esb_monitor`, `peripheral/802154_phy_test`·`802154_sniffer`, `mpsl/timeslot`과 `peripheral/radio_test`에서 시작한다. | 예제별 대상 보드·역할·상대 장치·설정을 읽고, 기존 Arduino 예제, 추가할 예제, 직접 SDK 경로 또는 보류 사유를 기록한다. 시험·진단 예제의 용도를 구분한다. |
| 2. 무선 자원과 구성 선택 | 기존 `radio_ieee802154`·`radio_esb`와 지정 공존 구성을 대조한다. RADIO, 고주파 클록, MPSL 타임슬롯을 누가 확보하고 언제 반환하는지 역할별로 정한다. | 사용 가능한 조합, 충돌을 거부하는 위치, 중단·오류 시 정리 경로가 정리되고 공개 API·예제에서 설정과 실패 원인을 확인할 수 있다. 기존 메뉴로 표현되는 구성은 그 메뉴를 재사용한다. |
| 3. 대표 빌드와 메모리 | 기본 Blink와 역할별 대표 예제를 같은 SDK에서 빌드한다. 두 보드의 공통 FQBN과 보드별 차이를 기록한다. | 허용 조합은 빌드되고 지원 밖 조합은 예상 사유로 거부된다. 프로파일을 바꿨다가 돌아와도 다른 구성의 캐시를 쓰지 않는다. 실제 Kconfig와 Flash·RAM을 v0.8.0의 같은 스케치·구성에 대조해 기본 빌드에 추가된 비용을 확인한다. |

구성과 빌드는 [메뉴 정의](../boards.txt), [IEEE 802.15.4 라이브러리 설정](../libraries/NUCODE_Radio_IEEE802154/zephyr/feature.yml), [ESB 라이브러리 설정](../libraries/NUCODE_Radio_ESB/zephyr/feature.yml), [공존 라이브러리 설정](../libraries/NUCODE_Radio_Coexistence/zephyr/feature.yml)을 기준으로 한다. M39의 Nordic DK 두 대와 Mac 실기 결과는 아래에 기록했다.

## 두 보드의 빌드 결과

NU54VDK는 CMSIS-DAP 메뉴(`upload_probe=pyocd`), Nordic nRF54L15 DK는 온보드 J-Link 메뉴(`upload_probe=dk_jlink`)로 각각 컴파일했다. 두 보드의 Arduino FQBN은 `nucode:zephyr:nu54dk`, Zephyr 타깃은 `nrf54l15dk/nrf54l15/cpuapp/nu54dk`다. 두 메뉴에서 각 행의 Flash·RAM과 HEX가 일치해 한 표로 표시했다. SDK 예제 9개는 소스를 대조했고, 아래 수치는 동봉된 Arduino 스케치를 각각 링크한 결과다.

| Feature set | Arduino 예제 | Flash (B) | RAM (B) |
| --- | --- | ---: | ---: |
| `standard` | Blink | 81,868 | 29,443 |
| `radio_esb` | Blink | 57,852 | 26,289 |
| `radio_ieee802154` | Radio154Transmitter | 97,462 | 38,752 |
| `radio_ieee802154` | Radio154Receiver | 97,158 | 38,748 |
| `radio_esb` | EsbPtx | 66,920 | 27,880 |
| `radio_esb` | EsbPrx | 66,876 | 27,876 |
| `ble` | NUSPeripheral | 348,508 | 138,935 |
| `coexistence_ble_154` | Ble154Coexistence | 358,455 | 143,605 |
| `coexistence_ble_esb` | BleEsbCoexistence | 337,600 | 135,856 |
| `coexistence_ble_mesh` | BleMeshCoexistence | 424,316 | 170,442 |
| `external_coexistence` | RadioCoexistenceOneWire | 327,888 | 134,037 |

Flash는 ELF의 text+data, RAM은 data+bss다. Apple Silicon Mac에서 Arduino CLI 1.6.0·NCS 3.4.2로 측정했다. 공개 0.8.0 설치본의 같은 스케치·프로파일 11개를 다시 빌드해 대조했고 메모리 차이는 모두 0 B였다. Kconfig 전체 파일은 설치 경로와 체크아웃 경로가 주석에 기록돼 해시가 다르다. 그 경로만 통일하면 파일 내용이 일치한다. 무선 라이브러리를 사용하지 않는 ESB 메뉴의 Blink는 프로파일 전환용 대조군이다. 실제 ESB 라이브러리를 포함한 메모리는 `EsbPtx`·`EsbPrx` 행에서 확인한다.

각 보드 메뉴에서 같은 Blink와 같은 빌드 디렉터리로 기본 → ESB → 기본 순서로 실행했다. 첫 두 빌드는 다른 캐시 키와 Kconfig를 사용했고, 세 번째는 원래 키의 캐시를 재사용해 처음과 같은 HEX를 생성했다. Standard의 Kconfig에서 BLE·802.15.4·ESB는 활성화되지 않았다. Standard에서 802.15.4 수신기를, BLE+802.15.4에서 ESB 수신기를 선택한 네 번의 빌드는 모두 오류 코드 `E_FEATURE_PROFILE`과 충돌한 라이브러리·선택한 프로파일을 보고했다. 행별 명령 인자·진단·해시와 비교 결과는 검증 원장에 있다. [빌드 검증 원장](<04_검증 기록/evidence/m38-radio-builds-ncs342.json>)

재현할 때는 `NUCODE_NCS_ROOT`와 `NUCODE_TOOLCHAIN_ROOT`를 고정 SDK와 호스트 도구 체인으로 지정하고, `NUCODE_BUILD_CACHE_ROOT`에 새 디렉터리를 사용한다. Arduino CLI가 개발 체크아웃을 찾도록 설정한다. 아래의 마지막 인자는 예제 폴더다. 두 번째 보드는 같은 명령에서 `pyocd`를 `dk_jlink`로 바꾼다.

```sh
arduino-cli compile --fqbn nucode:zephyr:nu54dk:upload_probe=pyocd --build-path build-switch libraries/NUCODE_NU54DK/examples/Blink
arduino-cli compile --fqbn nucode:zephyr:nu54dk:feature_set=radio_esb,upload_probe=pyocd --build-path build-switch libraries/NUCODE_NU54DK/examples/Blink
arduino-cli compile --fqbn nucode:zephyr:nu54dk:upload_probe=pyocd --build-path build-switch libraries/NUCODE_NU54DK/examples/Blink
```

## M39 무선 실기 결과

NCS 3.4.2에서 Nordic nRF54L15 DK 두 대에 같은 단독 시험 이미지를 올려 송신기와 수신기 역할을 바꿨다. 공존 시험에서는 A가 BLE peripheral 겸 무선 수신기, B가 무선 송신기, Mac이 BLE central이었다. 공개 Arduino API를 사용하는 시험 스케치로 수신한 바이트까지 대조했다.

| 구성 | 확인한 동작 |
| --- | --- |
| IEEE 802.15.4 | A→B·B→A 프레임의 순번·페이로드와 ACK 일치. 채널, PAN, 목적지 단축 주소를 각각 바꿔 미수신 확인. 수신기가 꺼진 상태에서 재시도 3회 뒤 NO_ACK, 양쪽 정지·재시작 뒤 새 프레임 수신. |
| ESB | 파이프 0과 1에서 각각 정방향·역방향 수신. 잘못된 파이프와 분리된 채널에서 미수신. 수신기가 꺼지면 최초 전송 포함 4회 뒤 실패, 재시작 후 수신·ACK 복원. |
| BLE + IEEE 802.15.4, BLE + ESB | 각 조합에서 DK 간 무선 프레임 3개와 ACK 3개를 대조했다. 같은 BLE 연결에서 각 프레임의 전후로 NUS 쓰기와 알림 6쌍, 무선 수신 정지 중 추가 1쌍의 전체 바이트가 일치했다. 무선 수신 재시작 후 세 번째 프레임이 도착했고 종료 후 Mac의 연결 해제를 확인했다. BLE + ESB는 실험용 조합이다. |

첫 802.15.4 이미지에서는 앱이 명령을 받기 전에 온도 보정 콜백이 초기화되지 않은 드라이버를 호출해 멈췄다. 온도 보정이 활성화된 구성에서 드라이버를 먼저 초기화한 뒤 재시험했다. ESB는 수신기가 설정한 파이프 하나만 열도록 수정했다. 두 DK를 가까이 뒀을 때 ESB 채널 40과 41 사이에서도 프레임과 ACK가 전달됐다. 분리 시험은 40과 70에서 통과했다. [최초 실패·재시험·이미지·UART·BLE 원장](<04_검증 기록/evidence/m39-ncs342-radio-two-dk.json>) · [재현 방법](../tests/hil/nu54dk/m39/README.md)

## M40 OpenThread 실기 결과

NCS 3.4.2에서 Arduino의 `OpenThread` FTD와 MTD Feature set을 추가했다. Nordic nRF54L15 DK 두 대로 검증했다. 부모 FTD는 망을 만들고 단일 라우터로서 `leader`가 된다. 수면형 MTD는 `child`가 된다. 자식이 가리키는 부모 주소, 부모의 자식 목록, 두 장치의 파티션 ID로 관계를 확인했다.

| 시험 | Nordic DK 두 대에서 확인한 결과 |
| --- | --- |
| 망 생성과 가입 | FTD가 새 운영 데이터셋을 생성했다. 로컬 UART로 자식에 한 번 전달한 뒤 자식이 같은 망에 가입했다. |
| IPv6/UDP | 최초 가입, 부모 재시작에 따른 링크 복구, 자식 보드 재부팅, 부모 보드 재부팅의 네 단계에서 각각 양방향으로 전송했다. 수신 측에서 송신 IPv6 주소·UDP 포트·길이·전체 바이트를 확인했다. |
| 단절과 자동 재가입 | 부모의 Thread 인터페이스를 내리자 자식이 스스로 `child → detached`로 바뀌었다. 부모를 다시 올리자 `child`로 복귀했다. 각각의 보드를 J-Link로 재부팅한 뒤에도 운영 데이터셋을 다시 입력하지 않고 통신했다. |
| 수면형 자식 | `RxOnWhenIdle=false`에서 2초간 자식 송신·부모 수신 데이터 폴 카운터가 증가했고 이후 하향 UDP가 도착했다. 재부팅하면 프로파일의 기본 폴 주기 500 ms가 적용된다. 전류는 별도로 측정하지 않았다. |
| 시험 종료 | 두 장치에서 시험 망을 떠나고 데이터셋이 사라졌는지 확인했다. 시험용 Settings는 기존 EEPROM·BLE 본딩에서 분리했다. |

**사용 방법.** Arduino에서 기본 예제 `BareMinimum`을 열고 각 보드에 FTD 또는 MTD Feature set을 선택해 업로드한다. 이 두 프로파일에서는 UART20을 OpenThread 셸이 사용한다. Serial Monitor를 **115200 baud**로 열고 `ot state`로 역할을 확인한다. 저장된 운영 데이터셋이 없는 보드는 `disabled` 상태에서 최초 설정을 기다린다. 데이터셋을 등록해 망에 가입한 보드는 재부팅 때 같은 망에 다시 연결한다. 보드 메뉴의 기본 Feature set은 Standard다. [프로파일과 실기 재현 절차](../tests/hil/nu54dk/m40/README.md)

일반 프로파일은 기존 Settings를 사용한다. Nordic의 PSA 영속 키 저장은 이미 준비된 장치 HUK에 의존하며 두 프로파일 모두 HUK 자동 기록을 끈다. 두 DK의 이번 가입 방식은 로컬 UART로 운영 데이터셋을 전달한 것이다. MeshCoP 무선 커미셔닝, Border Router를 통한 외부망, NU54VDK 실물은 이번 검증 범위 밖이다. [빌드·실기·복원 원장](<04_검증 기록/evidence/m40-ncs342-thread-two-dk.json>)

## Arduino IDE 기본 디버거

Windows 11에서 공개 RC3의 신규 설치와 0.8.0·0.8.1·RC2 직접 갱신을 확인했다. 네 경로의 Blink HEX가 동일했다. 기본 환경을 RC3로 갱신해 시험 DK에서 마지막 업로드 원본의 중단점과 한 줄 실행·재개·LED0 점멸을 확인했다. 다른 경로의 스케치 사본은 심볼 교체 후 연결됐지만 사본의 중단점에는 멈추지 않았다. [Windows 설치·갱신](<04_검증 기록/evidence/m41-v090-rc3-public-install-windows11.json>) · [IDE 실기](<04_검증 기록/evidence/m41-v090-rc3-arduino-debug-windows11.json>) · [한글 출력 수정 검증](<04_검증 기록/evidence/m41-v090-debug-console-utf8-windows11.json>)

macOS의 Arduino IDE 2.3.11에서 Nordic DK 두 대 중 한 대를 골라 Standard Blink를 디버깅했다. 86행 중단점에서 변수와 호출 스택을 확인했고, 한 줄 실행·재개·연결 종료 후 LED0 전환과 프로브 반환을 확인했다. 보드에 올린 ELF가 IDE에 열린 스케치 사본과 다른 경우에도 해당 보드의 소스와 줄을 다시 열었다. [실기 원장](<04_검증 기록/evidence/v090-arduino-native-debug.json>)

NU54VDK의 CMSIS-DAP 연결은 호스트 모의 시험을 통과했다. M41 지원표에는 NU54VDK 실물과 Windows·Ubuntu IDE에서의 디버그 검증 여부를 따로 표시한다. [사용 방법](<02_빌드 설계/05_업로드와_디버그.md#arduino-ide-2에서-스케치-디버깅>)

**Ozone 선택 기능.** 최초 실행기 검증에서는 실제 macOS IDE의 **Start Debugging**으로 별칭을 고른 뒤 해당 보드의 ELF를 시험용 프로그램에 전달했다. 정식 번호 후보에서 수행한 실제 Ozone 도입 평가는 M41 기록에 따로 정리했다. [최초 실행기 원장](<04_검증 기록/evidence/v090-ozone-optional.json>) · [Ozone 생성기 수정과 평가](#m41-ozone-프로젝트-수정과-재검증)

## M41 RC1 설치 검증

두 보드의 Feature set 18개와 디버거별 실기 범위를 확정했다. 비공개 후보 `0.9.0-rc.1`은 소스 `2caf79ba`와 NCS 3.4.2를 사용한다. Mac에서는 실제 IDE의 신규 설치와 0.8.1 갱신, 별도 CLI 두 경로의 설치본 Blink 빌드를 확인했다. Windows Server 2025와 Ubuntu 24.04 러너에서도 신규·갱신 4개 경로와 Blink 빌드가 통과했다. Mac에서는 설치본의 Standard → FTD → MTD → Standard 전환과 캐시 복귀도 확인했다. 기본 선택은 Standard와 Arduino 디버거다. [보드·역할별 지원표](05_릴리스/v0.9.0/SUPPORT_MATRIX.md) · [RC1 설치 경로와 증거](05_릴리스/v0.9.0/RC1.md)

macOS IDE·CLI와 Windows·Ubuntu 러너 CLI에서 공개 0.8.0 → 같은 RC1 직접 갱신을 확인했다. Mac의 갱신 설치본에서 두 보드 메뉴로 기존 대표 예제 16종을 각각 빌드해 32/32 통과했다. [0.8.0 갱신 원장](<04_검증 기록/evidence/m41-v090-rc1-direct-080.json>) · [두 보드 예제 회귀 원장](<04_검증 기록/evidence/m41-v090-rc1-installed-examples.json>)

## M41 정식 번호 패키지 검증

제품 소스를 `47a0b54e`로 갱신했다. Mac의 IDE와 macOS·Windows·Ubuntu CLI에서 신규 설치 및 0.8.0·0.8.1 직접 갱신을 확인했다. Mac IDE의 0.8.1 갱신은 같은 프로필에서 재시도해 통과했다. 세 호스트의 Standard Blink 빌드 9건에서 HEX와 ELF 로드 구간 해시가 일치했다. 이후 Windows 11에서 후보로 디버거 오류 표시를 확인했다. 후보를 보드에 업로드하거나 중단점을 재시험하지 않았다. [자산·설치·재현 명령](05_릴리스/v0.9.0/README.md) · [자산 원장](<04_검증 기록/evidence/m41-v090-final-package.json>) · [이전 후보 `bd7805c0`](https://github.com/EIDOSDATA/NU54VDK_Arduino_Core/tree/3fa2141795c9e32c3cff5c3c48bc7cfedb9c1b67/00_Docs/05_릴리스/v0.9.0)

macOS에서 Ozone 종료 뒤 IDE의 Threads에 `RUNNING`이 남는 현상을 추적한다. 공개 전 라이선스 검토와 별도 게시 승인이 남았다. 이후 태그·Release 게시, 공개 해시 대조, stable 인덱스 갱신·설치, main 병합·CI 순으로 마감한다.

## M41 Ozone 프로젝트 수정과 재검증

이전 후보에서 Ozone 3.52a의 프로젝트 구문 오류 86이 발생했다. 생성기를 수정한 후보를 Mac에 새로 설치하고 **Open in Ozone**에서 별칭으로 Blink 보드를 골랐다. 프로젝트 편집·재플래싱 없이 중단점에서 확인한 PC는 `0xBE32`다. 실행을 재개한 뒤 LED0가 다시 점멸하는 것을 사용자가 육안으로 확인했고, GPIO 출력 전환 간격 중앙값은 250.515 ms였다. 장치 시험은 macOS·Nordic DK의 Ozone 도입 평가로 수행했다. 정식 공개는 별도 승인 대기다. [새 설치본 실기](<04_검증 기록/evidence/m41-v090-ozone-fixed-runtime.json>) · [보드별 범위](05_릴리스/v0.9.0/SUPPORT_MATRIX.md)

공개 프리릴리스 `0.9.0-rc.2`는 `bd7805c0`에서 만들었다. Windows 11에서 Standard Blink를 빌드해 시험 DK에 한 번 업로드했다. RC2 기본 런처는 `_socket` 오류로 종료됐다. 디버거 Python 경로를 임시로 바꾸고 같은 ELF로 Ozone 3.50a 연결·하드웨어 중단점·재개를 확인했다. 사용자가 재개 후 LED0 점멸을 육안으로 확인했고 Ozone 종료도 확인했다. Ubuntu는 같은 DK에 Blink를 한 번 업로드했다. 기본 런처의 SDK Python 로딩 오류 및 Ozone 3.40i의 대상 연결 실패를 기록했다. 임시 Python 실행기와 Ozone 3.52a에서 같은 ELF로 86행 중단점(PC `0x0000BE34`)과 재개를 확인했다. 사용자 LED0 점멸 확인 후 Ozone을 종료했다. [Ubuntu 실기 원장](<04_검증 기록/evidence/m41-v090-ozone-ubuntu-runtime.json>) · [Windows 11 실기 원장](<04_검증 기록/evidence/m41-v090-ozone-windows11-runtime.json>) [새 PC에 붙여 넣을 메시지](05_릴리스/v0.9.0/OZONE_HOST_HANDOFF.md) · [공개 RC2의 macOS 설치](<04_검증 기록/evidence/m41-v090-rc2-public-install-macos.json>)

Windows의 `_socket` 오류와 Ubuntu의 `libpython3.12.so.1.0` 로딩 오류는 디버거가 Boards Manager Python을 설치 위치에서 직접 실행하도록 수정했다. `6d0881d3`의 로컬 패키지를 Ubuntu에 설치해 첫 Start Debugging으로 Ozone 3.52a가 열리고, 대상 DK의 86행 중단점(PC `0x0000BE34`)에서 정지·재개하는 것을 확인했다. [Ubuntu 수정본 실기 원장](<04_검증 기록/evidence/m41-v090-ozone-launcher-fix-ubuntu.json>)

**Windows 11의 Ozone 실행기 오류는 로컬 `0.9.0-rc.3`에서 해결 완료.** 첫 **Start Debugging**에서 Boards Manager의 `python.exe`를 직접 실행해 Ozone 3.50a를 열었다. Standard Blink를 한 번 업로드한 뒤 `Blink.ino` 86행의 하드웨어 중단점에서 두 차례 정지(PC `0x0000BE32`)하고 재개했다. 두 번째 재개 후 사용자가 LED0 재점멸을 육안으로 확인했고 Ozone을 종료했다. [Windows 11 수정본 실기 원장](<04_검증 기록/evidence/m41-v090-ozone-launcher-fix-windows11.json>)

**RC3 공개 완료.** 수정 소스 `6d0881d3`에 `v0.9.0-rc.3` 태그를 달고 프리릴리스를 게시했다. 공개 자산 7개의 크기와 SHA-256을 모두 대조했다. Nordic nRF54L15 DK를 기준으로 검증을 이어간다. 사용자 요청에 따라 NU54VDK 실물 검증은 보류한다. [RC3 설치 안내](05_릴리스/v0.9.0/RC3.md) · [패키지 원장](<04_검증 기록/evidence/m41-v090-rc3-package.json>) · [공개 원장](<04_검증 기록/evidence/m41-v090-rc3-publication.json>)

**M41 · Ubuntu 공개 RC3 실기 완료.** 공개 인덱스에서 RC3를 신규 설치하고 Standard Blink를 Nordic DK(3094)에 한 번 업로드했다. Arduino IDE 기본 디버거에서 86행 하드웨어 중단점(PC `0x0000BE32`), 변수·호출 스택, Step Over와 재개를 확인했다. 같은 ELF를 Ozone 3.52a에서 열어 86행 중단점(PC `0x0000BE34`)부터 실행을 재개했고 사용자가 LED0 재점멸을 확인했다. 두 디버거는 Boards Manager Python을 설치 위치에서 직접 실행했고, 종료 후 각각 프로브 잠금 반환을 확인했다. [Ubuntu 공개 RC3 실기](<04_검증 기록/evidence/m41-v090-rc3-debug-ubuntu.json>)

**M41 · macOS 공개 RC3 실기 완료.** Nordic DK(3094)에 한 번 업로드한 Standard Blink로 Arduino IDE 기본 디버거와 Ozone 3.52a의 86행 중단점·재개와 프로브 반환을 확인했다. 격리 프로필에서 디버그 CLI도 IDE와 같은 설정 파일을 읽도록 연결했다. 두 디버거 모두 임시 Python 설정 없이 실행됐다. Ozone에서 두 번째로 재개한 뒤 사용자가 LED0 점멸을 확인했다. [macOS 공개 RC3 실기](<04_검증 기록/evidence/m41-v090-rc3-debug-macos.json>)

**M41 · Windows 11 IDE에서 0.9.0 후보의 한글 표시 확인 완료.** RC3의 `gdbserver`가 CLI의 UTF-8 초기화를 건너뛰어 Windows에서 오류와 안내가 CP949로 출력됐다. Arduino IDE와 Ozone의 공통 진입점을 수정했다. 두 경로에서 표준 출력과 오류의 UTF-8 회귀 시험을 통과했다. Arduino IDE 2.3.11에서 공개 RC3의 깨짐을 재현하고, 수정 후보의 `gdb-server` 탭에서 보드 선택 안내와 `E_DEBUG_IMAGE`의 한글 및 `확인(✓, Verify)`을 확인했다. [Windows IDE 한글 표시 검증](<04_검증 기록/evidence/m41-v090-47a0b54e-ide-utf8-windows11.json>)

## M39부터 정식 공개까지

| 단계 | 목표 | 다음 단계로 넘길 증거 |
| --- | --- | --- |
| M39 · IEEE 802.15.4·ESB | 실제 송수신 상대와 채널·주소 필터·페이로드·ACK/재시도, 시간 초과 뒤 복구 및 stop/restart를 확인한다. 변경한 공존 조합에서 BLE 서비스도 확인한다. | 단독 짝 예제는 송수신 2대, 지정 내부 공존 예제는 DUT·무선 상대·BLE 상대의 세 역할을 기준으로 양방향 데이터와 오류·복구 결과를 기록한다. |
| M40 · OpenThread | 지원할 역할(FTD/MTD, 라우터/자식)과 구성을 선정한다. 실제 상대와 데이터셋 생성·가입·탈퇴, IPv6/UDP 통신, 상대 단절·재부팅 후 복구 및 저전력 동작을 검증한다. | 역할별 네트워크와 저장 조건, 교환한 패킷·재가입 결과. 외부망 연결을 제공하는 구성은 Border Router 장비와 경로를 명시한다. |
| M41 · 릴리스 | 보드·Feature set·역할별 지원표를 확정한다. 후보 패키지의 신규 설치와 v0.8.0·현재 공개판 v0.8.1에서의 갱신, 기존 프로파일 전환 및 대표 예제를 검증한다. | Windows·Ubuntu·macOS 설치 결과, 실기 조건, 자산 해시와 제한을 정리한다. 별도 공개 승인 후 태그·Release 게시, 공개 해시·stable 인덱스 설치 확인, main 병합·CI 및 배포 브랜치 확인 순서로 마감한다. |

v0.10.0은 M42~M45에서 Matter를 다룬다. Thread를 전송 경로로 선택하면 M40의 실제 네트워크 근거를 사용한다. M42에서 보드별 메모리·저장 영역과 자격 증명, 업데이트 경로를 정한 뒤 예제, 실제 커미셔너 시험, 배포 순으로 진행한다. 독립 API 개선과 v0.11.0 이후 버전의 배정은 별도 결정 사항이다. [후속 버전과 의존성](<01_아두이노 코어 설계/02_구현_로드맵.md#후속-버전의-착수와-인계>)
