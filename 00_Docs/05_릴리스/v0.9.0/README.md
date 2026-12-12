# 0.9.0 정식 번호 패키지 검증

**공개 승인 대기.** 현재 Boards Manager에서 지원하는 버전은 **0.8.1**이다. 0.9.0 후보는 제품 소스 `47a0b54e`에서 생성했다. 디버거가 Boards Manager의 Python을 직접 실행하도록 하고 Windows 디버그 콘솔의 한글 출력을 수정했다. 기존 IEEE 802.15.4·ESB의 송수신과 BLE 공존을 보강하고, Nordic DK 두 대에서 OpenThread 라우터·자식 간 통신과 재가입을 확인했다. 두 보드에서 검증한 역할과 디버거는 지원표에 정리했다. 기본 Feature set은 **Standard peripherals**, 기본 디버거는 **Arduino IDE**다. [현재 공개판](../v0.8.1/README.md) · [두 보드의 기능·실기 지원표](SUPPORT_MATRIX.md)

**공개 RC3**는 디버거가 Boards Manager의 Python을 직접 실행하도록 수정한 `6d0881d3`에서 생성했다. 아래 0.9.0 후보는 설치·갱신과 빌드를 시험했다. Nordic DK의 디버거 실기 결과는 각 시험에 사용한 버전에만 해당한다. Windows 11의 Arduino IDE 2.3.11에서 공개 RC3의 한글 깨짐을 재현했다. 같은 조건에서 0.9.0 후보는 한글 오류와 `확인(✓, Verify)`을 정상 표시했다. [Windows IDE 한글 표시 검증](<../../04_검증 기록/evidence/m41-v090-47a0b54e-ide-utf8-windows11.json>) · [RC3 설치](RC3.md) · [RC3 공개 원장](<../../04_검증 기록/evidence/m41-v090-rc3-publication.json>) · [실기 절차](OZONE_HOST_HANDOFF.md) · [기존 RC2](RC2.md)

## 1. 자산 생성과 해시

