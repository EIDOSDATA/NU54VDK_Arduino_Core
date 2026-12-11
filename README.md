# NU54VDK Arduino Core

NU54VDK와 Nordic nRF54L15 DK에서 Arduino 스케치를 실행하는 보드 패키지입니다. 정식 **v0.8.0**은 nRF54L15 애플리케이션 코어(CPUAPP)를 대상으로 Nordic nRF Connect SDK **3.4.2**와 Zephyr **4.4.2**를 사용합니다. [릴리스와 다운로드](https://github.com/EIDOSDATA/NU54VDK_Arduino_Core/releases/tag/v0.8.0) · [보드별 지원 범위](00_Docs/05_릴리스/v0.8.0/SUPPORT_MATRIX.md)

## 빠른 시작

### 1. Arduino IDE 2에 보드 설치

**Preferences / Settings → Additional Boards Manager URLs**에 아래 주소를 한 줄로 추가하세요. v0.7.0 공개 RC1 주소를 쓰던 경우에는 그 주소를 아래 주소로 교체하세요.

```text
https://raw.githubusercontent.com/EIDOSDATA/NU54VDK_Arduino_Core/main/package_nucode_nu54dk_index.json
```

**Boards Manager**에서 `NU54VDK`를 검색해 **NUCODE NU54VDK Zephyr Boards 0.8.0**을 설치하세요. 이미 v0.7.0을 쓰고 있다면 같은 카드에서 **Update**를 선택하세요. 카드에 **0.8.0 installed**가 표시되면 설치된 것입니다. [설치와 v0.7.0 갱신](00_Docs/05_릴리스/v0.8.0/README.md#설치와-갱신)

### 2. 보드와 업로드 프로브 선택

데이터 통신용 USB 케이블로 보드 한 대를 연결하세요. 두 보드 모두 **Tools → Board → NU54VDK (nRF54L15, Zephyr)**, **Feature set → Standard peripherals**를 선택합니다.

| 연결한 보드 | Tools → Upload probe | 직렬 포트 |
| --- | --- | --- |
| NU54VDK | `CMSIS-DAP - one probe auto (multiple: CLI UID)` | 해당 보드의 DAP UART |
| Nordic nRF54L15 DK | `Nordic DK onboard J-Link (exact serial)` | 같은 DK의 VCOM1(UART20) |

**Boards Manager 공개 0.8.0**에서 Nordic DK를 쓸 때는 J-Link의 전체 십진 일련번호를 환경 변수 `NUCODE_PROBE_UID`에 지정하세요. IDE가 열려 있으면 종료한 뒤 변수를 설정한 셸에서 IDE 실행 파일을 시작합니다. [Apple Silicon Mac 실행 명령](00_Docs/05_릴리스/v0.7.0/MIGRATION.md#apple-silicon-mac에서-nordic-dk로-업로드) · [프로브 설정과 문제 해결](<00_Docs/02_빌드 설계/05_업로드와_디버그.md>)

### 3. Blink 업로드와 직렬 통신 확인

1. **File → Examples → NUCODE NU54VDK → Blink**를 열고 **Verify**, **Upload**를 차례로 누릅니다. LED0가 약 250 ms마다 켜지거나 꺼지는지 확인하세요.
2. 같은 예제 메뉴에서 **SerialEcho**를 열고 업로드합니다. 위 표의 포트를 선택하고 **Serial Monitor**를 **115200 baud**, **Newline**으로 설정하세요. `hello`를 보내면 한 줄로 `NUCODE_M6_ECHO:hello`가 돌아옵니다. [Blink 소스](https://github.com/EIDOSDATA/NU54VDK_Arduino_Core/blob/v0.8.0/libraries/NUCODE_NU54DK/examples/Blink/Blink.ino) · [SerialEcho 소스](https://github.com/EIDOSDATA/NU54VDK_Arduino_Core/blob/v0.8.0/libraries/NUCODE_NU54DK/examples/SerialEcho/SerialEcho.ino)

## 다음에 읽을 문서

| 하고 싶은 일 | 안내 |
| --- | --- |
| 보드에서 쓸 기능 선택 | [기본 Standard, BLE, 무선·주변장치와 Nordic DK 개발용 TF-M 구성](00_Docs/05_릴리스/v0.8.0/SUPPORT_MATRIX.md) |
| 설치된 예제에서 시작 | [v0.8.0 예제 205개](https://github.com/EIDOSDATA/NU54VDK_Arduino_Core/blob/v0.8.0/libraries/EXAMPLES.md#reference--전체-205개) |
| 스케치에서 핀과 API 확인 | [NU54VDK 핀맵](<00_Docs/01_아두이노 코어 설계/13_NU54DK_P2_P4_커넥터_핀맵.md>) · [Arduino API 지원 범위](<00_Docs/01_아두이노 코어 설계/04_Arduino_API_지원_범위.md>) |
| 버전 전환 및 시험 결과 확인 | [v0.8.0 변경 사항과 설치](00_Docs/05_릴리스/v0.8.0/README.md) · [호스트별 설치 시험](00_Docs/05_릴리스/v0.8.0/RELEASE_CANDIDATE.md#설치와-빌드) · [Nordic DK 실기](00_Docs/05_릴리스/v0.8.0/RC1.md#nordic-dk-실기) |
| 개발판에서 보드 별칭 설정, 여러 보드에 업로드, 실패·미시도 보드 재시도 | [DK 선택과 업로드 방법](<00_Docs/02_빌드 설계/05_업로드와_디버그.md#v081-개발판의-보드-선택>) · [0.8.1 RC1 설치 검증](00_Docs/05_릴리스/v0.8.1/RC1.md) |
| 개발에 참여하거나 후속 작업 찾기 | [v0.8.1 업로드 개선](00_Docs/HANDOFF.md#다음-개발-작업) · [후속 무선 계획](00_Docs/TODO_v0.9.0.md) · [기여 안내](CONTRIBUTING.md) · [제품 로드맵](<00_Docs/01_아두이노 코어 설계/02_구현_로드맵.md#후속-버전의-착수와-인계>) · [문서 목차](00_Docs/README.md) |

문제 보고에는 OS, IDE/CLI 버전, 패키지 버전, 보드와 Feature set, 예제 이름 및 첫 오류를 포함해 주세요. 장치 일련번호와 인증 정보는 가려 주세요. [GitHub Issues](https://github.com/EIDOSDATA/NU54VDK_Arduino_Core/issues)

## 작성자와 라이선스

NUCODE의 Quantum이 개발합니다. NUCODE 작성 코드는 MIT 라이선스로 배포합니다. [라이선스](LICENSE) · [외부 구성요소 고지](third_party/THIRD_PARTY_NOTICES.md)
