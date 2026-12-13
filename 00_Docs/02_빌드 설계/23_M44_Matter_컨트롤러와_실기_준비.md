# Matter 컨트롤러와 실기 준비

[실행 계획](../TODO_v0.10.0.md) · [기기 키와 장비](19_M42_Matter_보안과_시험_장비.md) · [Arduino 예제와 설치](22_M43_Matter_예제와_설치.md)

## 2026-12-13 Windows에서 확인한 범위

Windows 11의 개발 환경은 NCS 3.4.2와 도구 모음 `5f5ef0cea0`을 사용한다. PowerShell의 `Get-Command`로 확인한 PATH에 `chip-tool`, `otbr-agent`, `ot-ctl`, `chip-ota-provider-app`과 `docker`가 없다. `usbipd`와 `wsl`은 있다. `wsl --list --verbose`에서 Ubuntu 24.04와 26.04는 WSL 2이며 정지 상태였다. 설치·서비스 시작·USB 전달·무선 검색은 수행하지 않았다. PATH 밖의 도구 존재 여부는 미확인이다.

[이전 조사](19_M42_Matter_보안과_시험_장비.md#장비와-연결)의 Windows BLE 중앙 역할과 IPv6 인터페이스만으로는 Thread 경로, BLE 등록과 DNS-SD를 판정할 수 없다. 고정한 [CHIP Tool 문서](https://github.com/nrfconnect/sdk-connectedhomeip/blob/1206d45da3271670e676f2371670a30154d4429e/docs/development_controllers/chip-tool/chip_tool_guide.md#L45-L64)는 Linux amd64·aarch64와 macOS 소스 빌드를 다룬다. [OTA 제공자](https://github.com/nrfconnect/sdk-connectedhomeip/blob/1206d45da3271670e676f2371670a30154d4429e/examples/ota-provider-app/linux/BUILD.gn#L19-L27)는 Linux 공통 실행 코드에 의존한다. 현재 고정 소스와 호스트에 준비된 Windows 네이티브 일괄 시험 경로는 확인되지 않았다.

## 시험망 제안

Windows에서 편집·빌드·보존 분석을 계속한다. 실물 시험을 승인받으면 보유한 Ubuntu PC에 컨트롤러와 경계 라우터를 함께 두는 구성을 우선 검토한다. 이 문서의 절차는 준비안이며 Ubuntu 자체와 도구의 실제 기동은 미검증이다.

| 구성 | 먼저 확인할 조건 | 중단 조건 |
| --- | --- | --- |
| Ubuntu 호스트 | [Nordic 단일 호스트 구성](https://github.com/nrfconnect/sdk-nrf/blob/f0b8ad4c737745efc407b294d99fbc2279ea09a1/doc/nrf/protocols/matter/getting_started/testing/thread_one_otbr.rst#L10-L36)의 내장 BLE, BlueZ·D-Bus, IPv6와 mDNS, 격리 시험망 | BLE 중앙 역할, 링크 로컬 탐색과 패킷 경로 중 하나라도 미확인 |
| 경계 라우터 | [고정 SDK OTBR 안내](https://github.com/nrfconnect/sdk-nrf/blob/f0b8ad4c737745efc407b294d99fbc2279ea09a1/doc/nrf/protocols/thread/tools.rst#L182-L225)의 `nrfconnect/otbr:fbde28a`와 실제 이미지 digest, IPv6 브리지·포워딩, 관리 포트 노출 범위 확인 | 문서의 privileged 컨테이너와 네트워크 변경은 이번 작업 범위 밖이다. 승인 전에는 실행하지 않는다. |
| DK B의 RCP | Nordic 문서의 nRF52840 예시와 보유한 nRF54L15 DK를 구분한다. [기존 RCP 빌드](19_M42_Matter_보안과_시험_장비.md#장비와-연결)의 UART20, 1,000,000 bps, 하드웨어 흐름 제어를 실제 포트·Spinel 설정과 대조한다. | RCP HEX 시작 주소가 0이며 ZMS `[0x174000, 0x17D000)`이 Arduino Settings와 겹친다. 보존 계획과 대상 확인 전 교체 불가 |
| 컨트롤러 | SDK의 `sdk-connectedhomeip` 커밋 `1206d45da3271670e676f2371670a30154d4429e` 기준으로 chip-tool·OTA 제공자를 빌드하고 버전과 해시만 기록한다. | 관리자 A·B의 개인 키, 저장 경로와 패브릭이 분리되지 않았거나 개발용 PAA 검증이 실패하면 등록 중단 |
| DK A | 빌드 원장의 앱·부트로더·공장 데이터 지문, 실물 배치, 미확정 이미지 유무, HUK 및 DAC의 기존 보관 상태, LittleFS와 양쪽 Settings 보존을 대조한다. | 신규 장치에 서명 앱만 기록해도 초기화되지 않는다. 기존 HUK와 DAC 서명이 확인되지 않으면 시작 거부가 정상이다. 재주입·자동 키 생성 금지 |

WSL 2를 대안으로 사용할 때에는 [USB 장치가 전달 중 Windows와 동시 사용되지 않는 점](https://learn.microsoft.com/en-us/windows/wsl/connect-usb#attach-a-usb-device)을 고려한다. BLE 어댑터와 RCP 직렬 장치 각각의 접근 가능성, [IPv6·멀티캐스트와 Hyper-V 방화벽](https://learn.microsoft.com/en-us/windows/wsl/networking#mirrored-mode-networking), TUN 및 경로를 따로 검증해야 한다. 현재 Windows에서 이를 충족한다고 판정하지 않았다. 별도 장비 구매는 보류한다.

## 실기 시작 전과 기록 기준

1. **기록 승인 전**에는 [배치와 보존 조건](18_M42_Matter_사용자_데이터_보호.md)을 적용한다. A·B의 실물 라벨, USB 연결, UART와 프로브 대응을 다시 확인한다. 이전 COM21·22와 COM19·20은 이력으로만 사용한다. 식별이 불확실하면 포트를 열지 않는다.
2. **운영 데이터**는 기존 시험망과 분리한다. 설정 코드, QR, Thread 데이터셋, 키, 컨트롤러 저장소, 공장 데이터 원문과 무가공 로그를 공유하거나 커밋하지 않는다. 보존 여부를 판정할 때에는 필요한 공개 지문과 시험별 판정만 남긴다.
3. **등록**은 정상 3회 각각 180초 이내, 잘못된 코드 거부 및 등록 후 보안 세션 읽기를 구분한다. 정상 시의 BLE 창 종료, Thread 연결, DNS-SD 발견과 최초 읽기 시각을 분리한다. 네트워크 연결만으로 등록 성공을 판정하지 않는다.
4. **출력과 통지**는 조명 endpoint 1에서 On/Off 10쌍, 밝기 1·127·254와 꺼짐, 구독 후 버튼 누름 10회를 각각 관찰한다. 직전 통지 확인 전 다음 버튼을 누르지 않는다. 설정값 읽기와 실제 LED 출력을 따로 기록한다. 모의 PWM은 여기에 포함하지 않는다.
5. **권한과 복구**는 A와 B의 허용·거부 및 B 제거 후 A 접근 유지, 전원·망·등록 창 복구 각 3회와 재등록 없는 180초 이내 재구독을 기록한다. 마지막 패브릭 제거와 초기화는 별도 승인 전 시행하지 않는다.
6. **OTA**는 수신과 자동 확정을 계속 차단한다. 서명 유효성, 시험 부팅·미확정 복귀, 변조 거부, 다운로드·설치 중단 복구, 동시 BLE·Thread 및 최대 RAM은 모두 실기 항목이다. 앱 단독 쓰기 계획과 후보 판정은 실행 권한을 주지 않는다.

현재 두 DK의 쓰기·등록·실기와 NU54VDK 자체 보드 시험은 모두 보류다. 시험 결과는 [M44 완료 조건](../TODO_v0.10.0.md)별로 실패와 재시도를 나누어 추가한다.
