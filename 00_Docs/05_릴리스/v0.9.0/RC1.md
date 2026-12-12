# 0.9.0 RC1 설치와 검증 범위

`0.9.0-rc.1`은 M41에서 검증하는 비공개 Boards Manager 후보다. macOS의 실제 IDE와 CLI, Windows Server 2025 및 Ubuntu 24.04의 CLI에서 신규 설치와 공개 `0.8.0`·`0.8.1` 각각에서의 직접 갱신을 확인했다. 일반 사용자의 stable 인덱스는 정식 `0.8.1`을 제공한다. RC1에 포함된 18개 Feature set의 두 보드별 지원 상태와 디버거별 실기 범위는 [지원표](SUPPORT_MATRIX.md)에서 확인할 수 있다.

## 패키지 확인과 재생성

| 항목 | 검증값 |
| --- | --- |
| 코어 소스 | `2caf79baba69250cc7140ed75af564e5f0b70833` |
| 보드 서브모듈 | `fe65f2f0880bd05b32e562d9bf1ee59142b4f4d3` |
| 코어 ZIP | `nucode-nu54dk-zephyr-0.9.0-rc.1.zip` · 13,351,528바이트 |
| ZIP SHA-256 | `6cc81cdb23580ae8736fcf724b6e5560017c9d30f4837fcc1a0a52660ab0aecb` |
| 원본 RC 인덱스 | `package_nucode_nu54dk_rc_index.json` |
| 원본 인덱스 SHA-256 | `c4cdd0e72091fbd9a1aee8fc4b781c499690710ad3b7a8745d36cf87e61f6e61` |

Mac에서 같은 소스로 두 번 생성했고, Ubuntu에서 독립 재생성한 코어 ZIP·인덱스·부속 파일 7개와 호스트별 초기 Python 3개도 전부 Mac의 파일과 바이트 단위로 일치했다. 릴리스 매니페스트, SPDX SBOM, 라이선스 목록, 고지, 체크섬 및 호스트별 초기 Python 도구의 해시는 [패키지 원장](<../../04_검증 기록/evidence/m41-v090-rc1-package.json>)에 있다.

재현하려면 서브모듈을 포함한 깨끗한 체크아웃을 위 코어 커밋에 맞춘 뒤 저장소 루트에서 Python 3.12로 다음 명령을 실행한다. 출력 경로는 저장소 밖에 새로 만들 수 있는 곳을 사용한다. macOS에서 SDK Python의 기본 인증서 경로로 다운로드가 실패한 경우, 시스템 인증서 묶음 `/etc/ssl/cert.pem`을 `SSL_CERT_FILE`로 지정하고 재시도했다.

```sh
python3.12 -B tools/ci/host_native_package.py \
  --source 2caf79baba69250cc7140ed75af564e5f0b70833 \
  --version 0.9.0-rc.1 \
  --output ../m41-rc1-rebuild
```

## macOS Boards Manager

Apple Silicon Mac(macOS 27.2.1, 빌드 `26B131`)에서 Arduino IDE 2.3.11과 IDE에 포함된 CLI 1.6.0을 사용했다. 두 경로에 같은 RC1 ZIP을 로컬 HTTP로 제공했다. 시험용 인덱스는 설치 대상을 로컬 서버로 가리키며 공개 0.8.1도 함께 표시한다. 따라서 인덱스 원본 해시와 시험용 인덱스 해시를 원장에 따로 기록했다.

| 경로 | 실제 IDE에서 확인한 동작 | 분리된 CLI 설치에서 확인한 결과 |
| --- | --- | --- |
| 신규 설치 | NUCODE 코어가 없는 환경에서 RC1 카드의 **INSTALL**을 누르고 설치 버전을 확인했다. | 빈 데이터 폴더에서 `core install nucode:zephyr@0.9.0-rc.1 --run-post-install`을 실행했다. |
| 공개 0.8.1에서 갱신 | 0.8.1이 설치된 별도 환경에서 **UPDATE**를 누르고 RC1으로 변경된 것을 확인했다. | 공개 stable 인덱스와 GitHub Release에서 0.8.1을 설치한 뒤 `core upgrade nucode:zephyr --run-post-install`을 실행했다. 이전 플랫폼 폴더가 제거되고 기존 사용자 스케치가 보존됐다. |

