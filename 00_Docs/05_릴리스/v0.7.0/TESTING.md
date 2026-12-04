# v0.7.0 검증 근거

| 검증 | 실제 범위 |
| --- | --- |
| SDK-W01~W03 | NCS 3.4.2와 고정 모듈·툴체인, Arduino 공개 예제 204개·추가 빌드 8개, Zephyr 빌드 210개와 대표 Feature set 메모리 비교. [SDK 전환 기록](../../TODO_v0.7.0.md#sdk-w03--기존-전체-build자원-회귀) |
| SDK-W04 | Nordic nRF54L15 DK 3대로 기본 주변장치 4개, 무선 16개, 서명 업데이트 3개를 통과했습니다. 시험별 소스, 실패와 재시도는 실제 원본에서 확인합니다. [실기 원장](<../../04_검증 기록/evidence/sdk-w04-nrf54l15dk-runtime.json>) |
| SDK-W05 초기 후보 | `48df0b25`의 세 OS별 Arduino 예제 204/204와 부정 Feature set 9/9. 비서명 HEX와 서명 앱·부트 image를 조건에 맞춰 비교했습니다. [설치본 전수 빌드](<../../04_검증 기록/evidence/sdk-w05-ncs-3.4.2-installed-examples-ci.json>) |
| SDK-W05 공개 RC1 | 소스 `35877169a6cffdd77def244695b525c2281a13c3`. 세 OS 설치 CI와 실제 Windows 11, Ubuntu 26.04.1, macOS 27.2.1 장치 시험 3/3. [RC1 자산](<../../04_검증 기록/evidence/sdk-w05-public-rc1.json>), [실물 호스트 지원표](SUPPORT_MATRIX.md) |
| SDK-W06 정식 후보 | 소스 `4c2400979576fc0d864fef2aabf47bb389c68e2a`. 설치·Blink 빌드 3/3과 OS별 예제 발견 204개를 확인했습니다. 세 OS에서 ZIP·부속 파일·인덱스와 Blink ARM ELF 로드 이미지·HEX가 일치했습니다. [정식 후보 CI](https://github.com/EIDOSDATA/NU54VDK_Arduino_Core/actions/runs/47363042339), [정식 후보 검증 원장](<../../04_검증 기록/evidence/sdk-w06-v0.7.0-release-candidate.json>) |

실제 macOS 27.2.1의 격리 Arduino CLI에서 공개 v0.6.0과 공개 RC1 각각에서 정식 후보로 갱신했습니다. 기존 SDK와 스케치북의 보존, RC1 경로의 제거·재설치, 설치 파일 963개와 예제 204개를 확인했습니다. 같은 정식 설치본의 Blink·BoardInfo·SerialEcho가 빌드됐고, Blink와 SerialEcho HEX는 실제 업로드한 공개 RC1 이미지와 일치했습니다. BoardInfo ELF에서 `0.7.0`을 확인했습니다. [Mac 설치·빌드 원장](<../../04_검증 기록/evidence/sdk-w06-v0.7.0-release-candidate.json>)

## 정식 공개 후 설치

공개 다운로드 9개와 stable 인덱스의 해시를 확인했습니다. 실제 Mac에서 IDE 내장 CLI로 공개 패키지를 설치하고 Boards Manager에서 **0.7.0 installed**를 확인했습니다. [공개 설치 원장](<../../04_검증 기록/evidence/sdk-w06-v0.7.0-publication.json>)

### main 게시 후 CI 이력

공개 인덱스를 갱신한 첫 실행에서 M10·M18이 v0.6.0 해시를 기대해 실패했습니다. v0.7.0 공개 인덱스의 실제 크기와 해시를 검사하도록 교정했고 M22의 이전 배포용 허용 목록에도 새 해시를 추가했습니다. M10·M18·M22의 패키지 및 배포 검사 51개가 통과했습니다. [최초 CI](https://github.com/EIDOSDATA/NU54VDK_Arduino_Core/actions/runs/47367898469) · [검사 교정](https://github.com/EIDOSDATA/NU54VDK_Arduino_Core/commit/204929752273886e4f8b0bb21d51a1c2a1c43c7c)

문서를 main에 반영하면서 M24 생성 문서의 링크 세 개를 바꿔 생성기 출력과 차이가 났습니다. 링크를 생성기 원본대로 복원한 커밋에서 문서·생성물·패키지 검사가 통과했습니다. 그 실행에서 Windows의 M11 호스트 시험은 시간 초과 후 자식 프로세스가 파일을 남겨 실패했습니다. 해당 시험은 CI 프로세스 종료를 확인하는 시험이며, 공개 설치와 USB 실기 근거는 위 표에 있습니다. [생성 문서 복원 후 CI](https://github.com/EIDOSDATA/NU54VDK_Arduino_Core/actions/runs/47370220812)
