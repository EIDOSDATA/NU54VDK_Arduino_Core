## NU54VDK Arduino Core 0.9.0

NU54VDK와 Nordic nRF54L15 DK용 정식판입니다. NCS 3.4.2와 Zephyr 4.4.2를 사용합니다.

### 설치와 갱신

Arduino IDE 2의 **Preferences / Settings → Additional Boards Manager URLs**에 아래 주소를 등록하세요. RC 인덱스를 쓰고 있다면 해당 주소를 아래 주소로 교체하세요. 다른 보드의 주소는 유지하세요.

```text
https://raw.githubusercontent.com/EIDOSDATA/NU54VDK_Arduino_Core/main/package_nucode_nu54dk_index.json
```

**Boards Manager**에서 `NU54VDK`를 검색한 뒤 **NUCODE NU54VDK Zephyr Boards → 0.9.0 → Install**을 선택하세요. 기존 설치는 **Update**로 갱신할 수 있습니다. 두 보드 모두 **NU54VDK (nRF54L15, Zephyr)**를 선택하고 **Standard peripherals**로 시작하세요.

### 0.8.1에서 달라진 점

- **Arduino IDE 디버거**가 기본입니다. 스케치를 한 번 업로드하고 그 원본에서 중단점을 설정한 뒤 **Start Debugging**을 누르세요. 별도로 설치한 Ozone을 사용하려면 **Tools → Debugger → Open in Ozone**을 선택하세요.
- **Windows 한글 출력**을 수정했습니다. RC3의 디버거가 건너뛰던 UTF-8 초기화를 적용했고 Windows 11의 Arduino IDE 2.3.11에서 한글과 `확인(✓, Verify)` 표시를 확인했습니다.
- **무선 통신**은 IEEE 802.15.4와 ESB의 주소 필터, ACK·재시도와 오류 복구를 검증했습니다. OpenThread 개발용 FTD·MTD 구성을 추가했습니다. Nordic DK 두 대에서 가입, 양방향 UDP 통신과 재가입을 확인했습니다.

### 확인한 범위

중단점·재개와 LED0 재점멸은 Windows, Ubuntu, macOS에서 Nordic nRF54L15 DK와 RC3로 확인했습니다. 정식 ZIP으로 설치·빌드와 Windows 한글 표시를 확인했습니다. NU54VDK 실물 디버깅은 이번 시험 범위에서 제외했습니다.

설치 폴더의 일부 예제와 도구 문서가 가리키는 `00_Docs`는 ZIP에 포함되지 않습니다. [저장소의 문서 링크](https://github.com/EIDOSDATA/NU54VDK_Arduino_Core/blob/main/00_Docs/05_릴리스/v0.9.0/README.md#설치본의-문서-링크)를 이용하세요.

[설치와 첫 업로드](https://github.com/EIDOSDATA/NU54VDK_Arduino_Core/blob/main/README.md#빠른-시작) · [보드별 지원 범위](https://github.com/EIDOSDATA/NU54VDK_Arduino_Core/blob/main/00_Docs/05_릴리스/v0.9.0/SUPPORT_MATRIX.md) · [제품 소스](https://github.com/EIDOSDATA/NU54VDK_Arduino_Core/tree/47a0b54eac02b99061d90da993b53e522c1c1dde) · [외부 구성요소 고지](https://github.com/EIDOSDATA/NU54VDK_Arduino_Core/releases/download/v0.9.0/nucode-nu54dk-zephyr-0.9.0.THIRD_PARTY_NOTICES.md)

코어 ZIP의 SHA-256은 `343744ac89943d8fdbc8c6882a2151ab04cd5fd7b3139dff4bac52c0bc75faed`입니다.
