# v0.8.0 정식 배포 후보

검증한 RC1의 소스 `6b86f242e8bf54d7641d8fdaee75775c1732502f`와 보드 서브모듈 `fe65f2f0880bd05b32e562d9bf1ee59142b4f4d3`로 Boards Manager 배포 자산을 재현했다. NCS v3.4.2와 플랫폼별 고정 툴체인을 사용한다. 정식 공개는 별도 승인 대기 중이며 현재 공개 stable 버전은 v0.7.0이다. [RC1 실기](RC1.md) · [공개 v0.7.0](https://github.com/EIDOSDATA/NU54VDK_Arduino_Core/releases/tag/v0.7.0)

## 배포 자산

| 파일 | SHA-256 |
| --- | --- |
| `nucode-nu54dk-zephyr-0.8.0.zip` · 13,220,987바이트 | `e8bfbc7d5ccf2e5aabea3f7905b626a8c8da5580e8e844e8f92cc6f0ea00c3e9` |
| `package_nucode_nu54dk_index.json` | `f9c4d963ed8f9b45276d9ef53c79c2ef3abf7a739eb55ad2581d0a53cf838a31` |
| `nucode-nu54dk-zephyr-0.8.0.release-manifest.json` | `40ce94557e8633cb709cf47bc03ff485fe371200fc9a29265c04dcf01d5ace37` |

ZIP과 매니페스트, 체크섬, SPDX SBOM, 라이선스 목록, 제3자 고지를 두 번 만들어 바이트 단위로 대조했다. ZIP 안의 999개 파일 중 RC1과 내용이 다른 5개는 `platform.txt`의 버전 줄과 생성된 메타데이터다. ZIP 안팎의 매니페스트가 같으며 매니페스트의 파일 해시 994개와 인덱스의 ZIP 크기·해시를 대조했다. 이미 공개된 세 초기 Python 도구 아카이브를 다시 내려받아 새 인덱스의 크기·SHA-256과 대조했다.

## 설치와 빌드

공식 형식 인덱스의 파일을 로컬 HTTP로 제공해 Arduino CLI 1.5.1의 Boards Manager로 신규 설치와 공개 v0.7.0에서의 갱신을 검증했다. 각 경로에서 설치 예제 205개를 발견했고 Blink·SerialEcho·TF-M BLE 설정의 Blink를 빌드했다. 갱신에서 공개 ZIP의 파일 해시, 이전 패키지 경로 제거, 사용자 스케치북 보존을 확인했다. 세 러너에서 각각 재생성한 ZIP의 SHA-256이 Mac에서 보관한 ZIP과 일치한다. [호스트 검증 CI](https://github.com/EIDOSDATA/NU54VDK_Arduino_Core/actions/runs/48636790231)

| GitHub Actions 호스트 | 신규 설치와 예제 빌드 | v0.7.0 갱신과 예제 빌드 |
| --- | --- | --- |
| Windows Server 2025 x64 | PASS · 3/3 | PASS · 3/3 |
| Ubuntu 24.04 x64 | PASS · 3/3 | PASS · 3/3 |
| macOS 26 arm64 | PASS · 3/3 | PASS · 3/3 |

실물 Mac의 macOS 27.2.1 arm64에서 두 설치 경로와 예제 빌드가 통과했다. 빈 Arduino 데이터 디렉터리를 각각 사용했고 검증한 NCS·툴체인 설치는 재사용했다. v0.7.0 전용 인덱스를 v0.8.0 전용으로 바꾼 뒤 `core upgrade`로 최신 버전을 설치하는 경로도 통과했다. 이전 패키지 경로가 제거됐으며 사용자의 스케치북이 유지됐다.

이번 후보의 Blink·SerialEcho HEX는 RC1에서 Nordic DK에 올려 확인한 HEX와 각각 SHA-256이 같다. NU54VDK의 CMSIS-DAP 선택으로 다시 빌드한 Standard Blink도 Nordic DK의 J-Link 선택과 같은 HEX를 생성했다. TF-M 서명·데이터 보존과 복구의 장치 결과는 RC1 실기에 해당한다. v0.8.0의 Windows·Linux 실물 USB 시험은 `NOT_RUN`이다. [RC1 Nordic DK 실기](RC1.md#nordic-dk-실기) · [정식 패키지 원장](<../../04_검증 기록/evidence/m37-v0.8.0-final-package.json>)

## 공개 승인 뒤

1. 고정 소스에 `v0.8.0` 태그를 지정하고 GitHub Release에 검증한 자산을 올린다.
2. 공개 URL에서 ZIP과 부속 자산의 크기·SHA-256을 다시 대조한다.
3. 공개 stable 인덱스를 반영하고 Boards Manager에서 공개 URL로 설치를 확인한다.

두 보드의 공개 프로파일과 개발용 TF-M의 범위는 지원표를 따른다. [공개 지원표](SUPPORT_MATRIX.md) · [M37 실행 계획](../../TODO_v0.8.0.md#m37에서-할-일)
