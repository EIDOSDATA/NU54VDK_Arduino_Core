# NU54VDK Arduino Core v0.8.0

NCS 3.4.2와 Zephyr 4.4.2를 사용하는 NU54VDK·Nordic nRF54L15 DK용 정식 보드 패키지입니다. 보드 식별자는 `nucode:zephyr:nu54dk`, 기본 Feature set은 **Standard peripherals**입니다. [GitHub Release](https://github.com/EIDOSDATA/NU54VDK_Arduino_Core/releases/tag/v0.8.0) · [공개 자산 검증 기록](<../../04_검증 기록/evidence/m37-v0.8.0-publication.json>)

## 설치와 갱신

처음 설치할 때는 Arduino IDE 2에 stable 인덱스를 등록합니다. v0.7.0에서 같은 인덱스를 사용 중이면 Boards Manager에서 **NUCODE NU54VDK Zephyr Boards**를 찾아 **Update**를 누르세요. 설치 후 카드에 표시된 버전은 **0.8.0**입니다. 기존 스케치로 시작할 때는 사용하던 보드, Feature set과 업로드 프로브를 선택합니다. [인덱스 주소와 첫 업로드](../../../README.md#빠른-시작)

CLI에서 같은 stable 인덱스를 추가한 환경은 다음 명령으로 설치 버전을 지정하고 확인할 수 있습니다.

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
