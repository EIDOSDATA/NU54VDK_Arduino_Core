# 0.9.0-rc.2 프리릴리스

> 이전 버전의 오류를 재현할 때 사용하는 기록이다. 지금 디버거를 시험하려면 [공개 RC3](RC3.md)를 설치한다. 두 RC 주소의 인덱스 파일명은 같으므로 사용할 주소 하나만 등록한다.

Arduino IDE에서 **Tools → Debugger → Open in Ozone**을 선택해 선택한 보드에 마지막으로 업로드한 ELF를 열 수 있다. 이 후보는 Ozone 3.52a에서 발생한 프로젝트 구문 오류 86을 수정한 소스 `bd7805c04828bf5862070217ce109ea82cf72be3`로 만들었다. 기본 디버거는 Arduino IDE, 기본 Feature set은 Standard peripherals다.

**Preferences → Additional Boards Manager URLs**에 아래 주소를 추가하고 **Boards Manager → NUCODE NU54VDK Zephyr Boards → 0.9.0-rc.2 → Install**을 선택한다.

```text
https://github.com/EIDOSDATA/NU54VDK_Arduino_Core/releases/download/v0.9.0-rc.2/package_nucode_nu54dk_rc_index.json
```

| RC2 자산 | SHA-256 |
| --- | --- |
| 코어 ZIP | `d28988543b1643977bdc5b75d63c54c82d72d3e08ec302f34aff08338536ee91` |
| Boards Manager RC 인덱스 | `76f1c0a7ade673a382e7319b0ad75bac31493622930d1d26d9d180136b6c26da` |
| 릴리스 매니페스트 | `0551c8d340947e0cfc23f69495ff650a15d2fa8140d26451c1064b466382ccc2` |

같은 제품 소스의 정식 번호 후보로 macOS에서 Nordic DK의 하드웨어 중단점·재개·LED0 점멸을 확인했다. Windows 11의 RC2 기본 런처는 `_socket` 오류로 종료됐다. 디버거 Python 경로를 임시로 바꿔 Ozone 3.50a에서 Blink 중단점과 재개를 확인했다. 사용자가 재개 후 LED0 점멸을 육안으로 확인했다. Ubuntu 26.04.1 LTS에서는 기본 런처의 SDK Python 로딩 오류 및 Ozone 3.40i의 대상 연결 실패를 기록했다. 임시 Python 실행기와 Ozone 3.52a에서 같은 업로드 ELF로 Blink 중단점과 재개를 확인했다. 사용자가 LED0 점멸을 육안으로 확인했다. [Ubuntu 실기 원장](<../../04_검증 기록/evidence/m41-v090-ozone-ubuntu-runtime.json>) · [Windows 11 실기 원장](<../../04_검증 기록/evidence/m41-v090-ozone-windows11-runtime.json>) 두 DK를 연결해야 별칭 선택 창을 확인할 수 있다. [Windows 11 → Ubuntu 현장 인계](https://github.com/EIDOSDATA/NU54VDK_Arduino_Core/blob/Dev-0.9.0/00_Docs/05_릴리스/v0.9.0/OZONE_HOST_HANDOFF.md) · [Mac 실기 기준선](https://github.com/EIDOSDATA/NU54VDK_Arduino_Core/commit/8d021e7c5f683b72fd02078e15750cebe481f8b5)

공개 안정판은 0.8.1이다. 0.9.0 정식 릴리스는 실기 결과 보고 후 별도 승인으로 진행한다.