IDE와 CLI 네 경로에서 설치된 RC1 파일 1,019개의 내용을 ZIP과 대조했다. CLI로 설치한 두 환경에서는 각각 라이브러리 25개에서 예제 205개를 발견했고 기본 메뉴는 **Standard peripherals**와 **Arduino IDE (default)**였다. 설치 후 준비 단계는 기존 NCS 3.4.2와 macOS 툴체인 `fa36dcc52a`을 재사용했다. SDK를 처음부터 다운로드·설치하는 환경은 이 시험의 범위 밖이다.

CLI로 설치한 두 환경의 `NUCODE_NU54DK/Blink`를 빌드했을 때 Flash 81,868바이트, RAM 29,443바이트를 사용했다. 두 HEX의 SHA-256은 `d1c4bba331d3ead05cfd38741dc3cac6c33c74de5918e279132a0d78a7cf693d`로 일치했다. ELF 해시와 빌드 매니페스트는 경로별로 기록했다. 사용자 전역 설치는 공개 0.8.1이었으며 시험 후에도 배포 ZIP의 1,003개 파일과 일치했다. [IDE·CLI 설치와 빌드 원장](<../../04_검증 기록/evidence/m41-v090-rc1-boards-manager.json>)

### 설치본에서 프로파일 전환

신규 설치한 RC1에서 IDE 기본 예제 `BareMinimum`을 같은 빌드 폴더로 네 번 빌드했다. 아래 크기는 Nordic DK 업로드 메뉴에서 사용한 Flash와 RAM 바이트다.

| 빌드 순서 | Flash | RAM | 결과 |
| --- | ---: | ---: | --- |
| 1. Standard | 78,480 | 29,435 | 기본 구성 생성 |
| 2. OpenThread FTD | 351,397 | 96,885 | 라우터 구성, M40의 FTD HEX와 일치 |
| 3. OpenThread MTD | 296,329 | 82,446 | 수면형 자식 구성, M40의 MTD HEX와 일치 |
| 4. Standard 복귀 | 78,480 | 29,435 | 최초 캐시 재사용, Kconfig와 HEX 일치 |

세 프로파일에서 서로 다른 캐시 키를 확인했다. [프로파일별 키·Kconfig·ELF·HEX 원장](<../../04_검증 기록/evidence/m41-v090-rc1-boards-manager.json>)

## Windows·Ubuntu 설치 러너

| 호스트 | RC1 신규 설치 | 공개 0.8.1에서 갱신 |
| --- | --- | --- |
| Windows Server 2025 x64 | 설치·Blink 빌드 통과 | 갱신·Blink 빌드 통과 |
| Ubuntu 24.04 x64 | 설치·Blink 빌드 통과 | 갱신·Blink 빌드 통과 |

