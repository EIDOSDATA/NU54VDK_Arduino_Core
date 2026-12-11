# v0.7.0 설치와 버전 전환

| 항목 | v0.6.0에서 바뀌는 점 |
| --- | --- |
| Boards Manager | Boards Manager에서 **NUCODE NU54VDK Zephyr Boards 0.7.0**을 선택합니다. RC1 인덱스를 쓰던 환경은 전환 시 RC 인덱스를 제거하고 [0.7.0 게시 당시 인덱스](https://raw.githubusercontent.com/EIDOSDATA/NU54VDK_Arduino_Core/6f49c0ff302631635b57b0df318a317cb4bc2b67/package_nucode_nu54dk_index.json) 주소를 사용하세요. |
| 보드와 예제 | **NU54VDK (nRF54L15, Zephyr)** 와 예제 그룹 **NUCODE NU54VDK**를 고릅니다. CLI FQBN `nucode:zephyr:nu54dk`와 기존 Feature set 식별자는 계속 사용합니다. |
| Nordic SDK | 설치기가 NCS 3.4.2와 호스트별 고정 툴체인을 확인합니다. 완료 표시는 해당 사용자 상태의 `prerequisites/v3.4.2/ready.json`입니다. macOS의 SDK 경로는 `/opt/nordic/ncs/v3.4.2`입니다. 이전 SDK 경로를 설정했다면 새 버전의 고정 경로를 확인하세요. [고정 환경](<../../02_빌드 설계/12_Host별_고정_Nordic_환경_설치.md>) |
| 프로브와 UART | NU54VDK는 CMSIS-DAP를, Nordic DK는 exact serial J-Link를 선택합니다. Nordic DK의 UART20은 같은 USB 장치의 VCOM1에서 확인합니다. [업로드 안내](<../../02_빌드 설계/05_업로드와_디버그.md>) |
| 저장소와 펌웨어 업데이트 | 기존 API, 저장 형식과 지원 layout을 유지합니다. 검증한 3.4.0→3.4.2 서명 업데이트·롤백의 시험 조건과 사용할 키를 확인합니다. [서명 업데이트 시험](<../../04_검증 기록/evidence/sdk-w04-nrf54l15dk-runtime.json>) |

RC1을 사용 중이라면 패키지 표기만으로 소스를 판단하지 말고 `release-manifest.json`에서 `core_revision`을 확인하세요. 공개 RC1의 패키지 버전은 `0.7.0-rc.1`이고 소스의 `coreVersion()` 표기는 `0.6.0`입니다. 정식 v0.7.0에서 두 표기를 `0.7.0`에 맞췄습니다. [후보 검증](TESTING.md)

macOS에서 공개 v0.6.0과 공개 RC1 각각의 정식 후보 갱신을 격리 CLI로 확인했습니다. 이전 SDK와 스케치북을 보존했습니다. [설치 시험](TESTING.md)

기존 스케치에는 예제별 `nucode-build.json`, `prj.conf`, `app.overlay`가 필요한지 확인하세요. 보드 예제의 첫 주석에 권장 Feature set, 보드 수와 입력 조건이 있습니다. [예제 안내](https://github.com/EIDOSDATA/NU54VDK_Arduino_Core/blob/4c2400979576fc0d864fef2aabf47bb389c68e2a/libraries/EXAMPLES.md)

## Apple Silicon Mac에서 Nordic DK로 업로드

SEGGER J-Link Software의 Apple Silicon 패키지를 설치하고 IDE를 종료합니다. DK를 USB로 연결한 뒤 macOS 기본 셸(zsh)에서 다음과 같이 실행하세요. 입력값은 해당 J-Link의 전체 십진 일련번호입니다.

```zsh
read -r 'NUCODE_PROBE_UID?J-Link serial: '
export NUCODE_PROBE_UID
"/Applications/Arduino IDE.app/Contents/MacOS/Arduino IDE"
```

실행된 IDE에서 **Nordic DK onboard J-Link (exact serial)**을 고릅니다. 업로드 중 프로브를 찾지 못하면 SEGGER 라이브러리 설치 경로를 확인하세요. [macOS 실기와 복구](KNOWN_ISSUES.md)
