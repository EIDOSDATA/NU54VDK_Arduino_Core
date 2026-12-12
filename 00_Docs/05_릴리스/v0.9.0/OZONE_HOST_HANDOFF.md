# 공개 RC3 디버깅 확인 · Nordic nRF54L15 DK

공개 [0.9.0-rc.3](RC3.md)의 제품 소스는 `6d0881d3809efe6fbed01ab24db834fa4f1ab695`다. Windows와 Ubuntu 실기에 사용한 로컬 ZIP과 공개 ZIP의 SHA-256은 `0509c623823bb1d77e5dd3b090fe73ecd42c513704f30a53584f44612628d79e`로 같다. [패키지 원장](<../../04_검증 기록/evidence/m41-v090-rc3-package.json>) · [공개 자산 확인](<../../04_검증 기록/evidence/m41-v090-rc3-publication.json>)

Windows 11의 공개 RC3는 신규 설치와 세 갱신 경로를 통과했다. 기본 디버거는 **마지막 업로드에 사용한 스케치 원본**에서 중단점을 확인했다. 내용이 같은 다른 폴더의 사본에 설정한 중단점은 적중하지 않았다. `gdb-server`의 한글 출력 수정은 `47a0b54e`부터 적용되며 공개 RC3에는 없다. [Windows 설치·갱신](<../../04_검증 기록/evidence/m41-v090-rc3-public-install-windows11.json>) · [IDE 실기](<../../04_검증 기록/evidence/m41-v090-rc3-arduino-debug-windows11.json>) · [한글 출력 수정 검증](<../../04_검증 기록/evidence/m41-v090-debug-console-utf8-windows11.json>)

## Ubuntu와 macOS의 공개 RC3 실기 결과

- **Ubuntu 26.04.1 LTS · PASS.** 공개 인덱스에서 RC3를 신규 설치하고 Standard Blink를 Nordic DK(3094)에 한 번 업로드했다. Arduino IDE 기본 디버거에서 86행 하드웨어 중단점(PC `0x0000BE32`), 변수·호출 스택, Step Over와 재개를 확인했다. 같은 ELF를 Ozone 3.52a에서 열어 86행 중단점(PC `0x0000BE34`)부터 실행을 재개했고 사용자가 LED0 재점멸을 확인했다. 두 디버거는 Boards Manager Python을 설치 위치에서 직접 실행했고, 종료 후 각각 프로브 잠금 반환을 확인했다. [Ubuntu 공개 RC3 실기](<../../04_검증 기록/evidence/m41-v090-rc3-debug-ubuntu.json>)
- **macOS 27.2.1 arm64 · PASS.** Nordic DK(3094)에 Standard Blink를 한 번 업로드했다. Arduino IDE 2.3.11은 원본 86행에서 `high=true`와 PC `0x0000BE32`를 표시했다. Step Over 후 `digitalWrite`(PC `0x0000F10E`)에서 재개했다. Ozone 3.52a는 같은 ELF의 86행에 두 번 멈췄고 두 번 모두 PC는 `0x0000BE34`였다. 두 번째 Continue 후 사용자가 LED0 재점멸을 확인했다. 두 디버거 모두 Boards Manager Python을 직접 실행했고 종료 후 프로브 잠금을 반환했다. [macOS 공개 RC3 실기](<../../04_검증 기록/evidence/m41-v090-rc3-debug-macos.json>)

macOS에서 Ozone과 프로브 소유 프로세스가 종료되고 잠금을 다시 획득해 반환한 뒤에도 Arduino IDE의 **Threads**에는 `(debug_ui=ozone) RUNNING`이 남았다. **Stop**을 누른 뒤에도 표시가 남아 격리 IDE를 종료했다. 표시가 남는 원인은 확인하지 못했다. 이 현상은 관찰 기록만 보존하며 0.9.0 공개를 위한 추가 조사나 재시험은 진행하지 않는다.
- **NU54VDK 실물 검증은 보류**한다. Arduino 메뉴의 보드 이름은 두 보드가 공유한다. 실제 대상은 시험용 Nordic nRF54L15 DK 한 대다.

## Windows 11에서 0.9.0 후보의 한글 표시 확인

