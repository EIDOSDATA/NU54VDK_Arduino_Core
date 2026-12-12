# 0.9.0 정식 번호 패키지 검증

**공개 승인 대기.** 현재 Boards Manager에서 지원하는 버전은 **0.8.1**이다. 0.9.0 후보에는 Ozone 3.52a가 읽을 수 있도록 디버그 프로젝트 생성기를 수정한 제품 소스 `bd7805c0`을 사용한다. 기존 IEEE 802.15.4·ESB의 송수신과 BLE 공존을 보강하고, Nordic DK 두 대에서 OpenThread 라우터·자식 간 통신과 재가입을 확인했다. 두 보드에서 검증한 역할과 디버거는 지원표에 정리했다. 기본 Feature set은 **Standard peripherals**, 기본 디버거는 **Arduino IDE**다. [현재 공개판](../v0.8.1/README.md) · [두 보드의 기능·실기 지원표](SUPPORT_MATRIX.md)

**공개 RC3**는 디버거가 Boards Manager의 Python을 직접 실행하도록 수정한 `6d0881d3`에서 생성했다. 아래 정식 번호 후보의 자산과 설치 수치는 기존 `bd7805c0`에서 얻었다. 정식 배포에 수정본을 반영하려면 제품 소스 고정을 갱신하고 자산을 다시 검증해야 한다. [RC3 설치](RC3.md) · [RC3 공개 원장](<../../04_검증 기록/evidence/m41-v090-rc3-publication.json>) · [실기 절차](OZONE_HOST_HANDOFF.md) · [기존 RC2](RC2.md)

## 1. 자산 생성과 해시

