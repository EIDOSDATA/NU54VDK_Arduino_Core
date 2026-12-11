# 0.9.0 정식 번호 패키지 검증

**공개 승인 대기.** 현재 Boards Manager에서 지원하는 버전은 **0.8.1**이다. 0.9.0은 검증한 RC1 소스에서 생성한 비공개 배포 자산이다. 기존 IEEE 802.15.4·ESB의 송수신과 BLE 공존을 보강하고, Nordic DK 두 대에서 OpenThread 라우터·자식 간 통신과 재가입을 확인했다. 두 보드에서 검증한 역할과 디버거는 지원표에 정리했다. 기본 Feature set은 **Standard peripherals**, 기본 디버거는 **Arduino IDE**다. [현재 공개판](../v0.8.1/README.md) · [두 보드의 기능·실기 지원표](SUPPORT_MATRIX.md)

## 1. 자산 생성과 해시

제품 소스는 `2caf79baba69250cc7140ed75af564e5f0b70833`, 보드 정의는 `fe65f2f0880bd05b32e562d9bf1ee59142b4f4d3`이다. macOS에서 두 차례 생성한 다음 7개 파일의 바이트가 일치했다. Ubuntu 24.04에서 독립 생성한 7개 자산과 초기 Python 도구 3개도 Mac의 파일과 해시·크기가 일치했다. 인덱스에는 플랫폼 버전 `0.9.0` 하나와 기존 공개 호스트용 Python 도구의 주소가 들어 있다. [제품 소스](https://github.com/EIDOSDATA/NU54VDK_Arduino_Core/tree/2caf79baba69250cc7140ed75af564e5f0b70833) · [보관용 후보 인덱스](package_nucode_nu54dk_candidate_index.json) · [파일별 해시 원장](<../../04_검증 기록/evidence/m41-v090-final-package.json>)

| 자산 파일명 | 바이트 | SHA-256 |
| --- | ---: | --- |
| `nucode-nu54dk-zephyr-0.9.0.zip` | 13,341,273 | `e2ade38773a9f0a5f335c0f66255aef843a290d5fbbacd4ccb759956584694d7` |
| `package_nucode_nu54dk_index.json` | 2,982 | `20a690cfe11171970b5c329211a737596271f1b139ff9900a3117ca588e64113` |
| `nucode-nu54dk-zephyr-0.9.0.release-manifest.json` | 443,505 | `689a9a8ccedb9d5c545adbd8af188bf3a7cd8b5d60fb86cf0213441210971908` |
| `nucode-nu54dk-zephyr-0.9.0.CHECKSUMS.sha256` | 547 | `c02bfd77168e7c07be340b5d62bf6bfe103dc2263955051a63f87c64b6cb5b0c` |
| `nucode-nu54dk-zephyr-0.9.0.spdx.json` | 783,322 | `e1baaab68501c95e9ee6825c253d400648e02210ca4b9e95e5fb098305b61fc7` |
| `nucode-nu54dk-zephyr-0.9.0.license-inventory.json` | 56,578 | `449abbd6207ed8d9d8f984566d0880f217d7f188719f49c0d60648b7df8eebfd` |
| `nucode-nu54dk-zephyr-0.9.0.THIRD_PARTY_NOTICES.md` | 2,751 | `b60bdd0795d18af4610ca4cf8eb597ad678bb06a1e6dfa42b41e30e256c74f40` |

RC1과 ZIP 내부 경로·파일 권한 1,019개가 같다. 그중 1,014개는 내용까지 같다. 변경된 5개는 `platform.txt`의 패키지 버전, 매니페스트, SPDX SBOM, 라이선스 목록, 체크섬이다. 매니페스트와 SBOM의 파일별 해시 1,014개, ZIP 내부 체크섬 1,018개와 외부 체크섬 5개를 실제 파일에 대조했다. [RC1 자산·설치·예제 회귀](RC1.md)

### 같은 자산 재생성

검증 도구와 제품 소스를 서로 다른 체크아웃으로 준비한다. 아래 예시는 Python 3.12와 Git을 사용한다. 공개 초기 Python 도구의 원본을 받으려면 네트워크 연결이 필요하다. 검증한 Mac에서는 시스템 Git을 유지하고 SDK의 Python 3.12와 시스템 인증서를 사용했다. 같은 환경에서는 먼저 `export PATH="$PATH:/opt/nordic/ncs/toolchains/fa36dcc52a/bin" SSL_CERT_FILE=/etc/ssl/cert.pem`을 실행한다.

```sh
work_dir="$(mktemp -d)"
repo_url="https://github.com/EIDOSDATA/NU54VDK_Arduino_Core.git"
product_sha="2caf79baba69250cc7140ed75af564e5f0b70833"
git clone --no-checkout "$repo_url" "$work_dir/verify"
git -C "$work_dir/verify" checkout --detach 004a0934128e000142a5819700d3a46d3f4c1e0b
git clone --no-checkout "$repo_url" "$work_dir/product"
git -C "$work_dir/product" checkout --detach "$product_sha"
git -C "$work_dir/product" submodule update --init --recursive
python3.12 -B "$work_dir/verify/tools/ci/host_native_package.py" \
  --repository "$work_dir/product" --source "$product_sha" \
  --version 0.9.0 --output "$work_dir/final"
```

`final/package/`와 `final/repeated/`에 각각 같은 7개 파일이 생긴다. `final/producer.json`의 `archive`와 `index` 해시를 위 표와 대조한다.

## 2. Boards Manager 설치와 직접 갱신

공개 전에는 시험용 인덱스에서 코어 ZIP의 URL을 시험 서버로 연결하고, 위 표의 ZIP을 그대로 설치한다. 신규 설치는 NUCODE 코어가 없는 데이터 디렉터리에서 시작한다. 갱신은 공개 버전 0.8.0과 0.8.1을 각각 설치한 환경에서 0.9.0으로 직접 교체한다.

| 환경 | 신규 설치 | 0.8.0 → 0.9.0 | 0.8.1 → 0.9.0 |
| --- | --- | --- | --- |
| macOS 27.2.1 arm64 · Arduino CLI 1.6.0 | 통과 | 통과 | 통과 |
| macOS 27.2.1 arm64 · Arduino IDE 2.3.11 화면 | 통과 | 통과 | 통과 |
| Windows Server 2025 · 러너 CLI | 통과 | 통과 | 통과 |
| Ubuntu 24.04 · 러너 CLI | 통과 | 통과 | 통과 |

Windows Server 2025와 Ubuntu 24.04의 GitHub Actions 러너에서 각각 신규 설치와 두 직접 갱신을 통과했다. 6개 설치 경로 모두 동봉 예제 205개를 발견하고 Standard Blink를 빌드했다. 결과 HEX는 Mac의 세 CLI 빌드와 일치했다. 이 두 운영체제에서는 CLI 설치와 빌드를 검증했고 IDE 화면·USB 장치 시험은 미실행이다. [경로별 CI 원장](<../../04_검증 기록/evidence/m41-v090-final-windows-linux.json>) · [정식 번호 자산·설치 CI](https://github.com/EIDOSDATA/NU54VDK_Arduino_Core/actions/runs/48834759928) · [RC1 설치 회귀 CI](https://github.com/EIDOSDATA/NU54VDK_Arduino_Core/actions/runs/48834759301)

Mac IDE에서는 0.9.0만 제공하는 시험 인덱스를 사용했다. 신규 설치 카드의 **0.9.0 installed**와 두 이전 버전에서 **UPDATE**를 누른 뒤의 설치 완료 출력을 확인했다. IDE 세 경로와 별도 CLI 세 경로에서 설치 파일 1,019개를 ZIP과 대조하고 사용자 스케치 보존을 확인했다. [macOS IDE·CLI 경로별 원장](<../../04_검증 기록/evidence/m41-v090-final-macos.json>)

Mac CLI로 설치한 세 경로에서 빌드한 Standard Blink는 Flash 81,868바이트, RAM 29,443바이트를 사용했고 HEX 해시는 모두 RC1과 같은 `d1c4bba331d3ead05cfd38741dc3cac6c33c74de5918e279132a0d78a7cf693d`였다. 설치 검증에는 이미 준비된 NCS 3.4.2를 사용했다. 두 보드의 무선·디버거 실물 시험과 설치본 대표 예제 회귀의 범위는 앞선 단계에서 기록했다. [RC1 설치 및 회귀 32건](RC1.md) · [보드·역할별 실기 범위](SUPPORT_MATRIX.md)

## SDK 표시와 배포 고지

- `BoardInfo` 예제의 `NU54DK.ncsVersion()`은 고정 문자열 `3.4.0`을 표시한다. 실제 패키지는 NCS **3.4.2**, Zephyr **4.4.2**를 사용한다. 설치 폴더의 `release-manifest.json`에서 `ncs_version`, `ncs_revision`, `toolchain_bundle_ids`를 확인할 수 있다. [SDK 고정 정보](../../../tools/ci/ncs-3.4.2.lock.json)
- Boards Manager가 사용하는 별도 `nu54-python` 도구 세 개는 공개 파일을 다시 내려받아 해시와 크기를 검증했다. 코어 ZIP에는 제3자 고지, 라이선스 목록과 SPDX SBOM이 들어 있다. `license-inventory.json`의 `legal_review_status`는 `required-before-final-public-release`다. Ozone은 사용자가 별도 설치하는 선택 도구다. [재배포 자산 검증](<../../04_검증 기록/evidence/m41-v090-final-package.json>) · [선택 디버거의 설치와 사용 조건](<../../02_빌드 설계/05_업로드와_디버그.md#ozone에서-열기>)

공개 승인을 받은 후 제품 소스에 `v0.9.0`을 태그하고 검증한 자산을 게시한다. 공개 다운로드와 위 해시를 대조한 뒤 stable 인덱스를 갱신하고 실제 공개 경로로 설치를 확인한다. 이후 `main` 병합·CI와 릴리스 브랜치를 확인한다. [M41 인계](../../TODO_v0.9.0.md)
