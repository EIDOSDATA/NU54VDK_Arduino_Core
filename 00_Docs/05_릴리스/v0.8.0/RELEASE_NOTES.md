# NU54VDK Arduino Core v0.8.0

NU54VDK와 Nordic nRF54L15 DK용 Boards Manager 패키지입니다. nRF Connect SDK 3.4.2와 Zephyr 4.4.2를 사용합니다. Arduino IDE 2에서 **NUCODE NU54VDK Zephyr Boards 0.8.0**을 설치하거나 기존 버전을 갱신하세요. [Boards Manager stable 인덱스](https://raw.githubusercontent.com/EIDOSDATA/NU54VDK_Arduino_Core/main/package_nucode_nu54dk_index.json)

## v0.7.0에서 달라진 점

- 두 보드의 기본값은 **Standard peripherals**입니다. `standard`와 `ble`에서 라이브러리를 선택해 앱 설정을 저장하고 PSA 난수·HMAC·AES-128-GCM·ECDSA P-256과 KMU 영속 키를 사용할 수 있습니다.
- Nordic DK에는 개발용 TF-M 최소 구성과 MCUboot 서명 업데이트용 BLE·UART·외장 SPI NOR Feature set이 추가됐습니다. 두 보드의 메뉴 16개 중 10개는 공통 공개 지원, 2개는 실험용, TF-M 4개는 Nordic DK 개발용입니다. [보드별 지원표](https://github.com/EIDOSDATA/NU54VDK_Arduino_Core/blob/4265153643cc8c03def1b5a623ae7e1fbddf9bec/00_Docs/05_릴리스/v0.8.0/SUPPORT_MATRIX.md)
- Windows·Ubuntu·macOS에서 신규 설치와 v0.7.0 갱신 뒤 예제 빌드를 확인했습니다. 업데이트·롤백과 저장소·본딩 보존의 장치 실기는 비공개 RC1과 Nordic DK 한 대에서 확인했습니다. [설치·빌드 결과](https://github.com/EIDOSDATA/NU54VDK_Arduino_Core/actions/runs/48636790231)

## 동봉 고지 정정

별도 Arduino 도구 `nu54-python 3.12.16-20261026.nu54.1`의 Windows x64, Linux x64, macOS arm64 파일은 이미 공개됐습니다. 코어 ZIP의 제3자 고지와 초기 도구 메타데이터에 남아 있는 ‘미게시’는 패키지 준비 당시의 표기입니다. 공개 파일 3개의 크기와 SHA-256은 인덱스와 일치합니다. [초기 Python 도구 다운로드](https://github.com/EIDOSDATA/NU54VDK_Arduino_Core/releases/tag/tools-nu54-python-3.12.16-20261026.nu54.1)

동봉 고지에 표시된 NCS 툴체인 번들 `5f5ef0cea0`은 Windows x64용입니다. Ubuntu x64는 `197d1ad490`, macOS arm64는 `fa36dcc52a`를 사용합니다. 세 값은 릴리스 매니페스트의 `toolchain_bundle_ids`에 기록되어 있습니다.

## BoardInfo의 SDK 버전 표시

이번 배포본에서 `BoardInfo` 예제의 `NU54DK.ncsVersion()`은 고정 문자열 `3.4.0`을 출력합니다. 실제 설치·빌드에 사용한 SDK는 **NCS 3.4.2**입니다. 설치본의 `release-manifest.json`에서 `ncs_version`과 `ncs_revision`을 확인할 수 있습니다.

제품 소스는 `6b86f242e8bf54d7641d8fdaee75775c1732502f`이며 코어 ZIP의 SHA-256은 `e8bfbc7d5ccf2e5aabea3f7905b626a8c8da5580e8e844e8f92cc6f0ea00c3e9`입니다.
