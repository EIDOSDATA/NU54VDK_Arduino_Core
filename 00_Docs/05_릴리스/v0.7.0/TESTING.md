# v0.7.0 검증 근거

| 검증 | 실제 범위 |
| --- | --- |
| SDK-W01~W03 | NCS 3.4.2와 고정 모듈·툴체인, Arduino 공개 예제 204개·추가 빌드 8개, Zephyr 빌드 210개와 대표 Feature set 메모리 비교. [SDK 전환 기록](../../TODO_v0.7.0.md#sdk-w03--기존-전체-build자원-회귀) |
| SDK-W04 | Nordic nRF54L15 DK 3대로 기본 주변장치 4개, 무선 16개, 서명 업데이트 3개를 통과했습니다. 시험별 소스, 실패와 재시도는 실제 원본에서 확인합니다. [실기 원장](<../../04_검증 기록/evidence/sdk-w04-nrf54l15dk-runtime.json>) |
| SDK-W05 초기 후보 | `48df0b25`의 세 OS별 Arduino 예제 204/204와 부정 Feature set 9/9. 비서명 HEX와 서명 앱·부트 image를 조건에 맞춰 비교했습니다. [설치본 전수 빌드](<../../04_검증 기록/evidence/sdk-w05-ncs-3.4.2-installed-examples-ci.json>) |
| SDK-W05 공개 RC1 | 소스 `35877169a6cffdd77def244695b525c2281a13c3`. 세 OS 설치 CI와 실제 Windows 11, Ubuntu 26.04.1, macOS 27.2.1 장치 시험 3/3. [RC1 자산](<../../04_검증 기록/evidence/sdk-w05-public-rc1.json>), [실물 호스트 지원표](SUPPORT_MATRIX.md) |
| SDK-W06 정식 후보 | 소스 `4c2400979576fc0d864fef2aabf47bb389c68e2a`. 설치·Blink 빌드 3/3과 OS별 예제 발견 204개를 확인했습니다. 세 OS에서 ZIP·부속 파일·인덱스와 Blink ARM ELF 로드 이미지·HEX가 일치했습니다. [정식 후보 CI](https://github.com/EIDOSDATA/NU54VDK_Arduino_Core/actions/runs/47363042339), [정식 후보 검증 원장](<../../04_검증 기록/evidence/sdk-w06-v0.7.0-release-candidate.json>) |

실제 macOS 27.2.1의 격리 Arduino CLI에서 공개 v0.6.0과 공개 RC1 각각에서 정식 후보로 갱신했습니다. 기존 SDK와 스케치북의 보존, RC1 경로의 제거·재설치, 설치 파일 963개와 예제 204개를 확인했습니다. 같은 정식 설치본의 Blink·BoardInfo·SerialEcho가 빌드됐고, Blink와 SerialEcho HEX는 실제 업로드한 공개 RC1 이미지와 일치했습니다. BoardInfo ELF에서 `0.7.0`을 확인했습니다. [Mac 설치·빌드 원장](<../../04_검증 기록/evidence/sdk-w06-v0.7.0-release-candidate.json>)

실물 3/3은 공개 RC1의 판정입니다. 정식 후보의 설치·빌드 결과와 공개 후 URL·설치 판정은 같은 원장의 해당 단계에서 확인합니다. [릴리스 체크리스트](RELEASE_CHECKLIST.md)
