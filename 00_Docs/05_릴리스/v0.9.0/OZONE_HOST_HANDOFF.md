# Windows 11 → Ubuntu에서 Ozone 실기 이어가기

같은 Nordic nRF54L15 DK의 기존 Blink를 유지한 채 Windows 11 x64, 이어 Ubuntu x86_64 데스크톱에서 **Arduino IDE → Open in Ozone → 하드웨어 중단점 → 재개 → LED0**를 확인한다. 각 호스트에서 직접 USB를 연결한다. 보드 두 대 중 **Blink 시험 보드**를 골라야 별칭 선택 창도 검증할 수 있다. 단독 연결은 자동 선택으로 기록한다.

| 환경 | 이 후보에서 확인한 범위 | 현장 결과 |
| --- | --- | --- |
| Apple Silicon Mac · Ozone 3.52a | 두 DK에서 별칭 선택, 실행 중인 Blink 연결, 하드웨어 중단점·재개·LED0 육안 및 GPIO 확인 | [PASS](<../../04_검증 기록/evidence/m41-v090-ozone-fixed-runtime.json>) |
| Windows 11 x64 | 첫 번째 현장 시험. Windows Server 2025 CI에서는 후보 설치·빌드를 확인했다. | NOT RUN |
| Ubuntu x86_64 데스크톱 | Windows에서 보드를 인계받아 수행한다. Ubuntu 24.04 CI에서는 후보 설치·빌드를 확인했다. | NOT RUN |

## 옮길 파일과 프로그램

현장 담당자에게 비공개 인계 ZIP `NU54-Ozone-0.9.0-Windows-Ubuntu.zip`을 전달한다. 두 PC에서 각각 로컬 폴더에 풀고 최상위 `START-HERE.md`를 연다. 이 파일에 실제 포함된 명령과 두 OS용 시작 메시지가 있다. Windows 시험을 마치면 같은 ZIP을 Ubuntu에서 사용한다.

| 입력 | 고정값 또는 용도 |
| --- | --- |
| 현장 전달 ZIP SHA-256 · 크기 | `03e2e4d2844bd40d59b7d37b0980e02f4a413813feb713f627937ec32ad0d9ad` · 64,227,232 B |
| 개발 브랜치 · 제품 소스 | `Dev-0.9.0` · `bd7805c04828bf5862070217ce109ea82cf72be3` |
| 후보 ZIP SHA-256 | `04aae706658669add0939258e4a50c608daf17c8d2ac3d7a0d1b4c44f066b03d` |
| 원본 후보 인덱스 SHA-256 | `7e29b0da90e5e5b94caecbab08bd9ae79b7ceca08184b9a902d77e7a87990ddd` |
| 마지막 업로드 Blink ELF SHA-256 | `bb5b317a9e62b0191d749ae504aff3c28c0b2854d66bb7924230e459575619c1` |
| 같은 업로드의 HEX SHA-256 | `d1c4bba331d3ead05cfd38741dc3cac6c33c74de5918e279132a0d78a7cf693d` |