제품 소스는 `47a0b54eac02b99061d90da993b53e522c1c1dde`, 보드 정의는 `fe65f2f0880bd05b32e562d9bf1ee59142b4f4d3`이다. 배포 인덱스에는 플랫폼 버전 0.9.0과 호스트별 초기 Python 도구가 들어간다. [제품 소스](https://github.com/EIDOSDATA/NU54VDK_Arduino_Core/tree/47a0b54eac02b99061d90da993b53e522c1c1dde) · [후보 인덱스 검증용 사본](package_nucode_nu54dk_candidate_index.json) · [자산 해시 원장](<../../04_검증 기록/evidence/m41-v090-final-package.json>)

macOS에서 각각 새로 생성한 두 세트의 자산 7개가 모두 바이트 단위로 일치했다. GitHub Actions에서 생성한 자산 7개와 초기 Python 도구 3개도 Mac의 파일과 일치했다.

| 자산 파일명 | 바이트 | SHA-256 |
| --- | ---: | --- |
| `nucode-nu54dk-zephyr-0.9.0.zip` | 13,341,359 | `343744ac89943d8fdbc8c6882a2151ab04cd5fd7b3139dff4bac52c0bc75faed` |
| `package_nucode_nu54dk_index.json` | 2,982 | `04d3191c66f5dedd8b27f61796a536e08d93134795397f5d746d631aec36e9c9` |
| `nucode-nu54dk-zephyr-0.9.0.release-manifest.json` | 443,505 | `731316fc9b199db98fe85842e4ab590a03fac9ede3fc23c26596676742f7068a` |
| `nucode-nu54dk-zephyr-0.9.0.CHECKSUMS.sha256` | 547 | `66e56503b7e152051c49a6e9c8d64416a3968c862e3aa9112de18a5f326a0707` |
| `nucode-nu54dk-zephyr-0.9.0.spdx.json` | 783,322 | `3768ad6d0ce00b1cb8ac238019160b1910ff8e279cf7e5cf2d8fe060f725307f` |
| `nucode-nu54dk-zephyr-0.9.0.license-inventory.json` | 56,578 | `449abbd6207ed8d9d8f984566d0880f217d7f188719f49c0d60648b7df8eebfd` |
| `nucode-nu54dk-zephyr-0.9.0.THIRD_PARTY_NOTICES.md` | 2,751 | `b60bdd0795d18af4610ca4cf8eb597ad678bb06a1e6dfa42b41e30e256c74f40` |

공개 RC3와 후보 ZIP의 파일 1,019개를 비교했다. 상대 경로와 권한은 모두 같고 1,013개 파일의 내용이 일치했다. 달라진 파일은 `gdbserver`, `platform.txt`, 라이선스 목록, 매니페스트, SBOM, 체크섬이다. [이전 후보 `bd7805c0`의 자산·설치 기록](https://github.com/EIDOSDATA/NU54VDK_Arduino_Core/tree/3fa2141795c9e32c3cff5c3c48bc7cfedb9c1b67/00_Docs/05_릴리스/v0.9.0)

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

**후보 인덱스를 IDE에 그대로 등록하지 않는다.** 코어 ZIP 주소는 아직 게시되지 않은 `v0.9.0` Release를 가리킨다. 공개 시험판은 [RC3 주소](RC3.md#boards-manager-설치)로 설치한다.

후보 재현 시 시험용 인덱스에서 코어 ZIP의 URL을 시험 서버로 연결하고, 위 표의 ZIP을 그대로 설치한다. 신규 설치는 NUCODE 코어가 없는 데이터 디렉터리에서 시작한다. 갱신은 공개 버전 0.8.0과 0.8.1을 각각 설치한 환경에서 0.9.0으로 직접 교체한다.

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

[후보 파일별 대조 기록](<../../04_검증 기록/evidence/m41-v090-47a0b54e-notices.json>)과 [배포 자산 원장](<../../04_검증 기록/evidence/m41-v090-final-package.json>)을 함께 사용한다. 코어 ZIP의 1,019개 파일 중 아래 라이선스 원문 4개와 고지 2개를 `license-inventory.json`에 적힌 크기·SHA-256과 대조했다.

| 대상 | 대조 결과 |
| --- | --- |
| 자체 코드 | `LICENSE`의 MIT 원문이 일치했다. |
| ArduinoCore-API 1.5.2 | `third_party/ArduinoCore-API/LICENSE`와 `third_party/THIRD_PARTY_NOTICES.md`가 일치했다. 구성요소 표기는 `LGPL-2.1-or-later AND MIT`다. |
| 보드 정의 | `board_package/NU54DK_Zephyr_DTS/`의 `LICENSE`(MIT), `LICENSES/Apache-2.0.txt`와 `NOTICE`가 일치했다. |
| ZIP 안팎의 문서 | `THIRD_PARTY_NOTICES.md`, `license-inventory.json`, `sbom.spdx.json`과 `release-manifest.json`이 각각 별도 배포 파일과 바이트 단위로 일치했다. |
| 별도 도구 `nu54-python` | Windows x64, Linux x64, macOS arm64 아카이브가 기존 공개 도구의 크기·해시와 일치했다. 각 아카이브의 `NU54_LICENSES` 파일 20개를 [고정 목록](../../../tools/nu54-prerequisites/bootstrap-pins.json)과 대조했고 `NU54_PROVENANCE.json` 동봉을 확인했다. |

NCS·Zephyr·툴체인과 J-Link 소프트웨어는 코어 ZIP에 넣지 않는다. [Ozone](<../../02_빌드 설계/05_업로드와_디버그.md#ozone에서-열기>)도 사용자가 별도로 설치한다. 파일 대조만으로 외부 도구의 사용권이나 법률 검토 완료를 판단할 수 없다. 후보의 `legal_review_status` 값은 `required-before-final-public-release`다.

### 후보 ZIP의 문서 링크

제품 소스 `47a0b54e`의 ZIP에는 `00_Docs`가 없다. BLE 예제·외장 플래시 안내 5개와 사전 설치 도구 안내 1개에서 이 폴더로 연결한 링크 21개를 설치 폴더 안에서 열 수 없다. 설치본에서 링크가 열리지 않으면 아래 저장소 문서에서 같은 항목을 선택한다.

- [BLE Audio](../../../libraries/NUCODE_BLE_Audio/examples/README.md) · [BLE ISO](../../../libraries/NUCODE_BLE_ISO/examples/README.md) · [방향 탐지](../../../libraries/NUCODE_BLE_DirectionFinding/examples/README.md) · [ConnectedCteResponder](../../../libraries/NUCODE_BLE_DirectionFinding/examples/ConnectedCteResponder/README.md)
- [Mesh Update 외장 플래시](../../../libraries/NUCODE_BLE_Mesh_Update/extras/외부_flash_적용_안내.md) · [사전 설치 도구](../../../tools/nu54-prerequisites/README.md)

`Dev-0.9.0` 문서에서는 21개 링크를 GitHub의 고정된 문서로 연결했다. 기존 ZIP의 파일 목록에 수정한 문서를 대입해 경로를 확인했다. **위 표의 ZIP에는 이 수정이 들어 있지 않다.**

### 정식 공개 전 결정

1. **배포 담당자**가 위의 파일 대조를 마쳤다. 배포 조건 검토자는 구성요소별로 적용한 조건, 필요한 고지와 소스 제공 방법, 검토 결과를 기록한다. 현재 원장에는 파일 대조 결과만 있다.
2. **프로젝트 소유자**가 검토 결과를 바탕으로 위 제품 소스(`47a0b54e`)와 자산 7개를 정식 배포할지 결정한다. 현재 공개 승인은 대기 중이다. ZIP에 들어가는 문서나 소스를 바꾸면 자산을 다시 생성하고 해시와 설치 결과를 재확인한다.
3. **승인 후** 배포 담당자가 승인된 소스에 `v0.9.0` 태그를 붙여 Release를 게시한다. 공개 다운로드 해시를 대조한 다음 stable 인덱스를 갱신하고 실제 설치를 확인한다. 마지막으로 `main` 병합·CI와 배포 브랜치를 확인한다. [M41 인계](../../TODO_v0.9.0.md)
