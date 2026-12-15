# 검증 기록

## 0.10.0 M45 Windows 설치·회귀

[지원 범위와 절차](<../02_빌드 설계/24_M45_Matter_지원_범위.md>) · [후보별 Windows 원장](evidence/m45-matter-regression-windows11.json). 후보 3은 기존 예제 205/205와 보완 6/7이다. 외장 SPI NOR 실패를 수정한 후보 4에서 기존 18개 프로필을 각각 한 번씩 검증했다. 템플릿과 조명 빌드, 거부 82건과 호스트 340건이 통과했다. 두 후보의 결과를 합산하지 않는다.

## 0.10.0 M44 실기 준비

[BLE 광고 종료 계측](<../02_빌드 설계/29_M44_W01_BLE_광고_종료_계측.md>) · [원장](evidence/m44-advertising-windows11.json). Windows CLI에서 시험용 조명 모델을 빌드했다. 호스트 421/421건 통과, 변조 입력 42/42건 거부. 두 DK의 과거 복원 기록을 재대조하고, 가상 입력에서 재광고 후 마지막 정지를 구별했다. 실기 등록 0/3, 현재 보존 상태 미확인. 장치 접근·기록·초기화는 없었다.

[WSL2 가상 Thread 경로](<../02_빌드 설계/28_M44_W01_WSL2_가상_Thread_경로.md>) · [검증 원장](evidence/m44-wsl2-thread-path-windows11.json). 서로 다른 네트워크 공간에서 가상 RCP 두 대와 Linux 조명으로 IP 자동 발견·등록·CASE 읽기와 재접속을 3회 검증했다. SRP와 백본 mDNS 응답도 별도로 대조했다. Windows 393/393. 모드 선택 오류가 있던 중간 실행을 제외했다. 실제 BLE 등록·기기 기록은 미실행이다.

[두 DK의 보존 조건](<../02_빌드 설계/27_M44_W01_기기별_보존_조건.md>) · [제한 판독과 가상 대조 원장](evidence/m44-preservation-windows11.json). 승인 범위인 첫 52 KiB에서 각 기기의 Blink 대조본과 53,244 B가 일치했다. 초기 전송 오류·재시험, 가상 페이지 변경과 M36 이전 사본의 중첩, Windows 호스트 378/378과 WSL2 가상 조명 3/3을 기록했다. 기존 저장소·키 보존은 미확인, 실제 BLE 등록과 Thread 가입은 미실행이다.

[등록 사전 점검](<../02_빌드 설계/25_M44_W01_등록_사전점검.md>) · [개발용 증명과 컨트롤러 준비 원장](evidence/m44-onboarding-windows11.json). 후보 4의 공장 자료, BLE 등록 문자열, 검증자와 인증 선언을 대조했다. 잘못된 입력 16건 거부, 호스트 357/357 통과. 기존 Ubuntu 가상 디스크 경로 오류와 이후 별도 WSL2 시험을 구분한다.

[Windows 한 대의 WSL2 시험](<../02_빌드 설계/26_M44_WSL2_단일_PC_검증.md>) · [호스트 원장](evidence/m44-wsl2-windows11.json). MediaTek 임시 모듈로 BLE 중앙 역할 확인 후 복원, 가상 Spinel·Thread 망 형성, 별도 Linux 조명의 IP 등록·제어·구독과 두 관리자·재접속을 확인했다. 실물 DK와 OTA 전송은 미실행이다.

