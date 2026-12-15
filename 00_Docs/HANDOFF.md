# 개발 인계

**정식 지원 버전은 0.9.0입니다.** Arduino Boards Manager의 [stable 인덱스](../package_nucode_nu54dk_index.json)는 한 버전만 제공합니다. RC 주소를 쓰던 경우 [설치 안내](../README.md#빠른-시작)에 따라 주소를 교체합니다.

## 다음 개발 작업

| 확인할 항목 | 현재 기준 |
| --- | --- |
| 작업 브랜치 | `Dev-0.10.0` · [분기점 5be29b8a](https://github.com/EIDOSDATA/NU54VDK_Arduino_Core/commit/5be29b8ad8d5d42e1f56321786c10fc4ff478557) · [개발 환경과 검사](../CONTRIBUTING.md) |
| 목표 | Nordic nRF54L15 DK를 BLE로 등록하고 Thread에서 조명을 제어한다. [0.10.0 실행 계획](TODO_v0.10.0.md) |
| 완료한 조사 | [W01 · 원본 SDK와 파티션](<00_사전 리서치/06_Matter_지원_사전조사.md>) · [W02 · NCS 3.4.2 고정과 BoardInfo ELF](<04_검증 기록/evidence/m42-ncs342-only-windows11.json>) · [W03 · 메모리와 핀 실측](<02_빌드 설계/17_M42_Matter_메모리_실측.md>) · [W04 · 업로드와 보호 영역](<02_빌드 설계/18_M42_Matter_사용자_데이터_보호.md>) · [W05 · 보안과 시험 장비](<02_빌드 설계/19_M42_Matter_보안과_시험_장비.md>) |
| Windows 빌드 완료 | [M43-W01 · Arduino와 Matter](<02_빌드 설계/20_M43_Matter_Arduino_빌드.md>) · [검사 결과](<04_검증 기록/evidence/m43-matter-build-windows11.json>) · 전용 프로필에서 `template`을 링크하고 Standard Blink의 분리를 확인했다. |
| 런타임 완료 | [M43-W02 · 스케치 API와 큐](<02_빌드 설계/21_M43_Matter_런타임.md>) · [검증 원장](<04_검증 기록/evidence/m43-matter-runtime-windows11.json>) · Windows 호스트 292/292, 거부 시험 34/34. 서명 앱 562,692 B, 정적 RAM 218,987 B. Standard·BLE·Thread 회귀 빌드 완료. |
| 예제·설치 | [M43-W03~W05 · 예제와 설치](<02_빌드 설계/22_M43_Matter_예제와_설치.md>) · [후보별 원장](<04_검증 기록/evidence/m43-matter-examples-windows11.json>) · [소스 78e40be2](https://github.com/EIDOSDATA/NU54VDK_Arduino_Core/commit/78e40be2acc114574a70e264e4880f1e359833cb)에서 만든 로컬 후보 3으로 Windows CLI 10/10, 호스트 319/319, 잘못된 입력 거부 408/408. 설치 예제 215개를 발견했고 공개 예제 검사 문제는 0건이다. |
| M44-W01 준비 | [두 DK의 USB·RCP 점검 원장](<04_검증 기록/evidence/m44-dk-readiness-windows11.json>) · B의 RCP에서 영구 저장소와 KMU 드라이버를 제외했다. 호스트 346/346 통과. A의 HUK·DAC와 부팅 중 KMU 기록 가능성, 두 기기의 배치·갱신 상태는 실물 확인 전이다. 기존 시험망의 본딩·키를 옮기지 않는다. |
| M44-W01 등록 준비 | [등록 사전 점검](<02_빌드 설계/25_M44_W01_등록_사전점검.md>) · Windows에서 개발용 등록 자료와 호스트 357건을 확인했다. |
| M44-W01 현재 | [기기별 보존 조건](<02_빌드 설계/27_M44_W01_기기별_보존_조건.md>) · [원장](<04_검증 기록/evidence/m44-preservation-windows11.json>) · 승인받은 첫 52 KiB에서 A는 로컬 Blink 100 ms, B는 M41과 같은 Blink 250 ms 코드와 일치했다. 나머지 메모리와 키는 읽지 않았다. Windows 378/378, WSL2 가상 PASE 오류·정상 등록 대조 3/3. |
| M44-W01 계측 | [BLE 광고 종료 계측](<02_빌드 설계/29_M44_W01_BLE_광고_종료_계측.md>) · [검증 원장](<04_검증 기록/evidence/m44-advertising-windows11.json>) · 전용 스케치 서명 앱 594,496 B, 정적 RAM 222,571 B. 호스트 421/421 통과. SDK의 마지막 정지 통지와 최종 조회를 대조한다. 실제 무선 중단 시각과 RC4 조명 동작은 미확인이다. |
| M44-W01 다음 순서 | A는 서명 앱만 올려도 기존 Blink 7페이지가 바뀌며, B의 RCP는 20페이지를 교체한다. 기기별 전체 배치와 미확정 갱신, M36 보안 저장소·이전 사본 사용 여부와 복원 근거, A의 키 상태를 먼저 확인한다. 배치 확인 전에는 Matter 상태 주소도 읽지 않는다. M36의 LittleFS 사본과 겹친다. 추가 판독·기록·초기화·DK USB 전달은 승인 전이다. 실물 등록 0/3. |
| M44 호스트 | [WSL2 단일 PC](<02_빌드 설계/26_M44_WSL2_단일_PC_검증.md>) · [기존 원장](<04_검증 기록/evidence/m44-wsl2-windows11.json>) · `NU54-M44-2404`에서 임시 모듈로 내장 BLE 중앙 역할을 확인하고 원상 복구했다. 별도 Ubuntu PC는 실제 USB·BLE 동시 사용 또는 Thread 경로가 막힐 때 검토한다. |
| M44-W01 결합 시험 | [가상 Thread에서 Linux 조명 등록](<02_빌드 설계/28_M44_W01_WSL2_가상_Thread_경로.md>) · [원장](<04_검증 기록/evidence/m44-wsl2-thread-path-windows11.json>) · `routed` 모드에서 가상 Thread 가입 뒤 IP 자동 발견과 등록·CASE 읽기 3/3, 조명 제어·통지 각 20/20. Windows 393/393. 실기에서는 B의 VCOM1과 RTS/CTS, BLE로 Thread 설정 전달, 광고 종료와 실제 경로를 확인해야 한다. `--require-w01-evidence`는 자료 검사 전용이다. M44 실기 0/5. |
| 다음 작업 | M43 4/5. W05의 IDE 2.3.11 Verify 통과. 앱 HEX·BIN은 CLI와 일치하며 자동완성은 미검증이다. W03의 실제 조명 출력은 M44-W02에서 확인한다. [오프라인 입력 대조](<04_검증 기록/evidence/m44-matter-preflight-windows11.json>)와 실기 판정을 구분한다. [M44 컨트롤러 준비](<02_빌드 설계/23_M44_Matter_컨트롤러와_실기_준비.md>)와 [M45 지원표 초안](<02_빌드 설계/24_M45_Matter_지원_범위.md>)을 참조한다. 보드 기록·키 변경·자동 확정·OTA 수신과 공개는 계속 보류한다. |
| 설치 회귀 | [Windows 원장](<04_검증 기록/evidence/m45-matter-regression-windows11.json>) · 후보 3의 권장 예제 205/205와 보완 6/7. [후보 4 소스](https://github.com/EIDOSDATA/NU54VDK_Arduino_Core/commit/2ac1ef2a3bf207d905668c65d0ca78dc5ccbd3f6)의 대표 프로필 18/18에서 TF-M 외장 SPI NOR 실패 해결 완료. 후보 4 전체 212건은 미실행이다. 새 설치·0.9.0 갱신과 호스트 340/340을 확인했다. |
| 조명 검증 입력 | 후보 4에서 템플릿과 조명 설치본 빌드 및 입력 거부 82/82. 후보 3과 서명 앱 HEX·BIN, 부트로더와 공장 데이터가 같아도 ZIP과 캐시는 다르다. 관측 검사기에 `--candidate rc4`를 명시한다. 조명의 정적 RAM 여유는 35,531 B다. B의 5차 RCP는 RAM 설정으로 빌드했으며 실제 VCOM1 흐름 제어는 미확인이다. |
| 향후 방향 | [0.11.0부터 1.0.0까지의 제안과 채택 조건](ROADMAP_TO_1.0.md) |

**장비** — Windows에서 DK 두 대와 BLE 중앙 역할을 확인했다. 두 번째 DK는 RCP 후보로 사용 가능하다. 기존 앱·설정 보존을 확인하기 전에는 기록하지 않는다. [Windows 우선 점검](<02_빌드 설계/19_M42_Matter_보안과_시험_장비.md#windows에서-먼저-확인할-것>) 후 필요한 경우에만 Ubuntu를 검토한다.

**키 보호** — W03의 여섯 이미지는 첫 부팅 때 HUK를 생성하고 DAC 개인 키를 KMU로 옮길 수 있다. 자동 생성을 끈 두 설정에도 HUK가 필요하다. 기기 상태와 이전 성공을 확인하기 전에 키를 다시 넣거나 공장 초기화하지 않는다.

**런타임 제약** — W02의 `begin()`은 기존 HUK와 이미 이전한 개발용 DAC를 요구한다. 미이전 상태에서 자동 주입을 시도하지 않는다. `end()`는 스케치만 분리한다. 부분 초기화 실패나 시작 시간 초과 뒤에는 재부팅이 필요하다. `check_image`는 두 슬롯·서버·증명·저장소·제어 상태를 읽어 후보 여부만 알린다. 실제 확정은 계속 차단한다. SDK의 기존 로컬 변경이 없는 환경과 실물에서의 검증은 남아 있다.

**쓰기가 차단된 이유** — 일반 앱이 Matter 저장소와 겹치고, sysbuild의 기본 기록 순서에는 공장 데이터가 포함된다. M43-W01은 서명 앱 단독 범위를 산출한다. 현재 기기의 배치, 키 상태와 미확정 업데이트를 확인할 방법이 준비될 때까지 Matter 업로드와 두 디버거를 차단한다. 프로필을 바꿔서 공장 데이터를 기록하거나 기존 DK를 초기화하지 않는다.

**업데이트** — [M42-W04의 4 KiB 오차](<02_빌드 설계/18_M42_Matter_사용자_데이터_보호.md#ota-수신-주소와-복구>)를 새 프로필에서 교정했다. 모의 저장장치에서 시작 주소 `0xB7000`과 최대 664 KiB를 확인했다. OTA 자동 시작과 부팅 직후 이미지 확정은 보류한다. 실제 교환·복귀는 M44에서 검증한다. M42-W02의 `0.10.0-rc.1`은 로컬 시험 입력이다.

### 0.9.0 공개본을 확인할 때

| 목적 | 확인할 기준 |
| --- | --- |
| 공개 ZIP 재현 | [`v0.9.0`](https://github.com/EIDOSDATA/NU54VDK_Arduino_Core/releases/tag/v0.9.0)의 제품 소스 `47a0b54e`와 보드 정의 `fe65f2f0`. [정확한 재생성 명령](05_릴리스/v0.9.0/README.md#같은-자산-재생성) |
| 공개 후 문서·인덱스 확인 | `Release-0.9.0`은 이력 정리 전의 커밋을 보존합니다. 분기점 `5be29b8a`와 파일 내용이 같습니다. 설치본에 없는 [예제·도구 문서 링크](05_릴리스/v0.9.0/README.md#설치본의-문서-링크)는 저장소에서 엽니다. |
| Windows 신규 설치·이전 판 갱신 | [공개 인덱스와 CLI 검증](<04_검증 기록/evidence/m41-v090-public-install-windows11.json>)에서 새 설치와 0.8.0·0.8.1·RC3 각각에서 0.9.0으로 갱신한 결과를 확인합니다. |
| 배포 파일과 고지 확인 | [자산 7개 다운로드 결과](<04_검증 기록/evidence/m41-v090-public-assets.json>) · [구성요소와 고지 대조](05_릴리스/v0.9.0/README.md#sdk-표시와-배포-고지) |
| 디버거 시험 재현 | 중단점·실행 재개는 [RC3 실기](05_릴리스/v0.9.0/OZONE_HOST_HANDOFF.md)에서, 한글·기호는 [정식 ZIP의 Windows IDE 시험](<04_검증 기록/evidence/m41-v090-47a0b54e-ide-utf8-windows11.json>)에서 확인했습니다. |
| 이전 버전 재현 | [지원 종료 버전](05_릴리스/README.md)의 태그와 공개 자산을 사용합니다. 0.9.0 설치가 참조하는 별도 `nu54-python` 도구 Release를 유지합니다. |

### 실기 범위와 제외 항목

- Nordic nRF54L15 DK에서 M39의 무선 송수신·BLE 공존과 M40의 OpenThread 가입·복구를 시험했습니다. [무선 결과](TODO_v0.9.0.md#m39-무선-실기-결과) · [OpenThread 결과](TODO_v0.9.0.md#m40-openthread-실기-결과)
- Windows 11에서는 빌드와 디버거가 서로 다른 버전을 사용할 수 있습니다. 콘솔의 `--platform-root`까지 확인합니다. [Windows 설정 경로와 첫 시도](05_릴리스/v0.9.0/OZONE_HOST_HANDOFF.md#격리-프로필에서-재현할-때)
- **NU54VDK 실물 검증은 보류**합니다. macOS에서 Ozone 종료 후 남은 `RUNNING` 표시는 [당시 관찰 기록](<04_검증 기록/evidence/m41-v090-rc3-debug-macos.json>)만 보존하며 추가 조사와 재시험은 제외합니다.

## 개발 환경과 결과 기록

NCS v3.4.2와 보드 서브모듈 `fe65f2f0880bd05b32e562d9bf1ee59142b4f4d3`이 기준입니다. 후속 실기는 실제 보드·프로브와 이미지 해시를 확인한 뒤 진행합니다. [SDK 고정 정보](../tools/ci/ncs-3.4.2.lock.json) · [HIL 안내](../tests/hil/nu54dk/README.md)

v0.7.0 공개 RC1의 USB 실기는 Windows 11, Ubuntu 26.04.1, macOS 27.2.1에서 확인했습니다. Mac·Linux의 SEGGER 라이브러리, SDK GDB 서버, UART 재시험 조건은 해당 버전의 절차를 참조하세요. [v0.7.0 검증 근거](05_릴리스/v0.7.0/TESTING.md) · [macOS 실기 원장](<04_검증 기록/evidence/sdk-w05-macos-public-rc1-runtime.json>) · [Linux 절차](<02_빌드 설계/16_SDK-W05_Linux_실기_검증.md>)

## v0.8.0 마감 기록

| v0.8.0 단계 | 확인한 범위 | 근거 |
| --- | --- | --- |
| M34 저장소·암호화 | Nordic DK에서 전원 재인가 후 앱 데이터·영속 키와 BLE 본딩 보존, 임시 키 소멸, 변조 거부를 확인했습니다. | [M34 마감 원장](<04_검증 기록/evidence/m34-closure.json>) |
| M35 TF-M | Nordic DK의 `tfm_minimal`에서 Non-secure 장애 후 PSA 서비스 복구를 확인했습니다. 호출자 분리 옵션을 켠 시험에서는 두 사용자 스레드의 임시 HMAC 키 접근을 검증했습니다. SDK 주변장치 예제에서 GPIO·IRQ·DMA의 소유권을 검증했습니다. | [M35 실기 기록](<04_검증 기록/README.md#v080-m35-tf-m>) |
| M36 MCUboot | Nordic DK 개발용 프로파일에서 BLE·UART·외장 SPI NOR 서명 전송, 시험 부팅·롤백, 전원 차단 복구와 저장소·본딩 보존을 검증했습니다. | [M36 마감 원장](<04_검증 기록/evidence/m36-closure.json>) |
| M37 패키징·공개 | 지원표를 확정하고 Windows·Ubuntu·macOS 러너와 실물 Mac에서 후보 설치·갱신·빌드를 확인했습니다. 승인된 소스로 태그와 Release를 게시하고 공개 해시와 stable 인덱스 설치를 확인했습니다. | [지원표](05_릴리스/v0.8.0/SUPPORT_MATRIX.md) · [정식 패키지 원장](<04_검증 기록/evidence/m37-v0.8.0-final-package.json>) · [공개 기록](<04_검증 기록/evidence/m37-v0.8.0-publication.json>) |

M37의 설치본 장치 실기는 비공개 RC1을 사용해 Nordic DK 한 대에서 수행했습니다. 마지막으로 확인한 DK 이미지는 시험 키 B·보안 카운터 2를 사용한 확정판입니다. v0.8.0의 Windows·Linux 실물 USB 시험과 NU54VDK 재실기는 `NOT_RUN`입니다. [RC1 실기](05_릴리스/v0.8.0/RC1.md) · [시험 키와 유선 복구](05_릴리스/v0.8.0/SIGNING_RECOVERY.md)

### v0.8.1 업로드 개선 기록

한 대 자동 식별과 여러 대 선택, 별칭 및 실패한 대상의 재시도는 [0.8.1 릴리스 문서](05_릴리스/v0.8.1/README.md)에 정리했습니다. Mac에서 실물 DK를 골랐고 여러 보드에 같은 HEX를 차례로 쓰는 동작은 모의 기록기로 확인했습니다. [보드 선택](<04_검증 기록/evidence/v0.8.1-dk-upload-selection.json>) · [혼합 보드](<04_검증 기록/evidence/v0.8.1-mixed-board-upload.json>) · [여러 DK](<04_검증 기록/evidence/v0.8.1-dk-multi-upload.json>) · [별칭과 재시도](<04_검증 기록/evidence/v0.8.1-board-aliases-retry.json>)

## 과거 결과 찾기

| 필요한 근거 | 문서 |
| --- | --- |
| v0.7.0 공개·설치와 보드별 지원 | [배포 기록](05_릴리스/v0.7.0/RELEASE_CHECKLIST.md) · [SDK 전환 실기](TODO_v0.7.0.md) |
| v0.5.0 공개·지원 경계 | [274번](<04_검증 기록/274_v0.5.0_정식_릴리스_승인과_공개.md>) · [v0.5.0 Testing](<05_릴리스/v0.5.0/TESTING.md>) |
| M29-W01~W08 8/8 완료와 M30 인계 | [ATT/GATT·L2CAP 계약](<01_아두이노 코어 설계/16_M29_ATT_GATT_L2CAP_착수_계약.md>) · [고정 readiness 원장](../variants/nu54dk/m29-ble-readiness.json) |
| M30-W01~W08 완료와 M30-POWER-01 원본 근거 | [Security·Profile·DFU 계약](<01_아두이노 코어 설계/17_M30_BLE_Security_Profile_DFU_착수_계약.md>) · [고정 readiness 원장](../variants/nu54dk/m30-ble-readiness.json) |
| M32 완료 | [M32 완료 TODO](TODO_M32.md) · [287번](<04_검증 기록/287_M32_W12_정합성_감사와_후속_인계.md>) |
| M33 W01-W05 완료 | [M33 TODO](TODO_M33.md)와 연결된 296·298-301번 기록 |
| M32 통합·이력 보관 | [295번](<04_검증 기록/295_M32_문서_전수_정비와_main_Squash_통합.md>) · [이력 보관](M33_HANDOFF.md#m32-원본-이력-보관) |
| 전체 문서 감사 | [문서 안내](README.md) · [감사 원장](document-review.json) |

v0.6.0의 M33-W06은 실기 PASS 46개와 사용자 수락 3개(#29, #40, #44)로 마감했고 #29 분석은 유예했다. HOST-W07의 다섯 환경 및 W08 공개 설치 결과, Ubuntu 26.04.1 native에서 프로브 인식과 잠금 획득까지 확인한 범위는 버전별 기록을 따른다. 이전 Windows 경로 `D:/w06`과 Mac 전달 자료는 당시 실행을 재현할 때 사용한다. [M33 인계](M33_HANDOFF.md), [Mac 인계](MAC_HANDOFF.md), [v0.6.0 검증 기록](05_릴리스/v0.6.0/TESTING.md)
