# v0.8.0 정식 배포 후보

이 문서는 **정식 공개 승인 전** 후보를 검증한 기록이다. 당시 공개 stable은 v0.7.0이었다. 공개한 v0.8.0의 설치 방법과 결과는 정식판 안내에서 확인한다. [v0.8.0 정식판](README.md)

NCS v3.4.2와 플랫폼별 고정 툴체인을 사용해 RC1의 소스 `6b86f242e8bf54d7641d8fdaee75775c1732502f`와 보드 서브모듈 `fe65f2f0880bd05b32e562d9bf1ee59142b4f4d3`로 Boards Manager 배포 자산을 재현했다. 설치 검증 워크플로는 별도 커밋 `2a1699a5`에서 이 소스를 지정해 실행했다. [RC1 실기](RC1.md) · [공개 v0.7.0](https://github.com/EIDOSDATA/NU54VDK_Arduino_Core/releases/tag/v0.7.0)

## v0.7.0에서 달라지는 점

- `standard`와 `ble`에서 `NUCODE_Crypto`를 선택하면 PSA 난수, HMAC, AES-128-GCM, ECDSA P-256과 KMU 영속 AES 키를 사용할 수 있다. Nordic DK에서 전원 재인가 뒤 앱 데이터와 영속 키 보존을 확인했다. [암호 API](../../../libraries/NUCODE_Crypto/src/NUCODE_Crypto.h) · [저장소·암호 검증](<../../01_아두이노 코어 설계/23_M34_저장소와_암호화_지원_및_검증.md>)
- Nordic DK에는 Trusted Firmware-M(TF-M)의 보안 서비스를 사용하는 개발용 Feature set 4개가 추가됐다. 최소 구성과 MCUboot 서명 업데이트용 BLE·UART·외장 SPI NOR 구성 중에서 선택한다. 두 보드의 기본값은 **Standard peripherals**다. [Feature set 지원표](SUPPORT_MATRIX.md)

## 배포 자산

| 파일 | SHA-256 |
| --- | --- |
| `nucode-nu54dk-zephyr-0.8.0.zip` · 13,220,987바이트 | `e8bfbc7d5ccf2e5aabea3f7905b626a8c8da5580e8e844e8f92cc6f0ea00c3e9` |
| `package_nucode_nu54dk_index.json` | `f9c4d963ed8f9b45276d9ef53c79c2ef3abf7a739eb55ad2581d0a53cf838a31` |
| `nucode-nu54dk-zephyr-0.8.0.release-manifest.json` | `40ce94557e8633cb709cf47bc03ff485fe371200fc9a29265c04dcf01d5ace37` |

ZIP과 매니페스트, 체크섬, SPDX SBOM, 라이선스 목록, 제3자 고지를 두 번 만들어 바이트 단위로 대조했다. ZIP 안의 999개 파일 중 RC1과 내용이 다른 5개는 `platform.txt`의 버전 줄과 생성된 메타데이터다. ZIP 안팎의 매니페스트가 같으며 매니페스트의 파일 해시 994개와 인덱스의 ZIP 크기·해시를 대조했다. 이미 공개된 세 초기 Python 도구 아카이브를 다시 내려받아 새 인덱스의 크기·SHA-256과 대조했다.

## 설치와 빌드

후보 인덱스와 자산을 로컬 HTTP로 제공하고 Arduino CLI 1.5.1로 설치했다. 각 설치 경로에서 예제 205개를 열거했다. 아래 3/3은 Standard의 Blink와 SerialEcho, `tfm_dfu_ble`의 Blink까지 세 빌드가 통과했다는 뜻이다. 세 러너에서 각각 재생성한 ZIP도 보관본과 SHA-256이 일치했다. [호스트 검증 CI](https://github.com/EIDOSDATA/NU54VDK_Arduino_Core/actions/runs/48636790231)

| GitHub Actions 호스트 | 신규 설치와 예제 빌드 | v0.7.0 갱신과 예제 빌드 |
| --- | --- | --- |
| Windows Server 2025 x64 | PASS · 3/3 | PASS · 3/3 |
| Ubuntu 24.04 x64 | PASS · 3/3 | PASS · 3/3 |
| macOS 26 arm64 | PASS · 3/3 | PASS · 3/3 |

실물 Mac(macOS 27.2.1 arm64)에서도 신규 설치·갱신과 세 예제 빌드가 각각 통과했다. 빈 Arduino 데이터 디렉터리를 각각 사용했고 검증한 NCS·툴체인 설치는 재사용했다. v0.7.0 전용 인덱스를 v0.8.0 전용으로 바꾼 뒤 `core upgrade`로 최신 버전을 설치하는 경로도 통과했다. 이전 패키지 경로가 제거됐으며 사용자의 스케치북이 유지됐다.

이번 후보의 Blink·SerialEcho HEX는 RC1에서 Nordic DK에 올려 확인한 HEX와 각각 SHA-256이 같다. NU54VDK의 CMSIS-DAP 선택으로 다시 빌드한 Standard Blink도 Nordic DK의 J-Link 선택과 같은 HEX를 생성했다. 장치 업로드, TF-M 서명 업데이트와 유선 복구는 RC1에서 Nordic DK 한 대로 확인했다. 정식 파일의 추가 USB 시험은 두 보드 모두 `NOT_RUN`이다. Windows·Linux의 v0.8.0 결과는 위 CI의 설치·빌드 범위다. [RC1 Nordic DK 실기](RC1.md#nordic-dk-실기) · [정식 패키지 원장](<../../04_검증 기록/evidence/m37-v0.8.0-final-package.json>)

## 재배포 검토와 공개 순서

후보의 `license-inventory.json`은 `legal_review_status`를 `required-before-final-public-release`로 기록한다. v0.7.0 재배포 승인은 그 버전의 소스와 자산에 적용됐다. v0.8.0은 위 해시의 후보와 제3자 고지를 대상으로 재배포 검토 및 정식 공개 승인을 기록한다. [v0.7.0 승인 기록](../v0.7.0/RELEASE_CHECKLIST.md)

### 패키지 동봉 고지 정정

별도 Arduino 도구 `nu54-python 3.12.16-20261026.nu54.1`의 Windows x64, Linux x64, macOS arm64 아카이브는 공개되어 있다. 후보 ZIP의 `THIRD_PARTY_NOTICES.md`와 초기 도구 메타데이터에 남은 “미게시”는 패키지 준비 당시의 표기다. Boards Manager가 사용하는 세 공개 파일의 크기와 SHA-256은 후보 인덱스와 일치했다. [공개 도구 다운로드](https://github.com/EIDOSDATA/NU54VDK_Arduino_Core/releases/tag/tools-nu54-python-3.12.16-20261026.nu54.1) · [파일별 해시 대조](<../../04_검증 기록/evidence/m37-v0.8.0-final-package.json>)

동봉 고지의 NCS 툴체인 번들 `5f5ef0cea0`은 Windows x64용이다. Ubuntu x64는 `197d1ad490`, macOS arm64는 `fa36dcc52a`를 사용한다. 세 값은 배포 매니페스트의 `toolchain_bundle_ids`에서 확인할 수 있다.

### 후보 검증 당시 정한 게시 순서

1. 승인된 소스 `6b86f242`에 `v0.8.0` 태그를 지정하고 GitHub Release에 검증한 자산을 올리고 본문에 위 동봉 고지 정정을 함께 싣는다.
2. 공개 URL에서 ZIP과 부속 자산의 크기·SHA-256을 대조한 뒤 공개 stable 인덱스를 반영한다.
3. 공개 stable 인덱스로 Boards Manager 설치를 검증한다. `Dev-0.8.0`을 `main`에 병합해 제품 소스와 설치 안내를 반영하고, 원격 커밋과 CI를 확인한 뒤 통합한 `main`에서 `Release-0.8.0`을 만든다.

두 보드의 공개 프로파일과 개발용 TF-M의 범위는 지원표를 따른다. [공개 지원표](SUPPORT_MATRIX.md) · [M37 실행 계획](../../TODO_v0.8.0.md#m37에서-할-일)
