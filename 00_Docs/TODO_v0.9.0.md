# v0.9.0 무선·네트워크 개발 계획

**목표**는 기존 Arduino IEEE 802.15.4·ESB 예제의 사용 범위를 넓히고, OpenThread에서 실제 상대와 네트워크에 가입해 IPv6/UDP 데이터를 주고받을 수 있는 구성을 제공하는 것이다. 공개 지원판은 0.8.1이다. `Dev-0.9.0`에서 `main`의 `cb1e31d6`을 기준으로 M38의 예제·자원 대조와 두 보드의 대표 빌드를 시작했다. SDK는 NCS 3.4.2, 보드 정의는 `fe65f2f0`이다. [SDK 고정 정보](../tools/ci/ncs-3.4.2.lock.json) · [제품 로드맵](<01_아두이노 코어 설계/02_구현_로드맵.md#후속-버전의-착수와-인계>)

## v0.8.0에서 이어받는 기능

| 사용 경로 | 공개판에서 가능한 일 | v0.9.0에서 확인할 차이 |
| --- | --- | --- |
| BLE·Mesh | BLE 연결·본딩 및 지정한 BLE+Mesh 역할 | 변경한 무선 프로파일이 기존 연결과 서비스에 미치는 영향 |
| 단독 IEEE 802.15.4·ESB | `Radio154Transmitter`와 `Radio154Receiver`, `EsbPtx`와 `EsbPrx`로 짝을 이뤄 송수신 | 채널·주소·페이로드·ACK/재시도와 중단·재개 중 기존 API가 다루는 범위, 추가할 예제·진단과 실측 근거 |
| BLE와 다른 무선의 공존 | BLE+802.15.4는 지정 조합을 공개 지원한다. BLE+ESB는 실험용이다. 외부 1-wire는 지정 결선과 예제에 한한다. | 바뀐 역할·부하에서 양쪽 서비스 진행, 손실·지연과 종료 후 자원 반환 |
| OpenThread | 이전 NCS 3.4.0에서 CLI를 빌드한 기록이 있다. | M40에서 3.4.2의 역할, 네트워크 가입·실제 패킷·복구를 판정 |

기존 근거에는 역할·보드 수·SDK 버전이 붙어 있다. 0.8.0에서 확인한 두 보드의 기준선은 당시 지원표에서, 예제별 상대 장치는 예제 목록에서 확인한다. [v0.8.0 지원표](05_릴리스/v0.8.0/SUPPORT_MATRIX.md) · [공개 예제와 역할](../libraries/EXAMPLES.md) · [SDK 3.4.2 장치 회귀](<04_검증 기록/evidence/sdk-w04-nrf54l15dk-runtime.json>) · [M17 Thread 빌드 기록](../coverage/ncs-v3.4.0/records/nrf.openthread-cli.json)

## M38 착수 범위와 합격 기준

NCS 3.4.2 예제 9개를 Arduino 역할과 대조했고, 단독·BLE 공존 구성의 자원 소유권과 충돌 진단을 확인했다. 기본 Feature set은 **Standard peripherals**다. 기존 메뉴와 라이브러리 설정으로 대표 빌드와 메모리·캐시 합격 기준을 충족했다. [SDK 예제 대조](<02_빌드 설계/M38_무선_예제_대조.md>) · [무선 자원·반환·충돌 기준](<02_빌드 설계/M38_무선_자원과_공존.md>)

| 순서 | 작업 | 완료를 판정할 근거 |
| --- | --- | --- |
| 1. SDK 예제 대조 | 고정 SDK의 `nrf/samples` 아래 `esb/esb_ptx`·`esb/esb_prx`, 두 역할의 `_ble` 변형, `esb/esb_monitor`, `peripheral/802154_phy_test`·`802154_sniffer`, `mpsl/timeslot`과 `peripheral/radio_test`에서 시작한다. | 예제별 대상 보드·역할·상대 장치·설정을 읽고, 기존 Arduino 예제, 추가할 예제, 직접 SDK 경로 또는 보류 사유를 기록한다. 시험·진단 예제의 용도를 구분한다. |
| 2. 무선 자원과 구성 선택 | 기존 `radio_ieee802154`·`radio_esb`와 지정 공존 구성을 대조한다. RADIO, 고주파 클록, MPSL 타임슬롯을 누가 확보하고 언제 반환하는지 역할별로 정한다. | 사용 가능한 조합, 충돌을 거부하는 위치, 중단·오류 시 정리 경로가 정리되고 공개 API·예제에서 설정과 실패 원인을 확인할 수 있다. 기존 메뉴로 표현되는 구성은 그 메뉴를 재사용한다. |
| 3. 대표 빌드와 메모리 | 기본 Blink와 역할별 대표 예제를 같은 SDK에서 빌드한다. 두 보드의 공통 FQBN과 보드별 차이를 기록한다. | 허용 조합은 빌드되고 지원 밖 조합은 예상 사유로 거부된다. 프로파일을 바꿨다가 돌아와도 다른 구성의 캐시를 쓰지 않는다. 실제 Kconfig와 Flash·RAM을 v0.8.0의 같은 스케치·구성에 대조해 기본 빌드에 추가된 비용을 확인한다. |

구성과 빌드는 [메뉴 정의](../boards.txt), [IEEE 802.15.4 라이브러리 설정](../libraries/NUCODE_Radio_IEEE802154/zephyr/feature.yml), [ESB 라이브러리 설정](../libraries/NUCODE_Radio_ESB/zephyr/feature.yml), [공존 라이브러리 설정](../libraries/NUCODE_Radio_Coexistence/zephyr/feature.yml)을 기준으로 한다. M39에서는 실제 무선 상대와 BLE 상대에서 데이터 전달과 정지·재시작을 확인한다.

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

## M39부터 정식 공개까지

| 단계 | 목표 | 다음 단계로 넘길 증거 |
| --- | --- | --- |
| M39 · IEEE 802.15.4·ESB | 실제 송수신 상대와 채널·주소 필터·페이로드·ACK/재시도, 시간 초과 뒤 복구 및 stop/restart를 확인한다. 변경한 공존 조합에서 BLE 서비스도 확인한다. | 단독 짝 예제는 송수신 2대, 지정 내부 공존 예제는 DUT·무선 상대·BLE 상대의 세 역할을 기준으로 양방향 데이터와 오류·복구 결과를 기록한다. |
| M40 · OpenThread | 지원할 역할(FTD/MTD, 라우터/자식)과 구성을 선정한다. 실제 상대와 데이터셋 생성·가입·탈퇴, IPv6/UDP 통신, 상대 단절·재부팅 후 복구 및 저전력 동작을 검증한다. | 역할별 네트워크와 저장 조건, 교환한 패킷·재가입 결과. 외부망 연결을 제공하는 구성은 Border Router 장비와 경로를 명시한다. |
| M41 · 릴리스 | 보드·Feature set·역할별 지원표를 확정한다. 후보 패키지의 신규 설치와 v0.8.0·현재 공개판 v0.8.1에서의 갱신, 기존 프로파일 전환 및 대표 예제를 검증한다. | Windows·Ubuntu·macOS 설치 결과, 실기 조건, 자산 해시와 제한을 정리한다. 별도 공개 승인 후 태그·Release 게시, 공개 해시·stable 인덱스 설치 확인, main 병합·CI 및 배포 브랜치 확인 순서로 마감한다. |

v0.10.0은 M42~M45에서 Matter를 다룬다. Thread를 전송 경로로 선택하면 M40의 실제 네트워크 근거를 사용한다. M42에서 보드별 메모리·저장 영역과 자격 증명, 업데이트 경로를 정한 뒤 예제, 실제 커미셔너 시험, 배포 순으로 진행한다. 독립 API 개선과 v0.11.0 이후 버전의 배정은 별도 결정 사항이다. [후속 버전과 의존성](<01_아두이노 코어 설계/02_구현_로드맵.md#후속-버전의-착수와-인계>)
