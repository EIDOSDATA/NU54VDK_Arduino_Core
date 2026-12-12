# Windows 11 → Ubuntu에서 Open in Ozone 확인하기

**합격 기준은 Arduino IDE의 디버그 버튼으로 실제 Ozone이 열리고, Blink의 하드웨어 중단점에서 멈춘 뒤 실행을 재개하면 LED0가 다시 점멸하는 것이다.** Windows 11에서 먼저 수행하고 같은 Nordic nRF54L15 DK를 Ubuntu로 옮긴다. 각 PC에서 Blink를 한 번 업로드하면 그 PC의 코어가 ELF와 업로드 기록을 자동으로 보관한다. 시험용 DK 한 대와 데이터 USB 케이블이면 된다.

## 새 PC의 Codex에 붙여 넣기

> 현재 PC에서 공개 0.9.0-rc.2의 Open in Ozone을 실기로 검증해. Arduino Boards Manager에 아래 RC2 URL을 추가하고 시험용 Nordic nRF54L15 DK 한 대에 이 PC에서 Standard Blink를 빌드·업로드해. Tools → Debugger → Open in Ozone을 선택하고 Start Debugging을 눌러 실제 Ozone 창이 열리는지, Blink 하드웨어 중단점에서 멈추는지 확인해. 중단점을 지우고 재개한 뒤 LED0가 다시 점멸하는지 나에게 물어봐. 결과를 Dev-0.9.0에 커밋·푸시해. Windows가 끝나면 Ozone을 종료하고 Ubuntu로 보드를 옮길 때 알려줘. Ubuntu에서 같은 절차를 반복해. 정식 공개는 별도 승인이다.

```text
https://github.com/EIDOSDATA/NU54VDK_Arduino_Core/releases/download/v0.9.0-rc.2/package_nucode_nu54dk_rc_index.json
```

## 각 PC에서 확인할 세 단계

1. **설치·업로드.** 해당 OS용 Arduino IDE 2, Ozone과 J-Link Software Pack을 준비한다. 위 주소로 **NUCODE NU54VDK Zephyr Boards 0.9.0-rc.2**를 설치한다. 설치본의 **Blink**를 열고 **Board → NU54VDK (nRF54L15, Zephyr)**, **Feature set → Standard peripherals**, **Upload probe → Nordic DK onboard J-Link (one DK / selected port)**를 골라 시험용 보드에 업로드한다. LED0가 점멸하는지 본다. [Arduino IDE](https://www.arduino.cc/en/software/) · [SEGGER 설치 파일](https://www.segger.com/downloads/jlink/) · [RC2 설치 안내](RC2.md)
2. **Ozone 열기·중단.** **Tools → Debugger → Open in Ozone**을 선택하고 Arduino 툴바의 **Start Debugging**을 누른다. DK 한 대면 자동 선택된다. 두 대 이상이면 방금 Blink를 올린 보드를 고른다. 실제 Ozone 창에서 `Blink.ino`의 `writeBuiltinLed(bool)`에 하드웨어 중단점을 걸고 실행해 그 줄에서 멈추는지 확인한다. [디버거 메뉴와 사용법](<../../02_빌드 설계/05_업로드와_디버그.md#ozone에서-열기>)
3. **재개·기록.** 중단점을 지우고 **Continue**를 누른다. 사용자가 시험 보드의 LED0 재점멸을 확인하면 OS·IDE·Ozone 버전과 창 열림·중단점·재개·LED 관측을 기록한다. 실패하면 첫 오류와 재시험 결과를 남긴다. Windows 결과를 저장하고 Ozone을 종료한 뒤에 보드를 Ubuntu로 옮긴다.

| 환경 | Ozone 실물 결과 |
| --- | --- |
| macOS · Nordic DK | 같은 제품 소스의 정식 번호 후보에서 통과. [Mac 실기 기록](<../../04_검증 기록/evidence/m41-v090-ozone-fixed-runtime.json>) |
| Windows 11 · Nordic DK | RC2 기본 런처는 `_socket` 오류로 종료. 디버거 Python 경로를 임시로 바꿔 Ozone 3.50a 연결·하드웨어 중단점·재개를 확인. 사용자 LED0 점멸 확인 및 Ozone 종료 확인. [Windows 11 실기 원장](<../../04_검증 기록/evidence/m41-v090-ozone-windows11-runtime.json>) |
| Ubuntu 26.04.1 LTS · 같은 Nordic DK | 첫 업로드는 잠금 디렉터리 권한 오류로 중단됐다. 권한을 고친 뒤 Blink를 한 번 업로드했다. 기본 실행은 SDK Python의 `libpython3.12.so.1.0` 로딩 오류로 종료됐고, 임시 Python 실행기로 창을 연 Ozone 3.40i는 대상 연결에 실패했다. Ozone 3.52a에서는 같은 ELF로 연결해 86행의 하드웨어 중단점(PC `0x0000BE34`)과 재개를 확인했다. 사용자가 LED0 점멸을 확인한 뒤 Ozone을 종료했다. [Ubuntu 실기 원장](<../../04_검증 기록/evidence/m41-v090-ozone-ubuntu-runtime.json>) |

공개 RC2의 각 PC 결과는 `Dev-0.9.0`의 `00_Docs/04_검증 기록/evidence/m41-v090-ozone-windows11-runtime.json` 또는 `m41-v090-ozone-ubuntu-runtime.json`에 기록한다. 두 호스트에서 실제로 확인한 항목만 이 표와 지원표에 반영한다. [보드별 지원표](SUPPORT_MATRIX.md)

## Ozone 실행기 수정본 실기

`6d0881d3`에서 생성한 로컬 후보 `0.9.0-rc.3`을 Ubuntu와 Windows에서 동일한 ZIP으로 설치했다. Ubuntu에서는 Boards Manager의 `bin/python3.12`를 직접 실행해 Ozone 3.52a의 중단점과 재개를 확인했다. [Ubuntu 수정본 실기 원장](<../../04_검증 기록/evidence/m41-v090-ozone-launcher-fix-ubuntu.json>)

**Windows 11 · 로컬 `0.9.0-rc.3` · PASS.** 첫 **Start Debugging**에서 Arduino가 Boards Manager의 `python.exe`를 직접 실행해 Ozone 3.50a를 열었다. Standard Blink를 한 번 업로드하고 같은 세션에서 `Blink.ino` 86행 `writeBuiltinLed(bool)`의 하드웨어 중단점에 두 번 멈췄다. 두 번 모두 PC는 `0x0000BE32`였다. 매번 중단점을 지우고 **Continue**로 재개했다. 두 번째 재개 후 사용자가 LED0 재점멸을 육안으로 확인했다. Ozone을 종료하고 프로브 잠금이 풀린 것을 확인했다. [Windows 11 수정본 실기 원장](<../../04_검증 기록/evidence/m41-v090-ozone-launcher-fix-windows11.json>)
