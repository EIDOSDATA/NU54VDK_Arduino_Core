# 0.9.0 RC1 설치와 검증 범위

`0.9.0-rc.1`은 M41에서 검증하는 비공개 Boards Manager 후보다. macOS의 실제 IDE와 CLI, Windows Server 2025 및 Ubuntu 24.04의 CLI에서 신규 설치와 공개 `0.8.1`에서의 갱신을 확인했다. 일반 사용자의 stable 인덱스는 정식 `0.8.1`을 제공한다. RC1에 포함된 18개 Feature set의 두 보드별 지원 상태와 디버거별 실기 범위는 [지원표](SUPPORT_MATRIX.md)에서 확인할 수 있다.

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

## 실기 범위와 다음 검증

이번 설치 시험에서는 두 보드에 펌웨어를 쓰거나 무선 상대에 연결하지 않았다. IEEE 802.15.4·ESB 양방향 통신, Mac을 상대로 한 BLE 공존, OpenThread 라우터·자식의 재가입은 M39~M40에서 Nordic DK 두 대로 확인했다. Arduino 기본 디버거의 중단점·재개는 macOS의 Nordic DK 한 대에서 확인했다. NU54VDK의 CMSIS-DAP와 선택형 Ozone 실행기는 지원표에 실물, 호스트 모의 시험, 미실행 범위를 각각 표시했다. [보드·역할별 검증 범위](SUPPORT_MATRIX.md)

정식 후보를 마감하기 전에는 0.8.0에서의 직접 갱신, 대표 스케치를 사용한 기존 프로파일 회귀와 전환 결과를 대조한다. 정식 공개는 검증 결과를 보고한 뒤 별도 승인으로 진행한다. [M41 계획](../../TODO_v0.9.0.md)