네 작업 모두 설치 전용 환경에서 후보 파일 1,019개를 대조하고 예제 205개를 발견했다. 설치본의 Standard Blink는 모두 Flash 81,868바이트, RAM 29,443바이트였고 HEX의 주소·데이터가 일치했다. 두 갱신 작업에서 구버전 폴더 제거와 기존 스케치북 보존도 확인했다. Windows·Ubuntu의 결과는 GitHub 호스팅 러너에서 수행한 CLI 설치·컴파일 범위다. [GitHub Actions 실행](https://github.com/EIDOSDATA/NU54VDK_Arduino_Core/actions/runs/48820126623) · [Windows·Ubuntu 결과 원장](<../../04_검증 기록/evidence/m41-v090-rc1-windows-linux.json>)

## 공개 0.8.0에서 직접 갱신

출발점은 정식 `v0.8.0` 소스 `6b86f242`의 배포 ZIP이다. 0.8.0을 제공하던 공개 stable 인덱스와 그 인덱스가 지정한 ZIP의 SHA-256을 확인하고 설치 파일 999개를 대조했다. 시험용 인덱스에는 0.8.0과 같은 RC1만 담았다. [0.8.0 당시 인덱스](https://github.com/EIDOSDATA/NU54VDK_Arduino_Core/blob/74662915b1725dfd83c5ea2a77001799046db515/package_nucode_nu54dk_index.json)

Mac의 실제 Arduino IDE 2.3.11에서 **0.8.0 installed** 카드에 표시된 **0.9.0-rc.1 → UPDATE**를 눌렀다. IDE 출력에 `Replacing platform nucode:zephyr@0.8.0 with nucode:zephyr@0.9.0-rc.1`이 표시됐다. 별도 Mac CLI 환경에서는 `arduino-cli core upgrade nucode:zephyr --run-post-install`로 같은 교체를 확인했다. 두 환경 모두 갱신 후 RC1 파일 1,019개가 ZIP과 같았고 기존 사용자 스케치도 보존됐다.

Windows Server 2025와 Ubuntu 24.04 러너에서도 `core upgrade` 한 번으로 같은 RC1을 설치했다. 각 러너에서 0.8.0 제거, 사용자 스케치 보존, RC1 파일 전수 일치와 설치본 Blink 빌드를 확인했다. 두 러너 모두 Flash 81,868바이트, RAM 29,443바이트였다. [세 호스트의 갱신 원장](<../../04_검증 기록/evidence/m41-v090-rc1-direct-080.json>) · [GitHub Actions 실행](https://github.com/EIDOSDATA/NU54VDK_Arduino_Core/actions/runs/48825783380)

### 갱신 설치본의 무선·주변장치 예제 회귀

Mac에서 0.8.0을 RC1으로 갱신한 뒤 그 설치 폴더의 예제 16종을 컴파일·링크했다. 보드 메뉴와 Zephyr 타깃을 공유하는 NU54VDK에는 `upload_probe=pyocd`, Nordic nRF54L15 DK에는 `upload_probe=dk_jlink`를 선택했다. 각 보드에서 아래 16개가 모두 통과했다.

| 범위 | Feature set | 사용한 예제 |
| --- | --- | --- |
| 기본 주변장치 | `standard` | Blink, SerialEcho, AnalogReadA0, WireRuntimePins, SPITransaction |
| 비동기 SPI | `fabric` | SpiAsyncLoopback |
| BLE 양쪽 역할 | `ble` | NUSPeripheral, NUSCentral |
| 단독 무선 양쪽 역할 | `radio_ieee802154`, `radio_esb` | Radio154Receiver, Radio154Transmitter, EsbPrx, EsbPtx |
| BLE 공존과 외부 공존 | `coexistence_ble_154`, `coexistence_ble_esb`, `coexistence_ble_mesh`, `external_coexistence` | Ble154Coexistence, BleEsbCoexistence, BleMeshCoexistence, RadioCoexistenceOneWire |

32개 빌드의 ELF와 HEX를 각각 해시로 확인했다. 16쌍 모두 두 보드 메뉴에서 Kconfig, Flash·RAM 사용량과 HEX가 일치했다. 두 배포 ZIP의 동봉 예제 `.ino` 205개도 경로와 내용이 같았다. [예제별 명령·메모리·ELF·HEX 원장](<../../04_검증 기록/evidence/m41-v090-rc1-installed-examples.json>)

공개 0.8.0 빌드 기록이 있는 10종은 버전 간에도 대조했다. Blink, NUSPeripheral, BleMeshCoexistence, RadioCoexistenceOneWire는 HEX까지 같았다. Flash는 802.15.4 단독 송·수신에서 각각 12바이트, BLE+802.15.4에서 16바이트, ESB PTX·PRX와 BLE+ESB에서 각각 52바이트 증가했다. 10종 모두 RAM 사용량은 같았다. ELF에서 802.15.4의 온도 보정 초기화 함수와 ESB의 수신 파이프 설정 함수를 확인했다. [M39 구현 변경](https://github.com/EIDOSDATA/NU54VDK_Arduino_Core/commit/e723893b) · [0.8.0 기준 빌드](<../../04_검증 기록/evidence/m38-radio-builds-ncs342.json>)

## 실기 범위와 다음 검증

이번 설치 시험에서는 두 보드에 펌웨어를 쓰거나 무선 상대에 연결하지 않았다. IEEE 802.15.4·ESB 양방향 통신, Mac을 상대로 한 BLE 공존, OpenThread 라우터·자식의 재가입은 M39~M40에서 Nordic DK 두 대로 확인했다. Arduino 기본 디버거의 중단점·재개는 macOS의 Nordic DK 한 대에서 확인했다. NU54VDK의 CMSIS-DAP와 선택형 Ozone 실행기는 지원표에 실물, 호스트 모의 시험, 미실행 범위를 각각 표시했다. [보드·역할별 검증 범위](SUPPORT_MATRIX.md)

RC1의 소스는 `2caf79ba`다. 이후 `bd7805c0`에서 Ozone 프로젝트 생성기를 수정했다. [당시 후보의 자산·설치·Ozone 평가](https://github.com/EIDOSDATA/NU54VDK_Arduino_Core/tree/3fa2141795c9e32c3cff5c3c48bc7cfedb9c1b67/00_Docs/05_릴리스/v0.9.0) · [현재 0.9.0 후보](README.md)