ZIP에는 후보 코어와 OS별 초기 Python 도구, 설치용 로컬 인덱스 서버, 실제 Blink 보드의 업로드 영수증·ELF와 별칭 복원 도구, 현장 증거 도구가 들어 있다. 업로드 기록은 원래 Mac에 보관돼 있으므로 새 PC에서 명시적으로 복원해야 한다. 전달 파일은 시험 PC에만 보관한다. Git에는 식별 정보를 가린 관측 결과를 담는다. 후보의 기준 해시와 Mac 실측은 이전 커밋에도 남아 있다. [후보 자산 원장](<../../04_검증 기록/evidence/m41-v090-final-package.json>) · [Mac 기준 커밋](https://github.com/EIDOSDATA/NU54VDK_Arduino_Core/commit/8d021e7c5f683b72fd02078e15750cebe481f8b5)

각 PC에서 Arduino IDE 2, 해당 OS용 SEGGER Ozone과 J-Link Software and Documentation Pack을 준비한다. Mac 비교 기준은 Arduino IDE 2.3.11과 Ozone 3.52a다. 설치한 실제 버전을 결과에 쓴다. NCS 3.4.2 툴체인 번들은 Windows `5f5ef0cea0`, Ubuntu `197d1ad490`이다. 새 PC에서 SDK·툴체인을 처음 설치할 때는 네트워크와 로컬 저장 공간이 필요할 수 있다. [Arduino IDE 설치](https://www.arduino.cc/en/software/) · [SEGGER 다운로드](https://www.segger.com/downloads/jlink/) · [고정 SDK 설치 입력](../../../tools/nu54-prerequisites/platform-pins-3.4.2.json) · [Ozone 설치와 사용 조건](<../../02_빌드 설계/05_업로드와_디버그.md#ozone에서-열기>)

## 각 PC에서 실행할 순서

1. 두 DK를 데이터 USB 케이블로 연결한다. Windows에서는 장치 관리자에서 J-Link·COM 포트를 확인한다. Ubuntu에서는 네이티브 데스크톱에 로그인한 일반 사용자에게 J-Link USB 접근 권한이 있는지 확인한다.
2. 인계 ZIP의 로컬 서버가 알려 준 URL을 Arduino IDE의 **Additional Boards Manager URLs**에 추가한다. **Boards Manager → NUCODE NU54VDK Zephyr Boards → 0.9.0**을 설치하고, 설치 폴더를 인계 도구로 확인한다. 예전에 설치한 다른 0.9.0 후보도 같은 번호를 사용하므로 ZIP과 설치 파일의 일치가 판별 기준이다. 설치 시험용 사용자 계정을 쓰면 평소 Arduino 환경을 그대로 둘 수 있다.
3. 인계 도구로 연결한 시험 보드와 저장된 영수증·ELF를 대조하고 별칭을 복원한다. 이미 다른 업로드 기록이 있다면 첫 오류와 기존 기록을 보존하고 보드가 맞는지 확인한다.
4. 설치본의 **File → Examples → NUCODE NU54VDK → Blink**를 연다. **Board → NU54VDK (nRF54L15, Zephyr)**, **Feature set → Standard peripherals**, **Upload probe → Nordic DK onboard J-Link (one DK / selected port)**, **Debugger → Open in Ozone**을 고른다. **Verify(✓)**로 해당 PC의 빌드 경로를 준비하고 **Start Debugging**을 누른다. 창에서 **Blink 시험 보드**를 고른다. 이 절차의 펌웨어 쓰기 횟수는 0회다.
5. Ozone이 연 프로젝트와 `uploaded.elf`를 세션 중에 확인한다. 직접 연 프로젝트나 새 PC에서 빌드한 ELF로 대체하면 Arduino 실행 경로와 마지막 업로드 ELF를 검증할 수 없다. 원래 Mac의 소스 경로를 찾지 못하면 Disassembly에서 아래 주소를 사용하고 소스 표시 상태를 따로 적는다. 프로젝트 수정·다시 쓰기·리셋을 제안하는 창에서는 멈추고 메시지를 기록한다. Zephyr 스레드 표시 경고 186만 나오면 수정 사항을 적용하지 않고 **Continue**할 수 있다.
6. `writeBuiltinLed(bool)` 진입점 `0x0000BE32`에 **하드웨어** 중단점을 건다. 실행해 멈추면 실제 PC, 대상 메모리의 첫 4바이트 `01 46 00 20`, 사용한 ELF를 대조한다. 중단점을 **제거한 뒤 Continue**한다. 보드 앞의 작업자가 해당 DK의 **LED0**가 약 250 ms마다 전환되는지 확인한다. 육안 확인과 GPIO 계측은 따로 기록한다. [Ozone 명령·중단점 설명서](https://www.segger.com/downloads/jlink/UM08025)
7. CPU가 실행 중인 상태에서 디버거를 분리하고 Ozone을 종료한다. Windows 결과를 보존하고 J-Link를 해제한 뒤 두 DK를 Ubuntu로 옮긴다. Ubuntu에서 같은 절차를 반복한다. 별칭 선택, 접속, 중단점, 재개, LED0 중 실패한 항목이 있으면 첫 오류와 재시도 결과를 보존한다.

## 브랜치에 남길 결과

각 호스트의 실제 관측을 `00_Docs/04_검증 기록/evidence/m41-v090-ozone-windows11-runtime.json` 또는 `m41-v090-ozone-ubuntu-runtime.json`으로 기록한다. 위 표와 지원표에 실제 시험한 범위를 반영하고 `Dev-0.9.0`에 커밋·푸시해 원격 SHA를 확인한다. 공개 문서나 캡처에서는 원시 J-Link 일련번호, USB 식별자와 개인 경로를 가린다. [보드별 지원표](SUPPORT_MATRIX.md) · [M41 인계](../../TODO_v0.9.0.md)

필수 기록은 OS 버전·빌드·아키텍처, IDE/Ozone/J-Link 버전, 설치한 코어·ELF 해시, 연결한 보드 수와 선택 방법, 대상 프로브 해시, 실제 PC·명령 바이트, 중단점 제거·실행 재개와 LED0 관측, 재플래싱·프로젝트 수동 수정 횟수, 첫 오류·재시도다. Windows와 Ubuntu에서 직접 관측한 항목만 각각 PASS로 바꾼다. 정식 공개는 별도 승인 대상이다.
