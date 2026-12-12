# 개발 인계

지원 버전은 **0.8.1 하나**입니다. 공개 제품 소스는 `v0.8.1` 태그의 `7edb1be1`이며, 공개 stable 인덱스는 `main`에 있습니다. 기존 0.7.0과 0.8.0은 0.8.1 갱신 시험의 출발 버전이며, 과거 동작은 각 버전의 태그와 배포 기록으로 재현합니다. [0.8.1 안내](05_릴리스/v0.8.1/README.md) · [이전 버전 기록](05_릴리스/README.md)

## v0.8.0 마감 기록

| v0.8.0 단계 | 확인한 범위 | 근거 |
| --- | --- | --- |
| M34 저장소·암호화 | Nordic DK에서 전원 재인가 후 앱 데이터·영속 키와 BLE 본딩 보존, 임시 키 소멸, 변조 거부를 확인했습니다. | [M34 마감 원장](<04_검증 기록/evidence/m34-closure.json>) |
| M35 TF-M | Nordic DK의 `tfm_minimal`에서 Non-secure 장애 후 PSA 서비스 복구를 확인했습니다. 호출자 분리 옵션을 켠 시험에서는 두 사용자 스레드의 임시 HMAC 키 접근을 검증했습니다. SDK 주변장치 예제에서 GPIO·IRQ·DMA의 소유권을 검증했습니다. | [M35 실기 기록](<04_검증 기록/README.md#v080-m35-tf-m>) |
| M36 MCUboot | Nordic DK 개발용 프로파일에서 BLE·UART·외장 SPI NOR 서명 전송, 시험 부팅·롤백, 전원 차단 복구와 저장소·본딩 보존을 검증했습니다. | [M36 마감 원장](<04_검증 기록/evidence/m36-closure.json>) |
| M37 패키징·공개 | 지원표를 확정하고 Windows·Ubuntu·macOS 러너와 실물 Mac에서 후보 설치·갱신·빌드를 확인했습니다. 승인된 소스로 태그와 Release를 게시하고 공개 해시와 stable 인덱스 설치를 확인했습니다. | [지원표](05_릴리스/v0.8.0/SUPPORT_MATRIX.md) · [정식 패키지 원장](<04_검증 기록/evidence/m37-v0.8.0-final-package.json>) · [공개 기록](<04_검증 기록/evidence/m37-v0.8.0-publication.json>) |

M37의 설치본 장치 실기는 비공개 RC1을 사용해 Nordic DK 한 대에서 수행했습니다. 마지막으로 확인한 DK 이미지는 시험 키 B·보안 카운터 2를 사용한 확정판입니다. v0.8.0의 Windows·Linux 실물 USB 시험과 NU54VDK 재실기는 `NOT_RUN`입니다. [RC1 실기](05_릴리스/v0.8.0/RC1.md) · [시험 키와 유선 복구](05_릴리스/v0.8.0/SIGNING_RECOVERY.md)

## 다음 개발 작업

현재 개발 브랜치는 `Dev-0.9.0`이고, `main`과 `Release-0.8.1`은 공개판 기준입니다. 이전 지원 브랜치의 마지막 커밋과 복원 번들 해시는 [브랜치 정리 기록](<04_검증 기록/evidence/v0.8.1-support-branches.json>)에 있습니다.

**공개 시험판은 [0.9.0-rc.3](05_릴리스/v0.9.0/RC3.md)입니다.** 디버거 실행기를 수정한 `6d0881d3`에서 생성했습니다. Windows와 Ubuntu에서 시험한 ZIP과 공개 ZIP의 SHA-256이 같습니다. [공개 자산 7개 확인](<04_검증 기록/evidence/m41-v090-rc3-publication.json>) · [호스트별 디버거 실기와 재현 절차](05_릴리스/v0.9.0/OZONE_HOST_HANDOFF.md)

실물 시험 대상은 Nordic nRF54L15 DK입니다. NU54VDK 실물 검증은 보류합니다. Windows 11 IDE에서 0.9.0 후보의 한글 안내와 확인 표시(✓)를 검증했습니다. macOS에서 Ozone 종료 뒤 IDE에 남는 세션 표시는 관찰 기록만 보존합니다. 추가 조사와 재시험은 0.9.0 공개 범위에서 제외했습니다. 공개 전 라이선스 검토와 별도 게시 승인이 남았습니다.

**M41의 정식 번호 후보는 `47a0b54e`입니다.** Boards Manager Python 직접 실행과 Windows 한글 진단 수정을 반영했습니다. Mac과 GitHub Actions의 자산 7개와 Python 도구 3개가 일치합니다. Mac의 IDE와 세 운영체제의 CLI에서 신규 설치와 0.8.0·0.8.1 직접 갱신을 통과했습니다. Mac IDE의 0.8.1 갱신은 첫 시도가 대기 상태에 머물러 같은 프로필에서 재시도했습니다. 세 운영체제의 CLI 빌드 9건 모두 Blink HEX가 같았습니다. 두 보드 예제 회귀 32건은 RC1에서 수행했습니다. [후보 자산·설치 결과](05_릴리스/v0.9.0/README.md) · [설치 CI](https://github.com/EIDOSDATA/NU54VDK_Arduino_Core/actions/runs/48975990088) · [RC1 회귀](05_릴리스/v0.9.0/RC1.md) · [두 보드의 지원 범위](05_릴리스/v0.9.0/SUPPORT_MATRIX.md)

**Arduino IDE 기본 디버거**는 macOS의 IDE 2.3.11에서 확인했습니다. 연결한 Nordic DK 두 대 중 한 대를 별칭으로 골라 온보드 J-Link로 Blink 소스 중단점, 한 줄 실행, 변수 확인, 실행 재개를 검증했습니다. IDE에 열린 스케치 사본과 보드에 마지막으로 업로드한 ELF가 다르면, 디버그 버튼을 한 번 더 눌러 선택한 보드의 심볼과 소스를 엽니다. NU54VDK 실물 검증은 보류했습니다. [디버그 사용 방법](<02_빌드 설계/05_업로드와_디버그.md#arduino-ide-2에서-스케치-디버깅>) · [IDE 실기 원장](<04_검증 기록/evidence/v090-arduino-native-debug.json>)

**Windows 11에서 공개 RC3의 Arduino IDE 기본 디버거 실기를 통과했습니다.** 업로드에 쓴 원본 Blink에서 86행 중단점(PC `0x0000BE32`), 변수·호출 스택, 한 줄 실행과 재개를 확인했습니다. 사용자가 LED0 재점멸을 확인한 뒤 세션을 종료하고 프로브 잠금을 반환했습니다. 내용이 같아도 다른 경로의 사본에 건 중단점은 적중하지 않았습니다. 별도 설치한 후보 `47a0b54e`의 `gdb-server` 탭에서 같은 오류를 유도해 한글과 `확인(✓, Verify)`을 확인했습니다. [Windows IDE 한글 표시 검증](<04_검증 기록/evidence/m41-v090-47a0b54e-ide-utf8-windows11.json>) · [Windows 설치·갱신](<04_검증 기록/evidence/m41-v090-rc3-public-install-windows11.json>) · [IDE 실기](<04_검증 기록/evidence/m41-v090-rc3-arduino-debug-windows11.json>) · [한글 출력 수정 검증](<04_검증 기록/evidence/m41-v090-debug-console-utf8-windows11.json>)

**Ozone 선택 기능**은 **Tools → Debugger → Open in Ozone**에서 켭니다. 새 패키지를 설치한 Mac에서 **Blink 시험 보드**를 골랐고, 마지막 업로드 ELF와 자동 생성 프로젝트로 다시 플래싱하지 않고 하드웨어 중단점과 재개를 확인했습니다. LED0 핀 출력을 계측했고 사용자가 실제 점멸을 육안으로 확인했습니다. NU54VDK의 CMSIS-DAP·pyOCD 연결은 호스트 모의 시험을 통과했습니다. Windows 11의 RC2 기본 런처는 `_socket` 오류로 종료됐습니다. 디버거 Python 경로를 임시로 바꿔 Ozone 3.50a에서 Standard Blink 중단점과 재개를 확인했습니다. 사용자가 실행 재개 후 시험 DK의 LED0 점멸을 육안으로 확인했습니다. [Windows 11 실기 원장](<04_검증 기록/evidence/m41-v090-ozone-windows11-runtime.json>) · [설치·사용 조건](<02_빌드 설계/05_업로드와_디버그.md#ozone에서-열기>) · [Nordic DK의 도입 평가](05_릴리스/v0.9.0/README.md#ozone-프로젝트-수정과-실기-범위)

**Ubuntu RC2 Ozone 실기를 마쳤습니다.** Ubuntu 26.04.1 LTS에서 같은 시험 DK에 Blink를 한 번 업로드했습니다. 기본 실행의 SDK Python 로딩 오류를 기록했습니다. 임시 Python 실행기와 Ozone 3.52a를 사용해 같은 ELF로 `Blink.ino` 86행에서 정지(PC `0x0000BE34`)하고 재개했습니다. 사용자가 LED0 점멸을 육안으로 확인한 뒤 Ozone을 종료했습니다. [Ubuntu 실기 원장](<04_검증 기록/evidence/m41-v090-ozone-ubuntu-runtime.json>) · [호스트별 현장 인계](05_릴리스/v0.9.0/OZONE_HOST_HANDOFF.md)

**개발 브랜치의 Arduino 디버거는 Boards Manager Python을 설치 위치에서 직접 실행합니다.** 수정 소스 `6d0881d3`의 시험 설치본에서 **Start Debugging**을 한 번 눌러 Ubuntu의 Ozone 3.52a를 열었습니다. 시험 DK의 `Blink.ino` 86행에서 정지(PC `0x0000BE34`)하고 재개했습니다. [Ubuntu 수정본 실기 원장](<04_검증 기록/evidence/m41-v090-ozone-launcher-fix-ubuntu.json>)

**Windows 11에서 로컬 `0.9.0-rc.3`의 Ozone 실기를 통과했습니다.** 첫 **Start Debugging**에서 Boards Manager의 `python.exe`를 직접 실행해 Ozone 3.50a를 열었습니다. Standard Blink를 한 번 업로드하고 `Blink.ino` 86행의 하드웨어 중단점에서 두 차례 정지(PC `0x0000BE32`)하고 재개했습니다. 두 번째 재개 후 사용자가 LED0 재점멸을 육안으로 확인했습니다. Ozone을 종료하고 프로브 잠금 해제를 확인했습니다. [Windows 11 수정본 실기 원장](<04_검증 기록/evidence/m41-v090-ozone-launcher-fix-windows11.json>)

**Ubuntu 26.04.1 LTS에서 공개 RC3의 두 디버거 실기를 통과했습니다.** 공개 인덱스에서 신규 설치해 시험 DK(3094)에 Standard Blink를 한 번 업로드했습니다. 기본 디버거는 86행(PC `0x0000BE32`)에서 정지해 변수·호출 스택·Step Over·재개를 확인했습니다. Ozone 3.52a는 같은 ELF로 86행(PC `0x0000BE34`)에 멈춘 뒤 재개했습니다. 사용자가 LED0 재점멸을 확인했고, 두 세션의 프로브 잠금 반환도 확인했습니다. [Ubuntu 공개 RC3 실기](<04_검증 기록/evidence/m41-v090-rc3-debug-ubuntu.json>)

**macOS 27.2.1에서 공개 RC3의 두 디버거 실기를 통과했습니다.** 연결한 Nordic DK 두 대 중 3094에 Standard Blink를 한 번 업로드했습니다. Arduino IDE 2.3.11에서 원본 86행(PC `0x0000BE32`), `high=true`와 호출 스택을 확인했습니다. Step Over로 `digitalWrite`에 멈춘 뒤 재개했습니다. Ozone 3.52a에서는 같은 ELF로 86행(PC `0x0000BE34`)에 두 번 멈췄습니다. 두 번째 재개 후 사용자가 LED0 재점멸을 확인했습니다. 두 세션 모두 종료 후 프로브 잠금을 반환했습니다. Ozone 종료 뒤 IDE의 Threads에는 Stop을 눌러도 `RUNNING`이 남아 격리 IDE를 종료했습니다. [macOS 공개 RC3 실기](<04_검증 기록/evidence/m41-v090-rc3-debug-macos.json>)

### v0.8.1 업로드 개선 기록

0.8.1에는 Nordic DK 한 대의 자동 식별, 여러 대의 포트 선택, 분리·불일치 시 업로드 중단을 반영했습니다. macOS에서 실물 DK 한 대의 자동 선택과 두 대를 동시에 연결한 상태의 포트 선택을 확인했습니다. 네 VCOM 모두 해당 보드의 J-Link를 선택했고, 기존 단일 대상 메뉴에서 두 대를 연결한 채 포트를 생략하거나 다른 DK의 프로브를 지정하면 기록 전에 중단했습니다. 두 보드의 펌웨어를 유지했습니다. Windows·Linux의 실물 USB 검증은 남아 있습니다. [업로드 방법](<02_빌드 설계/05_업로드와_디버그.md#v081-보드-선택>) · [대상 선택 검증 기록](<04_검증 기록/evidence/v0.8.1-dk-upload-selection.json>)

**여러 대에 같은 스케치를 올릴 때는** Upload probe에서 **NU54VDK + Nordic nRF54L15 DK (choose boards)**를 선택합니다. Mac의 IDE 메뉴와 두 실물 DK의 개별·전체 선택 및 취소를 확인했습니다. Standard Blink는 한 번 빌드했고, 동일 HEX의 순차 호출과 첫 오류·연결 분리 시 중단은 모의 기록기로 검증했습니다. 모의 시험에서는 두 보드에 같은 HEX를 전달하고 보드별 CMSIS-DAP·J-Link 보호 설정을 확인했습니다. NU54VDK 단독과 혼합 USB 실기, 실제 순차 쓰기, Windows·Linux 실물 USB 시험은 남아 있습니다. [혼합 보드 검증](<04_검증 기록/evidence/v0.8.1-mixed-board-upload.json>) [여러 DK 실기 및 모의 기록](<04_검증 기록/evidence/v0.8.1-dk-multi-upload.json>)

**별칭과 선택 재시도**를 구현했습니다. Mac에서 실물 Nordic DK 두 대의 별칭 저장·복원·삭제와 개별·동시 선택을 확인했습니다. 모의 기록기에서는 A 완료 후 B가 실패하면 B와 미시도 C만 재선택할 수 있고, 같은 이미지로 재시도해도 A는 한 번만 기록됐습니다. 일부만 마치면 IDE에 부분 완료로 표시합니다. [실물·모의 시험 기록](<04_검증 기록/evidence/v0.8.1-board-aliases-retry.json>)

**0.8.1 RC1**은 소스 `7edb1be1`의 비공개 후보입니다. macOS에서는 IDE와 CLI에서 신규 설치·공개 0.8.0 갱신을 확인했고, IDE의 별칭 창과 선택 창에 연결된 두 DK가 한 줄씩 표시됐습니다. Windows Server 2025와 Ubuntu 24.04 러너에서도 같은 ZIP으로 CLI 신규 설치·갱신을 검증했습니다. 네 설치본에서 빌드한 Standard Blink의 HEX가 일치했습니다. [macOS 검증 원장](<04_검증 기록/evidence/v0.8.1-rc1-boards-manager.json>) · [Windows·Ubuntu 검증 원장](<04_검증 기록/evidence/v0.8.1-rc1-windows-linux-install.json>)

**0.8.1 정식 공개**를 완료했습니다. 승인된 `7edb1be1`에 태그를 붙이고 Release에 게시한 자산 7개의 해시를 검증한 후 stable 인덱스를 0.8.1 단일 버전으로 전환했습니다. 공개 인덱스를 사용한 Mac 신규 설치와 0.7.0·0.8.0에서의 갱신에 모두 성공했습니다. IDE 2.3.11에서도 새 프로필로 설치해 **0.8.1 installed**를 확인했습니다. [IDE 신규 설치](<04_검증 기록/evidence/v0.8.1-public-ide.json>) · [공개 설치·갱신 검증](<04_검증 기록/evidence/v0.8.1-public-install.json>) · [GitHub Release](https://github.com/EIDOSDATA/NU54VDK_Arduino_Core/releases/tag/v0.8.1) · [공개 다운로드 검증](<04_검증 기록/evidence/v0.8.1-public-assets.json>)

## 개발 환경과 결과 기록

NCS v3.4.2와 보드 서브모듈 `fe65f2f0880bd05b32e562d9bf1ee59142b4f4d3`이 기준입니다. 후속 실기는 실제 보드·프로브와 이미지 해시를 확인한 뒤 진행합니다. [SDK 고정 정보](../tools/ci/ncs-3.4.2.lock.json) · [HIL 안내](../tests/hil/nu54dk/README.md)

v0.7.0 공개 RC1의 USB 실기는 Windows 11, Ubuntu 26.04.1, macOS 27.2.1에서 확인했습니다. Mac·Linux의 SEGGER 라이브러리, SDK GDB 서버, UART 재시험 조건은 해당 버전의 절차를 참조하세요. [v0.7.0 검증 근거](05_릴리스/v0.7.0/TESTING.md) · [macOS 실기 원장](<04_검증 기록/evidence/sdk-w05-macos-public-rc1-runtime.json>) · [Linux 절차](<02_빌드 설계/16_SDK-W05_Linux_실기_검증.md>)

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
