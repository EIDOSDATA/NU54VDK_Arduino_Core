# NU54VDK Arduino Core 0.8.1

0.8.1은 NU54VDK와 Nordic nRF54L15 DK의 업로드 대상 선택을 개선한 패치입니다. 현재 지원이 종료됐습니다. [0.9.0으로 갱신](../v0.9.0/README.md)하세요. [v0.8.1 릴리스 노트](RELEASE_NOTES.md) · [GitHub Release](https://github.com/EIDOSDATA/NU54VDK_Arduino_Core/releases/tag/v0.8.1) · [Boards Manager 설치 안내](../../../README.md#빠른-시작)

## 업로드할 보드 선택

**Tools → Board**에서 **NU54VDK (nRF54L15, Zephyr)**를 고른 뒤 **Tools → Upload probe**에서 용도에 맞는 항목을 선택합니다. 기본 Feature set은 **Standard peripherals**입니다.

| 하려는 일 | 선택할 항목과 동작 |
| --- | --- |
| 보드 한 대에 업로드 | **NU54VDK + Nordic nRF54L15 DK (choose boards)**에서 연결한 보드·프로브가 하나면 바로 업로드합니다. |
| 여러 보드에 같은 스케치 업로드 | 같은 메뉴에서 원하는 보드를 체크합니다. 한 번 빌드한 이미지를 순서대로 기록합니다. |
| 보드에 이름 붙이기 | **Manage board aliases (no flash)**에서 보드별 별칭을 이 컴퓨터에 저장합니다. |
| 업로드 도중 오류가 난 경우 | 같은 이미지로 다시 시도하면 실패·미시도 보드 중에서 대상을 고를 수 있습니다. 이미 성공한 보드에는 다시 쓰지 않습니다. |

0.7.0에서 Nordic DK를 사용하며 매번 J-Link 일련번호를 지정했다면, 0.8.1에서는 보드 한 대만 연결하고 **choose boards**를 선택할 수 있습니다. 특정 J-Link를 지정하거나 여러 종류의 보드를 연결하는 방법은 업로드 안내를 확인하세요. [보드 선택과 재시도](<../../02_빌드 설계/05_업로드와_디버그.md#보드-선택>)

## 공개 패키지와 인덱스

RC1에서 검증한 코어 소스 `7edb1be1`로 0.8.1 ZIP을 두 번 생성해 같은 SHA-256을 확인했습니다. 코어 ZIP은 13,257,566바이트이며 SHA-256은 `3675110d5cf5e39242977f1225b331a90e0e3f17a91228a571dcb54e5060faf7`입니다. ZIP의 1,003개 파일 중 RC1과 다른 것은 버전 표시와 생성 메타데이터 5개입니다. [패키지 재현·해시 원장](<../../04_검증 기록/evidence/v0.8.1-final-package.json>)

GitHub Release에서 코어 ZIP, 체크섬, 매니페스트, SPDX SBOM, 라이선스 목록, 제3자 고지와 인덱스를 내려받아 공개 전 기록한 크기·SHA-256과 대조했습니다. 당시 stable 인덱스는 0.8.1만 제공했으며 Release에 첨부한 인덱스와 일치했습니다. [공개 자산 7개 검증](<../../04_검증 기록/evidence/v0.8.1-public-assets.json>) · [당시 0.8.1 인덱스](https://github.com/EIDOSDATA/NU54VDK_Arduino_Core/releases/download/v0.8.1/package_nucode_nu54dk_index.json)

검증 도구는 커밋 `5fefe90d`가 포함된 체크아웃에서 실행하고, 제품 파일은 아래처럼 별도 디렉터리에 고정합니다. `--output`에는 새 디렉터리 경로를 지정합니다.

```sh
git clone https://github.com/EIDOSDATA/NU54VDK_Arduino_Core.git ../nu54-081-source
git -C ../nu54-081-source switch --detach 7edb1be153c7851c2addb13b4ae36deceb23749c
git -C ../nu54-081-source submodule update --init --recursive
python3 -B tools/ci/host_native_package.py --repository ../nu54-081-source \
  --source 7edb1be153c7851c2addb13b4ae36deceb23749c \
  --version 0.8.1 --output ../nu54-081-assets
```

## SDK와 검증 범위

SDK는 NCS 3.4.2, Zephyr 4.4.2입니다. `BoardInfo` 예제의 `NU54DK.ncsVersion()`에는 이전 버전에서 쓰던 문자열 `3.4.0`이 남아 있습니다. 실제 SDK 버전과 리비전은 설치 폴더의 `release-manifest.json`에서 확인할 수 있습니다. [SDK 고정 정보](../../../tools/ci/ncs-3.4.2.lock.json)

Apple Silicon Mac에서 공개 stable 인덱스와 Arduino CLI 1.6.0으로 빈 환경 신규 설치, 0.7.0 → 0.8.1 갱신, 0.8.0 → 0.8.1 갱신을 확인했습니다. 세 설치본 모두 코어 파일 1,003개가 공개 ZIP과 일치했고 예제 205개를 찾았습니다. Standard Blink는 같은 HEX를 생성했고, 두 갱신 경로에서 기존 스케치가 보존됐습니다. 갱신 전 CLI 검색에는 컴퓨터에 설치된 이전 버전도 표시될 수 있습니다. [공개 설치·갱신 검증](<../../04_검증 기록/evidence/v0.8.1-public-install.json>) · [공개 전 시험](<../../04_검증 기록/evidence/v0.8.1-final-macos-install.json>)

공개판의 Arduino IDE 2.3.11 신규 설치도 별도의 빈 프로필에서 확인했습니다. Boards Manager에서 **INSTALL**을 누른 뒤 카드에 **0.8.1 installed**와 **REMOVE**가 표시됐고 파일 1,003개가 공개 ZIP과 일치했습니다. [공개 IDE 설치 검증](<../../04_검증 기록/evidence/v0.8.1-public-ide.json>)

RC1에서는 macOS IDE와 CLI의 신규 설치·갱신, Nordic DK 두 대의 별칭 입력과 대상 선택을 확인했습니다. Windows Server 2025와 Ubuntu 24.04에서 수행한 신규 설치·갱신과 설치본 Blink 빌드도 RC1 기준입니다. 정식 0.8.1 패키지의 Windows·Ubuntu 설치와 실물 USB 업로드는 미실행입니다. 혼합 보드 순차 쓰기와 실패 후 재시도는 모의 시험을 수행했습니다. [RC1 설치 결과](RC1.md) · [혼합 보드 시험](<../../04_검증 기록/evidence/v0.8.1-mixed-board-upload.json>) · [별칭·재시도 시험](<../../04_검증 기록/evidence/v0.8.1-board-aliases-retry.json>)
