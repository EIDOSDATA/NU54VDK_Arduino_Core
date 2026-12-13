# M42-W05 · Matter 보안과 시험 장비

2026-12-13 · Windows 11 · NCS 3.4.2 · [검증 원장](<../04_검증 기록/evidence/m42-matter-security-windows11.json>) · [개발 계획](../TODO_v0.10.0.md) · [W04의 쓰기 범위](18_M42_Matter_사용자_데이터_보호.md)

[M43-W01 · Windows Arduino 빌드](20_M43_Matter_Arduino_빌드.md)에서 전용 프로필과 호스트 검사를 마쳤다. W03의 여섯 구성은 부팅 중 하드웨어 고유 키(HUK)를 생성하고 기기 증명용 개인 키를 옮길 수 있다. 이 이미지를 DK에 기록하지 않는다. 두 보드 모두 USB 열거만 수행했다. 공장 데이터 주입, 실물 등록, 전원 중단과 업데이트는 미실행이다.

## 장비와 연결

**Windows 11 PC와 Nordic nRF54L15 DK 두 대를 그대로 사용한다.** 사용자가 두 번째 DK를 사용할 수 있다고 확인했다. 지금은 장비를 옮기거나 새로 살 필요가 없다. Ubuntu는 이후 컨트롤러와 Border Router를 실행할 수 있는 대안이다.

| 준비물 | 필요한 이유 | 현재 상태와 다음 점검 |
| --- | --- | --- |
| Windows 11 PC | Arduino IDE·CLI 빌드, 산출물·저장 영역 확인, 승인 후 USB 기록과 관찰 | NCS 3.4.2에서 W03~W05 호스트 시험 완료. M43도 이 PC에서 진행 |
| DK A 한 대와 데이터 USB 케이블 | 조명 예제의 LED·버튼·재부팅, 직렬 로그와 복구 시험 | Windows에서 PCA10156과 COM21·22 확인. 이전 배치·데이터와 키 상태는 미확인 |
| DK B 한 대와 별도 데이터 USB 케이블 | 자체 Thread Border Router 사용 시 IEEE 802.15.4 무선 송수신기(RCP)로 동작 | PCA10156과 COM19·20 확인. RCP 빌드 성공. 사용 가능하며 기록 전 기존 앱 교체와 Arduino 설정 보존 방안을 확인 |
| BLE 중앙 역할을 지원하는 어댑터 한 개 | 설정 코드로 첫 연결을 맺고 DK A에 시험용 Thread 망 정보를 전달 | Windows의 기본 어댑터가 BLE와 중앙 역할을 모두 지원한다. 등록 시험은 남았다. 별도 동글 구매 보류 |
| IPv6와 멀티캐스트가 통하는 시험망 | Border Router를 통한 IP 통신과 mDNS 탐색, 등록 후 보안 세션 확인 | Windows의 IPv6 연결 물리 인터페이스 1개 확인. 실제 탐색과 왕복은 미실행. 유선 LAN 또는 단말 간 통신을 허용하는 Wi-Fi 사용 |
| DK A만 끌 수 있는 전원 | B와 PC를 유지하면서 A의 저장 상태와 전원 복구를 시험 | USB만으로 전원이 공급되면 첫 시험에는 케이블 분리로 충분하다. 정해진 순간 반복 차단이 필요할 때만 포트별 전원 제어 허브 등을 검토한다. |
| 컨트롤러·Border Router·OTA 제공자 | 등록·조명 제어·구독, IP와 Thread 망 연결, M44-W05의 정상·변조·중단 이미지 제공 | Windows PATH에 `chip-tool`, `otbr-agent`, `ot-ctl`, `chip-ota-provider-app`이 없다. 실제 실행 경로와 시험망은 미확인 |

### Windows에서 먼저 확인할 것

저장소 루트에서 다음 명령을 실행한다. 보드가 없어도 호스트 기능을 조회할 수 있다.

```powershell
python -B tools/ci/m42_host_readiness.py
```

