# NU54VDK Arduino Core

NU54VDK와 Nordic nRF54L15 DK의 nRF54L15 애플리케이션 코어(CPUAPP)에서 Arduino 스케치를 실행하는 보드 패키지입니다. 두 보드 모두 Nordic nRF Connect SDK 3.4.2와 Zephyr 4.4.2를 사용합니다.

**정식 지원 버전은 0.9.0입니다.** Arduino IDE에서 중단점, 변수와 호출 스택을 확인할 수 있습니다. SEGGER Ozone을 별도로 설치하면 같은 스케치를 Ozone에서도 디버깅할 수 있습니다. Windows 디버거의 한글 깨짐을 수정했습니다.

- 보드 한 대는 자동으로 식별하고, 여러 대는 원하는 보드를 골라 같은 이미지를 순서대로 업로드합니다.
- 18개 Feature set과 25개 라이브러리의 예제 205개를 제공합니다. OpenThread 개발용 FTD·MTD 구성과 무선 역할별 시험 조건은 [지원표](00_Docs/05_릴리스/v0.9.0/SUPPORT_MATRIX.md)에서 확인하세요.

[정식 릴리스와 다운로드](https://github.com/EIDOSDATA/NU54VDK_Arduino_Core/releases/tag/v0.9.0) · [변경 사항](00_Docs/05_릴리스/v0.9.0/RELEASE_NOTES.md) · [설치·시험 결과와 배포 파일](00_Docs/05_릴리스/v0.9.0/README.md)

## 빠른 시작

### 1. Arduino IDE 2에 보드 설치

Arduino IDE 2의 **Preferences / Settings → Additional Boards Manager URLs**에 아래 주소를 추가하세요. 이전 RC 인덱스를 등록했다면 그 항목을 교체하세요.

```text
https://raw.githubusercontent.com/EIDOSDATA/NU54VDK_Arduino_Core/main/package_nucode_nu54dk_index.json
```

**Boards Manager**에서 `NU54VDK`를 검색해 **NUCODE NU54VDK Zephyr Boards → 0.9.0 → Install**을 선택합니다. 이전 버전은 같은 카드에서 **Update**로 갱신하세요. 설치 후 **0.9.0 installed**를 확인하세요.

### 2. 보드와 업로드 프로브 선택

데이터 통신용 USB 케이블로 보드를 연결하세요. 두 보드는 같은 Arduino 보드 메뉴를 사용합니다. **Tools → Board → NU54VDK (nRF54L15, Zephyr)**, **Feature set → Standard peripherals**, **Upload probe → NU54VDK + Nordic nRF54L15 DK (choose boards)**를 선택합니다.

| 연결한 보드 | 업로드 동작 | Serial Monitor 포트 |
| --- | --- | --- |
| NU54VDK 한 대 | 온보드 CMSIS-DAP을 자동 선택 | 해당 보드의 DAP UART |
| Nordic nRF54L15 DK 한 대 | 온보드 J-Link를 자동 선택 | 같은 DK의 VCOM1(UART20) |
| 여러 대 | 보드 목록에서 기록할 대상을 체크 | 통신할 보드의 포트 |

보드에 이름을 붙이려면 **Upload probe → Manage board aliases (no flash)**를 선택하고 **Upload**를 누르세요. 별칭을 저장한 뒤 **choose boards**로 돌아가면 보드 선택 창에서 이름을 확인할 수 있습니다. [보드 선택과 재시도](<00_Docs/02_빌드 설계/05_업로드와_디버그.md#보드-선택>)

### 3. Blink 업로드와 직렬 통신 확인

1. **File → Examples → NUCODE NU54VDK → Blink**를 열고 **Verify**, **Upload**를 차례로 누릅니다. LED0가 약 250 ms마다 켜지거나 꺼지는지 확인하세요.
2. 같은 메뉴에서 **SerialEcho**를 열고 업로드합니다. 위 표의 포트를 선택하고 **Serial Monitor**를 **115200 baud**, **Newline**으로 설정하세요. `hello`를 보내면 한 줄로 `NUCODE_M6_ECHO:hello`가 돌아옵니다. [Blink 소스](libraries/NUCODE_NU54DK/examples/Blink/Blink.ino) · [SerialEcho 소스](libraries/NUCODE_NU54DK/examples/SerialEcho/SerialEcho.ino)

Blink를 디버깅하려면 SerialEcho를 올리기 전에 **업로드한 Blink 원본**에서 `writeBuiltinLed(bool)`의 `digitalWrite(...)` 줄에 중단점을 설정하고 **Start Debugging**을 누르세요. 디버거는 선택한 보드에 마지막으로 업로드한 스케치의 심볼을 사용합니다. [디버거 선택과 오류 해결](<00_Docs/02_빌드 설계/05_업로드와_디버그.md#arduino-ide-2에서-스케치-디버깅>)

## 다음에 읽을 문서

| 하고 싶은 일 | 안내 |
| --- | --- |
| 보드에서 쓸 기능 선택 | [Feature set과 예제 선택](<00_Docs/02_빌드 설계/07_구성_프로필과_Arduino_예제_배포.md>) |
| 설치된 예제에서 시작 | [25개 라이브러리의 예제 205개](libraries/EXAMPLES.md) |
| 스케치에서 핀과 API 확인 | [NU54VDK 핀맵](<00_Docs/01_아두이노 코어 설계/13_NU54DK_P2_P4_커넥터_핀맵.md>) · [Arduino API 지원 범위](<00_Docs/01_아두이노 코어 설계/04_Arduino_API_지원_범위.md>) |
| 버전 전환 및 시험 결과 확인 | [0.8.0·0.8.1·RC3에서 0.9.0으로 갱신한 결과](00_Docs/05_릴리스/v0.9.0/README.md#2-boards-manager-설치와-직접-갱신) · [설치 폴더에서 열리지 않는 문서](00_Docs/05_릴리스/v0.9.0/README.md#설치본의-문서-링크) |
| 스케치 디버깅 | [Arduino IDE 기본 디버거](<00_Docs/02_빌드 설계/05_업로드와_디버그.md#arduino-ide-2에서-스케치-디버깅>) · [선택 기능인 SEGGER Ozone 설치와 사용](<00_Docs/02_빌드 설계/05_업로드와_디버그.md#ozone에서-열기>) |
| 여러 보드에 이름을 붙이고 같은 펌웨어 올리기 | [보드별 별칭, 여러 보드 선택과 재시도](<00_Docs/02_빌드 설계/05_업로드와_디버그.md#보드-선택>) |
| 개발에 참여하거나 후속 작업 찾기 | [개발 인계](00_Docs/HANDOFF.md#다음-개발-작업) · [0.9.0 보드별 무선·디버거 지원표](00_Docs/05_릴리스/v0.9.0/SUPPORT_MATRIX.md) · [기여 안내](CONTRIBUTING.md) · [제품 로드맵](<00_Docs/01_아두이노 코어 설계/02_구현_로드맵.md#후속-버전의-착수와-인계>) · [문서 목차](00_Docs/README.md) |

문제 보고에는 OS, IDE/CLI 버전, 패키지 버전, 보드와 Feature set, 예제 이름 및 첫 오류를 포함해 주세요. 장치 일련번호와 인증 정보는 가려 주세요. [GitHub Issues](https://github.com/EIDOSDATA/NU54VDK_Arduino_Core/issues)

## 작성자와 라이선스

NUCODE의 Quantum이 개발합니다. NUCODE 작성 코드는 MIT 라이선스로 배포합니다. [라이선스](LICENSE) · [외부 구성요소 고지](third_party/THIRD_PARTY_NOTICES.md)
