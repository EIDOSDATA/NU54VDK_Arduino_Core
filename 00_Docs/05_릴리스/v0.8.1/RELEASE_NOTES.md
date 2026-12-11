## 0.8.1에서 달라진 점

NU54VDK와 Nordic nRF54L15 DK에 같은 스케치를 올릴 때, **Tools → Upload probe → NU54VDK + Nordic nRF54L15 DK (choose boards)**를 선택하세요. 보드 한 대는 자동으로 식별합니다. 여러 대를 연결하면 체크한 보드에 한 번 빌드한 이미지를 순서대로 기록합니다.

- **보드별 별칭**을 쓰려면 **Manage board aliases (no flash)**를 선택하고 **Upload**를 누르세요. 이름을 저장한 뒤 **choose boards**로 돌아가면 선택 창에 별칭이 표시됩니다.
- **업로드가 도중에 멈추면** 같은 이미지로 다시 시도하세요. 실패한 보드와 아직 시도하지 않은 보드 중에서 다시 기록할 대상을 고를 수 있습니다.

## 설치와 갱신

Arduino IDE 2의 **Preferences / Settings → Additional Boards Manager URLs**에 아래 주소를 추가하세요.

```text
https://raw.githubusercontent.com/EIDOSDATA/NU54VDK_Arduino_Core/main/package_nucode_nu54dk_index.json
```

**Boards Manager**에서 `NU54VDK`를 검색해 **NUCODE NU54VDK Zephyr Boards 0.8.1**을 설치하세요. 기존 0.7.0·0.8.0 사용자는 같은 카드에서 **Update**를 선택하세요. 현재 지원 버전은 **0.8.1** 하나입니다.

## 검증 범위와 버전 정보

- Apple Silicon Mac에서 정식 번호 패키지의 신규 설치와 0.7.0·0.8.0에서의 갱신을 각각 검증했습니다. 세 설치본에서 빌드한 Standard Blink의 HEX가 같았고 기존 사용자 스케치가 보존됐습니다. [설치 검증 기록](https://github.com/EIDOSDATA/NU54VDK_Arduino_Core/blob/5fefe90d0349a2c2dee52c2b8e08e4e55715e84a/00_Docs/04_검증%20기록/evidence/v0.8.1-final-macos-install.json)
- 같은 제품 소스의 RC1에서 macOS IDE와 Nordic DK 두 대로 별칭·선택 창을 확인했습니다. 두 보드의 펌웨어 쓰기는 0회였습니다. 혼합 보드 순차 쓰기와 실패 후 재시도는 모의 시험으로, Windows Server 2025·Ubuntu 24.04의 RC1 설치·갱신은 GitHub Actions에서 확인했습니다. [RC1 검증 기록](https://github.com/EIDOSDATA/NU54VDK_Arduino_Core/blob/ba3d8f3f09791bd714808323f71ebf377b0194a2/00_Docs/05_릴리스/v0.8.1/RC1.md)
- 실제 SDK는 **NCS 3.4.2**, Zephyr는 **4.4.2**입니다. `BoardInfo` 예제의 `NU54DK.ncsVersion()`은 이전 문자열 `3.4.0`을 표시합니다. 설치 폴더의 `release-manifest.json`에서 실제 SDK 리비전을 확인할 수 있습니다.

제품 소스는 `7edb1be153c7851c2addb13b4ae36deceb23749c`입니다. 코어 ZIP의 SHA-256은 `3675110d5cf5e39242977f1225b331a90e0e3f17a91228a571dcb54e5060faf7`입니다. [제품 소스](https://github.com/EIDOSDATA/NU54VDK_Arduino_Core/tree/v0.8.1)
