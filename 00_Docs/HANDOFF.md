# 개발 인계

지원 버전은 **0.8.1 하나**입니다. 공개 제품 소스는 `v0.8.1` 태그의 `7edb1be1`이며, 공개 stable 인덱스는 `main`에 있습니다. 기존 0.7.0과 0.8.0은 0.8.1 갱신 시험의 출발 버전이며, 과거 동작은 각 버전의 태그와 배포 기록으로 재현합니다. [0.8.1 안내](05_릴리스/v0.8.1/README.md) · [이전 버전 기록](05_릴리스/README.md)

## 다음 개발 작업

작업 브랜치는 `Dev-0.9.0`입니다. `main`과 `Release-0.8.1`은 정식 0.8.1 기준입니다. [브랜치 정리 기록](<04_검증 기록/evidence/v0.8.1-support-branches.json>) · [개발 환경 준비](../CONTRIBUTING.md)

| 구분 | 제품 소스 | 확인할 문서 |
| --- | --- | --- |
| 사용자 설치 | `v0.8.1` · `7edb1be1` | [설치와 첫 업로드](../README.md#빠른-시작) |
| 공개 시험판 | `v0.9.0-rc.3` · `6d0881d3` | [RC3 설치](05_릴리스/v0.9.0/RC3.md) · [호스트별 중단점·재개·LED0](05_릴리스/v0.9.0/OZONE_HOST_HANDOFF.md) |
| 미공개 0.9.0 후보 | `47a0b54e` | [자산 7개와 설치 결과](05_릴리스/v0.9.0/README.md) · [Windows IDE 한글 확인](<04_검증 기록/evidence/m41-v090-47a0b54e-ide-utf8-windows11.json>) |

### 공개 전 확인할 사항

1. [보드별 지원표](05_릴리스/v0.9.0/SUPPORT_MATRIX.md)와 [M41 기록](TODO_v0.9.0.md#m41-정식-번호-패키지-검증)에서 시험한 버전을 확인합니다. RC3에서 실행한 중단점·재개 시험과 후보의 설치·빌드·표시 시험은 따로 기록했습니다.
2. [배포 고지와 승인 범위](05_릴리스/v0.9.0/README.md#sdk-표시와-배포-고지)를 확인합니다. 원문·고지의 파일 대조는 완료했습니다. 정식 배포 조건 검토 결과와 프로젝트 소유자의 게시 승인 기록은 별개입니다. 승인 전에는 태그·Release·stable 인덱스를 변경하지 않습니다.
3. 이후 문서 수정은 `47a0b54e`의 ZIP에 소급 반영되지 않습니다. 설치본에 포함되는 파일을 바꿔 게시하려면 먼저 새 소스를 고정하고 패키지 검증 결과를 갱신합니다.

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