Arduino IDE 2.3.11에서 각 설치본의 Blink를 새 경로로 복사해 **Verify**만 했다. 마지막 업로드 ELF와 사본의 디버그 ELF가 다른 상태로 **Start Debugging**을 눌러 3094를 선택했다. Windows에서 GDB가 열어 둔 ELF의 교체가 거부되면 `gdb-server` 탭에 `E_DEBUG_IMAGE`가 표시된다. 공개 RC3에서는 한글이 깨졌고, 후보에서는 보드 선택 안내와 `확인(✓, Verify)`을 포함한 오류 문장이 정상으로 보였다. 이 시험은 안내를 확인하고 종료했다. [Windows IDE 한글 표시 검증](<../../04_검증 기록/evidence/m41-v090-47a0b54e-ide-utf8-windows11.json>)

## 격리 프로필에서 재현할 때

Windows에서 IDE 설정만 후보로 바꾸면 빌드는 후보를 쓰고 디버그 버튼은 기본 RC3를 실행할 수 있다. 실제로 첫 실행의 `--platform-root`가 RC3여서 보드 선택을 취소했다. 이 PC에서는 `%LOCALAPPDATA%\Arduino15\arduino-cli.yaml`이 없었다. 그 경로에 `%USERPROFILE%\.arduinoIDE\arduino-cli.yaml`과 같은 후보 설정을 임시로 두고 `core list`와 `debug -I`로 확인했다. 재시도에서는 실행 중인 Python 경로와 `--platform-root`가 모두 후보 설치 폴더를 가리켰다. 시험 뒤 기존 설정을 복원했다.

Mac의 첫 Start Debugging에서 `Unknown FQBN: unknown package nucode`가 표시됐다. 같은 격리 HOME에서 내장 CLI의 `core list`와 `debug -I`를 실행해 보드 패키지를 찾지 못하는 것을 확인했다. 격리 HOME 안의 `Library/Arduino15/arduino-cli.yaml`을 해당 프로필의 `.arduinoIDE/arduino-cli.yaml`에 연결해 해결했다. 재시험에는 업로드 때 만든 ELF를 그대로 썼다.

## 각 PC의 Codex에 붙여 넣기

> EIDOSDATA/NU54VDK_Arduino_Core의 Dev-0.9.0 최신 인계와 RC3 원장을 읽고, 이 PC에서 아래 공개 RC3를 격리 설치해. 코어 ZIP과 매니페스트의 소스를 대조하고 Nordic nRF54L15 DK(J-Link 끝자리 3094)에서만 Standard Blink를 한 번 빌드·업로드해. Arduino IDE 기본 디버거와 Open in Ozone을 하나씩 시험해. 임시 Python 설정 없이 실제 실행 경로, Blink.ino 86행 하드웨어 중단점, PC, 재개를 기록해. 재개 후 LED0 육안 확인을 나에게 요청해. 아래 절차대로 세션 종료와 프로브 반환까지 확인하고 첫 오류와 재시험도 기록해. 이 PC의 결과와 지원표·인계를 Dev-0.9.0에 커밋·푸시해. NU54VDK 실물 검증은 보류하고 정식 공개는 진행하지 마.

```text
https://github.com/EIDOSDATA/NU54VDK_Arduino_Core/releases/download/v0.9.0-rc.3/package_nucode_nu54dk_rc_index.json
```

## 실기 절차

1. **설치와 업로드**
   RC2 주소가 있으면 RC3 주소로 바꾼다. **NUCODE NU54VDK Zephyr Boards 0.9.0-rc.3**의 Blink 예제를 열고 **Board → NU54VDK (nRF54L15, Zephyr)**, **Feature set → Standard peripherals**, **Upload probe → Nordic DK onboard J-Link (one DK / selected port)**를 선택한다. 이 PC에서 업로드한 ELF와 HEX 해시를 기록한다. 재시험에는 같은 ELF를 사용한다.
2. **기본 디버거**
   **Tools → Debugger → Arduino IDE (default)**에서 **Start Debugging**을 누른다. `Blink.ino`의 `writeBuiltinLed(bool)` 86행에서 정지하면 PC, 변수, 호출 스택과 한 줄 실행을 확인한다. 중단점을 지운 뒤 실행을 재개하고 디버거를 종료한다.
