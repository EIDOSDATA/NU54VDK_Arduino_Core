# NU54VDK Arduino Core

NU54VDK와 Nordic nRF54L15 DK에서 Arduino 스케치를 실행하는 보드 패키지입니다. **지원 버전은 0.8.1 하나이며 정식 공개를 준비 중입니다.** NCS 3.4.2와 Zephyr 4.4.2를 사용하며, 한 대의 Nordic DK를 자동 감지하고 여러 보드를 연결하면 업로드 대상을 고를 수 있습니다. [0.8.1 개발 브랜치](https://github.com/EIDOSDATA/NU54VDK_Arduino_Core/tree/Dev-0.8.1) · [후보 설치와 장치 선택 검증](https://github.com/EIDOSDATA/NU54VDK_Arduino_Core/blob/ba3d8f3f09791bd714808323f71ebf377b0194a2/00_Docs/05_릴리스/v0.8.1/RC1.md)

## 빠른 시작

### 1. Arduino IDE 2에 보드 설치

**Preferences / Settings → Additional Boards Manager URLs**에 공개 인덱스 주소를 등록하세요.

```text
https://raw.githubusercontent.com/EIDOSDATA/NU54VDK_Arduino_Core/main/package_nucode_nu54dk_index.json
```

현재 이 주소에 표시되는 0.8.0은 지원이 종료된 이전 버전입니다. 0.8.1 공개 자산의 해시를 확인한 뒤 같은 주소가 0.8.1만 제공하도록 전환합니다. 그때 **Boards Manager**에서 `NU54VDK`를 검색해 **NUCODE NU54VDK Zephyr Boards 0.8.1**을 설치하세요.

### 2. 보드와 업로드 프로브 선택

0.8.1 설치 후 데이터 통신용 USB 케이블로 보드를 연결하고 **Tools → Board → NU54VDK (nRF54L15, Zephyr)**와 **Feature set → Standard peripherals**를 선택하세요.

| 연결한 보드 | Tools → Upload probe |
| --- | --- |
| NU54VDK 한 대 | `CMSIS-DAP - one probe auto (multiple: CLI UID)` |
| Nordic nRF54L15 DK 한 대 | `Nordic DK onboard J-Link (one DK / selected port)` |
| 지원 보드 여러 대 | `NU54VDK + Nordic nRF54L15 DK (choose boards)`를 선택하고 업로드할 보드를 체크합니다. |

**Manage board aliases (no flash)**에서는 보드별 이름을 정할 수 있습니다. [대상 선택·별칭·실패 후 재시도](https://github.com/EIDOSDATA/NU54VDK_Arduino_Core/blob/7edb1be153c7851c2addb13b4ae36deceb23749c/00_Docs/02_%EB%B9%8C%EB%93%9C%20%EC%84%A4%EA%B3%84/05_%EC%97%85%EB%A1%9C%EB%93%9C%EC%99%80_%EB%94%94%EB%B2%84%EA%B7%B8.md)

### 3. Blink 업로드와 직렬 통신 확인

1. **File → Examples → NUCODE NU54VDK → Blink**를 열고 **Verify**, **Upload**를 누릅니다. LED0가 약 250 ms마다 전환되는지 확인하세요.
2. **SerialEcho**를 업로드한 뒤 NU54VDK의 DAP UART 또는 Nordic DK의 VCOM1(UART20)을 선택하세요. **Serial Monitor**를 **115200 baud**, **Newline**으로 설정하고 `hello`를 보내면 `NUCODE_M6_ECHO:hello`가 돌아옵니다. [Blink](https://github.com/EIDOSDATA/NU54VDK_Arduino_Core/blob/7edb1be153c7851c2addb13b4ae36deceb23749c/libraries/NUCODE_NU54DK/examples/Blink/Blink.ino) · [SerialEcho](https://github.com/EIDOSDATA/NU54VDK_Arduino_Core/blob/7edb1be153c7851c2addb13b4ae36deceb23749c/libraries/NUCODE_NU54DK/examples/SerialEcho/SerialEcho.ino)

## 다음에 읽을 문서

| 하고 싶은 일 | 안내 |
| --- | --- |
| 보드에서 쓸 기능 선택 | [0.8.1 후보 소스의 보드 메뉴](https://github.com/EIDOSDATA/NU54VDK_Arduino_Core/blob/7edb1be153c7851c2addb13b4ae36deceb23749c/boards.txt) |
| 설치된 예제에서 시작 | [0.8.1 예제 목록](https://github.com/EIDOSDATA/NU54VDK_Arduino_Core/blob/7edb1be153c7851c2addb13b4ae36deceb23749c/libraries/EXAMPLES.md) |
| 스케치에서 핀과 API 확인 | [NU54VDK 핀맵](<00_Docs/01_아두이노 코어 설계/13_NU54DK_P2_P4_커넥터_핀맵.md>) · [Arduino API 지원 범위](<00_Docs/01_아두이노 코어 설계/04_Arduino_API_지원_범위.md>) |
| 지원 버전과 검증 결과 확인 | [배포 상태](00_Docs/05_릴리스/README.md) · [0.8.1 RC1 설치 시험](https://github.com/EIDOSDATA/NU54VDK_Arduino_Core/blob/ba3d8f3f09791bd714808323f71ebf377b0194a2/00_Docs/05_릴리스/v0.8.1/RC1.md) |
| 개발에 참여하거나 후속 작업 찾기 | [기여 안내](CONTRIBUTING.md) · [제품 로드맵](<00_Docs/01_아두이노 코어 설계/02_구현_로드맵.md#후속-버전의-착수와-인계>) · [문서 목차](00_Docs/README.md) |

문제 보고에는 OS, IDE/CLI 버전, 패키지 버전, 보드와 Feature set, 예제 이름 및 첫 오류를 포함해 주세요. 장치 일련번호와 인증 정보는 가려 주세요. [GitHub Issues](https://github.com/EIDOSDATA/NU54VDK_Arduino_Core/issues)

## 작성자와 라이선스

NUCODE의 Quantum이 개발합니다. NUCODE 작성 코드는 MIT 라이선스로 배포합니다. [라이선스](LICENSE) · [외부 구성요소 고지](third_party/THIRD_PARTY_NOTICES.md)
