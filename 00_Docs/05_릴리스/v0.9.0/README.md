# 0.9.0 정식 릴리스

**0.9.0은 Boards Manager에서 제공하는 유일한 정식판이다.** [설치와 첫 업로드](../../../README.md#빠른-시작) · [변경 사항](RELEASE_NOTES.md) · [GitHub Release](https://github.com/EIDOSDATA/NU54VDK_Arduino_Core/releases/tag/v0.9.0) · [보드별 지원표](SUPPORT_MATRIX.md)

제품 소스 `47a0b54e`에서 Windows 디버거의 한글 출력을 수정했다. Windows 11의 Arduino IDE 2.3.11에서 RC3의 한글 깨짐을 재현하고 정식 ZIP에서 한글과 `확인(✓, Verify)` 표시를 확인했다. Nordic DK에서 중단점·실행 재개와 LED0를 확인한 버전은 RC3다. [Windows IDE 시험](<../../04_검증 기록/evidence/m41-v090-47a0b54e-ide-utf8-windows11.json>) · [디버거별 실기](OZONE_HOST_HANDOFF.md)

## 1. 자산 생성과 해시

제품 소스는 `47a0b54eac02b99061d90da993b53e522c1c1dde`, 보드 정의는 `fe65f2f0880bd05b32e562d9bf1ee59142b4f4d3`이다. 배포 인덱스에는 플랫폼 버전 0.9.0과 호스트별 초기 Python 도구가 들어간다. [제품 소스](https://github.com/EIDOSDATA/NU54VDK_Arduino_Core/tree/47a0b54eac02b99061d90da993b53e522c1c1dde) · [현재 인덱스](../../../package_nucode_nu54dk_index.json) · [배포 전 검증용 사본](package_nucode_nu54dk_candidate_index.json) · [자산 해시 원장](<../../04_검증 기록/evidence/m41-v090-final-package.json>)

macOS에서 각각 새로 생성한 두 세트의 자산 7개가 모두 바이트 단위로 일치했다. GitHub Actions에서 생성한 자산 7개와 초기 Python 도구 3개도 Mac의 파일과 일치했다. 정식으로 게시한 뒤 인증 없이 내려받은 파일 7개도 Windows IDE에서 사용한 배포 세트와 크기·SHA-256이 모두 일치했다. [공개 다운로드 검증](<../../04_검증 기록/evidence/m41-v090-public-assets.json>)

| 자산 파일명 | 바이트 | SHA-256 |
| --- | ---: | --- |
| `nucode-nu54dk-zephyr-0.9.0.zip` | 13,341,359 | `343744ac89943d8fdbc8c6882a2151ab04cd5fd7b3139dff4bac52c0bc75faed` |
| `package_nucode_nu54dk_index.json` | 2,982 | `04d3191c66f5dedd8b27f61796a536e08d93134795397f5d746d631aec36e9c9` |
| `nucode-nu54dk-zephyr-0.9.0.release-manifest.json` | 443,505 | `731316fc9b199db98fe85842e4ab590a03fac9ede3fc23c26596676742f7068a` |
| `nucode-nu54dk-zephyr-0.9.0.CHECKSUMS.sha256` | 547 | `66e56503b7e152051c49a6e9c8d64416a3968c862e3aa9112de18a5f326a0707` |
| `nucode-nu54dk-zephyr-0.9.0.spdx.json` | 783,322 | `3768ad6d0ce00b1cb8ac238019160b1910ff8e279cf7e5cf2d8fe060f725307f` |
| `nucode-nu54dk-zephyr-0.9.0.license-inventory.json` | 56,578 | `449abbd6207ed8d9d8f984566d0880f217d7f188719f49c0d60648b7df8eebfd` |
| `nucode-nu54dk-zephyr-0.9.0.THIRD_PARTY_NOTICES.md` | 2,751 | `b60bdd0795d18af4610ca4cf8eb597ad678bb06a1e6dfa42b41e30e256c74f40` |

RC3와 정식 ZIP의 파일 1,019개를 비교했다. 상대 경로와 권한은 모두 같고 1,013개 파일의 내용이 일치했다. 달라진 파일은 `gdbserver`, `platform.txt`, 라이선스 목록, 매니페스트, SBOM, 체크섬이다. [이전 후보 `bd7805c0`의 자산·설치 기록](https://github.com/EIDOSDATA/NU54VDK_Arduino_Core/tree/3fa2141795c9e32c3cff5c3c48bc7cfedb9c1b67/00_Docs/05_릴리스/v0.9.0)

### 같은 자산 재생성

검증 도구와 제품 소스를 서로 다른 체크아웃으로 준비한다. 아래 예시는 Python 3.12와 Git을 사용한다. 공개 초기 Python 도구의 원본을 받으려면 네트워크 연결이 필요하다. 검증한 Mac에서는 시스템 Git을 유지하고 SDK의 Python 3.12와 시스템 인증서를 사용했다. 같은 환경에서는 먼저 `export PATH="$PATH:/opt/nordic/ncs/toolchains/fa36dcc52a/bin" SSL_CERT_FILE=/etc/ssl/cert.pem`을 실행한다.

```sh
work_dir="$(mktemp -d)"
repo_url="https://github.com/EIDOSDATA/NU54VDK_Arduino_Core.git"
product_sha="47a0b54eac02b99061d90da993b53e522c1c1dde"
git clone --no-checkout "$repo_url" "$work_dir/verify"
git -C "$work_dir/verify" checkout --detach d3aec53ef27991ec422d3fb9256deb6da958221a
git clone --no-checkout "$repo_url" "$work_dir/product"
git -C "$work_dir/product" checkout --detach "$product_sha"
git -C "$work_dir/product" submodule update --init --recursive
python3.12 -B "$work_dir/verify/tools/ci/host_native_package.py" \
  --repository "$work_dir/product" --source "$product_sha" \
  --version 0.9.0 --output "$work_dir/final"
```

`final/package/`와 `final/repeated/`에 각각 같은 7개 파일이 생긴다. `final/producer.json`의 `archive`와 `index` 해시를 위 표와 대조한다.

## 2. Boards Manager 설치와 직접 갱신

Arduino IDE의 추가 Boards Manager URL에 [정식 인덱스](https://raw.githubusercontent.com/EIDOSDATA/NU54VDK_Arduino_Core/main/package_nucode_nu54dk_index.json)를 등록한다. RC 주소는 제거한다. **Boards Manager → NUCODE NU54VDK Zephyr Boards → 0.9.0**에서 새 설치는 **Install**, 기존 설치는 **Update**를 선택한다.

### 공개 후 Windows 11 설치 결과

Arduino IDE 2.3.11에 포함된 CLI 1.6.0에서 `main`의 공개 주소로 시험했다. **신규 설치와 0.8.0·0.8.1·RC3에서 0.9.0으로 직접 갱신한 네 경로가 통과했다.** 각 프로필에서 설치 파일 1,019개를 배포 ZIP과 대조했다. Standard Blink를 각각 빌드해 같은 HEX를 얻었다. Arduino IDE와 Ozone의 디버그 설정이 설치본의 Python을 가리켰고, 두 실행기의 한글 오류가 UTF-8로 출력됐다. [경로별 설치·빌드·실행기 기록](<../../04_검증 기록/evidence/m41-v090-public-install-windows11.json>)

### 공개 전 설치 결과

아래 표는 공개 전 정식 ZIP을 시험 서버로 제공해 확인한 결과다. 각 환경에서 새 프로필과 0.8.0·0.8.1이 각각 설치된 프로필을 따로 사용했다.

| 환경 | 신규 설치 | 0.8.0 → 0.9.0 | 0.8.1 → 0.9.0 |
| --- | --- | --- | --- |
| macOS 27.2.1 arm64 · Arduino IDE 2.3.11 | 통과 | 통과 | 통과 |
| macOS 27.2.1 arm64 · Arduino CLI 1.6.0 | 통과 | 통과 | 통과 |
| Windows Server 2025 · 러너 CLI | 통과 | 통과 | 통과 |
| Ubuntu 24.04 · 러너 CLI | 통과 | 통과 | 통과 |

Mac에서 IDE와 CLI에 각각 세 개의 격리 프로필을 사용했다. IDE의 최초 0.8.1 갱신은 기본 라이브러리 설치 출력과 함께 `Processing`에 머물렀고 서버에 후보 ZIP 요청이 없었다. IDE를 닫고 기존 파일 1,003개와 스케치를 대조한 뒤 같은 프로필에서 다시 **UPDATE**를 눌러 성공했다. 첫 지연 원인은 확인하지 못했다. 여섯 설치본 각각에서 파일 1,019개가 후보 ZIP과 일치했고 기존 스케치도 그대로였다. [macOS IDE·CLI](<../../04_검증 기록/evidence/m41-v090-47a0b54e-install-macos.json>)

세 운영체제의 CLI 설치본에서 Standard Blink를 9회 빌드했다. 모두 Flash 81,868 B, RAM 29,443 B였다. HEX SHA-256은 `d1c4bba331d3ead05cfd38741dc3cac6c33c74de5918e279132a0d78a7cf693d`로 같았다. ELF 전체 해시는 설치 경로별로 차이가 있었다. 9개 ELF의 로드 구간 해시는 Mac에서 실기 검증한 공개 RC3와 일치했다. 후보는 보드에 업로드하지 않았다. [Windows·Ubuntu 설치 CI](https://github.com/EIDOSDATA/NU54VDK_Arduino_Core/actions/runs/48975990088) · [Windows·Ubuntu CLI](<../../04_검증 기록/evidence/m41-v090-47a0b54e-install-windows-linux.json>)

Mac의 설치본으로 Arduino와 Ozone 실행기에 각각 잘못된 포트 번호 0을 전달했다. 두 실행기 모두 장치에 연결하기 전에 종료 코드 2와 UTF-8 한국어 오류를 반환했다. 실행기 해시와 두 오류 문구는 [Windows 11 소스 시험](<../../04_검증 기록/evidence/m41-v090-debug-console-utf8-windows11.json>)과 일치했다.

## Ozone 프로젝트 수정과 실기 범위

Mac의 Arduino IDE에서 **Open in Ozone**을 고르면 보드별로 저장한 마지막 업로드 ELF를 연다. 이전 후보 `2caf79ba`에서는 IDE가 Ozone을 실행했지만 Ozone 3.52a가 프로젝트를 읽다가 오류 86으로 중단됐다. 당시에는 임시 프로젝트의 문법을 고쳐 같은 Blink ELF에서 중단점과 재개를 확인했다.

수정본은 각 설정 명령의 결과를 지역 변수에 저장해 확인한다. 어느 명령이 실패하든 이후 설정을 건너뛰고 보드 연결을 시작하지 않는다. J-Link 프로젝트는 실행 중인 펌웨어에 연결하고 하드웨어 중단점을 사용한다. [생성기 수정](https://github.com/EIDOSDATA/NU54VDK_Arduino_Core/commit/bd7805c04828bf5862070217ce109ea82cf72be3)

이전 후보 `bd7805c0`을 새로 설치한 Apple Silicon Mac에서 Arduino IDE의 **Open in Ozone**을 선택했다. 연결한 Nordic DK 두 대 중 **Blink 시험 보드**를 골랐다. Ozone 3.52a가 생성된 프로젝트를 그대로 열고, 다시 플래싱하지 않고 마지막 업로드 ELF로 온보드 J-Link에 연결했다. Zephyr 스레드 정보에 관한 경고 186이 표시됐고 디버깅은 계속됐다.

- **중단점.** `writeBuiltinLed(bool)`의 하드웨어 중단점에서 실제 PC `0xBE32`와 장치의 첫 4바이트 `01 46 00 20`이 ELF와 일치했다.
- **재개와 LED0.** 중단점을 제거하고 재개했다. 실행 중에 LED0 출력 핀 P2.09를 3.509초 동안 76회 읽어 전환 14회와 전환 간격 중앙값 250.515 ms를 확인했다. 보드 앞의 사용자도 재개 후 실제 LED0가 다시 점멸하는 것을 육안으로 확인했다.
- **종료와 펌웨어 보존.** Ozone 종료 후 독립적으로 확인한 GPIO 출력 전환은 13회(중앙값 250.97 ms)였다. 업로드 HEX에 해당하는 플래시 세 구간 81,868 B를 다시 읽어 시험 전과 일치하는지 확인했다. [무편집 프로젝트·중단점·GPIO 실측 원장](<../../04_검증 기록/evidence/m41-v090-ozone-fixed-runtime.json>)

이 실기는 macOS와 Nordic DK에서 수행한 Ozone 도입 평가다. [공개 RC3의 macOS·Ubuntu 실기](OZONE_HOST_HANDOFF.md)에서는 두 디버거를 같은 업로드 ELF로 확인했다. Windows·Ubuntu 러너에서 검증한 범위는 설치와 빌드이며 NU54VDK의 CMSIS-DAP·pyOCD 경로는 호스트 모의 시험 범위다. [보드별 실기 범위](SUPPORT_MATRIX.md) · [RC1 무선·주변장치 예제 회귀](RC1.md)

## SDK 표시와 배포 고지

- `BoardInfo` 예제의 `NU54DK.ncsVersion()`은 고정 문자열 `3.4.0`을 표시한다. 실제 패키지는 NCS **3.4.2**, Zephyr **4.4.2**를 사용한다. 설치 폴더의 `release-manifest.json`에서 `ncs_version`, `ncs_revision`, `toolchain_bundle_ids`를 확인할 수 있다. [SDK 고정 정보](../../../tools/ci/ncs-3.4.2.lock.json)

### 실제로 대조한 파일

[배포 파일별 대조 기록](<../../04_검증 기록/evidence/m41-v090-47a0b54e-notices.json>)과 [배포 자산 원장](<../../04_검증 기록/evidence/m41-v090-final-package.json>)을 함께 사용한다. 코어 ZIP의 1,019개 파일 중 아래 라이선스 원문 4개와 고지 2개를 `license-inventory.json`에 적힌 크기·SHA-256과 대조했다.

| 대상 | 대조 결과 |
| --- | --- |
| 자체 코드 | `LICENSE`의 MIT 원문이 일치했다. |
| ArduinoCore-API 1.5.2 | `third_party/ArduinoCore-API/LICENSE`와 `third_party/THIRD_PARTY_NOTICES.md`가 일치했다. 구성요소 표기는 `LGPL-2.1-or-later AND MIT`다. |
| 보드 정의 | `board_package/NU54DK_Zephyr_DTS/`의 `LICENSE`(MIT), `LICENSES/Apache-2.0.txt`와 `NOTICE`가 일치했다. |
| ZIP 안팎의 문서 | `THIRD_PARTY_NOTICES.md`, `license-inventory.json`, `sbom.spdx.json`과 `release-manifest.json`이 각각 별도 배포 파일과 바이트 단위로 일치했다. |
| 별도 도구 `nu54-python` | Windows x64, Linux x64, macOS arm64 아카이브가 기존 공개 도구의 크기·해시와 일치했다. 각 아카이브의 `NU54_LICENSES` 파일 20개를 [고정 목록](../../../tools/nu54-prerequisites/bootstrap-pins.json)과 대조했고 `NU54_PROVENANCE.json` 동봉을 확인했다. |

NCS·Zephyr·툴체인과 J-Link 소프트웨어는 코어 ZIP에 넣지 않는다. [Ozone](<../../02_빌드 설계/05_업로드와_디버그.md#ozone에서-열기>)도 사용자가 별도로 설치한다. 파일 대조만으로 외부 도구의 사용권이나 법률 검토 완료를 판단할 수 없다. 생성 당시 ZIP에 기록된 `legal_review_status` 값은 `required-before-final-public-release`다.

### 설치본의 문서 링크

제품 소스 `47a0b54e`의 ZIP에는 `00_Docs`가 없다. BLE 예제·외장 플래시 안내 5개와 사전 설치 도구 안내 1개에서 이 폴더로 연결한 링크 21개를 설치 폴더 안에서 열 수 없다. 설치본에서 링크가 열리지 않으면 아래 저장소 문서에서 같은 항목을 선택한다.

- [BLE Audio](../../../libraries/NUCODE_BLE_Audio/examples/README.md) · [BLE ISO](../../../libraries/NUCODE_BLE_ISO/examples/README.md) · [방향 탐지](../../../libraries/NUCODE_BLE_DirectionFinding/examples/README.md) · [ConnectedCteResponder](../../../libraries/NUCODE_BLE_DirectionFinding/examples/ConnectedCteResponder/README.md)
- [Mesh Update 외장 플래시](../../../libraries/NUCODE_BLE_Mesh_Update/extras/외부_flash_적용_안내.md) · [사전 설치 도구](../../../tools/nu54-prerequisites/README.md)

저장소의 안내서에서 21개 링크를 고쳤다. 정식 ZIP은 Windows IDE에서 검증한 파일을 그대로 배포했으므로 설치 폴더에는 수정 전 문서가 들어 있다.

### 정식 공개 기록

2026-12-12 프로젝트 소유자가 실제 IDE 검증을 마친 `47a0b54e`의 정식 게시를 승인했다. `v0.9.0` 태그와 제품 소스의 일치 여부를 검사하고 [게시 작업](https://github.com/EIDOSDATA/NU54VDK_Arduino_Core/actions/runs/48984203560)에서 자산을 다시 생성해 원장과 대조했다. 게시 후 공개 파일을 검증하고 `main`의 인덱스에 0.9.0 한 버전만 등록했다.

[이전 코어 Release 13개](<../../04_검증 기록/evidence/m41-v090-support.json>)에는 지원 종료를 표시하고 파일 101개와 URL을 유지했다. 설치에 필요한 [Python 도구](https://github.com/EIDOSDATA/NU54VDK_Arduino_Core/releases/tag/tools-nu54-python-3.12.16-20261026.nu54.1)는 계속 제공한다. [M41 기록](../../TODO_v0.9.0.md#m39부터-정식-공개까지)
