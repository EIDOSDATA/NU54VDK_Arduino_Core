# 0.9.0-rc.3 프리릴리스

Windows와 Ubuntu에서 Arduino IDE의 **Start Debugging**을 누르면 Boards Manager에 설치된 `nu54-python`을 직접 실행한다. RC2에서 발생한 Windows의 `_socket` 오류와 Ubuntu의 `libpython3.12.so.1.0` 로딩 오류를 수정했다. [제품 소스 `6d0881d3`](https://github.com/EIDOSDATA/NU54VDK_Arduino_Core/commit/6d0881d3809efe6fbed01ab24db834fa4f1ab695)

## Boards Manager 설치

1. Arduino IDE의 **Preferences → Additional Boards Manager URLs**에 아래 주소를 등록한다. RC2 주소가 있으면 RC3 주소로 교체한다. 다른 패키지 주소는 유지한다.
2. **Boards Manager → NUCODE NU54VDK Zephyr Boards**에서 **0.9.0-rc.3**을 선택해 설치한다.

```text
https://github.com/EIDOSDATA/NU54VDK_Arduino_Core/releases/download/v0.9.0-rc.3/package_nucode_nu54dk_rc_index.json
```

## Nordic nRF54L15 DK에서 확인한 범위

보드 메뉴는 **NU54VDK (nRF54L15, Zephyr)**, Feature set은 **Standard peripherals**, Upload probe는 **Nordic DK onboard J-Link (one DK / selected port)**다. 설치본의 Blink를 검증하고 대상 DK에 한 번 업로드한다. 여러 DK가 연결돼 있다면 포트가 어느 보드의 것인지 확인한다.

- **Arduino IDE (default)**에서 업로드한 원본 `Blink.ino`의 `writeBuiltinLed(bool)` 안 `digitalWrite(...)` 줄(86행)에 중단점을 설정한다. **Start Debugging**으로 해당 보드를 선택하고 **Continue**로 중단점까지 실행한다.
- **Open in Ozone**은 별도 설치한 Ozone에서 같은 업로드 ELF를 연다. 기본 디버거를 종료하고 **Tools → Debugger → Open in Ozone**을 고른 뒤 **Start Debugging**을 누른다. 시험이 끝나면 Ozone을 닫는다.
- **Windows 11에서 한글이 깨지면** `gdb-server` 탭의 오류 코드를 확인한다. `E_DEBUG_IMAGE`와 `Verify`가 함께 보이고 ELF가 사용 중이면 세션을 종료하고 원본에서 **Verify → Start Debugging**을 실행한다. 공개 RC3의 한글 출력 문제는 [미공개 0.9.0 후보](README.md)에서 수정했다.

Windows 11의 기본 디버거는 공개 RC3에서, Ozone은 공개 ZIP과 해시가 같은 로컬 RC3에서 확인했다. Ubuntu와 macOS는 공개 RC3에서 두 디버거를 모두 확인했다. NU54VDK 실물 시험은 보류했다. [운영체제별 실기](OZONE_HOST_HANDOFF.md) · [설치·문제 해결](<../../02_빌드 설계/05_업로드와_디버그.md#arduino-ide-2에서-스케치-디버깅>)

## 정식 지원판으로 돌아가기

추가 URL 목록에서 RC 주소를 제거하고 [정식 인덱스](../../../README.md#빠른-시작)를 등록한다. Boards Manager에서 `0.8.1`을 선택해 설치한 뒤 카드의 설치 버전을 확인한다. 0.8.1에서는 IDE 디버거 메뉴를 제공하지 않는다.

## 공개 파일 대조

| RC3 자산 | SHA-256 |
| --- | --- |
| 코어 ZIP | `0509c623823bb1d77e5dd3b090fe73ecd42c513704f30a53584f44612628d79e` |
| Boards Manager RC 인덱스 | `74f160076614a96e70a1cde3b66bff2bde2bcdbcc898cad58647e1bef32b1feb` |
| 릴리스 매니페스트 | `7439cffd26cebd119634dc90eb65b7667a617d7120b06ded279bcc25695e2ce6` |

공개 안정판은 0.8.1이다. 0.9.0 정식 공개는 별도 승인 후 진행한다.
