# 개발 인계

현재 공개판은 **v0.7.0**이고 개발 브랜치는 **`Dev-0.8.0`**입니다. v0.8.0 정식 배포 후보는 설치·갱신 검증을 마쳤고 공개 승인을 기다리고 있습니다. [공개판 설치 안내](05_릴리스/v0.7.0/README.md) · [v0.8.0 배포 후보와 해시](05_릴리스/v0.8.0/RELEASE_CANDIDATE.md)

## 현재 상태

| v0.8.0 단계 | 확인한 범위 | 근거 |
| --- | --- | --- |
| M34 저장소·암호화 | Nordic DK에서 전원 재인가 후 앱 데이터·영속 키와 BLE 본딩 보존, 임시 키 소멸, 변조 거부를 확인했습니다. | [M34 마감 원장](<04_검증 기록/evidence/m34-closure.json>) |
| M35 TF-M | Nordic DK의 `tfm_minimal`에서 Non-secure 장애 후 PSA 서비스 복구를 확인했습니다. 호출자 분리 옵션을 켠 시험에서는 두 사용자 스레드의 임시 HMAC 키 접근을 검증했습니다. SDK 주변장치 예제에서 GPIO·IRQ·DMA의 소유권을 검증했습니다. | [M35 실기 기록](<04_검증 기록/README.md#v080-m35-tf-m>) |
| M36 MCUboot | Nordic DK 개발용 프로파일에서 BLE·UART·외장 SPI NOR 서명 전송, 시험 부팅·롤백, 전원 차단 복구와 저장소·본딩 보존을 검증했습니다. | [M36 마감 원장](<04_검증 기록/evidence/m36-closure.json>) |
| M37 패키징·공개 | 두 보드의 지원표를 확정했습니다. Windows·Ubuntu·macOS 러너와 실물 Mac에서 정식 후보 신규 설치, 공개 v0.7.0 갱신, 대표 예제 빌드를 통과했습니다. | [지원표](05_릴리스/v0.8.0/SUPPORT_MATRIX.md) · [정식 패키지 원장](<04_검증 기록/evidence/m37-v0.8.0-final-package.json>) |

M37의 설치본 장치 실기는 비공개 RC1을 사용해 Nordic DK 한 대에서 수행했습니다. 마지막으로 확인한 DK 이미지는 시험 키 B·보안 카운터 2를 사용한 확정판입니다. v0.8.0의 Windows·Linux 실물 USB 시험과 NU54VDK 재실기는 `NOT_RUN`입니다. [RC1 실기](05_릴리스/v0.8.0/RC1.md) · [시험 키와 유선 복구](05_릴리스/v0.8.0/SIGNING_RECOVERY.md)

## 다음 개발 작업

정식 공개 승인 후 다음 순서로 M37을 마감합니다.

1. 검증한 제품 소스 `6b86f242e8bf54d7641d8fdaee75775c1732502f`에 `v0.8.0` 태그를 지정합니다. GitHub Release에 검증한 자산을 올리고 본문에 [동봉 고지 정정](05_릴리스/v0.8.0/RELEASE_CANDIDATE.md#패키지-동봉-고지-정정)을 싣습니다.
2. 공개 URL에서 파일의 크기·SHA-256을 대조하고 stable 인덱스를 반영합니다. 공개 인덱스로 Boards Manager 설치를 확인합니다.
3. `Dev-0.8.0`의 제품 소스와 이력을 `main`에 병합하고 공개 인덱스와 설치 안내를 확인합니다. 원격 SHA와 CI 결과를 확인한 뒤 통합한 `main`에서 배포 기록 브랜치 `Release-0.8.0`을 만듭니다. [v0.7.0 통합 기록](https://github.com/EIDOSDATA/NU54VDK_Arduino_Core/commit/31b0c6c177e2ee4782019958af4fa90b4d326190)

[정식 배포 후보](05_릴리스/v0.8.0/RELEASE_CANDIDATE.md) · [마일스톤 계획과 결과](TODO_v0.8.0.md)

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