3. **Ozone**
   **Tools → Debugger → Open in Ozone**에서 **Start Debugging**을 누른다. Boards Manager Python의 실제 경로와 Ozone 창이 열리는지 확인한다. 같은 중단점에 정지하면 PC를 기록하고 중단점을 지운 뒤 **Continue**를 누른다. 사용자가 LED0 재점멸을 확인하면 Ozone을 닫고 프로브 잠금 반환을 확인한다.
4. **결과**
   OS·Arduino IDE·Ozone 버전, 공개 ZIP·소스·보드, 실제 관찰과 실패·재시험을 호스트별로 기록한다. 기존 로컬 시험과 RC2 기록을 보존한다. [디버거 사용법](<../../02_빌드 설계/05_업로드와_디버그.md#ozone에서-열기>)

## 기존 공개 RC2 및 Mac 기준선

| 환경 | Ozone 실물 결과 |
| --- | --- |
| macOS · Nordic DK | 같은 제품 소스의 정식 번호 후보에서 통과. [Mac 실기 기록](<../../04_검증 기록/evidence/m41-v090-ozone-fixed-runtime.json>) |
| Windows 11 · Nordic DK | RC2 기본 런처는 `_socket` 오류로 종료. 디버거 Python 경로를 임시로 바꿔 Ozone 3.50a 연결·하드웨어 중단점·재개를 확인. 사용자 LED0 점멸 확인 및 Ozone 종료 확인. [Windows 11 실기 원장](<../../04_검증 기록/evidence/m41-v090-ozone-windows11-runtime.json>) |
| Ubuntu 26.04.1 LTS · 같은 Nordic DK | 첫 업로드는 잠금 디렉터리 권한 오류로 중단됐다. 권한을 고친 뒤 Blink를 한 번 업로드했다. 기본 실행은 SDK Python의 `libpython3.12.so.1.0` 로딩 오류로 종료됐고, 임시 Python 실행기로 창을 연 Ozone 3.40i는 대상 연결에 실패했다. Ozone 3.52a에서는 같은 ELF로 연결해 86행의 하드웨어 중단점(PC `0x0000BE34`)과 재개를 확인했다. 사용자가 LED0 점멸을 확인한 뒤 Ozone을 종료했다. [Ubuntu 실기 원장](<../../04_검증 기록/evidence/m41-v090-ozone-ubuntu-runtime.json>) |

공개 RC2의 각 PC 결과는 `Dev-0.9.0`의 `00_Docs/04_검증 기록/evidence/m41-v090-ozone-windows11-runtime.json` 또는 `m41-v090-ozone-ubuntu-runtime.json`에 기록한다. 두 호스트에서 실제로 확인한 항목만 이 표와 지원표에 반영한다. [보드별 지원표](SUPPORT_MATRIX.md)

## Ozone 실행기 수정본 실기

`6d0881d3`에서 생성한 로컬 후보 `0.9.0-rc.3`을 Ubuntu와 Windows에서 동일한 ZIP으로 설치했다. Ubuntu에서는 Boards Manager의 `bin/python3.12`를 직접 실행해 Ozone 3.52a의 중단점과 재개를 확인했다. [Ubuntu 수정본 실기 원장](<../../04_검증 기록/evidence/m41-v090-ozone-launcher-fix-ubuntu.json>)

**Windows 11 · 로컬 `0.9.0-rc.3` · PASS.** 첫 **Start Debugging**에서 Arduino가 Boards Manager의 `python.exe`를 직접 실행해 Ozone 3.50a를 열었다. Standard Blink를 한 번 업로드하고 같은 세션에서 `Blink.ino` 86행 `writeBuiltinLed(bool)`의 하드웨어 중단점에 두 번 멈췄다. 두 번 모두 PC는 `0x0000BE32`였다. 매번 중단점을 지우고 **Continue**로 재개했다. 두 번째 재개 후 사용자가 LED0 재점멸을 육안으로 확인했다. Ozone을 종료하고 프로브 잠금이 풀린 것을 확인했다. [Windows 11 수정본 실기 원장](<../../04_검증 기록/evidence/m41-v090-ozone-launcher-fix-windows11.json>)
