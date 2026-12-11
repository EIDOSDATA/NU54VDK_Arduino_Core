# NU54VDK Arduino Core v0.8.0

0.8.0의 지원은 종료됐습니다. 아래는 NCS 3.4.2·Zephyr 4.4.2 기반 0.8.0을 배포할 당시의 기록입니다. [현재 지원 버전과 설치 안내](../README.md)

0.8.0은 NU54VDK와 Nordic nRF54L15 DK를 지원했습니다. 보드 식별자는 `nucode:zephyr:nu54dk`, 기본 Feature set은 **Standard peripherals**입니다. [GitHub Release](https://github.com/EIDOSDATA/NU54VDK_Arduino_Core/releases/tag/v0.8.0) · [공개 자산 검증 기록](<../../04_검증 기록/evidence/m37-v0.8.0-publication.json>)

## 설치와 갱신

공개 당시에는 stable 인덱스에서 **NUCODE NU54VDK Zephyr Boards** 카드를 선택해 신규 설치하거나 v0.7.0에서 갱신했습니다. 갱신 후 카드에는 **0.8.0 installed**가 표시됐습니다.

당시 CLI 시험을 재현하려면 [0.8.0 공개 당시 인덱스](https://raw.githubusercontent.com/EIDOSDATA/NU54VDK_Arduino_Core/74662915b1725dfd83c5ea2a77001799046db515/package_nucode_nu54dk_index.json)를 추가한 격리 환경에서 다음 명령을 사용합니다.

```sh
arduino-cli core update-index
arduino-cli core install nucode:zephyr@0.8.0
arduino-cli core list
```

Boards Manager 갱신은 컴퓨터의 코어 패키지를 설치합니다. Nordic DK 펌웨어를 기존 레이아웃에서 개발용 TF-M 레이아웃으로 전환하려면 플래시 주소와 BLE 본딩 형식이 맞는지 먼저 확인하세요. 전환·유선 복구에서 EEPROM과 기존 본딩을 보존한 조건은 지원표에 있습니다. [v0.7.0 레이아웃 전환](SUPPORT_MATRIX.md#공개-v070-레이아웃-전환)

## v0.7.0에서 달라진 점

- `standard`와 `ble`에서 `NUCODE_Crypto`를 선택하면 PSA 난수, HMAC, AES-128-GCM, ECDSA P-256과 KMU 영속 AES 키를 사용할 수 있습니다. 앱 설정 API는 기존 저장 형식을 사용하고, 키가 없거나 버퍼가 작아 읽기에 실패하면 호출자의 버퍼를 보존합니다. [SettingsStorage 예제](../../../libraries/NUCODE_NU54DK/examples/SettingsStorage/SettingsStorage.ino) · [VolatileHmac 예제](../../../libraries/NUCODE_Crypto/examples/VolatileHmac/VolatileHmac.ino)
- Nordic DK에는 TF-M 보안 서비스를 사용하는 개발용 Feature set 네 개가 있습니다. 최소 구성인 `tfm_minimal`과 MCUboot 서명 업데이트용 `tfm_dfu_ble`, `tfm_dfu_uart`, `tfm_dfu_spi_nor` 중에서 고릅니다. BLE·Mesh 및 단독 IEEE 802.15.4·ESB는 기존 프로파일로 사용할 수 있습니다. [두 보드의 Feature set 16개](SUPPORT_MATRIX.md) · [서명 키와 복구](SIGNING_RECOVERY.md)

## 검증 범위와 동봉 고지

공개 stable 인덱스를 사용한 Apple Silicon Mac 신규 설치와 v0.7.0 갱신에서 설치 파일 999개를 각각 대조했습니다. 예제 205개를 찾았고 신규 설치본의 Standard Blink는 후보와 같은 HEX를 생성했습니다. 기존 사용자 환경의 Arduino IDE 2.3.11에서도 **0.8.0 installed**를 확인했습니다. [공개 다운로드·설치 원장](<../../04_검증 기록/evidence/m37-v0.8.0-publication.json>)

정식 후보의 신규 설치·v0.7.0 갱신과 대표 예제 빌드는 Windows·Ubuntu·macOS 러너와 실물 Apple Silicon Mac에서 통과했습니다. 설치본 업로드, 서명 업데이트와 복구 실기는 같은 소스의 RC1을 사용해 Nordic DK 한 대에서 수행했습니다. Windows·Linux의 v0.8.0 실물 USB 시험과 NU54VDK의 재실기는 미실행입니다. [호스트별 검증 결과](RELEASE_CANDIDATE.md#설치와-빌드) · [RC1 Nordic DK 실기](RC1.md#nordic-dk-실기)

ZIP 안의 초기 Python 도구 “미게시” 표기는 패키지 준비 당시의 설명입니다. Windows x64·Linux x64·macOS arm64용 도구 세 개는 별도 공개 자산으로 설치됩니다. OS별 SDK 툴체인 번들 ID와 도구 다운로드 근거는 정정문에서 확인하세요. [동봉 고지 정정](RELEASE_CANDIDATE.md#패키지-동봉-고지-정정)

`BoardInfo` 예제에서 NCS 버전이 `3.4.0`으로 표시되는 것은 배포본의 `NU54DK.ncsVersion()`에 들어 있는 고정 문자열 때문입니다. 설치본이 사용한 NCS 3.4.2와 정확한 리비전은 `release-manifest.json`의 `ncs_version` 및 `ncs_revision`에서 확인하세요. [릴리스 노트](RELEASE_NOTES.md#boardinfo의-sdk-버전-표시)