제품 소스는 `bd7805c04828bf5862070217ce109ea82cf72be3`, 보드 정의는 `fe65f2f0880bd05b32e562d9bf1ee59142b4f4d3`이다. 배포 인덱스에는 플랫폼 버전 0.9.0과 호스트별 초기 Python 도구가 들어간다. [제품 소스](https://github.com/EIDOSDATA/NU54VDK_Arduino_Core/tree/bd7805c04828bf5862070217ce109ea82cf72be3) · [후보 인덱스](package_nucode_nu54dk_candidate_index.json) · [자산 해시 원장](<../../04_검증 기록/evidence/m41-v090-final-package.json>)

macOS에서 각각 새로 생성한 두 세트의 자산 7개가 모두 바이트 단위로 일치했다. GitHub Actions에서 생성한 자산 7개와 초기 Python 도구 3개도 Mac의 파일과 일치했다.

| 자산 파일명 | 바이트 | SHA-256 |
| --- | ---: | --- |
| `nucode-nu54dk-zephyr-0.9.0.zip` | 13,341,534 | `04aae706658669add0939258e4a50c608daf17c8d2ac3d7a0d1b4c44f066b03d` |
| `package_nucode_nu54dk_index.json` | 2,982 | `7e29b0da90e5e5b94caecbab08bd9ae79b7ceca08184b9a902d77e7a87990ddd` |
| `nucode-nu54dk-zephyr-0.9.0.release-manifest.json` | 443,505 | `a9dbe88760ee8e03f30b0175c86f774004ae1466205af98560e5c32788921852` |
| `nucode-nu54dk-zephyr-0.9.0.CHECKSUMS.sha256` | 547 | `08155903270fd04c47bf44881582969e9b78e69c5767c7218f34d3e718ccc0cd` |
| `nucode-nu54dk-zephyr-0.9.0.spdx.json` | 783,322 | `fbdd12b1736882607b280de67ae0d267aac336cecf967391e6a9e121ac753f9f` |
| `nucode-nu54dk-zephyr-0.9.0.license-inventory.json` | 56,578 | `449abbd6207ed8d9d8f984566d0880f217d7f188719f49c0d60648b7df8eebfd` |
| `nucode-nu54dk-zephyr-0.9.0.THIRD_PARTY_NOTICES.md` | 2,751 | `b60bdd0795d18af4610ca4cf8eb597ad678bb06a1e6dfa42b41e30e256c74f40` |

이전 정식 번호 후보 `2caf79ba`의 ZIP과 비교해 1,019개 경로와 파일 권한이 일치했다. 실행 코드에서 달라진 파일은 `ozone_project.py` 하나이며, 동봉 매니페스트·SBOM·체크섬에는 바뀐 소스와 파일 해시가 반영됐다. [이전 후보의 자산·설치 기록](https://github.com/EIDOSDATA/NU54VDK_Arduino_Core/tree/ad796ee270c34b1185b6b3806431ab2cbb72fa22/00_Docs/05_릴리스/v0.9.0)

### 같은 자산 재생성

검증 도구와 제품 소스를 서로 다른 체크아웃으로 준비한다. 아래 예시는 Python 3.12와 Git을 사용한다. 공개 초기 Python 도구의 원본을 받으려면 네트워크 연결이 필요하다. 검증한 Mac에서는 시스템 Git을 유지하고 SDK의 Python 3.12와 시스템 인증서를 사용했다. 같은 환경에서는 먼저 `export PATH="$PATH:/opt/nordic/ncs/toolchains/fa36dcc52a/bin" SSL_CERT_FILE=/etc/ssl/cert.pem`을 실행한다.

```sh
work_dir="$(mktemp -d)"
repo_url="https://github.com/EIDOSDATA/NU54VDK_Arduino_Core.git"
product_sha="bd7805c04828bf5862070217ce109ea82cf72be3"
git clone --no-checkout "$repo_url" "$work_dir/verify"
git -C "$work_dir/verify" checkout --detach 123d52398a8fedd9c8abfabbb469a849b73b7df3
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
| macOS 27.2.1 arm64 · Arduino IDE 2.3.11 | 통과 | 통과 | 통과 |
| macOS 27.2.1 arm64 · Arduino CLI 1.6.0 | 통과 | 통과 | 통과 |
| Windows Server 2025 · 러너 CLI | 통과 | 통과 | 통과 |
| Ubuntu 24.04 · 러너 CLI | 통과 | 통과 | 통과 |

Mac의 Arduino IDE에서 신규 설치와 두 버전의 직접 갱신을 각각 확인했다. 세 운영체제의 CLI 설치본으로 빌드한 Standard Blink는 9개 경로 모두 Flash 81,868 B, RAM 29,443 B였다. HEX의 SHA-256도 모두 `d1c4bba331d3ead05cfd38741dc3cac6c33c74de5918e279132a0d78a7cf693d`였다. [Windows·Ubuntu 설치 CI](https://github.com/EIDOSDATA/NU54VDK_Arduino_Core/actions/runs/48842503152) · [macOS IDE·CLI](<../../04_검증 기록/evidence/m41-v090-final-macos.json>) · [Windows·Ubuntu CLI](<../../04_검증 기록/evidence/m41-v090-final-windows-linux.json>)

## Ozone 프로젝트 수정과 실기 범위

Mac의 Arduino IDE에서 **Open in Ozone**을 고르면 보드별로 저장한 마지막 업로드 ELF를 연다. 이전 후보 `2caf79ba`에서는 IDE가 Ozone을 실행했지만 Ozone 3.52a가 프로젝트를 읽다가 오류 86으로 중단됐다. 당시에는 임시 프로젝트의 문법을 고쳐 같은 Blink ELF에서 중단점과 재개를 확인했다.

수정본은 각 설정 명령의 결과를 지역 변수에 저장해 확인한다. 어느 명령이 실패하든 이후 설정을 건너뛰고 보드 연결을 시작하지 않는다. J-Link 프로젝트는 실행 중인 펌웨어에 연결하고 하드웨어 중단점을 사용한다. [생성기 수정](https://github.com/EIDOSDATA/NU54VDK_Arduino_Core/commit/bd7805c04828bf5862070217ce109ea82cf72be3)

수정본을 새로 설치한 Apple Silicon Mac에서 Arduino IDE의 **Open in Ozone**을 선택했다. 연결한 Nordic DK 두 대 중 **Blink 시험 보드**를 골랐다. Ozone 3.52a가 생성된 프로젝트를 그대로 열고, 다시 플래싱하지 않고 마지막 업로드 ELF로 온보드 J-Link에 연결했다. Zephyr 스레드 정보에 관한 경고 186이 표시됐고 디버깅은 계속됐다.

- **중단점.** `writeBuiltinLed(bool)`의 하드웨어 중단점에서 실제 PC `0xBE32`와 장치의 첫 4바이트 `01 46 00 20`이 ELF와 일치했다.
- **재개와 LED0.** 중단점을 제거하고 재개했다. 실행 중에 LED0 출력 핀 P2.09를 3.509초 동안 76회 읽어 전환 14회와 전환 간격 중앙값 250.515 ms를 확인했다. 보드 앞의 사용자도 재개 후 실제 LED0가 다시 점멸하는 것을 육안으로 확인했다.
- **종료와 펌웨어 보존.** Ozone 종료 후 독립적으로 확인한 GPIO 출력 전환은 13회(중앙값 250.97 ms)였다. 업로드 HEX에 해당하는 플래시 세 구간 81,868 B를 다시 읽어 시험 전과 일치하는지 확인했다. [무편집 프로젝트·중단점·GPIO 실측 원장](<../../04_검증 기록/evidence/m41-v090-ozone-fixed-runtime.json>)

이 실기는 macOS와 Nordic DK에서 수행한 Ozone 도입 평가다. Windows·Ubuntu 러너에서 검증한 범위는 설치와 빌드이며 NU54VDK의 CMSIS-DAP·pyOCD 경로는 호스트 모의 시험 범위다. [보드별 실기 범위](SUPPORT_MATRIX.md) · [RC1 무선·주변장치 예제 회귀](RC1.md)

## SDK 표시와 배포 고지

- `BoardInfo` 예제의 `NU54DK.ncsVersion()`은 고정 문자열 `3.4.0`을 표시한다. 실제 패키지는 NCS **3.4.2**, Zephyr **4.4.2**를 사용한다. 설치 폴더의 `release-manifest.json`에서 `ncs_version`, `ncs_revision`, `toolchain_bundle_ids`를 확인할 수 있다. [SDK 고정 정보](../../../tools/ci/ncs-3.4.2.lock.json)
- Boards Manager가 사용하는 별도 `nu54-python` 도구 세 개는 공개 파일을 다시 내려받아 해시와 크기를 검증했다. 코어 ZIP에는 제3자 고지, 라이선스 목록과 SPDX SBOM이 들어 있다. `license-inventory.json`의 `legal_review_status`는 `required-before-final-public-release`다. Ozone은 사용자가 별도 설치하는 선택 도구다. [재배포 자산 검증](<../../04_검증 기록/evidence/m41-v090-final-package.json>) · [선택 디버거의 설치와 사용 조건](<../../02_빌드 설계/05_업로드와_디버그.md#ozone에서-열기>)

공개 승인을 받은 후 제품 소스에 `v0.9.0`을 태그하고 검증한 자산을 게시한다. 공개 다운로드와 위 해시를 대조한 뒤 stable 인덱스를 갱신하고 실제 공개 경로로 설치를 확인한다. 이후 `main` 병합·CI와 릴리스 브랜치를 확인한다. [M41 인계](../../TODO_v0.9.0.md)