[두 DK의 USB 이력과 RCP 점검](evidence/m44-dk-readiness-windows11.json) · [시도별 원인과 재현 절차](<../02_빌드 설계/23_M44_Matter_컨트롤러와_실기_준비.md#2026-12-15--m44-w01-기기-대응과-rcp-저장소-분리>). B의 RAM 설정 RCP는 FLASH 106,120 B, 정적 RAM 25,728 B다. 호스트 346/346 통과. 보드 기록, 키 변경과 실제 보존 시험은 하지 않았다.

[조명 후보 지문과 관측 자료 검사](<../02_빌드 설계/23_M44_Matter_컨트롤러와_실기_준비.md#m44-w01w02-관측-자료-대조>) · [오프라인 검사 원장](evidence/m44-matter-preflight-windows11.json). 설치본 지문 5개와 최초 호스트 시험 8건을 대조했다. 첫 누름 전 구독 상태와 연결 시각 검사를 보강해 9건을 재검사했다. 후보 4 추가 후 10건과 두 후보의 조명 앱 모의 보존 검사를 마쳤다. 실제 등록·출력·통지 관측은 미실행이다.

## 0.10.0 M43 Arduino 통합

[W01 · Windows 빌드와 재검사 절차](<../02_빌드 설계/20_M43_Matter_Arduino_빌드.md>)와 [산출물·거부 시험 원장](evidence/m43-matter-build-windows11.json)에 개발 소스의 Matter 스케치와 Standard Blink를 대조한 결과를 기록했다. 두 초기 빌드 실패와 부트로더 보호가 빠진 중간 결과를 따로 보존했다. 보드 업로드, BLE 등록, Thread 제어와 OTA 실기는 `NOT_RUN`이다.

[W02 · 런타임과 메모리 비교](<../02_빌드 설계/21_M43_Matter_런타임.md>)와 [호스트·빌드 원장](evidence/m43-matter-runtime-windows11.json)에 호스트 환경 실패 두 차례와 재시험 292/292, 슬롯 판독 오류, 거부 시험 34/34, Standard·BLE·Thread 회귀와 캐시 해시를 기록했다. 기존 205개 예제는 모두 보였다. 전체 예제 검사는 새 라이브러리에 예제가 없어 실패했다. W03에서 다시 검사한다.

[W03~W05 · 예제와 설치 검증](<../02_빌드 설계/22_M43_Matter_예제와_설치.md>)과 [후보별 Windows 원장](evidence/m43-matter-examples-windows11.json)에 첫 검사 실패와 재시험을 구분했다. 로컬 후보 3에서 설치 예제 215개를 모두 찾았고 공개 예제 검사 문제는 0건이다. Matter 빌드 10/10, 잘못된 입력 거부 408/408, 호스트 시험 319/319, 일반 프로필 3종 분리와 캐시 재검증을 마쳤다. 기존 라이브러리의 대표 빌드 5건과 설치본 런타임 재시험 15건을 구분했다. 첫 실행의 권한 창 대기 후 IDE에서 한글 표시와 Template Verify를 확인했다. 서명 앱 HEX·BIN은 CLI와 일치하고 ELF·MAP 파일 지문 차이는 따로 대조했다. [실기 준비](<../02_빌드 설계/23_M44_Matter_컨트롤러와_실기_준비.md>)는 장치 시험의 성공 판정에 포함하지 않는다.

## 0.10.0 M42 조사와 배치 검증

[Windows 11의 고정 SDK·샘플 구성·빌드 기록](evidence/m42-matter-sdk-survey-windows11.json)과 [사전 조사](<../00_사전 리서치/06_Matter_지원_사전조사.md>)는 Nordic DK 대상이다. Arduino 통합, 실물 등록, 재부팅과 OTA 복구는 [M42~M45 계획](../TODO_v0.10.0.md)에서 추적한다.

[W02 · NCS 3.4.2 고정과 설치본 BoardInfo 빌드](evidence/m42-ncs342-only-windows11.json)는 Windows 11에서 코어 버전별 선택, 이전 SDK 거부, 로컬 시험 ZIP과 ELF를 대조한 결과다. 첫 빌드의 헤더 탐색 실패와 수정 후 결과를 함께 기록했다.

[W03 · 메모리와 핀 검증](<../02_빌드 설계/17_M42_Matter_메모리_실측.md>)과 [산출물별 해시 및 여유](evidence/m42-matter-layout-windows11.json)에 두 샘플과 세 배치의 결과를 남겼다. 첫 조명 링크 실패, NFC 출력 제외, 외장 슬롯 경고를 포함한다. 보드 업로드는 수행하지 않았다.

[W04 · 사용자 데이터 보호](<../02_빌드 설계/18_M42_Matter_사용자_데이터_보호.md>)와 [영역별 전후 비교](evidence/m42-matter-storage-windows11.json)에서 앱 단독 기록을 모의 시험했다. 여섯 빌드에서 일반 업로드를 거부했으며, 내장 비압축 OTA 수신 주소와 부트로더의 불일치를 확인했다. 장치에 쓰지 않았다.

[W05 · 보안과 장비](<../02_빌드 설계/19_M42_Matter_보안과_시험_장비.md>)와 [Windows 검증 원장](evidence/m42-matter-security-windows11.json)에 개발용 인증서와 키 대응 6건, 운영 키 이전 장애 3종, HUK 자동 생성 제외 설정 2건, RCP 빌드와 Windows 장비 확인 결과를 기록했다. 장치 키 쓰기, BLE 등록과 Thread·OTA 실기는 미실행이다.

## 0.9.0 정식 공개

[Windows 11 공개 설치·갱신](evidence/m41-v090-public-install-windows11.json)에서 신규, 0.8.0, 0.8.1, RC3의 네 경로를 확인했다. 네 설치본의 Standard Blink HEX와 두 디버거의 한글 오류 바이트가 각각 기존 기록과 일치했다. [지원 종료한 코어 Release와 보존한 파일](evidence/m41-v090-support.json)

Windows IDE 한글 표시를 확인한 `47a0b54e`를 `v0.9.0`으로 게시했다. 공개 파일 7개를 다시 내려받아 기존 시험본과 대조했다. [공개 파일·주소·해시](evidence/m41-v090-public-assets.json) · [정식 설치와 변경 사항](../05_릴리스/v0.9.0/README.md) · [보드별 검증 범위](../05_릴리스/v0.9.0/SUPPORT_MATRIX.md)

## v0.9.0 M41 공개 RC3

수정 소스 `6d0881d3`에서 만든 `0.9.0-rc.3`을 공개했다. GitHub Actions에서 재생성한 배포 자산 7개를 게시한 뒤 공개 URL에서 파일을 내려받아 해시와 크기를 검증했다. [RC3 패키지](evidence/m41-v090-rc3-package.json) · [공개 검증](evidence/m41-v090-rc3-publication.json) · [설치 안내](../05_릴리스/v0.9.0/RC3.md)

Windows 11에서 공개 RC3 신규 설치와 0.8.0·0.8.1·RC2 갱신을 확인했다. 네 경로의 Standard Blink HEX가 같았다. 기본 환경을 갱신한 뒤 업로드 원본의 86행 중단점, 변수, 호출 스택, 한 줄 실행, 재개와 LED0 재점멸을 확인했다. RC3의 한글 출력 오류는 이후 개발 소스 `47a0b54e`에서 수정했다. [Windows 설치·갱신](<evidence/m41-v090-rc3-public-install-windows11.json>) · [IDE 실기](<evidence/m41-v090-rc3-arduino-debug-windows11.json>) · [한글 출력 수정 검증](<evidence/m41-v090-debug-console-utf8-windows11.json>)

Ubuntu 26.04.1 LTS에서 공개 RC3를 신규 설치하고 Nordic DK(3094)에서 기본 디버거와 Ozone 3.52a의 중단점·재개를 확인했다. 기본 디버거의 변수·호출 스택·한 줄 실행과 Ozone 재개 후 사용자 LED0 재점멸도 기록했다. [Ubuntu 공개 RC3 실기](evidence/m41-v090-rc3-debug-ubuntu.json)

macOS 27.2.1에서 공개 RC3를 격리 설치하고 Nordic DK(3094)에 한 번 업로드했다. 같은 ELF에서 Arduino IDE의 86행 중단점·변수·스택·Step Over와 Ozone의 86행 중단점 두 차례, 재개 후 사용자 LED0 확인과 두 세션의 잠금 반환을 기록했다. [macOS 공개 RC3 실기](evidence/m41-v090-rc3-debug-macos.json)

## v0.9.0 M41 정식 번호 패키지

최종 후보 `47a0b54e`로 정식 번호 자산을 재생성했다. Mac의 IDE와 세 운영체제의 CLI에서 신규 설치·직접 갱신을 각각 확인했다. CLI 빌드 9건의 Blink HEX와 ELF 로드 구간 해시가 일치했다. Mac IDE의 0.8.1 갱신은 같은 프로필에서 재시도해 통과했다. [설치·재현 절차](../05_릴리스/v0.9.0/README.md) · [자산 원장](evidence/m41-v090-final-package.json) · [macOS IDE·CLI](evidence/m41-v090-47a0b54e-install-macos.json) · [Windows·Ubuntu CLI](evidence/m41-v090-47a0b54e-install-windows-linux.json)

Windows 11에서 공개 RC3와 0.9.0 후보로 같은 디버그 오류를 유도했다. Arduino IDE 2.3.11의 `gdb-server` 탭에서 후보의 보드 안내와 `확인(✓, Verify)`을 포함한 오류가 정상 표시됐다. 보드에 다시 쓰지 않았다. [IDE 화면 대조·실행 경로](evidence/m41-v090-47a0b54e-ide-utf8-windows11.json)

코어 ZIP의 라이선스 원문 4개·고지 2개와 별도 Python 도구에 동봉한 고지 60개를 고정 해시와 대조했다. [파일 대조 기록](evidence/m41-v090-47a0b54e-notices.json) · [배포 승인 범위](../05_릴리스/v0.9.0/README.md#sdk-표시와-배포-고지)

### 이전 후보와 실행기 수정 이력

이전 후보 `bd7805c0`은 Ozone 프로젝트 생성기 수정 당시의 기록이다. [당시 자산 원장](https://github.com/EIDOSDATA/NU54VDK_Arduino_Core/blob/3fa2141795c9e32c3cff5c3c48bc7cfedb9c1b67/00_Docs/04_검증%20기록/evidence/m41-v090-final-package.json) · [macOS IDE·CLI](evidence/m41-v090-final-macos.json) · [Windows·Ubuntu CLI](evidence/m41-v090-final-windows-linux.json)

0.9.0-rc.2를 공개 RC 인덱스로 macOS Arduino CLI에 신규 설치했다. Windows 11에서는 RC2 기본 런처의 `_socket` 오류를 재현했다. 디버거 Python 경로를 임시로 바꿔 실제 Ozone 3.50a 연결·Blink 하드웨어 중단점·재개를 확인했다. 사용자가 재개 후 LED0 점멸을 육안으로 확인했다. Ubuntu 26.04.1 LTS에서는 SDK Python 로딩 오류와 Ozone 3.40i 대상 연결 실패를 기록했다. 임시 Python 실행기와 Ozone 3.52a로 같은 업로드 ELF의 하드웨어 중단점과 재개를 확인했고, 사용자가 LED0 점멸을 육안으로 확인했다. [Ubuntu 실기 원장](evidence/m41-v090-ozone-ubuntu-runtime.json) · [Windows 11 실기 원장](evidence/m41-v090-ozone-windows11-runtime.json) [공개 RC2 설치 원장](evidence/m41-v090-rc2-public-install-macos.json) · [새 PC에서 실기 시작](../05_릴리스/v0.9.0/OZONE_HOST_HANDOFF.md)

**Windows 11 · 로컬 `0.9.0-rc.3` · PASS.** 첫 **Start Debugging**으로 Boards Manager의 `python.exe`가 Ozone 3.50a를 열었다. Standard Blink를 한 번 업로드한 뒤 같은 세션에서 `Blink.ino` 86행의 하드웨어 중단점에 두 번 멈췄다. 두 번 모두 PC는 `0x0000BE32`였다. 두 번째 재개 후 사용자가 LED0 재점멸을 확인했고 Ozone을 종료했다. [Windows 11 수정본 실기 원장](evidence/m41-v090-ozone-launcher-fix-windows11.json)

## v0.9.0 M41 RC1 설치

후보의 ZIP·인덱스를 두 번 생성해 대조했다. macOS에서 실제 IDE 카드의 신규 설치·0.8.1 갱신과 독립 CLI 설치본의 Blink 빌드를 확인했다. Windows·Ubuntu 러너에서도 신규·갱신 4개 경로 모두 설치 파일 검증과 Blink 빌드가 통과했다. [RC1 결과](../05_릴리스/v0.9.0/RC1.md) · [지원표](../05_릴리스/v0.9.0/SUPPORT_MATRIX.md) · [자산 해시](evidence/m41-v090-rc1-package.json) · [macOS IDE·CLI](evidence/m41-v090-rc1-boards-manager.json) · [Windows·Ubuntu](evidence/m41-v090-rc1-windows-linux.json)

같은 RC1으로 공개 0.8.0에서 직접 갱신한 결과는 macOS IDE·CLI, Windows·Ubuntu 러너 CLI에서 확인했다. Mac의 갱신 설치본에서 9개 Feature set의 기존 대표 예제 16종을 두 보드 메뉴로 빌드한 결과는 32/32 통과다. [0.8.0 직접 갱신](evidence/m41-v090-rc1-direct-080.json) · [설치본 예제별 결과](evidence/m41-v090-rc1-installed-examples.json)

## v0.9.0 개발판 Arduino IDE 디버깅

macOS의 Arduino IDE 2.3.11이 Nordic DK 두 대를 선택 창에 표시했다. 한 대를 골라 온보드 J-Link로 연결했고, Blink 86행 중단점에서 프로그램 카운터가 `0xbe32`인 것을 확인했다. **Step Over**로 한 줄을 실행하고 변수 `high`의 `false`와 `true`를 관측했다. **Continue**로 재개한 뒤 LED0의 전환 간격 중앙값은 250.54 ms였다.

IDE에서 Blink 사본을 연 상태로 다른 ELF가 올라간 보드를 선택한 시험도 진행했다. 두 번째로 디버그 버튼을 누르자, IDE가 해당 보드에 마지막으로 업로드한 ELF에 기록된 저장소의 Blink 소스를 열었다. 버튼을 두 번 누르는 동안 펌웨어 쓰기는 없었다. NU54VDK 실물과 Windows·Linux 호스트의 디버그 실기는 미실행이다. [IDE 실기 원장](evidence/v090-arduino-native-debug.json) · [사용 방법](<../02_빌드 설계/05_업로드와_디버그.md#arduino-ide-2에서-스케치-디버깅>)

**Ozone에서 열기.** 최초 실행기 검증에서는 macOS IDE에서 별칭으로 선택한 Nordic DK의 ELF를 시험용 프로그램이 읽는 데까지 확인했다. 이후 같은 보드에서 실제 Ozone 3.52a가 `2caf79ba` 프로젝트를 읽을 때 오류 86이 발생했고 임시 프로젝트를 수동 보정하면 디버깅이 가능했다. 수정 후보에서 별칭으로 같은 보드를 고르자 프로젝트 편집과 재플래싱 없이 중단점에서 멈췄고, 재개 뒤 사용자가 LED0 점멸을 확인했다. 핀 전환 간격 중앙값은 250.515 ms였다. [수정 설치본 Ozone 실기 원장](evidence/m41-v090-ozone-fixed-runtime.json) · [최초 실행기 원장](evidence/v090-ozone-optional.json) · [릴리스 문서의 실기 범위](../05_릴리스/v0.9.0/README.md#ozone-프로젝트-수정과-실기-범위)

## v0.9.0 M40 OpenThread

Nordic DK 두 대에서 FTD 부모와 수면형 MTD 자식이 망을 구성했다. 부모 연결 단절, 자식 재부팅, 부모 재부팅 뒤의 복구와 양방향 IPv6/UDP를 확인했다. [결과와 사용 범위](../TODO_v0.9.0.md#m40-openthread-실기-결과) · [역할·폴링·UDP·이미지 원장](evidence/m40-ncs342-thread-two-dk.json)

## v0.9.0 M39 무선 송수신과 BLE 공존

Nordic DK 두 대에서 IEEE 802.15.4·ESB 양방향 송수신, 필터, 무응답 재시도와 재시작을 확인했다. 두 BLE 공존 조합에서 Mac은 각각 7개 NUS 응답의 전체 바이트를 확인했다. [실기 결과와 제한](../TODO_v0.9.0.md#m39-무선-실기-결과) · [장치별 기록과 이미지 해시](evidence/m39-ncs342-radio-two-dk.json)

## v0.9.0 M38 무선 빌드

NCS 3.4.2에서 두 보드 메뉴로 24회 빌드에 성공했고, 호환되지 않는 조합 4회가 예상 사유로 거부됐다. Standard Blink와 0.8.0 대조 결과, 무선 예제별 Flash·RAM 및 프로파일 복귀 시 재사용한 캐시 키를 기록했다. [결과표와 재현 명령](../TODO_v0.9.0.md#두-보드의-빌드-결과) · [검증 원장](evidence/m38-radio-builds-ncs342.json)

## v0.8.1 정식 공개

GitHub Release의 자산 7개를 내려받아 공개 전 기록한 SHA-256·크기와 대조했고 `main`의 stable 인덱스는 0.8.1만 제공한다. Apple Silicon Mac에서 신규 설치와 이전 두 버전에서의 갱신을 확인했고 세 설치본의 Standard Blink HEX가 일치했다. IDE 2.3.11의 빈 프로필에서도 0.8.1 설치를 확인했다. [공개 IDE 설치 원장](evidence/v0.8.1-public-ide.json) · [공개 설치·갱신 원장](evidence/v0.8.1-public-install.json) · [공개 자산 검증 원장](evidence/v0.8.1-public-assets.json)

## v0.8.1 정식 번호 · 공개 전 설치

RC1의 소스로 0.8.1 패키지를 두 번 생성하고, 게시 예정 인덱스가 0.8.1만 제공하는지 확인했다. Mac에서는 신규 설치·0.7.0에서 갱신·0.8.0에서 갱신한 설치본 각각에서 Standard Blink가 같은 HEX를 생성했다. [후보 자산과 재현성 원장](evidence/v0.8.1-final-package.json) · [Mac 설치·갱신 원장](evidence/v0.8.1-final-macos-install.json) · [버전별 안내](../05_릴리스/v0.8.1/README.md)

## v0.8.1 RC1 · Boards Manager

| 환경 | 확인한 범위 | 기록 |
| --- | --- | --- |
| Apple Silicon Mac | IDE와 CLI의 신규 설치·공개 0.8.0 갱신. 두 Nordic DK의 펌웨어를 보존하며 설치본의 별칭 입력칸과 대상 선택 체크박스를 확인했다. | [macOS 설치·IDE·장치 선택](evidence/v0.8.1-rc1-boards-manager.json) |
| Windows Server 2025·Ubuntu 24.04 러너 | CLI 신규 설치·공개 0.8.0 갱신 네 경로에서 각각 설치 파일 1,003개를 대조했다. 네 Standard Blink 빌드가 같은 HEX를 생성했다. | [Windows·Ubuntu 설치와 빌드](evidence/v0.8.1-rc1-windows-linux-install.json) |

후보 소스와 ZIP·인덱스 해시, 재생성 명령은 [0.8.1 RC1 릴리스 문서](../05_릴리스/v0.8.1/RC1.md)에 있다.

## v0.8.1 개발판 · DK 업로드 대상 선택

Mac에서 실물 DK 한 대의 자동 선택을 확인한 뒤 두 대를 함께 연결했다. 각 보드의 VCOM0·VCOM1을 번갈아 선택한 네 번 모두 해당 USB 장치의 J-Link와 일치했다. 두 대에서 포트를 고르지 않은 경우, 존재하지 않는 포트, 선택한 포트와 고정한 프로브가 서로 다른 경우에는 모두 중단했다. 두 보드의 펌웨어를 유지했다. [대상 선택 기록](evidence/v0.8.1-dk-upload-selection.json)

여러 DK 모드는 IDE 2.3.11에서 메뉴를 확인하고 Standard Blink를 빌드했다. 실제 두 DK의 체크박스는 A만·B만·모두 선택·취소·창 닫기를 시험했다. 한 HEX를 여러 보드에 쓰는 순서와 오류 처리는 모의 기록기로 확인했다. [여러 DK 업로드 기록](evidence/v0.8.1-dk-multi-upload.json)

후속 변경에서 NU54VDK의 온보드 CMSIS-DAP과 Nordic DK의 J-Link를 같은 창에서 선택하도록 했다. 실제 Mac에서 Nordic DK 두 대를 선택하고, 모의 기록기로 두 모델의 혼합 순서·HEX 일치·백엔드 분리를 확인했다. NU54VDK 실물은 이번 시험에 연결하지 않았다. [혼합 보드 기록](evidence/v0.8.1-mixed-board-upload.json)

Mac에서 Nordic DK 두 대의 별칭을 독립된 사용자 데이터 폴더에 저장한 뒤 새 프로세스에서 복원하고, 각 보드 및 두 보드 동시 선택을 확인했다. 펌웨어 쓰기는 모의 기록기로 시험했다. 실패·미시도 대상만의 재선택, 두 번째 오류, 일부 제외, 다른 장치가 같은 포트를 차지한 경우를 확인했다. [별칭과 재시도 검증](evidence/v0.8.1-board-aliases-retry.json)

<a id="v080-m37-공개-후보-검증"></a>

<a id="v080-m37-배포-후보-검증"></a>

## v0.8.0 M37 패키지와 공개 검증

| 검증 대상 | 결과와 증거 |
| --- | --- |
| 정식 공개 | 검증한 소스에 붙인 태그, 고지 정정과 함께 게시한 자산의 크기·SHA-256, 공개 stable 인덱스로 확인한 설치 결과를 기록했다. [공개 검증 원장](evidence/m37-v0.8.0-publication.json) · [정식판 안내](../05_릴리스/v0.8.0/README.md) |
| 정식 배포 후보 | RC1과 같은 소스의 v0.8.0 ZIP·인덱스·매니페스트를 재현했다. 세 OS 러너와 실물 Mac에서 신규 설치·v0.7.0 갱신·예제 빌드를 확인했다. [정식 패키지 원장](evidence/m37-v0.8.0-final-package.json) · [자산 해시](../05_릴리스/v0.8.0/RELEASE_CANDIDATE.md) |
| 비공개 RC1 | Mac 설치·갱신과 Nordic DK의 Blink, SerialEcho, 저장소·PSA, 서명 전송·롤백·유선 복구를 확인했다. [RC1 패키지·실기 원장](evidence/m37-v0.8.0-rc1-package-and-runtime.json) |
| TF-M 보호와 앱 데이터 이전 | Nordic DK에서 UART 보조 슬롯 쓰기 제한, Non-secure 쓰기 보호, 기존 `nucode/` 앱 레코드의 시험 부팅·롤백 후 보존을 확인했다. [보호·이전 실기](evidence/m37-nrf54l15dk-release-boundaries-runtime.json) |
| 공개 v0.7.0에서 최초 전환 | 기존 `ble`에서 TF-M으로 정상 전환한 뒤, 불완전한 설치에서 유선 복구한 뒤 각각 EEPROM·앱 데이터·기존 BLE 본딩을 확인했다. [전환·복구 실기](evidence/m37-nrf54l15dk-public-070-relayout-runtime.json) |
| 서명 키·보안 카운터 | Nordic DK에서 시험 키 교체, 미승인 키·이전 키·낮은 카운터 거부와 승인 이미지 유선 복구를 확인했다. [서명·복구 실기](evidence/m37-nrf54l15dk-signing-rotation-recovery-runtime.json) |

두 보드의 Feature set별 공개·실험·개발 지원 범위는 [v0.8.0 지원표](../05_릴리스/v0.8.0/SUPPORT_MATRIX.md)에 있다.

## v0.8.0 M36 메모리 레이아웃과 롤백

Nordic DK용 MCUboot 후보 빌드, DTS의 저장소 비중첩, 고정 imgtool의 최대 코드 예산·변조·크기 초과를 확인했다. [레이아웃 원장](evidence/m36-nrf54l15dk-layout.json) · [주소와 합격 기준](<../01_아두이노 코어 설계/25_M36_Nordic_DK_메모리_레이아웃과_롤백.md>)

같은 DK에서 TF-M 결합 서명 이미지의 부팅, 기존 Settings/ZMS 36 KiB의 Secure 스테이징, EEPROM·본딩 설정 레코드 보존과 확정 전 롤백을 확인했다. [결합 이미지 실기와 ELF·HEX 해시](evidence/m36-nrf54l15dk-combined-runtime.json)

후속 실기에서 기준판, 시험판과 롤백 뒤 기준판의 LittleFS 파일·볼륨 해시가 일치했다. 세 부팅에서 기존 M34 본딩의 L4 암호화 재연결과 GATT 읽기를 확인했다. [LittleFS·본딩 실기와 ELF·HEX 해시](evidence/m36-nrf54l15dk-littlefs-bond-runtime.json)

KMU 슬롯 128의 같은 보호형 AES-128 키를 재사용해 기준판, 시험판과 확정 전 롤백 뒤 기준판에서 같은 암호문을 읽고 변조된 태그를 거부했다. [KMU 실기와 ELF·HEX 해시](evidence/m36-nrf54l15dk-kmu-rollback-runtime.json)

최초 주소 전환 중 전원을 차단했다. 재인가 뒤 불완전한 이미지를 거부했고, 유선 복원 후 이전 펌웨어의 확정 부팅, EEPROM과 기존 BLE 암호화 재연결을 확인했다. [전원 차단과 복원 실기](evidence/m36-nrf54l15dk-relayout-power-loss-runtime.json)

Settings/ZMS 36 KiB의 첫 4 KiB를 쓴 뒤 DK 전원을 차단했다. 재인가 후 기준판으로 자동 롤백했고, 유효 표식이 없는 사본의 거부, 기존 EEPROM 및 같은 BLE 본딩의 L4 암호화 재연결을 확인했다. [사본 기록 중 전원 차단 실기](evidence/m36-nrf54l15dk-settings-copy-power-loss-runtime.json)

Settings/ZMS 36 KiB의 사본과 마지막 유효 표식을 쓴 뒤 DK 전원을 차단했다. 재인가 후 기준판이 완전한 사본을 인식했고, 기존 EEPROM과 같은 BLE L4 본딩이 유지됐다. [유효 표식 기록 후 전원 차단 실기](evidence/m36-nrf54l15dk-settings-validity-power-loss-runtime.json)

MCUboot offset swap의 섹터 8에서 첫 복사와 상태 기록을 마친 뒤 DK의 전원을 차단했다. 재인가 후 기록된 다음 단계에서 swap을 재개해 서명 시험판을 부팅했고, EEPROM과 같은 BLE L4 본딩이 유지됐다. [MCUboot swap 중 전원 차단 실기](evidence/m36-nrf54l15dk-mcuboot-swap-power-loss-runtime.json)

MCUboot 시험판이 기본 슬롯에 부팅 확정 표식을 기록한 뒤 DK의 전원을 차단했다. 재인가 후 같은 확정 이미지가 부팅했고, EEPROM과 기존 BLE L4 본딩이 유지됐다. [부팅 확정 전원 차단 실기](evidence/m36-nrf54l15dk-mcuboot-confirm-power-loss-runtime.json)

새 TF-M 레이아웃에서 BLE로 전송한 서명 변조본을 MCUboot가 거부했다. 16 KiB 수신 뒤 연결을 끊고 오프셋 0부터 정상 이미지를 다시 전송해 시험 부팅, EEPROM 보존, 기존 BLE L4 재연결을 확인했다. [BLE 서명 업데이트 실기](evidence/m36-nrf54l15dk-ble-signed-update-runtime.json)

새 TF-M 레이아웃에서 MCUboot의 UART 복구 기능이 서명 변조본의 시험 부팅 요청을 거부했다. 16 KiB 수신 뒤 UART를 닫았다가 오프셋 0부터 정상 이미지를 다시 전송했다. 시험 부팅, 기존 EEPROM과 BLE L4 본딩 유지를 확인했다. [UART 서명 업데이트 실기](evidence/m36-nrf54l15dk-uart-signed-update-runtime.json)

새 TF-M 레이아웃에서 DK의 온보드 SPI NOR를 보조 슬롯으로 사용했다. 서명 변조본 거부, 16 KiB 수신 뒤 J-Link 전송을 중단하고 정상 이미지를 처음부터 다시 보낸 시험 부팅, 확정 전 롤백과 EEPROM·BLE L4 본딩 유지를 확인했다. [외장 SPI NOR 서명 업데이트 실기](evidence/m36-nrf54l15dk-external-signed-update-runtime.json)

Standard와 M36 서명 업데이트 프로파일 세 개를 동일 Blink로 빌드했다. Nordic DK의 업로드와 LED0 동작, 이미지별 Flash·RAM을 대조했다. [M36 Arduino Feature set 실기](evidence/m36-nrf54l15dk-feature-sets-runtime.json)

통합 BLE·UART·외장 SPI NOR 프로파일의 서명 시험판을 해당 경로로 전송했다. Nordic DK에서 시험 부팅, 미확정 롤백, EEPROM과 기존 BLE 본딩 보존을 확인했다. [통합 프로파일 서명 전송 실기](evidence/m36-nrf54l15dk-feature-sets-transfer-runtime.json)

통합 BLE 프로파일에서 섹터 45의 두 번째 swap 상태 기록 후 Nordic DK 전원을 차단했다. 재인가 뒤 섹터 46부터 교환이 진행됐고 서명 시험판 부팅과 EEPROM·기존 L4 본딩 유지를 확인했다. [통합 BLE swap 전원 차단 실기](evidence/m36-nrf54l15dk-feature-set-swap-second-phase-power-loss-runtime.json)

통합 BLE·UART·외장 SPI NOR의 기본 Blink 빌드 3/3에서 기존 KMU 슬롯 128의 접근 정책과 SICR 비중첩을 확인했다. 슬롯 재배정이 필요 없어 DK에서는 키 이전을 다시 실행하지 않았다. [통합 프로파일 KMU 배정 원장](evidence/m36-nrf54l15dk-feature-sets-kmu-slot-audit.json) · [기존 슬롯 128 롤백 실기](evidence/m36-nrf54l15dk-kmu-rollback-runtime.json)

Nordic DK의 개발용 프로파일을 M36 합격 기준과 대조했다. 기존 실기 근거, 마감 재시험 및 공개 전 검증 항목을 기록했다. [M36 마감 원장](evidence/m36-closure.json)

## v0.8.0 M35 TF-M

Nordic nRF54L15 DK 한 대에서 NCS 3.4.2의 두 `/ns` 예제가 sysbuild와 실기를 통과했다. [빌드·실기 원장](evidence/m35-tfm-ns-nrf54l15dk-runtime.json) · [메모리·주변장치 소유권과 합격 기준](<../01_아두이노 코어 설계/24_M35_TF-M_보안_영역_및_리소스_소유권.md>)

Arduino `tfm_minimal`은 같은 DK에서 PSA 정상·권한 거부, Non-secure panic 뒤 재기동과 서비스 복원을 통과했다. [Arduino 실기 원장](evidence/m35-tfm-arduino-ns-runtime.json)

동일 휘발성 키 ID의 소유자 HMAC과 다른 사용자 스레드의 HMAC·삭제 거부를 같은 DK에서 확인했다. [호출자별 키 소유권 실기](evidence/m35-tfm-arduino-key-owners-runtime.json)

DK 전용 GPIO 보정의 Secure SPIM21·EasyDMA 소유권, SPI 패드 디지털 신호 3/3, P1.13의 전기적 입력 IRQ 2/2와 시험 후 복원을 확인했다. [주변장치 실기와 산출물 해시](evidence/m35-tfm-peripheral-ownership-runtime.json)

## v0.8.0 M34 저장소와 암호화

| 확인할 내용 | Nordic nRF54L15 DK 실기 기록 |
| --- | --- |
| M34 합격 기준, 마감 빌드와 추가 실기 | [마감 원장](evidence/m34-closure.json) · [지원표와 판정](<../01_아두이노 코어 설계/23_M34_저장소와_암호화_지원_및_검증.md#m34-마감-판정>) |
| 앱 데이터의 쓰기·읽기·전원 재인가·삭제 | [Settings/ZMS 23/23](evidence/m34-standard-storage-runtime.json) |
| `ble` 앱 데이터와 BLE 본딩 공존 | [전원 재인가 후 값 유지와 본딩 재연결, 앱 삭제 후 본딩 유지](evidence/m34-ble-storage-bond-runtime.json) |
| `ble` 본딩 중 AES-128-GCM·ECDSA P-256 | [정상·변조 거부, CRACEN 호출과 기존 본딩 재연결 25/25](evidence/m34-ble-psa-cracen-runtime.json) |
| `ble` KMU 영속 AES-128-GCM 키와 본딩 공존 | [전원 재인가·내보내기 거부·슬롯 정리와 기존 본딩 재연결 29/29](evidence/m34-ble-kmu-bond-runtime.json) |
| `secure_ble_dfu`의 서명된 업데이트와 EEPROM·BLE 본딩 | [서명 OTA, EEPROM 값과 기존 L4 본딩 보존 1/1](evidence/m34-secure-ble-dfu-storage-bond-runtime.json) |
| PSA 난수와 임시 HMAC 키 수명 | [임시 키 생성·삭제·전원 재인가](evidence/m34-standard-psa-volatile-runtime.json) |
| AES-128-GCM과 ECDSA P-256 | [정상 벡터와 변조 거부 30/30](evidence/m34-standard-aes-gcm-ecdsa-runtime.json) |
| KMU 영속 AES-128-GCM 키 | [전원 재인가·삭제·슬롯 정리 19/19](evidence/m34-standard-kmu-aes-128-runtime.json) |

## v0.7.0 SDK 전환

| 확인할 내용 | 기록 |
| --- | --- |
| NCS 3.4.2 개발 소스 빌드 | [Arduino 예제 204개](evidence/sdk-w03-ncs-3.4.2-arduino-examples.json), [Zephyr 시험 210개](evidence/sdk-w03-ncs-3.4.2-zephyr-build-ci.json) |
| 실기 준비 | [Nordic nRF54L15 DK 3대의 J-Link와 UART 열거](evidence/sdk-w04-nrf54l15dk-preflight.json). 타깃 접속 0회, 펌웨어 쓰기 0회. [실기 범위와 기존 보드 시험 결과](../TODO_v0.7.0.md#sdk-w04-fixture) |
| 공개 RC1 | [배포 자산, 세 OS 설치 CI와 Windows 격리 CLI](evidence/sdk-w05-public-rc1.json), [Boards Manager RC 인덱스](https://github.com/EIDOSDATA/NU54VDK_Arduino_Core/releases/download/v0.7.0-rc.1/package_nucode_nu54dk_rc_index.json) |
| 공개 RC1의 Windows 11 실기 | [기본 Arduino 프로필 설치, IDE 메뉴, J-Link, UART, 하드웨어 중단점](evidence/sdk-w05-windows-public-rc1-runtime.json) |
| 공개 RC1의 Ubuntu 26.04.1 LTS x86_64 실기 | PASS. [Boards Manager 갱신, IDE 메뉴, Blink LED, 하드웨어 중단점과 재개, SerialEcho 6/6 및 재시도](evidence/sdk-w05-linux-public-rc1-runtime.json), [Linux 검증 절차](<../02_빌드 설계/16_SDK-W05_Linux_실기_검증.md>) |
| 공개 RC1의 macOS 27.2.1 arm64 실기 | PASS. 공개 RC1 갱신과 IDE 메뉴를 확인했다. 같은 Blink HEX로 J-Link 업로드를 재시험해 LED0 GPIO 전이, GDB 하드웨어 중단점과 재개, SerialEcho 6/6을 통과했다. [실기 기록](evidence/sdk-w05-macos-public-rc1-runtime.json) |
| v0.7.0 정식 공개 | [태그, 공개 다운로드 9/9, stable 인덱스 및 Mac 설치](evidence/sdk-w06-v0.7.0-publication.json) |
| v0.7.0 정식 후보 | [소스, 패키지, 설치 및 공개 전 검증](evidence/sdk-w06-v0.7.0-release-candidate.json), [배포 체크리스트](../05_릴리스/v0.7.0/RELEASE_CHECKLIST.md) |
| 초기 비공개 설치 후보 | [세 OS의 예제 빌드와 이미지 비교](evidence/sdk-w05-ncs-3.4.2-installed-examples-ci.json), [Windows 갱신과 재설치](evidence/sdk-w05-windows-candidate-lifecycle.json) |

<!-- sdk-w04-index-begin -->
Nordic nRF54L15 DK 3대의 W04 실기 23개가 완료되었다. 운영 확인과 재시도 이력은 [실기 원장](evidence/sdk-w04-nrf54l15dk-runtime.json)과 [원본별 해시 및 UART 기록](https://github.com/EIDOSDATA/NU54VDK_Arduino_Core/blob/4c2400979576fc0d864fef2aabf47bb389c68e2a/00_Docs/04_%EA%B2%80%EC%A6%9D%20%EA%B8%B0%EB%A1%9D/evidence/sdk-w04-nrf54l15dk-evidence.zip)에 있다. [W05 실제 호스트 검증](../TODO_v0.7.0.md#sdk-w05-package)
<!-- sdk-w04-index-end -->

## 기록 읽는 방법

시험 기록의 판정은 명시한 소스, 보드, 입력과 실행 시간에 해당합니다. 최초 실패와 후속 재시험은 각 소스에서 확인하세요. 원시 UART 기록과 펌웨어 해시는 해당 문서의 증거 링크에 있습니다. [검증 자료 디렉터리](https://github.com/EIDOSDATA/NU54VDK_Arduino_Core/tree/8e7632d5b979cec3d96426d09f4256ed51c5f658/00_Docs/04_%EA%B2%80%EC%A6%9D%20%EA%B8%B0%EB%A1%9D/evidence)

<a id="최근-완료재개-기록"></a>
<a id="최종-결과부터-확인하기"></a>
<a id="주제별-찾아가기"></a>

## v0.6.0 및 이전 버전

| 찾는 자료 | 시작점 |
| --- | --- |
| 버전별 설치 및 지원 범위 | [릴리스 목차](../05_릴리스/README.md) |
| v0.6.0 설치 및 USB 문제 | [공개 설치](340_v0.6.0_정식_게시와_공개_설치_검증.md), [Windows SDK](341_v0.6.0_Windows_SDK_복구와_Blink_Verify.md), [Windows 업로드](342_v0.6.0_Windows_SWD_오류와_Blink_Upload.md), [Ubuntu 권한](343_v0.6.0_Ubuntu_USB와_업로드_잠금_권한.md) |
| v0.6.0 BLE·Mesh 및 예제 | [M32 마감](287_M32_W12_정합성_감사와_후속_인계.md), [M33 수락 항목](311_M33_W06_명시_수락_정정과_HOST_W04_착수.md), [M33 인계](../M33_HANDOFF.md) |
| v0.5.0 메모리, 무선 및 공개 | [메모리 최적화 결과](262_M31_메모리_최적화_P2_세_축_완료.md), [Windows 릴리스](274_v0.5.0_정식_릴리스_승인과_공개.md) |
| v0.4.0 주변장치 실기와 설치기 | [T13 실기](115_T13_U_UART00_완료와_T13_종료.md), [v0.4.0 공개](125_v0.4.0_정식_릴리스_공개와_T24_T25_마감.md), [v0.4.1 설치기](129_v0.4.1_설치기_유지보수_릴리스.md) |
| M29·M33의 개별 증거 묶음 | [EATT 시간 초과](evidence/m29-w07-08cc52d6-signed-eatt/diagnostic.md), [M33-W03 외부 서비스 시험 범위](evidence/m33-w03-exact-17182660/README.md), [M33-W04 DTM 시험](evidence/m33-w04-exact-e3a663d6/README.md) |

## P2 기록의 현행 판정 경계

P2의 세 기술 축은 [262번](<262_M31_메모리_최적화_P2_세_축_완료.md>)에서 완료했습니다. 이전 기록의 당시 미완료 조건을
현재 gate로 다시 적용하지 않습니다.

| 경계 | 적용 기준과 원본 |
| --- | --- |
| 고정 SDK/controller | NCS v3.4.0·제품 SDC 유지. nRF54L15 제품 IQ RX·AoD는 UNSUPPORTED. LL 연결형 성공·connectionless fault는 내부 진단 이력. [259번](<259_M31_P2_DF_고정_SDK_지원_경계.md>) |
| CS counter gap | 간헐 RF/controller loss·gap은 observe_only. 유효 raw·step·목표 수·양측 STOP·fault·중복/역행 검사는 유지. [260번](<260_M31_P2_CS_누락_분류와_256_step_장시간.md>) |
| Pool·stack·heap | SDC 역할/count 요구량·8-byte 정렬 준수. 내부 high-water API 부재는 추가 gate가 아니며 축소 근거가 없으면 크기 유지. [248번](<248_M31_P2_SDC_pool_정적_경계_감사.md>) · [262번](<262_M31_메모리_최적화_P2_세_축_완료.md>) |
| CoC credit | 로컬 net_buf 포화([257번](<257_M31_P2_CoC_송신_버퍼_부하와_복구.md>))와 상대 credit 직접 고갈·복구([262번](<262_M31_메모리_최적화_P2_세_축_완료.md>))는 다른 시험 |
| Native 비교 | [250번](<250_M31_P2_native_CS_비교와_DF_재진단.md>)의 RAS 진단은 설정이 다른 비교. 동등 조건 CoC·암호화 Audio FLASH/RAM 비용 판정은 [262번](<262_M31_메모리_최적화_P2_세_축_완료.md>) |

## 전체 기록 목차

번호로 기록을 찾을 때는 해당 구간을 펼치세요. 206번과 207번은 저장소에 없습니다. 현행 작업은 [개발 인계](../HANDOFF.md)에서 확인할 수 있습니다.

<details>
<summary>v0.6.0 호스트별 설치·실기·공개 — 316~343</summary>

- [316번 HOST W06 native package 구현과 검증 착수](<316_HOST_W06_native_package_구현과_검증_착수.md>)
- [317번 HOST W06 H6 설치 FAIL 원인과 교정](<317_HOST_W06_H6_설치_FAIL_원인과_교정.md>)
- [318번 HOST W06 H8 설치 통과와 SDK Git 전달 교정](<318_HOST_W06_H8_설치_통과와_SDK_Git_전달_교정.md>)
- [319번 HOST W06 H9 Kconfig 경로 원인과 native 교정](<319_HOST_W06_H9_Kconfig_경로_원인과_native_교정.md>)
- [320번 HOST W06 H10 POSIX Blink 통과와 Windows mode 교정](<320_HOST_W06_H10_POSIX_Blink_통과와_Windows_mode_교정.md>)
- [321번 HOST W06 H11 Windows macOS 통과와 Linux source 진단](<321_HOST_W06_H11_Windows_macOS_통과와_Linux_source_진단.md>)
- [322번 HOST W06 H12 native 전체 검증 마감과 W07 준비](<322_HOST_W06_H12_native_전체_검증_마감과_W07_준비.md>)
- [323번 HOST W07 도구 통합과 RC1 검증 착수](<323_HOST_W07_도구_통합과_RC1_검증_착수.md>)
- [324번 HOST W07 C1 Windows 진입점 FAIL과 C2 교정](<324_HOST_W07_C1_Windows_진입점_FAIL과_C2_교정.md>)
- [325번 HOST W07 C2 Windows 통과와 C3 probe FW 보호](<325_HOST_W07_C2_Windows_통과와_C3_probe_FW_보호.md>)
- [326번 HOST W07 C3 전체빌드와 C4 NUS 소유권 교정](<326_HOST_W07_C3_전체빌드와_C4_NUS_소유권_교정.md>)
- [327번 HOST W07 C4 실기 통과와 C5 거부 검증 예산 교정](<327_HOST_W07_C4_실기_통과와_C5_거부_검증_예산_교정.md>)
- [328번 HOST W07 C5 필수 자동검증과 사용자 OS gate](<328_HOST_W07_C5_필수_자동검증과_사용자_OS_gate.md>)
- [329번 M33 W07 v0.6.0 OS 지원 범위와 Windows11 진행](<329_M33_W07_v0.6.0_OS_지원_범위와_Windows11_진행.md>)
- [330번 HOST W07 C6 WSL2 지원과 Ubuntu24.04 검증](<330_HOST_W07_C6_WSL2_지원과_Ubuntu24.04_검증.md>)
- [331번 HOST W07 C11 macOS 26 27 호환성](<331_HOST_W07_C11_macOS_26_27_호환성.md>)
- [332번 HOST W08 문서 지원표 선행 정리](<332_HOST_W08_문서_지원표_선행_정리.md>)
- [333번 Mac 재개 문서와 전달 자료](<333_Mac_재개_문서와_전달_자료.md>)
- [334번 HOST W07 C11 macOS 26 실기 시작과 Gatekeeper 차단](<334_HOST_W07_C11_macOS_26_실기_시작과_Gatekeeper_차단.md>)
- [335번 HOST W07 C11 macOS 26 SDK 설치와 대표 빌드](<335_HOST_W07_C11_macOS_26_SDK_설치와_대표_빌드.md>)
- [336번 HOST W07 C11 macOS 26 실기 검증과 재연결](<336_HOST_W07_C11_macOS_26_실기_검증과_재연결.md>)
- [337번 HOST W07 C11 macOS 27 실기 검증과 마감](<337_HOST_W07_C11_macOS_27_실기_검증과_마감.md>)
- [338번 HOST W07 macOS 27 Arduino IDE Upload 교정](<338_HOST_W07_macOS_27_Arduino_IDE_Upload_교정.md>)
- [339번 HOST W08 v0.6.0 최종 후보와 배포 자산 준비](<339_HOST_W08_v0.6.0_최종_후보와_배포_자산_준비.md>)
- [340번 v0.6.0 정식 게시와 공개 설치 검증](<340_v0.6.0_정식_게시와_공개_설치_검증.md>)
- [341번 v0.6.0 Windows SDK 복구와 Blink Verify](<341_v0.6.0_Windows_SDK_복구와_Blink_Verify.md>)
- [342번 v0.6.0 Windows SWD 오류와 Blink Upload](<342_v0.6.0_Windows_SWD_오류와_Blink_Upload.md>)
- [343번 v0.6.0 Ubuntu USB와 업로드 잠금 권한](<343_v0.6.0_Ubuntu_USB와_업로드_잠금_권한.md>)

</details>

<details>
<summary>M33 최종 회귀와 호스트별 설치 준비 — 302~315</summary>

- [302번 M33 W06 빌드 통과와 runtime 중단 인계](<302_M33_W06_빌드_통과와_runtime_중단_인계.md>)
- [303번 M33 W06 재실행 최소화와 checkpoint 개선 계획](<303_M33_W06_재실행_최소화와_checkpoint_개선_계획.md>)
- [304번 M33 W06 실행 정리와 문서 전수 검토](<304_M33_W06_실행_정리와_문서_전수_검토.md>)
- [305번 M33 W06 집중 수정 정책과 문서 전수 정리](<305_M33_W06_집중_수정_정책과_문서_전수_정리.md>)
- [306번 M33 W06 개발 49개 완료와 최종 빌드 중단 인계](<306_M33_W06_개발_49개_완료와_최종_빌드_중단_인계.md>)
- [307번 M33 W06 연속검증 판단 정정과 마감 계획](<307_M33_W06_연속검증_판단_정정과_마감_계획.md>)
- [308번 M33 W06 READY 판정 불일치 교정과 독립 마감 재개](<308_M33_W06_READY_판정_불일치_교정과_독립_마감_재개.md>)
- [309번 M33 W06 DFU RRAM 초기화 교정과 증거 범위](<309_M33_W06_DFU_RRAM_초기화_교정과_증거_범위.md>)
- [310번 M33 W06 사용자 수락 마감 완료](<310_M33_W06_사용자_수락_마감_완료.md>)
- [311번 M33 W06 명시 수락 정정과 HOST W04 착수](<311_M33_W06_명시_수락_정정과_HOST_W04_착수.md>)
- [312번 HOST W04 최초 CI 실패와 교정 검증](<312_HOST_W04_최초_CI_실패와_교정_검증.md>)
- [313번 HOST W04 설치 마감과 HOST W05 경로 cache lock 착수](<313_HOST_W04_설치_마감과_HOST_W05_경로_cache_lock_착수.md>)
- [314번 HOST W05 경로 cache lock 교정과 native 검증](<314_HOST_W05_경로_cache_lock_교정과_native_검증.md>)
- [315번 HOST W05 native 마감과 HOST W06 package 착수](<315_HOST_W05_native_마감과_HOST_W06_package_착수.md>)

</details>

<details>
<summary>P2 실측·최종 기능 완료·RC/stable 공개·M32 마감·M33 W01-W05 — 238-301</summary>

- [238 — M31 메모리 최적화 P2: GATT 512 B 실기와 adaptive 정정](<238_M31_메모리_최적화_P2_GATT_실기와_Adaptive_정정.md>)
- [239 — M31 메모리 최적화 P2: CoC PASS, CS 당시 연속성 HOLD 기록](<239_M31_메모리_최적화_P2_CoC_CS_계측.md>)
- [240 — M31 메모리 최적화 P2: CIS·BIS 100 SDU × 20세션 실기 계측](<240_M31_메모리_최적화_P2_ISO_CIS_BIS_실기_계측.md>)
- [241 — M31 메모리 최적화 P2: LE Audio unicast LC3 실기 계측](<241_M31_메모리_최적화_P2_Audio_unicast_실기_계측.md>)
- [242 — M31 메모리 최적화 P2: AoA CTE beacon TX 계측](<242_M31_메모리_최적화_P2_DF_beacon_TX_계측.md>)
- [243 — M31 메모리 최적화 P2: 암호화 Audio broadcast 실기 계측](<243_M31_메모리_최적화_P2_Audio_broadcast_실기_계측.md>)
- [244 — M31 P2 연결형 DF IQ 수신 내부 진단](<244_M31_P2_DF_연결_IQ_진단.md>)
- [245 — M31 P2 CS 장기 연속성·중단 상태 진단](<245_M31_P2_CS_장기_연속성_진단.md>)
- [246 — M31 P2 연결형 DF IQ 수신의 내부 LL 메모리 계측](<246_M31_P2_DF_연결_IQ_메모리_계측.md>)
- [247 — M31 P2 connectionless DF 수신 재진단과 보류](<247_M31_P2_DF_connectionless_재진단과_보류.md>)
- [248 — M31 P2 SDC controller pool 정적 경계 감사](<248_M31_P2_SDC_pool_정적_경계_감사.md>)
- [249 — M31 P2 문서 정합성·가독성 감사](<249_M31_P2_문서_정합성_감사.md>)
- [250 — M31 P2 native RAS 비교·connectionless DF 재진단](<250_M31_P2_native_CS_비교와_DF_재진단.md>)
- [251 — M31 P2 두 채널 CoC 재연결 메모리 계측](<251_M31_P2_CoC_재연결_메모리_계측.md>)
- [252 — M31 P2 CS 장절차·반복 계수 경계 진단](<252_M31_P2_CS_장절차_반복계수_경계_진단.md>)
- [253 — M31 P2 Audio broadcast source 재시작·sink 재가입 메모리 계측](<253_M31_P2_Audio_broadcast_재가입_메모리_계측.md>)
- [254 — M31 P2 Audio unicast source 재시작·sink 재연결 메모리 계측](<254_M31_P2_Audio_unicast_재연결_메모리_계측.md>)
- [255 — M31 P2 CS 256-step·분할 RAS 실기 진단](<255_M31_P2_CS_256_step_분할_RAS_진단.md>)
- [256 — M31 P2 DF connectionless sync 대기 취소 진단](<256_M31_P2_DF_sync_대기_취소_진단.md>)
- [257 — M31 P2 CoC 송신 버퍼 포화·재연결 부하](<257_M31_P2_CoC_송신_버퍼_부하와_복구.md>)
- [258 — M31 P2 Audio/ISO 양방향 장시간·종료 경합](<258_M31_P2_Audio_양방향_장시간과_종료_복구.md>)
- [259 — M31 P2 DF 고정 SDK 지원 경계](<259_M31_P2_DF_고정_SDK_지원_경계.md>)
- [260 — M31 P2 CS 누락 원인 계수·256-step 장시간](<260_M31_P2_CS_누락_분류와_256_step_장시간.md>)
- [261 — P2 잔여 세 축 확정과 문서 전수 정비](<261_P2_잔여_세_축_확정과_문서_전수_정비.md>)
- [262 — M31 메모리 최적화 P2 세 축 완료](<262_M31_메모리_최적화_P2_세_축_완료.md>)
- [263 — M31-W04 Direction Finding 완료](<263_M31_W04_Direction_Finding_완료.md>)
- [264 — M31-W05 connected Channel Sounding 완료](<264_M31_W05_Channel_Sounding_완료.md>)
- [265 — M31-W06 자원·수명주기와 영향 회귀 완료](<265_M31_W06_자원_수명주기와_영향_회귀_완료.md>)
- [266 — M31-W07 설치 예제와 3보드 역할 HIL 완료](<266_M31_W07_설치_예제와_3보드_역할_HIL_완료.md>)
- [267 — M31-W08 Windows RC 준비와 M31 완료](<267_M31_W08_Windows_RC_준비와_M31_완료.md>)
- [268 — v0.5.0-rc.1 공개와 다운로드 smoke](<268_v0.5.0-rc.1_공개와_다운로드_smoke.md>)
- [269 — 공개 RC 이력 Squash와 문서 전수 정비](<269_공개_RC_이력_Squash와_문서_전수_정비.md>)
- [270 — main RC 통합 Squash와 문서 동기화](<270_main_RC_통합_Squash와_문서_동기화.md>)
- [271 — v0.5.0-rc.2 사용자 경험 교정과 검증](271_v0.5.0-rc.2_사용자경험_교정과_검증.md)
- [272 — RC2 사용자 수용과 main 통합 및 시험배포](272_RC2_사용자_수용과_main_통합_및_시험배포.md)
- [273 — RC2 GUI 연속 Upload runtime PM 교정](273_RC2_GUI_연속_Upload_Runtime_PM_교정.md)
- [274 — v0.5.0 정식 릴리스 승인과 공개](274_v0.5.0_정식_릴리스_승인과_공개.md)
- [275 — v0.5.0 공개 후 문서 전수 재검토](275_v0.5.0_공개_후_문서_전수_재검토.md)
- [276 — v0.6.0 후속 버전 배정과 문서 동기화](276_v0.6.0_후속_버전_배정과_문서_동기화.md)
- [277 — M32-W01 capability·자원·시험 계약 완료](277_M32_W01_capability_자원_시험_계약_완료.md)
- [278 — M32-W02 LE Power Control·Path Loss 완료](278_M32_W02_LE_Power_Control_Path_Loss_완료.md)
- [279 — M32-W03·W04 software/build와 exact HIL blocker](279_M32_W03_W04_software와_HIL_blocker.md)
- [280 — M32-W05 Nordic 확장 software/build와 exact HIL 완료](280_M32_W05_Nordic_확장_software와_HIL_blocker.md)
- [281 — M32-W06 Mesh 기반 software/build와 exact HIL 완료](281_M32_W06_Mesh_기반_software와_HIL_blocker.md)
- [282 — M32-W07 Mesh 1.1 software/build와 exact HIL 완료](282_M32_W07_Mesh_1.1_software와_HIL_blocker.md)
- [283 — M32-W08 BLOB·Mesh DFU software/build와 exact HIL blocker](283_M32_W08_BLOB_Mesh_DFU_software와_HIL_blocker.md)
- [284 — M32-W09 IEEE 802.15.4·ESB software/build와 exact HIL 완료](284_M32_W09_802154_ESB_software와_HIL_blocker.md)
- [285 — M32-W10 무선 공존 software/build와 exact HIL 완료](285_M32_W10_무선_공존_software와_HIL_blocker.md)
- [286 — M32-W11 software 회귀와 exact HIL·soak 완료](286_M32_W11_software_회귀와_HIL_soak_blocker.md)
- [287 — M32-W12 정합성 감사와 후속 인계](287_M32_W12_정합성_감사와_후속_인계.md)
- [288 — M32-W03 연결 timing·feature exact HIL 완료](288_M32_W03_연결_timing_feature_exact_HIL_완료.md)
- [289 — M32-W04 EAD exact HIL 진척](289_M32_W04_EAD_exact_HIL_진척.md)
- [290 — M32-W04 광고·identity·privacy exact HIL 완료](290_M32_W04_광고_identity_privacy_exact_HIL_완료.md)
- [291 — M32-W06 두 번째 node provisioning 교정 중 재부팅 인계](291_M32_W06_second_node_provisioning_FAIL과_재부팅_인계.md)
- [292 — 문서 전수 검토와 NCS 3.4.1 영향](292_문서_전수_검토와_NCS_3.4.1_영향.md)
- [293 — v0.7.0 SDK 전환 전용과 후속 마일스톤 재배정](293_v0.7.0_SDK_전환_전용과_후속_마일스톤_재배정.md)
- [294 — M32-W08 BLOB PASS와 signed MDFU timeout 진단·완료](294_M32_W08_BLOB_PASS와_MDFU_timeout_진단.md)
- [295 — M32 문서 전수 정비와 main Squash 통합](295_M32_문서_전수_정비와_main_Squash_통합.md)
- [296 — M33-W01 전체 예제 원장과 릴리스 계약](296_M33_W01_전체_예제_원장과_릴리스_계약.md)
- [297 — M33-W02 Beacon 코덱과 예제 착수](297_M33_W02_Beacon_코덱과_예제_착수.md)
- [298 — M33-W02 표준 GATT·Beacon 완료](298_M33_W02_표준_GATT_Beacon_완료.md)
- [299 — M33-W03 외부 ecosystem·companion 완료](299_M33_W03_외부_ecosystem과_companion_완료.md)
- [300 — M33-W04 DTM·HCI 진단 template 완료](300_M33_W04_DTM_HCI_진단_template_완료.md)
- [301 — M33-W05 전체 예제와 설치 경로 완료](301_M33_W05_전체_예제와_설치_경로_완료.md)

</details>

<details>
<summary>P0·P1 메모리 최적화 — 222~237</summary>

- [222 — M31 메모리 최적화 P0 완료](<222_M31_메모리_최적화_P0_완료.md>)
- [223 — M31 메모리 최적화 P1 GPIO 상태 절감](<223_M31_메모리_최적화_P1_GPIO_상태_절감.md>)
- [224 — M31 메모리 최적화 P1 UART20 lease 절감](<224_M31_메모리_최적화_P1_UART20_lease_절감.md>)
- [225 — M31 메모리 최적화 P1 Runtime Route 절감](<225_M31_메모리_최적화_P1_Runtime_Route_절감.md>)
- [226 — M31 메모리 최적화 P1 Resource Table 정렬](<226_M31_메모리_최적화_P1_Resource_Table_정렬.md>)
- [227 — M31 메모리 최적화 P1 CoC/GATT 분리](<227_M31_메모리_최적화_P1_CoC_GATT_분리.md>)
- [228 — M31 메모리 최적화 P1 GATT Schema Capacity](<228_M31_메모리_최적화_P1_GATT_Schema_Capacity.md>)
- [229 — M31 메모리 최적화 P1 GATT Client Context](<229_M31_메모리_최적화_P1_GATT_Client_Context.md>)
- [230 — M31 메모리 최적화 P1 GATT Event Payload](<230_M31_메모리_최적화_P1_GATT_Event_Payload.md>)
- [231 — M31 메모리 최적화 P1 GATT TX Payload](<231_M31_메모리_최적화_P1_GATT_TX_Payload.md>)
- [232 — M31 메모리 최적화 P1 GATT Inline Value](<232_M31_메모리_최적화_P1_GATT_Inline_Value.md>)
- [233 — M31 메모리 최적화 P1 GATT 방향 분리](<233_M31_메모리_최적화_P1_GATT_방향_분리.md>)
- [234 — M31 메모리 최적화 P1 GATT shared TX pool](<234_M31_메모리_최적화_P1_GATT_Shared_TX_Pool.md>)
- [235 — M31 메모리 최적화 P1 GATT client payload buffer](<235_M31_메모리_최적화_P1_GATT_Client_Payload_Buffer.md>)
- [236 — M31 메모리 최적화 P1 역할별 잔여 pool 감사](<236_M31_메모리_최적화_P1_역할별_잔여_Pool_감사.md>)
- [237 — M31 메모리 최적화 P1 정적 저장소 구현 완료](<237_M31_메모리_최적화_P1_정적_저장소_완료.md>)

</details>

<details>
<summary>M31 ISO·LE Audio·DF/CS 초기 검증 — 165~221</summary>

- [165 — M31-W01 완료와 W02 CIS/BIS 진행](<165_M31_W01_착수와_W02_CIS_개발_후보.md>)
- [166 — M31-W02 세 보드 CIS→BIS 기능 실기](<166_M31_W02_3보드_CIS_BIS_통합_실기.md>)
- [167 — M31-W02 설치 Arduino ISO 예제 완료](<167_M31_W02_설치_Arduino_ISO_예제_완료.md>)
- [168 — M31-W03 LC3 공개 Arduino API 실기 진행](<168_M31_W03_LC3_공개_API_실기_진행.md>)
- [169 — M31-W03 고정 NCS LE Audio 샘플의 NU54DK native 빌드](<169_M31_W03_NCS_Audio_샘플_NU54DK_빌드.md>)
- [170 — M31-W04 기본 안테나 CTE 송신 진행](<170_M31_W04_DF_CTE_송신_진행.md>)
- [171 — M31-W05 connected Channel Sounding native 2보드 착수](<171_M31_W05_CS_native_2보드_착수.md>)
- [172 — M31-W04 기본 안테나 IQ 수신 진단](<172_M31_W04_DF_기본안테나_IQ_수신_진단.md>)
- [173 — M31-W05 RAS native 100회 진단](<173_M31_W05_RAS_native_100회_진단.md>)
- [174 — M31-W04 연결 기반 AoA CTE 응답 실기](<174_M31_W04_연결_CTE_응답_실기.md>)
- [175 — M31-W05 Arduino RAS reflector 100회 진단](<175_M31_W05_Arduino_RAS_reflector_100회_진단.md>)
- [176 — M31-W05 Arduino RAS initiator 100회와 재시작 진단](<176_M31_W05_Arduino_RAS_initiator_100회와_재시작_진단.md>)
- [177 — M31-W05 RAS 재연결과 3보드 peer 분리 진단](<177_M31_W05_RAS_재연결과_3보드_peer_분리_진단.md>)
- [178 — M31-W04 연결 AoA 수신의 Host·controller 경계](<178_M31_W04_연결_AoA_수신_Host_Controller_경계.md>)
- [179 — M31-W05 Ranging UUID 위장 peer 거부 20회](<179_M31_W05_RAS_UUID_위장_peer_거부_20회.md>)
- [180 — M31-W05 미암호화 RAS Features 읽기 거부 20회](<180_M31_W05_미암호화_RAS_Features_읽기_거부_20회.md>)
- [181 — M31-W03 native BAP unicast LC3 실제 무선 전송](<181_M31_W03_native_BAP_LC3_실제_무선_전송.md>)
- [182 — M31-W03 Arduino BAP unicast LC3 sink 실기](<182_M31_W03_Arduino_BAP_unicast_LC3_sink_실기.md>)
- [183 — M31-W03 Arduino BAP unicast LC3 두 역할 실기](<183_M31_W03_Arduino_BAP_unicast_LC3_두_역할_실기.md>)
- [184 — M31-W03 Arduino BAP unicast LC3 재시작 복구 20회](<184_M31_W03_Arduino_BAP_unicast_재시작_복구_20회.md>)
- [185 — M31-W03 Arduino BAP stop/release 20회](<185_M31_W03_Arduino_BAP_stop_release_20회.md>)
- [186 — M31-W03 Arduino BAP 잘못된 상태 전이 거부 40회](<186_M31_W03_Arduino_BAP_잘못된_상태_거부_40회.md>)
- [187 — M31-W03 Arduino BAP 원격 codec·QoS 거부 각 20회](<187_M31_W03_Arduino_BAP_원격_codec_QoS_거부_각_20회.md>)
- [188 — M31-W03 Arduino BAP 원격 잘못된 ASE 상태 거부 20회](<188_M31_W03_Arduino_BAP_원격_잘못된_ASE_상태_거부_20회.md>)
- [189 — M31-W03 Arduino BAP 양방향 서버 실기](<189_M31_W03_Arduino_BAP_양방향_서버_실기.md>)
- [190 — M31-W03 Arduino BAP 양방향 client/server와 단방향 회귀](<190_M31_W03_Arduino_BAP_양방향_클라이언트_및_회귀.md>)
- [191 — M31-W02 공개 ISO 예제 재점검과 완료 판정 정정](<191_M31_W02_공개_ISO_예제_재점검.md>)
- [192 — M31-W02 공개 CIS 사용자 SDU 두 역할 실기](<192_M31_W02_공개_CIS_사용자_SDU_실기.md>)
- [193 — M31-W02 공개 BIS 사용자 SDU 두 역할 실기](<193_M31_W02_공개_BIS_사용자_SDU_실기.md>)
- [194 — M31-W02 공개 암호화 BIS 사용자 SDU와 잘못된 Code 거부](<194_M31_W02_공개_암호화_BIS_사용자_SDU_실기.md>)
- [195 — M31-W02 공개 BIS 시각 동기 사용자 SDU 실기](<195_M31_W02_공개_BIS_시각동기_사용자_SDU_실기.md>)
- [196 — M31-W02 공개 CIS→BIS 세 보드 사용자 SDU 실기](<196_M31_W02_공개_CIS_BIS_세_보드_사용자_SDU_실기.md>)
- [197 — M31-W02 공개 API 암호화 BIS 오류 후 복구](<197_M31_W02_공개_API_암호화_BIS_오류_후_복구.md>)
- [198 — M31-W02 공개 BIS sync loss·재시작 복구](<198_M31_W02_공개_BIS_sync_loss_재시작_복구.md>)
- [199 — M31-W02 격리 설치본 ISO 11예제·실기 완료](<199_M31_W02_격리_설치본_ISO_11예제와_완료.md>)
- [200 — M31 다른 PC 작업 인계 — 2026-09-17](<200_M31_다른_PC_작업_인계.md>)
- [201 — M31-W03 Arduino BAP broadcast 비암호화와 재가입](<201_M31_W03_Arduino_BAP_broadcast_비암호화와_재가입.md>)
- [202 — M31-W03 Arduino BAP broadcast 암호화와 negative 완료](<202_M31_W03_Arduino_BAP_broadcast_암호화와_negative_완료.md>)
- [203 — M31-W03 Arduino BASS 3역할과 복구 완료](<203_M31_W03_Arduino_BASS_3역할과_복구.md>)
- [204 — M31-W03 Arduino CAP 3역할과 broadcast 복구](<204_M31_W03_Arduino_CAP_3역할과_broadcast_복구.md>)
- [205 — M31-W03 Arduino CAP unicast 반복 실기](<205_M31_W03_Arduino_CAP_unicast_반복_실기.md>)
- [208 — M31-W03 Arduino Audio Control 완료](<208_M31_W03_Arduino_Audio_Control_완료.md>)
- [209 — M31-W03 Arduino CSIP 완료](<209_M31_W03_Arduino_CSIP_완료.md>)
- [210 — M31-W03 Arduino PBP 완료](<210_M31_W03_Arduino_PBP_완료.md>)
- [211 — M31-W03 Arduino Media·Call Control 완료](<211_M31_W03_Arduino_Media_Call_Control_완료.md>)
- [212 — M31-W03 Arduino TMAP·GMAP 완료](<212_M31_W03_Arduino_TMAP_GMAP_완료.md>)
- [213 — M31-W03 Arduino HAP·HAS 완료](<213_M31_W03_Arduino_HAP_HAS_완료.md>)
- [214 — M31-W03 LE Audio profile 완료](<214_M31_W03_LE_Audio_Profile_완료.md>)
- [215 — M31 W03 이력 squash와 문서 전수 정비](<215_M31_W03_이력과_문서_정비.md>)
- [216 — M31-W04 연결 AoA controller IQ event 진단](<216_M31_W04_연결_AoA_Controller_IQ_Event_진단.md>)
- [217 — M31-W05 비암호화 RAS ATT 오류 진단](<217_M31_W05_비암호화_RAS_ATT_오류_진단.md>)
- [218 — M31-W05 flash 직후 RAS 복구 재검증](<218_M31_W05_flash_직후_RAS_복구_재검증.md>)
- [219 — M31-W06 메모리 점유 감사와 최적화 계약](<219_M31_W06_메모리_점유_감사와_최적화_계약.md>)
- [220 — M31 릴리스 전환과 문서 전수 정비](<220_M31_릴리스_전환과_문서_전수_정비.md>)
- [221 — main 마일스톤별 이력 정리](<221_main_마일스톤별_이력_정리.md>)

</details>

<details>
<summary>M28·M29·M30 완료와 후속 계약 — 130~164</summary>

- [130 — 개발문서 전수 감사와 M28 착수 준비](<130_개발문서_전수감사와_M28_착수_준비.md>)
- [131 — M28-W01 Capability image와 Host·target 준비](<131_M28_W01_Capability_image와_Host_target_준비.md>)
- [132 — M28-W01 실제 HCI capability 완료](<132_M28_W01_실제_HCI_capability_완료.md>)
- [133 — M28-W01 CI container revision 교정](<133_M28_W01_CI_container_revision_교정.md>)
- [134 — M28-W02 고정 2-slot·generation link 기반](<134_M28_W02_2-slot_generation_link_기반.md>)
- [135 — M28-W03 확장 광고와 스캔](<135_M28_W03_확장_광고와_스캔.md>)
- [136 — M28-W04 periodic sync·PAST](<136_M28_W04_periodic_sync_PAST.md>)
- [137 — M28-W05 PAwR advertiser·scanner](<137_M28_W05_PAwR_advertiser_scanner.md>)
- [138 — M28-W06 privacy·RPA·link control](<138_M28_W06_privacy_RPA_link_control.md>)
- [139 — M28-W07 2보드 HIL 자동화 준비](<139_M28_W07_2보드_HIL_자동화_준비.md>)
- [140 — M28-W07 2·3보드 HIL과 W08 완료](<140_M28_W07_3보드_HIL과_W08_완료.md>)
- [141 — M29-W01 ATT/GATT·L2CAP capability 완료](<141_M29_W01_ATT_GATT_L2CAP_capability.md>)
- [142 — M29-W02 link별 GATT client와 long read 완료](<142_M29_W02_link별_GATT_long_read.md>)
- [143 — M29-W03 long/reliable write 완료](<143_M29_W03_long_reliable_write.md>)
- [144 — M29-W04 descriptor·authorization·read multiple 완료](<144_M29_W04_descriptor_authorization_read_multiple.md>)
- [145 — M29-W05 robust GATT cache migration 완료](<145_M29_W05_robust_GATT_cache_migration.md>)
- [146 — M29-W06 LE CoC·credit·고정 buffer 완료](<146_M29_W06_LE_CoC_credit_buffers.md>)
- [147 — M29-W07 Signed Write·EATT HIL 준비와 2보드 완료](<147_M29_W07_Signed_Write_EATT_HIL_준비.md>)
- [148 — 개발문서 전수 검토와 README 개선](<148_개발문서_전수검토와_README_개선.md>)
- [149 — M29-W07 3보드 통합·회귀·Windows 상호운용과 W08 완료](<149_M29_W07_3보드_회귀_상호운용과_W08_완료.md>)
- [150 — v0.5.0 다중 Host 지원 계획 정비](<150_v0.5.0_다중_Host_지원_계획_정비.md>)
- [151 — M30-W01 계약과 HOST-W01~W03 기반](<151_M30_W01_계약과_HOST_W01_W03_기반.md>)
- [152 — M30-W01 capability 실기 완료](<152_M30_W01_capability_실기_완료.md>)
- [153 — M30-W02 link별 security와 IO capability 5종 완료](<153_M30_W02_link별_security와_IO_5종_완료.md>)
- [154 — M30-W03 유선 OOB·bond/privacy·NFC adapter 완료](<154_M30_W03_유선_OOB_bond_privacy_NFC_adapter_완료.md>)
- [155 — M30-W04 일곱 BLE profile 완료](<155_M30_W04_7개_BLE_profile_완료.md>)
- [156 — M30-W05 MCUboot layout·서명 완료](<156_M30_W05_MCUboot_layout_signing_완료.md>)
- [157 — M30-W06 secure BLE DFU·negative·rollback 완료](<157_M30_W06_secure_BLE_DFU_negative_rollback_완료.md>)
- [158 — M30-W07 3보드 secure multi-link 완료](<158_M30_W07_3보드_secure_multi_link_완료.md>)
- [159 — M30-W08 전원 HIL 주입 직전 준비](<159_M30_W08_전원_HIL_주입_직전_준비.md>)
- [160 — 전체 문서 검토와 마일스톤 개정](<160_전체_문서_검토와_마일스톤_개정.md>)
- [161 — M30-W08 실제 전원 HIL과 M30 완료](<161_M30_W08_실제_전원_HIL과_M30_완료.md>)
- [162 — 전체 문서 정비와 M31 TODO 확정](<162_전체_문서_정비와_M31_TODO.md>)
- [163 — Bluetooth 전체 기능·예제와 마일스톤 재배치](<163_Bluetooth_전체_기능_예제와_마일스톤_재배치.md>)
- [164 — 사용자 후속 검증 범위와 DF IQ 인계](<164_사용자_후속_검증_범위와_DF_IQ_인계.md>)

</details>

<details>
<summary>v0.4.0 실기 마감·정식 공개·v0.4.1 — 104~129</summary>

- [104 — T13 S 결선의 복구·동시·안정성 검증](<104_T13_S_복구_동시_안정성_검증.md>)
- [105 — T13 S GPIO 전수 결선 진단](<105_T13_S_GPIO_전수_결선_진단.md>)
- [106 — Git 이력 정리와 구버전 패키지 공급 종료](<106_Git_이력_정리와_구버전_패키지_공급_종료.md>)
- [107 — T13 S 자동 진행과 peer 제어 System OFF 검증 계획](<107_T13_S_자동_진행과_System_OFF_계획.md>)
- [108 — T13 S 자동 실행 종료와 재개 항목](<108_T13_S_자동_실행_종료와_재개_항목.md>)
- [109 — T13 S 자원 충돌 수용과 세 복구 묶음 재검증](<109_T13_S_세_복구_묶음_재검증.md>)
- [110 — 전체 문서 정리와 T13 S 잔여 재개](<110_문서_정리와_T13_S_잔여_재개.md>)
- [111 — T13 S I2S 완료와 SPIS 연속 버퍼 교정](<111_T13_S_I2S_완료와_SPIS_연속_버퍼_교정.md>)
- [112 — T13 S SPI·TWI 완료와 System OFF 원인](<112_T13_S_SPI_TWI_완료와_System_OFF_원인.md>)
- [113 — T13 S 범위 종료와 U 준비](<113_T13_S_범위_종료와_U_준비.md>)
- [114 — 전체 문서 정비와 남은 마일스톤](<114_전체_문서_정비와_남은_마일스톤.md>)
- [115 — T13 U UART00 완료와 T13 종료](<115_T13_U_UART00_완료와_T13_종료.md>)
- [116 — T14 자원 충돌 판정과 PWM 식별 교정](<116_T14_자원_충돌_판정과_PWM_식별_교정.md>)
- [117 — T15 지원 범위와 Physical Gate 확정](<117_T15_지원_범위와_Physical_Gate_확정.md>)
- [118 — T16 Peripheral Fabric 설치 통합](<118_T16_Peripheral_Fabric_설치_통합.md>)
- [119 — T17 문서와 지원 매트릭스 정리](<119_T17_문서와_지원_매트릭스_정리.md>)
- [120 — T18 stable 공개 절차와 승인 차단](<120_T18_stable_공개_절차와_승인_차단.md>)
- [121 — T19 RC 소스 고정과 전체 회귀](<121_T19_RC_소스_고정과_전체_회귀.md>)
- [122 — T20 RC 설치 수명주기와 실제 Upload](<122_T20_RC_설치_수명주기와_실제_Upload.md>)
- [123 — T21 stable 패키지와 최종 검사](<123_T21_stable_패키지와_최종_검사.md>)
- [124 — T22 전 QDEC20/21 지원 범위 재확정](<124_T22전_QDEC_지원_범위_재확정.md>)
- [125 — v0.4.0 정식 릴리스 공개와 T24/T25 마감](<125_v0.4.0_정식_릴리스_공개와_T24_T25_마감.md>)
- [126 — 정식 공개 후 문서 전수 정비](<126_정식_공개_후_문서_전수_정비.md>)
- [127 — 후속 마일스톤 지원 경계와 착수 계획 정비](<127_후속_마일스톤_지원_경계와_착수_계획_정비.md>)
- [128 — Nordic 설치 복구 검증 로그 교정](<128_Nordic_설치_복구_검증_로그_교정.md>)
- [129 — v0.4.1 설치기 유지보수 릴리스](<129_v0.4.1_설치기_유지보수_릴리스.md>)

</details>

<details>
<summary>v0.4.0 준비·리팩토링·주변장치 실기 — 43~103</summary>

- [43 — v0.4.0 T01~T09 시험 준비와 구현 대조](<43_v0.4.0_시험_준비와_구현_대조.md>)
- [44 — M24 Fixture 101 UART 실기 검증](<44_M24_Fixture_101_UART_실기_검증.md>)
- [45 — M24 Fixture 102 UART 실기 검증](<45_M24_Fixture_102_UART_실기_검증.md>)
- [46 — M24 Fixture 103 UART 실기 검증](<46_M24_Fixture_103_UART_실기_검증.md>)
- [47 — M24 Fixture 201 SPI 실기 검증](<47_M24_Fixture_201_SPI_실기_검증.md>)
- [48 — M24 Fixture 202 SPI 실기 검증](<48_M24_Fixture_202_SPI_실기_검증.md>)
- [49 — M24 Fixture 203 SPI 실기 검증](<49_M24_Fixture_203_SPI_실기_검증.md>)
- [50 — M24 Fixture 301 TWI 실기 검증](<50_M24_Fixture_301_TWI_실기_검증.md>)
- [51 — R00 — 리팩토링 기준선과 characterization 계약](<51_R00_리팩토링_기준선.md>)
- [52 — R01 — Serial adapter의 Core target 소속 교정](<52_R01_CMake_source_소속_교정.md>)
- [53 — R02 — Serial 완료·timeout·DMA 수명주기](<53_R02_Serial_완료와_DMA_수명주기.md>)
- [54 — R03 — Analog/Stream ISR·정지 동기화](<54_R03_Analog_Stream_ISR_정지_동기화.md>)
- [55 — R04 — LittleFS File 공유 slot 수명주기](<55_R04_File_공유_slot_수명주기.md>)
- [56 — R05 — Core 소스와 패키지 identity](<56_R05_Core_소스와_패키지_identity.md>)
- [57 — R06 — builder 모듈과 설치 경로](<57_R06_builder_모듈과_설치_경로.md>)
- [58 — R07 — EventFabric 책임 분할](<58_R07_EventFabric_책임_분할.md>)
- [59 — R08 자원 관리자와 runtime route 책임 분리](<59_R08_자원과_경로_수명주기.md>)
- [60 — R09 Arduino SPI facade/backend 경계](<60_R09_Arduino_SPI_경계.md>)
- [61 — R10 Serial Fabric 동시 호출과 orchestration 분리](<61_R10_Serial_Fabric_동시_호출.md>)
- [62 — R11 Analog/Stream peripheral 분리](<62_R11_Analog_Stream_peripheral_분리.md>)
- [63 — R12 BLE·Storage 수명주기 구조 확대](<63_R12_BLE_Storage_수명주기.md>)
- [64 — R13 도구·정책·build 구조와 최종 software 입력](<64_R13_도구_정책_build_구조.md>)
- [65 — R13 후속 USB 무배선 실기와 작업 파일 정리](<65_R13_후속_USB_무배선_실기와_정리.md>)
- [66 — T09 UART 유휴 bias 교정과 BLE 무배선 회귀](<66_T09_UART_유휴_bias와_BLE_회귀.md>)
- [67 — T11 Fixture 101 current-source UART 회귀](<67_T11_Fixture_101_current_source_UART_회귀.md>)
- [68 — T11 Fixture 102 current-source UART 회귀](<68_T11_Fixture_102_current_source_UART_회귀.md>)
- [69 — T11 Fixture 103 current-source UART 회귀](<69_T11_Fixture_103_current_source_UART_회귀.md>)
- [70 — T11 Fixture 201 current-source SPI 회귀](<70_T11_Fixture_201_current_source_SPI_회귀.md>)
- [71 — T11 Fixture 202 current-source SPI 회귀](<71_T11_Fixture_202_current_source_SPI_회귀.md>)
- [72 — T11 Fixture 203 current-source SPI 회귀](<72_T11_Fixture_203_current_source_SPI_회귀.md>)
- [73 — T11 Fixture 301 current-source TWI 회귀와 통신 단독 검증 완료](<73_T11_Fixture_301_current_source_TWI_회귀.md>)
- [74 — T12 Fixture 401 current-source PWM→AIN0 실기 검증](<74_T12_Fixture_401_current_source_PWM_ADC_검증.md>)
- [75 — T12 Fixture 402 current-source PWM→AIN1 실기 검증](<75_T12_Fixture_402_current_source_PWM_ADC_검증.md>)
- [76 — T12 Fixture 403 current-source PWM→AIN2 실기 검증](<76_T12_Fixture_403_current_source_PWM_ADC_검증.md>)
- [77 — T12 Fixture 404 current-source PWM→AIN3 실기 검증](<77_T12_Fixture_404_current_source_PWM_ADC_검증.md>)
- [78 — T12 Fixture 405 — 공유 AIN4 오픈드레인 실기 검증](<78_T12_Fixture_405_current_source_공유_AIN4_검증.md>)
- [79 — T12 Fixture 406 — current-source 공유 AIN5 검증](<79_T12_Fixture_406_current_source_공유_AIN5_검증.md>)
- [80 — T12 Fixture 407 준비와 Host 실행 차단](<80_T12_Fixture_407_준비와_Host_실행_차단.md>)
- [81 — T12 Fixture 407 — Host 재개와 software 검증](<81_T12_Fixture_407_Host_재개와_검증.md>)
- [82 — T12 Fixture 407 — current-source 공유 AIN6 검증](<82_T12_Fixture_407_current_source_공유_AIN6_검증.md>)
- [83 — T12 Fixture 408 — current-source PWM→AIN7 검증](<83_T12_Fixture_408_current_source_PWM_ADC_검증.md>)
- [84 — T12 Fixture 420 — QDEC 기능 검증과 준비 취소 교정](<84_T12_Fixture_420_current_source_QDEC_검증.md>)
- [85 — T12 Fixture 420 — QDEC 수정본 재검증 완료](<85_T12_Fixture_420_current_source_QDEC_재검증.md>)
- [86 — T12 Fixture 430 — I2S 짧은 버퍼 실패 이력과 후속 해결 완료](<86_T12_Fixture_430_current_source_I2S_검증.md>)
- [87 — T12 Fixture 430 — DMA 자원 처리 지연 해결 완료와 I2S 전체 PASS](<87_T12_Fixture_430_current_source_I2S_재검증.md>)
- [88 — T12 Fixture 440 — PDM DMA·스테레오 실패 이력과 후속 해결 완료](<88_T12_Fixture_440_current_source_PDM_검증.md>)
- [89 — T10/T12 Fixture 440 — clock·gate 네 핀의 전기적 연결 관측](<89_T12_Fixture_440_clock_gate_분리_진단.md>)
- [90 — T10/T12 Fixture 440 — 재결선과 PDM 위상 진단](<90_T12_Fixture_440_재결선과_PDM_위상_진단.md>)
- [91 — T12 Fixture 440 — PDM 밀도와 연속 DMA 검증](<91_T12_Fixture_440_PDM_밀도와_연속_DMA_검증.md>)
- [92 — T12 Fixture 440 — PDM 연속 전체 검증](<92_T12_Fixture_440_PDM_연속_전체_검증.md>)
- [93 — Host 재검증과 T12 이후 남은 작업](<93_Host_재검증과_T12_이후_남은_작업.md>)
- [94 — T14 PWM 지연 시작 취소와 무점퍼 검증](<94_T14_PWM_지연_시작_취소와_무점퍼_검증.md>)
- [95 — T12 내부 ADC·TIMER·이벤트 무점퍼 검증](<95_T12_내부_ADC_TIMER_이벤트_무점퍼_검증.md>)
- [96 — 새 PC 인수 확인과 T12 PWM peer capture 첫 경로 준비](<96_새_PC_인수와_T12_PWM_peer_capture_준비.md>)
- [97 — T12 PWM peer capture 첫 240 조건 검증](<97_T12_PWM_peer_capture_첫_240조건_검증.md>)
- [98 — T13 단독 안정성 3 분 기준 조정](<98_T13_단독_안정성_3분_기준_조정.md>)
- [99 — 공통 결선 검사와 승인 전 자동 진행 계획](<99_공통_결선_검사와_승인_전_자동_진행_계획.md>)
- [100 — T12 공통 기능 묶음과 T13 시험 조합 확정](<100_T12_공통_기능_묶음과_T13_조합_확정.md>)
- [101 — T12 QDEC 누산 누락 원인 분리](<101_T12_QDEC_누산_누락_원인_분리.md>)
- [102 — 개발 문서 전수 검토와 v0.4.0 마일스톤 체크포인트](<102_개발_문서_전수_검토와_마일스톤_체크포인트.md>)
- [103 — TIMER 기능 완료 정리와 T13 자동 진행 경계](<103_TIMER_기능_완료와_T13_진행_경계.md>)

</details>

<details>
<summary>초기 기반·v0.1-v0.3 공개·v0.4.0 범위 — 01-42</summary>

- [1 — M1 도구 환경과 NU54DK 보드 실기 기준선](<01_M1_도구와_보드_기준선.md>)
- [2 — M2 Zephyr module과 Arduino runtime 기준선](<02_M2_Zephyr_Module과_Runtime_기준선.md>)
- [3 — M3 GPIO, 시간과 Scheduler 기준선](<03_M3_GPIO_시간과_Scheduler_기준선.md>)
- [4 — M4 ArduinoCore-API 계약 기준선](<04_M4_ArduinoCore_API_계약_기준선.md>)
- [5 — M5 Arduino CLI Build Adapter 기준선](<05_M5_Arduino_CLI_Build_Adapter_기준선.md>)
- [6 — M6 기본 Arduino API, Serial과 인터럽트 기준선](<06_M6_기본_Arduino_API_Serial과_인터럽트_기준선.md>)
- [7 — M7 Wire·SPI·ADC·PWM 기준선](<07_M7_Wire_SPI_ADC_PWM_기준선.md>)
- [8 — M8 업로드와 디버그 기준선](<08_M8_업로드와_디버그_기준선.md>)
- [9 — M9 증분 빌드, 캐시와 재현성 기준선](<09_M9_증분_빌드_캐시와_재현성_기준선.md>)
- [10 — M10 Boards Manager 패키징과 Clean Windows 기준선](<10_M10_Boards_Manager_패키징과_Clean_Windows_기준선.md>)
- [11 — M11 v0.1.0-rc.1 릴리스 후보 기준선](<11_M11_v0.1.0_rc1_릴리스_후보_기준선.md>)
- [12 — M11 v0.1.0-rc.2 공개 후 수동 검증 기록](<12_M11_v0.1.0_rc2_공개_후_수동_검증.md>)
- [13 — v0.1.0 정식 릴리스 공개 기록](<13_v0.1.0_정식_릴리스_공개_기록.md>)
- [14 — M12 CI/CD와 재현 빌드 기준선](<14_M12_CI_CD_기준선.md>)
- [15 — M13 구성 프로필 및 예제 배포 검증](<15_M13_구성_프로필_검증.md>)
- [16 — M14 Core API와 Variant 기준선](<16_M14_Core_API와_Variant_기준선.md>)
- [17 — M15 NU54DK Board/System 기준선](<17_M15_NU54DK_Board_System_기준선.md>)
- [18 — M16 BLE NUS 기준선](<18_M16_BLE_NUS_기준선.md>)
- [19 — M17 NCS 기능과 예제 Coverage 기준선](<19_M17_NCS_기능과_예제_Coverage_기준선.md>)
- [20 — M18 v0.2.0 RC1·RC2 공개 검증 기록](<20_M18_v0.2.0_rc1_공개_검증과_rc2_교정.md>)
- [21 — v0.2.0 정식 릴리스 공개 기록](<21_v0.2.0_정식_릴리스_공개_기록.md>)
- [22 — AC-01 connector GPIO와 Arduino 호환 API 검증](<22_AC-01_GPIO_호환성_검증.md>)
- [23 — M19 BLE Core/GAP 검증](<23_M19_BLE_Core_GAP_검증.md>)
- [24 — M20 범용 GATT server/client 검증](<24_M20_범용_GATT_검증.md>)
- [25 — M21 BLE 보안과 표준 Profile 검증](<25_M21_BLE_보안과_표준_Profile_검증.md>)
- [26 — AC-02A 핀과 주변장치 소유권 기준선](<26_AC-02A_핀과_주변장치_소유권_기준선.md>)
- [27 — AC-02B Peripheral/Analog runtime 기준선](<27_AC-02B_Peripheral_Analog_runtime_기준선.md>)
- [28 — AC-03 Storage와 Library 호환성 기준선](<28_AC-03_Storage와_Library_호환성_기준선.md>)
- [29 — M22 v0.3.0-rc.1 통합 릴리스 기준선](<29_M22_v0.3.0_rc1_통합_릴리스_기준선.md>)
- [30 — M22 v0.3.0-rc.2 통합 릴리스 기준선](<30_M22_v0.3.0_rc2_통합_릴리스_기준선.md>)
- [31 — M22 v0.3.0-rc.3 검증과 v0.3.0 stable 인계 기록](<31_M22_v0.3.0_rc3_검증과_stable_인계.md>)
- [32 — M22 v0.3.0 정식 릴리스 공개 기록](<32_M22_v0.3.0_정식_릴리스_공개_기록.md>)
- [33 — M23 Peripheral inventory와 공통 소유권 기준선](<33_M23_Peripheral_Inventory와_공통_소유권_기준선.md>)
- [34 — M24 Serial Fabric 경로와 API 계약 기준선](<34_M24_Serial_Fabric_경로와_API_계약_기준선.md>)
- [35 — M24 Serial Fabric 공통 backend 기준선](<35_M24_Serial_Fabric_공통_backend_기준선.md>)
- [36 — M24 Serial Fabric adapter와 온보드 HIL 준비 기록](<36_M24_Serial_Fabric_adapter와_온보드_HIL_준비.md>)
- [37 — M25 Analog·Event·Stream Fabric과 온보드 HIL 준비 기록](<37_M25_Analog_Event_Stream_Fabric과_온보드_HIL_준비.md>)
- [38 — M26 System Peripheral 판정과 온보드 HIL 준비 기록](<38_M26_System_Peripheral_판정과_온보드_HIL_준비.md>)
- [39 — M27 v0.4.0-rc.1 자동 준비와 HOLD 기록](<39_M27_v0.4.0_rc1_자동_준비와_HOLD.md>)
- [40 — M24~M26 온보드 재개와 USB·UART 진단](<40_M24_M26_온보드_재개와_USB_UART_진단.md>)
- [41 — M24~M26 온보드 protocol 교정과 실기 재검증](<41_M24_M26_온보드_protocol_교정과_실기_재검증.md>)
- [42 — v0.4.0 코어 기능 검증 범위 합의](<42_v0.4.0_코어_기능_검증_범위_합의.md>)

</details>
