# Nordic nRF54L15 DK 디버거 검증과 재현

> [정식 0.9.0 설치와 사용법](../../../README.md#빠른-시작) · [현재 디버거 설정](<../../02_빌드 설계/05_업로드와_디버그.md#arduino-ide-2에서-스케치-디버깅>) · 아래는 버전별 시험 기록이다. Windows 한글을 확인한 후보와 정식 ZIP의 SHA-256이 같다.

공개 [RC3](RC3.md)의 소스는 `6d0881d3`이다. Windows·Ubuntu에서 먼저 쓴 로컬 RC3와 공개 ZIP의 SHA-256이 모두 `0509c623823bb1d77e5dd3b090fe73ecd42c513704f30a53584f44612628d79e`다. [공개 자산 원장](<../../04_검증 기록/evidence/m41-v090-rc3-publication.json>)

## 호스트별 결과

시험 대상은 Nordic nRF54L15 DK 한 대(J-Link 끝자리 3094)다. 표의 PC는 해당 빌드에서 `Blink.ino` 86행의 하드웨어 중단점에 멈춘 주소다. 다른 빌드의 합격 기준으로 고정하지 않는다. **NU54VDK 실물 시험은 보류**했다.

| 호스트 | Arduino IDE 기본 디버거 | Open in Ozone | 근거 |
| --- | --- | --- | --- |
| Windows 11 | 공개 RC3, `0x0000BE32` | 동일 ZIP의 로컬 RC3, 3.50a, `0x0000BE32` 두 번 | [기본 디버거](<../../04_검증 기록/evidence/m41-v090-rc3-arduino-debug-windows11.json>) · [Ozone](<../../04_검증 기록/evidence/m41-v090-ozone-launcher-fix-windows11.json>) |
| Ubuntu 26.04.1 LTS | 공개 RC3, `0x0000BE32` | 공개 RC3, 3.52a, `0x0000BE34` | [두 디버거](<../../04_검증 기록/evidence/m41-v090-rc3-debug-ubuntu.json>) |
| macOS 27.2.1 arm64 | 공개 RC3, `0x0000BE32` | 공개 RC3, 3.52a, `0x0000BE34` 두 번 | [두 디버거](<../../04_검증 기록/evidence/m41-v090-rc3-debug-macos.json>) |

세 호스트 모두 기본 디버거에서 변수·호출 스택과 한 줄 실행을 확인했다. Ozone 실행기는 Boards Manager의 Python을 설치 위치에서 직접 실행했다. 각 호스트에서 실행을 재개한 뒤 사용자가 LED0 재점멸을 확인했다. Windows에서는 다른 경로에 복사한 스케치의 중단점이 적중하지 않았다. 업로드에 쓴 원본에서 시험했다.

macOS에서 Ozone과 프로브 소유 프로세스가 종료되고 잠금을 다시 획득해 반환한 뒤에도 Arduino IDE의 **Threads**에는 `(debug_ui=ozone) RUNNING`이 남았다. **Stop**을 누른 뒤에도 표시가 남아 격리 IDE를 종료했다. 표시가 남는 원인은 확인하지 못했다. 이 현상은 관찰 기록만 보존하며 0.9.0 공개를 위한 추가 조사나 재시험은 진행하지 않는다.

## Windows 11에서 0.9.0 후보의 한글 표시 확인

공개 RC3의 `gdbserver`는 빌더의 `main()`을 직접 호출해 표준 출력과 오류를 UTF-8로 설정하는 초기화 코드를 건너뛰었다. 이 Windows PC에서 RC3의 오류 출력은 CP949였다. [수정 소스 `47a0b54e`](https://github.com/EIDOSDATA/NU54VDK_Arduino_Core/commit/47a0b54eac02b99061d90da993b53e522c1c1dde)는 빌더를 `__main__`으로 실행해 일반 빌드와 같은 초기화 절차를 거친다. 후보의 오류 출력은 UTF-8이었다.

Arduino IDE 2.3.11에서 각 설치본의 Blink를 새 경로로 복사해 **Verify**만 했다. 마지막 업로드 ELF와 사본의 디버그 ELF가 다른 상태로 **Start Debugging**을 눌러 3094를 선택했다. Windows에서 GDB가 열어 둔 ELF의 교체가 거부되면 `gdb-server` 탭에 `E_DEBUG_IMAGE`가 표시된다. 공개 RC3에서는 한글이 깨졌고, 후보에서는 보드 선택 안내와 `확인(✓, Verify)`을 포함한 오류 문장이 정상으로 보였다. 표시 확인을 위해 만든 오류다. 이 시험에서는 보드에 다시 업로드하거나 중단점을 재시험하지 않았다. [Windows IDE 한글 표시 검증](<../../04_검증 기록/evidence/m41-v090-47a0b54e-ide-utf8-windows11.json>)

## 격리 프로필에서 재현할 때

Windows에서 IDE 설정만 후보로 바꾸면 빌드는 후보를 쓰고 디버그 버튼은 기본 RC3를 실행할 수 있다. 실제로 첫 실행의 `--platform-root`가 RC3여서 보드 선택을 취소했다. 이 PC에서는 `%LOCALAPPDATA%\Arduino15\arduino-cli.yaml`이 없었다. 그 경로에 `%USERPROFILE%\.arduinoIDE\arduino-cli.yaml`과 같은 후보 설정을 임시로 두고 `core list`와 `debug -I`로 확인했다. 재시도에서는 실행 중인 Python 경로와 `--platform-root`가 모두 후보 설치 폴더를 가리켰다. 시험 뒤 기존 설정을 복원했다.

Mac의 첫 Start Debugging에서 `Unknown FQBN: unknown package nucode`가 표시됐다. 같은 격리 HOME에서 내장 CLI의 `core list`와 `debug -I`를 실행해 보드 패키지를 찾지 못하는 것을 확인했다. 격리 HOME 안의 `Library/Arduino15/arduino-cli.yaml`을 해당 프로필의 `.arduinoIDE/arduino-cli.yaml`에 연결해 해결했다. 재시험에는 업로드 때 만든 ELF를 그대로 썼다.

## 실기 절차

기존 결과를 재현할 때만 [RC3 설치 및 디버깅 순서](RC3.md#nordic-nrf54l15-dk에서-확인한-범위)를 따른다. 시험 기록에는 사용한 패키지·소스·ZIP 해시, OS와 도구 버전, 보드 식별 정보의 일부, HEX와 ELF 해시, 첫 오류와 재시도 결과를 남긴다.

1. 업로드에 사용한 원본 스케치를 열고 디버그 세션 간에는 업로드한 ELF를 그대로 사용한다. 다른 디버거를 열기 전에 현재 세션을 종료한다.
2. 실제 실행기의 Python과 `--platform-root` 경로를 확인한다. 중단점에서 멈춘 파일·줄·PC를 기록하고 기본 디버거에서는 변수와 호출 스택도 확인한다.
3. 중단점을 지우고 실행을 재개한다. LED0 재점멸은 직접 관찰한 경우에만 기록한다. 디버거 종료와 프로브 잠금 반환을 별도로 확인한다.

## 기존 공개 RC2 및 Mac 기준선

| 환경 | Ozone 실물 결과 |
| --- | --- |
| macOS · Nordic DK | 같은 제품 소스의 정식 번호 후보에서 통과. [Mac 실기 기록](<../../04_검증 기록/evidence/m41-v090-ozone-fixed-runtime.json>) |
| Windows 11 · Nordic DK | RC2 기본 런처는 `_socket` 오류로 종료. 디버거 Python 경로를 임시로 바꿔 Ozone 3.50a 연결·하드웨어 중단점·재개를 확인. 사용자 LED0 점멸 확인 및 Ozone 종료 확인. [Windows 11 실기 원장](<../../04_검증 기록/evidence/m41-v090-ozone-windows11-runtime.json>) |
| Ubuntu 26.04.1 LTS · 같은 Nordic DK | 첫 업로드는 잠금 디렉터리 권한 오류로 중단됐다. 권한을 고친 뒤 Blink를 한 번 업로드했다. 기본 실행은 SDK Python의 `libpython3.12.so.1.0` 로딩 오류로 종료됐고, 임시 Python 실행기로 창을 연 Ozone 3.40i는 대상 연결에 실패했다. Ozone 3.52a에서는 같은 ELF로 연결해 86행의 하드웨어 중단점(PC `0x0000BE34`)과 재개를 확인했다. 사용자가 LED0 점멸을 확인한 뒤 Ozone을 종료했다. [Ubuntu 실기 원장](<../../04_검증 기록/evidence/m41-v090-ozone-ubuntu-runtime.json>) |

Ubuntu에서 공개 전 같은 ZIP으로 확인한 결과는 [실행기 수정본 기록](<../../04_검증 기록/evidence/m41-v090-ozone-launcher-fix-ubuntu.json>)에 있다. [보드별 지원표](SUPPORT_MATRIX.md) · [RC3 설치](RC3.md)
