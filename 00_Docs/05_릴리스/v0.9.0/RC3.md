# 0.9.0-rc.3 프리릴리스

Windows와 Ubuntu에서 Arduino IDE의 **Start Debugging**을 누르면 Boards Manager에 설치된 `nu54-python`을 직접 실행한다. RC2에서 발생한 Windows의 `_socket` 오류와 Ubuntu의 `libpython3.12.so.1.0` 로딩 오류를 수정했다. [제품 소스 `6d0881d3`](https://github.com/EIDOSDATA/NU54VDK_Arduino_Core/commit/6d0881d3809efe6fbed01ab24db834fa4f1ab695)

## Boards Manager 설치

1. Arduino IDE의 **Preferences → Additional Boards Manager URLs**에 아래 주소를 등록한다. RC2 주소가 있으면 RC3 주소로 교체한다. 다른 패키지 주소는 유지한다.
2. **Boards Manager → NUCODE NU54VDK Zephyr Boards**에서 **0.9.0-rc.3**을 선택해 설치한다.

```text
https://github.com/EIDOSDATA/NU54VDK_Arduino_Core/releases/download/v0.9.0-rc.3/package_nucode_nu54dk_rc_index.json
```

## Nordic nRF54L15 DK에서 확인한 범위

이 ZIP으로 Windows 11과 Ubuntu 26.04.1 LTS에 각각 시험 설치했다. 두 환경에서 임시 Python 설정 없이 Ozone을 열고 Standard Blink의 `writeBuiltinLed(bool)` 86행에 하드웨어 중단점을 걸어 정지와 재개를 확인했다. Windows에서는 두 번째 재개 후 LED0 재점멸도 육안으로 확인했다. [Windows 11 기록](https://github.com/EIDOSDATA/NU54VDK_Arduino_Core/blob/c0fd6541b890905b3f1a47b924bc4913c09ae43f/00_Docs/04_검증%20기록/evidence/m41-v090-ozone-launcher-fix-windows11.json) · [Ubuntu 기록](https://github.com/EIDOSDATA/NU54VDK_Arduino_Core/blob/7afd8f1b77546234ac51f03161fa354f41c54b7e/00_Docs/04_검증%20기록/evidence/m41-v090-ozone-launcher-fix-ubuntu.json)

기본 디버거는 Arduino IDE다. Ozone은 별도로 설치한 뒤 **Tools → Debugger → Open in Ozone**으로 선택한다. NU54VDK 실물 보드의 디버깅 검증은 보류했다.

| RC3 자산 | SHA-256 |
| --- | --- |
| 코어 ZIP | `0509c623823bb1d77e5dd3b090fe73ecd42c513704f30a53584f44612628d79e` |
| Boards Manager RC 인덱스 | `74f160076614a96e70a1cde3b66bff2bde2bcdbcc898cad58647e1bef32b1feb` |
| 릴리스 매니페스트 | `7439cffd26cebd119634dc90eb65b7667a617d7120b06ded279bcc25695e2ce6` |

공개 안정판은 0.8.1이다. 0.9.0 정식 공개는 별도 승인 후 진행한다.