[조회 도구](../../tools/ci/m42_host_readiness.py)는 Windows에서 [기본 Bluetooth 어댑터의 중앙 역할](https://learn.microsoft.com/en-us/uwp/api/windows.devices.bluetooth.bluetoothadapter.iscentralrolesupported?view=winrt-26100), BLE 지원과 IPv6 연결 수를 읽는다. `null`은 미확인이다. PATH 밖의 실행 파일은 별도 확인이 필요하다. 어댑터의 기능 표시는 페어링이나 실제 등록 성공을 보장하지 않는다. BLE 검색, 데이터셋 조회, 플래시와 서비스 설정 변경을 수행하지 않는다.

1. M43에서 Arduino 빌드, 앱 단독 이미지 검증, 한국어 진단과 업로드 거부를 Windows에서 시험한다. 최초 조명 시험에는 스마트폰, 별도 조명, 센서, Raspberry Pi가 필요하지 않다. COM 번호는 재연결 시 바뀔 수 있으므로 대상과 직렬 인터페이스를 다시 대조한다.
2. M44에서는 Windows에서 쓸 수 있는 컨트롤러의 BLE 등록·Thread 설정·읽기·쓰기·구독과 관리자별 저장소 분리부터 확인한다. 시험망의 활성 데이터셋을 사용할 수 있는 기존 Thread Border Router가 있으면 DK B와 자체 OTBR을 대신할 수 있다.
3. 자체 OpenThread Border Router(OTBR)를 위한 DK B 후보로 [NCS coprocessor](https://github.com/nrfconnect/sdk-nrf/blob/f0b8ad4c737745efc407b294d99fbc2279ea09a1/samples/openthread/coprocessor/sample.yaml)를 Windows에서 빌드했다. FLASH 111,604 B, RAM 26,024 B다. 생성 DTS에서 `uart20`, 1,000,000 bps, 하드웨어 흐름 제어를 확인했다. 호스트에서 실제 직렬 포트와 Spinel 통신을 확인한 뒤 IPv6 경로와 mDNS 탐색을 각각 시험한다.
4. RCP HEX는 주소 0부터 시작하고 ZMS 파티션 `[0x174000, 0x17D000)`은 기존 Arduino Settings와 겹친다. 앱 교체 전에 보존 방안을 확인한다. **두 보드 모두 쓰기 작업은 미실행이다.** 데이터셋, QR, 설정 코드, 키, 컨트롤러 저장소를 채팅·저장소·공개 로그에 붙이지 않는다.

### Ubuntu를 사용할 수 있는 경우

[CHIP Tool 빌드 안내](https://project-chip.github.io/connectedhomeip-doc/development_controllers/chip-tool/chip_tool_guide.html)는 Linux와 macOS를 명시하고 [OTBR 설치 예시](https://openthread.io/guides/border-router/build)는 Linux 호스트의 네트워크와 직렬 장치를 사용한다. 현재 고정 SDK와 이 PC에서 두 도구의 Windows 네이티브 동작은 미검증이다. Windows에서 필요한 시험을 수행할 수 없으면 제약을 먼저 기록한다. Ubuntu로의 이동을 M43의 전제 조건으로 두지 않는다.

- 사용자가 Ubuntu PC에 블루투스가 있다고 확인했다. [이전 USB 실기](<../04_검증 기록/evidence/m41-v090-rc3-debug-ubuntu.json>)는 완료했지만 이번 BLE 역할과 서비스는 미확인이다. 필요 시 `python3 -B tools/ci/m42_host_readiness.py`로 BlueZ 전원·중앙 역할, IPv6 멀티캐스트 가능 링크, 접근 가능한 ACM 포트 수와 Thread 역할을 조회한다. ACM 수와 DK 수는 다르다. Linux 조회는 가상 응답으로만 시험했다.
- Ubuntu 한 대에서 기기와 동일한 Matter 소스 `1206d45da3271670e676f2371670a30154d4429e`의 `chip-tool`, DK B와 연결한 OTBR, [OTA 제공자](https://github.com/project-chip/connectedhomeip/blob/master/examples/ota-provider-app/linux/README.md)를 실행하는 구성을 대안으로 둔다. 관리자별 신뢰 루트·패브릭·상태 디렉터리를 분리한다. OTA는 수신 주소와 복구 조건을 해결한 뒤 시험한다.

## 시험용과 생산용 자격 증명

| 구분 | W03의 여섯 개발 빌드 | 생산 경로의 요구 사항 |
| --- | --- | --- |
| 제조사와 제품 | 시험 VID `0xFFF1`, `template` PID `0x8000`, `light_bulb` PID `0x8005` | 배정받은 VID와 제품 PID를 펌웨어·인증서·인증 선언(CD)·등록 정보에 일치시킨다. 시험 루트와 시험 CD는 거부한다. |
| 기기 증명 | SDK의 시험 PAA 루트 → PAI 중간 인증서 → DAC 기기 인증서와 공유 시험 키 | 기기마다 독립된 DAC 키와 인증서를 발급한다. 발급 기관의 개인 키는 기기에 넣지 않는다. 주입 후 그 기기가 만든 서명을 DAC 공개키로 검증한다. |
| 등록 | 설정 코드, 디스크리미네이터, SPAKE2+ 반복 수·솔트·검증값과 등록 코드 생성 설정 확인 | 기기별 무작위 설정 코드와 솔트, 규격에 맞는 디스크리미네이터, 검증값 및 라벨을 대응시킨다. 라벨과 비밀 자료는 접근을 분리한다. |
| 펌웨어 서명 | 공개 예제 `root-ed25519.pem`과 MCUboot Ed25519. [W03 서명 확인](17_M42_Matter_메모리_실측.md) | 별도 보호된 서명 서비스에서 발급·교체·폐기한다. 기기에는 검증용 공개키만 둔다. DAC와 펌웨어 서명 키는 용도·수명·권한을 분리한다. |

호스트에서 W03 빌드마다 설정 세 개와 ELF·맵을 해시로 대조한 후 공장 HEX의 시험 DAC·PAI를 SDK와 비교했다. 처음 고른 `Chip-Development-PAA-Cert.der`는 발급자가 맞지 않았다. `Chip-Test-PAA-FFF1-Cert.der`로 두 단계의 서명을 확인하고, 시험 개인 키로 임의 메시지에 서명해 DAC 공개키로 검증했다. 여섯 건 모두 통과했다. 설정 코드로 실제 등록하거나 CD와 제품 인증을 심사한 결과는 없다.

생산 절차는 아직 구현하지 않았다. 승인된 생산 입력과 서명 키 식별자를 확인하고, 빈 장치와 주입 이력을 대조한 뒤 보안 설비에서 한 번만 주입한다. 부팅 후 증명 서명·등록 정보 대응과 보호 상태를 확인하고 합격한 기기만 출고 대상으로 기록한다. 실패하거나 중간에 끊기면 격리한다. M45에서는 개발용 키·시험 인증서 조합과 장치별 공장 HEX, 등록 파일, 실키가 공개 패키지나 로그에 들어가는 경로를 검사한다.

## 최초 부팅과 삭제 경계

- **HUK와 DAC를 구분한다.** HUK는 기기 고유의 저장소 암호화 키를 유도하는 데 사용한다. W03 여섯 구성에는 `CONFIG_HW_UNIQUE_KEY_WRITE_ON_CRYPTO_INIT=y`가 있다. [PSA 초기화 코드](https://github.com/nrfconnect/sdk-nrf/blob/f0b8ad4c737745efc407b294d99fbc2279ea09a1/subsys/nrf_security/src/psa_crypto_driver_wrappers.c#L158-L194)는 기록된 키가 없으면 생성한다. M43에서는 자동 생성을 끄고 필요한 HUK가 준비됐음을 확인할 수 없으면 중단한다. 내장 비압축 두 샘플의 CMake 설정에서 이 옵션을 꺼도 HUK 기반 저장소와 DAC 이전은 유지됐다. 이 추가 두 건은 설정까지만 확인했다.
- **최초 기록을 일반 업로드에서 분리한다.** 대상 식별과 기존 배치, 미확정 갱신 없음, 공장 영역 미사용, DAC용 KMU 슬롯 미사용, HUK 준비, 장치별 동의가 모두 필요하다. 미확인·부분 기록·재주입은 거부한다. W05는 [호스트의 거부 조건 시험](../../tests/host/test_m42_matter_security.py)까지만 수행했다. 실물 상태 판독과 업로더 연동은 M43에서 구현한다.
- **DAC 이전 성공을 증명한다.** `modules/lib/matter/src/platform/nrfconnect/FactoryDataProvider.cpp`의 `MoveDACPrivateKeyToSecureStorage`는 실패 시 호출부에서 `VerifyOrDie`로 중단된다. 기존 키 속성을 읽으면 가져오기를 건너뛸 수 있다. 이때도 공장 페이지의 개인 키 필드를 0으로 덮을 수 있어 이 필드만으로는 키 일치를 알 수 없다. 최초 주입 전 인증서·키의 대응을 검사한다. 첫 부팅 직후 KMU에 있는 키의 서명, DAC 공개키와의 일치, 원본 필드 제거와 나머지 영역 보존을 확인한다. 실패·전원 중단·불일치 시 자동 초기화하거나 재주입하지 않는다.
- **이전 후의 상태를 기준으로 보존한다.** 부팅 후 검증한 공장 정보와 공개키 지문을 보호된 기록에 둔다. 일반 업로드와 OTA에서 공장 페이지·KMU를 다시 쓰지 않는다. MCUboot의 FPROTECT는 켜져 있고 앱의 FPROTECT는 꺼져 있다. 공장 영역의 쓰기 방지와 재부팅 후 서명을 실기로 확인해야 한다.

| 저장 대상 | 유지할 때 | 삭제·교체 경계 |
| --- | --- | --- |
| HUK, KMU의 DAC 개인 키, 공장 페이지 `[0x161000, 0x162000)` | 재부팅, 업데이트, 마지막 관리자 제거와 공장 초기화 후에도 같은 기기를 증명 | 최초 DAC 이전에서 원본 필드만 제거. 폐기와 수리는 별도의 보안 절차로 분리 |
| 패브릭의 운영 키·인증서·권한, Thread 가입 정보와 관련 ITS·ZMS 상태 `[0x162000, 0x16C000)` | 일반 재부팅·갱신·전원 복구 후 재등록 없이 제어 | 관리자 B만 제거하면 A의 권한과 망을 유지. 마지막 패브릭 제거와 명시적 초기화는 따로 시험해 기존 제어와 자동 재가입이 불가능한지 확인 |
| LittleFS `[0x16C000, 0x174000)`와 Arduino Settings `[0x174000, 0x17D000)` | 위 작업 전부에서 보존 | Matter 초기화의 삭제 대상에서 제외한다. 일반 앱과 Matter 간 전환도 현재 보류 |
| 컨트롤러의 관리자별 상태와 시험망 데이터셋 | 정상 재접속과 권한 분리 검사까지 독립 보관 | 해당 시험 종료 후 시험망과 각 관리자 저장소에서 따로 정리한다. 한쪽 제거 후 다른 쪽의 접근도 확인한다. |

끝 주소는 포함하지 않는다. ZMS 초기화는 논리적 삭제다. 모든 바이트가 `0xFF`인지를 조건으로 삼지 않는다. [W04의 모의 시험](<../04_검증 기록/evidence/m42-matter-storage-windows11.json>)과 실제 기기에서의 접근 거부·재가입 검사를 구분한다.

## 운영 키 이전과 오류 주입

신규 구성은 처음부터 PSA를 쓴다. 이전 Mbed TLS 저장소(KVS)의 운영 키를 ITS로 옮기는 `CONFIG_NCS_SAMPLE_MATTER_OPERATIONAL_KEYS_MIGRATION_TO_ITS`를 끈다. Thread는 PSA ITS를 사용하고 신뢰 저장소는 Settings와 ZMS를 사용한다. DAC는 암호화된 KMU로 옮기는 별도 경로다.

[W01 원본 외장 샘플](<../04_검증 기록/evidence/m42-matter-sdk-survey-windows11.json>)은 명령행에서 운영 키 이전을 켰다. 이때 [Kconfig](https://github.com/nrfconnect/sdk-nrf/blob/f0b8ad4c737745efc407b294d99fbc2279ea09a1/samples/matter/common/src/Kconfig#L27-L41)의 실패 시 초기화 기본값이 켜진다. W03 여섯 구성은 모두 이전을 끄고 소스도 빌드에서 제외했다. 향후 기존 키 이전을 시험할 때에는 `CONFIG_NCS_SAMPLE_MATTER_FACTORY_RESET_ON_KEY_MIGRATION_FAILURE=n`을 명시하고 최종 빌드 설정을 다시 확인한다.

[시험 도구](../../tools/ci/m42_matter_security.py)와 [C++ 시험](../../tests/host/m42_migration_fault.cpp)은 고정 SDK의 [이전 관리자](https://github.com/nrfconnect/sdk-nrf/blob/f0b8ad4c737745efc407b294d99fbc2279ea09a1/samples/matter/common/src/migration/migration_manager.cpp)와 `PSAOperationalKeystore.cpp`의 `MigrateOpKeypairForFabric` 본문을 사용한다. Git 원본과 대조하고 임시 폴더에서 컴파일한다. 세 패브릭의 저장소와 암호 연산은 숫자 표식으로, 서버의 초기화 예약은 카운터로 대체했다.

| 두 번째 패브릭에서 실패시킨 작업 | 실패 직후 첫째 / 둘째 / 셋째 키의 위치 | 자동 초기화 끔 | 자동 초기화 켬 · 대조군 |
| --- | --- | --- | --- |
| 기존 키 읽기 | 새 저장소 / 기존 / 기존 | 오류 반환, 예약 0회 | 성공 반환, 예약 1회 |
| 새 저장소 기록 | 새 저장소 / 기존 / 기존 | 오류 반환, 예약 0회 | 성공 반환, 예약 1회 |
| 새 키 기록 뒤 기존 키 삭제 | 새 저장소 / 양쪽 / 기존 | 오류 반환, 예약 0회 | 성공 반환, 예약 1회 |

초기화를 끈 세 경우 모두 장애 제거 후 다시 실행하면 키 세 개가 새 저장소에 보존됐다. 이미 성공한 첫 패브릭의 변경은 남아 있다. 실제 저장소가 양쪽에 키를 보유하면 재시도 전에 동일한 키인지 검증해야 한다. SDK는 이미 대상 키가 존재하면 기존 키를 지울 수 있다. **실물에서의 서명, 전원 차단 후 ITS 복원과 관리자 A·B의 재접속은 미검증이다.** M44에서는 이전 실패와 DAC 초기화 실패를 따로 주입하고 초기화 요청·패브릭 개수·양쪽 제어 및 사용자 영역 보존을 확인한다.

## 이전 시험에서 이어받을 범위

| 근거 | 재사용할 확인 방법 | 추가 실기 |
| --- | --- | --- |
| [M32 공존](<../04_검증 기록/evidence/m32-w10-exact-512b027a/w10-closure-audit.json>) · [M39 무선](<../04_검증 기록/evidence/m39-ncs342-radio-two-dk.json>) | 과거 BLE와 무선 공존의 손실·재연결 측정. 현재 기준은 3.4.2 | BLE 등록 중 Thread 트래픽, 가입 이후 구독 연속성 |
| [M34 저장](<../04_검증 기록/evidence/m34-closure.json>) · [KMU AES](<../04_검증 기록/evidence/m34-standard-kmu-aes-128-runtime.json>) · [BLE 본딩](<../04_검증 기록/evidence/m34-ble-kmu-bond-runtime.json>) | 재부팅 전후 키 활용과 기존 저장소 대조 | DAC 서명과 일치, HUK 유도, 관리자별 운영 키와 권한 |
| [M36 전원 중단](<../04_검증 기록/evidence/m36-nrf54l15dk-mcuboot-swap-power-loss-runtime.json>) · [마감 범위](<../04_검증 기록/evidence/m36-closure.json>) | 같은 배치에서 갱신 단계별 USB 전원 중단과 복귀 확인. 배포 판정은 보류였다. | Matter 수신·교환·이미지 확정의 각 시점과 등록 상태 복구 |
| [M40 Thread](<../04_검증 기록/evidence/m40-ncs342-thread-two-dk.json>) | FTD 리더와 MTD 자식의 IPv6·UDP, 재가입, 데이터셋 정리 | OTBR·RCP, BLE 등록, mDNS, 인증 세션과 제어. M40의 시험망은 재사용하지 않는다. |

## M43 진입 조건

[W03 실측](17_M42_Matter_메모리_실측.md)의 조명 샘플 기준이다. 각 수치는 실행 / 갱신 순서다. 두 보드 모두 공장 영역과 사용자 영역을 위 경계에 보존하고 앱 단독 쓰기만 검토한다. 일반 앱 최대 영역이 Matter 데이터와 겹치므로 프로필 전환은 계속 차단한다.

| 보드·배치 | 유효 한도 KiB | 조명 여유 B | 실패 시 복구와 남은 조건 |
| --- | ---: | ---: | --- |
| Nordic DK · 내장 비압축 | 664 / 664 | 42,688 / 42,688 | 첫 Arduino 빌드 후보. 수신 시작 `0xB6000`을 `0xB7000`으로 고치고 길이·상태 공간·시험 부팅 복귀를 확인할 때까지 OTA 차단 |
| Nordic DK · 내장 압축 | 860 / 492 | 243,392 / 118,912 | 실험용 덮어쓰기. 자동 복귀 불가. 별도 복구가 필요하고 자동 복귀 필수 조합에서는 제외 |
| Nordic DK · 외장 교환 | 1,336 / 1,336 | 724,752 / 724,752 | MX25R64의 용량·지우기 단위, SPI00 소유권, 전원 중단과 교환 복귀를 실물로 확인할 때까지 보류 |
| NU54VDK · 내장 두 방식 | 같은 배치의 계산 한도만 참고 | 미측정 | 설계 검토만 유지한다. 실기 보류 |
| NU54VDK · 외장 | 해당 없음 | 해당 없음 | 현재 보드 정의에 외장 NOR가 없어 제외 |

Arduino 코어와 스케치를 합친 크기, PWM20과 P1.10 소유권을 다시 검사한다. `matter_init.cpp`는 공장 데이터 초기화 전에 `OtaConfirmNewImage()`를 호출한다. 정상 기기 증명·저장소·제어 경로가 검증되기 전에 이미지를 확정하면 이후 실패에서 자동 복귀를 기대할 수 없다. M43에서 확정 시점도 다룬다.

## 재검사

W03 보존 빌드와 같은 Windows 작업 사본에서 NCS 3.4.2와 도구 번들 `5f5ef0cea0`을 사용했다. SDK에 기존 로컬 차이가 있어 깨끗한 CI에서의 재현 여부는 미판정이다.

1. RCP는 NCS 환경에서 `west build -b nrf54l15dk/nrf54l15/cpuapp --sysbuild -d <시험경로>/rcp <SDK>/nrf/samples/openthread/coprocessor -o=-j5`로 빌드한다. 업로드 명령은 실행하지 않는다.
2. `toff`와 `loff` 각각 [W03 도구](../../tools/ci/m42_matter_layout.py)의 `overlays`와 `arguments`를 사용해 별도 `check-toff`와 `check-loff` 디렉터리를 지정한다. `build` 바로 뒤에 `--cmake-only`를 넣고 끝에 `-D<샘플>_CONFIG_<기호>=n`을 세 번 추가한다. 샘플은 `template`과 `light_bulb`, 기호는 `HW_UNIQUE_KEY_WRITE_ON_CRYPTO_INIT`, `NCS_SAMPLE_MATTER_OPERATIONAL_KEYS_MIGRATION_TO_ITS`, `NCS_SAMPLE_MATTER_FACTORY_RESET_ON_KEY_MIGRATION_FAILURE`다.
3. 저장소 루트에서 아래 명령으로 검사한다. `$stage`는 위 세 디렉터리의 상위 경로다. `$cases`와 `$toff`는 [W04와 같은 보존 입력](18_M42_Matter_사용자_데이터_보호.md#재검사)이다. 새로 만든 빌드는 기존 원장의 해시를 대신할 수 없다.

```powershell
$ncs = Join-Path $env:USERPROFILE 'ncs\v3.4.2'
$py = Join-Path $env:USERPROFILE 'ncs\toolchains\5f5ef0cea0\opt\bin\python.exe'
& $py -I -B -X utf8 tools/ci/m42_matter_security.py `
    --workspace $ncs --builds $cases --toff $toff --dry-configs $stage `
    --rcp "$stage/rcp" --compiler 'C:/msys64/ucrt64/bin/g++.exe'
python -B -m unittest discover -s tests/host -p test_m42_matter_security.py
```

W05의 호스트 테스트 10개와 [W04의 회귀 테스트](18_M42_Matter_사용자_데이터_보호.md#재검사) 130개가 통과했다. `PASS_HOST_ONLY`는 보존 빌드와 호스트 시험 범위에만 적용한다.
