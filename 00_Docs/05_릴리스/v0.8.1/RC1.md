# v0.8.1 RC1 후보 검증

`0.8.1-rc.1`은 NU54VDK와 Nordic nRF54L15 DK의 업로드 대상 선택을 개선한 비공개 시험용 패키지다. 공개 Boards Manager의 정식 버전은 **0.8.0**이다. [공개판 설치](../v0.8.0/README.md) · [개발판의 보드·별칭 선택 방법](<../../02_빌드 설계/05_업로드와_디버그.md#v081-개발판의-보드-선택>)

| 항목 | 검증값 |
| --- | --- |
| 코어 소스 | `7edb1be153c7851c2addb13b4ae36deceb23749c` |
| 보드 서브모듈 | `fe65f2f0880bd05b32e562d9bf1ee59142b4f4d3` |
| Core ZIP | `nucode-nu54dk-zephyr-0.8.1-rc.1.zip` · 13,267,661바이트 |
| ZIP SHA-256 | `88b2ece2cc726b4b3fa4c4dc61d54ca8044081d91964a890d43ddecc10c64e70` |
| RC 인덱스 SHA-256 | `b59e690948af89a73406ba707ef251a9666d75b7a652fdb7ea3912f5e6dacf90` |
| SDK | NCS 3.4.2 · Zephyr 4.4.2 · macOS arm64 툴체인 `fa36dcc52a` |

정확한 소스 커밋에서 코어 ZIP과 부속 파일을 두 번 생성해 바이트를 대조했다. 세 호스트용 초기 Python 도구도 각각 두 번 생성해 공개 도구의 고정 크기·해시와 대조했다. 매니페스트, SPDX SBOM, 라이선스 목록, 고지와 체크섬의 해시는 [검증 원장](<../../04_검증 기록/evidence/v0.8.1-rc1-boards-manager.json>)에 있다.

## macOS 설치와 IDE

Apple Silicon Mac에서 같은 ZIP을 로컬 HTTP 인덱스로 제공했다. 빈 Arduino 데이터 폴더에 RC1을 설치한 경우와 공개 0.8.0을 먼저 설치하고 `arduino-cli core upgrade nucode:zephyr`로 갱신한 경우에 각각 1,003개 파일이 ZIP과 일치했다. 갱신 뒤 0.8.0의 플랫폼 폴더가 제거되고 기존 사용자 스케치는 보존됐다.

별도의 빈 환경에서는 Arduino IDE 2.3.11의 Boards Manager 카드에서 **INSTALL**을 눌러 RC1을 신규 설치했다. 이어 같은 시험 환경에 공개 0.8.0을 설치한 후 카드가 제시한 **UPDATE**로 RC1에 갱신했다. GUI에서도 두 경로 모두 설치 파일 1,003개가 ZIP과 일치했고 시험용 스케치가 보존됐다.

IDE에서 Boards Manager 카드의 **0.8.1-rc.1 installed**와 **Standard peripherals**를 확인했다. 설치본의 Blink를 열고 **Tools → Upload probe**에서 아래 두 모드를 선택해 각각 **Upload** 버튼으로 실행했다.

| 모드 | Nordic DK 두 대에서 본 결과 |
| --- | --- |
| Manage board aliases (no flash) | 보드마다 별칭 입력칸이 하나씩 나타났다. 창을 닫자 IDE가 별칭 관리 취소와 펌웨어 기록 0대를 표시했다. |
| NU54VDK + Nordic nRF54L15 DK (choose boards) | 보드마다 체크박스가 하나씩 나타났고 두 상자 모두 비어 있었다. 업로드 확인 버튼은 비활성이었다. 선택 없이 창을 닫자 `NU54:E_UPLOAD_CANCELLED`로 끝났다. |

두 온보드 프로브의 쓰기 잠금을 유지하고 실제 창의 표시 상태를 시험기로 읽었다. 두 DK에 펌웨어를 쓰거나 리셋한 횟수는 0회다. NU54VDK 실물은 연결하지 않았다.

## Windows·Ubuntu 설치와 Blink

GitHub Actions에서 각 설치 경로를 별도 가상 머신으로 실행했다. Arduino CLI 1.5.1의 Boards Manager로 macOS에서 검증한 것과 같은 RC1 ZIP을 설치했다.

| 호스트 | 빈 환경에 RC1 설치 | 공개 0.8.0에서 RC1 갱신 | 설치본 Standard Blink |
| --- | --- | --- | --- |
| Windows Server 2025 x64 | 통과 | 통과 | 두 경로 모두 빌드 성공 |
| Ubuntu 24.04 x64 | 통과 | 통과 | 두 경로 모두 빌드 성공 |

네 설치본에서 각각 1,003개 파일이 RC1 ZIP과 일치했고 예제 205개를 찾았다. 갱신 시험에서는 먼저 공개 0.8.0의 파일 999개를 확인했다. `arduino-cli core upgrade nucode:zephyr`를 실행하자 구버전 플랫폼 폴더가 제거되고 사용자 스케치가 보존됐다.

Blink 네 빌드 모두 Flash 81,868바이트와 RAM 29,443바이트를 사용했고 HEX의 SHA-256도 일치했다. Windows·Ubuntu에서는 IDE 화면과 실물 USB 업로드를 시험하지 않았다. [설치 경로별 기록과 ELF·HEX 해시](<../../04_검증 기록/evidence/v0.8.1-rc1-windows-linux-install.json>) · [GitHub Actions 실행](https://github.com/EIDOSDATA/NU54VDK_Arduino_Core/actions/runs/48768260567)

## 후보 재생성

위 소스 커밋의 깨끗한 체크아웃과 해당 보드 서브모듈에서 다음 명령을 실행한다. `--output`에는 체크아웃 밖의 새 경로를 지정한다.

```sh
python3 -B tools/ci/host_native_package.py \
  --source 7edb1be153c7851c2addb13b4ae36deceb23749c \
  --version 0.8.1-rc.1 --output ../nu54-081-rc1
```

`package/`의 인덱스에는 게시 예정 URL이 들어 있다. 로컬 설치 시험에서는 HTTP 미러를 가리키는 인덱스 사본을 사용하고 ZIP과 도구 아카이브의 SHA-256은 그대로 검증한다.
