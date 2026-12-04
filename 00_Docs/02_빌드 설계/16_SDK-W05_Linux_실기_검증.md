# SDK-W05 공개 RC1 Linux 실기 검증

**검증 대상은 실제 Ubuntu 24.04 이상 x86_64 PC와 Nordic nRF54L15 DK 한 대다.** 데이터 통신용 USB 케이블로 DK의 온보드 J-Link에 연결한다. Linux 설치본에서 IDE 메뉴, LED, UART와 하드웨어 중단점을 확인한다. [W05 호스트별 현황](../TODO_v0.7.0.md#sdk-w05-package), [Ubuntu 26.04.1 실기 기록](<../04_검증 기록/evidence/sdk-w05-linux-public-rc1-runtime.json>), [Windows 11 비교 기록](<../04_검증 기록/evidence/sdk-w05-windows-public-rc1-runtime.json>)

## 1. 호스트와 USB 확인

- `cat /etc/os-release`와 `uname -m`으로 배포판, 버전과 아키텍처를 기록한다. 설치할 Arduino IDE 2.x 버전과 사용한 CLI 버전도 기록한다.
- Linux용 SEGGER J-Link 공유 라이브러리와 해당 USB 접근 권한을 준비한다. 시리얼 포트 접근 권한도 확인한다. IDE는 시험 계정으로 실행한다. [고정 설치 입력](https://github.com/EIDOSDATA/NU54VDK_Arduino_Core/blob/4c2400979576fc0d864fef2aabf47bb389c68e2a/tools/nu54-prerequisites/platform-pins-3.4.2.json), [호스트 환경과 USB 권한](<12_Host별_고정_Nordic_환경_설치.md>)
- `ls -l /dev/serial/by-id/`에서 이 DK의 포트들을 찾는다. `udevadm info --query=property --name=포트경로`의 일련번호와 인터페이스를 대조해 UART20에 연결된 VCOM1을 선택한다. 재연결 후 같은 보드인지 다시 확인한다.
- IDE를 닫고 Bash에서 다음을 실행한 뒤 같은 셸에서 IDE를 시작한다. J-Link 한 대만 연결해도 전체 십진 일련번호가 필요하다. 원본 일련번호와 by-id 경로는 로컬에서만 사용한다.

```bash
read -r -p 'J-Link serial: ' NUCODE_PROBE_UID
export NUCODE_PROBE_UID
```

## 2. 공개 RC1 설치

1. IDE 설정의 **Additional Boards Manager URLs**에 아래 URL을 추가한다. Boards Manager에서 `NUCODE NU54VDK Zephyr Boards`의 **0.7.0-rc.1**을 선택해 설치한다. [RC1 릴리스](https://github.com/EIDOSDATA/NU54VDK_Arduino_Core/releases/tag/v0.7.0-rc.1)

   ```text
   https://github.com/EIDOSDATA/NU54VDK_Arduino_Core/releases/download/v0.7.0-rc.1/package_nucode_nu54dk_rc_index.json
   ```

2. 기본 패키지 위치는 `~/.arduino15/packages/nucode/hardware/zephyr/0.7.0-rc.1`이다. IDE에서 다른 데이터 경로를 쓰면 그 위치를 사용한다. NCS는 기본 `~/ncs/v3.4.2`, Linux 툴체인은 `~/ncs/toolchains/197d1ad490`이다.
3. 설치 로그와 `prerequisites/v3.4.2/ready.json`에서 SDK와 툴체인을 확인한다. 상태 디렉터리는 `${XDG_DATA_HOME:-$HOME/.local/share}/NUCODE/NU54VDK_Arduino_Core`이고 기존 프로필은 같은 위치의 `NU54DK_Arduino_Core`를 재사용할 수 있다. 설치가 중단되면 첫 오류를 보존하고 원인을 해결한 뒤 설치된 플랫폼 디렉터리에서 `sh ./post_install.sh`를 다시 실행한다. [설치기의 검증 기준](https://github.com/EIDOSDATA/NU54VDK_Arduino_Core/blob/8e7632d5b979cec3d96426d09f4256ed51c5f658/tools/nu54-prerequisites/README.md)

| IDE에서 열 위치 | 확인할 값 |
| --- | --- |
| Boards Manager | `NUCODE NU54VDK Zephyr Boards`, 버전 `0.7.0-rc.1` |
| Tools > Board | `NU54VDK (nRF54L15, Zephyr)` |
| Tools > Feature set | `Standard peripherals` |
| Tools > Upload probe | `Nordic DK onboard J-Link (exact serial)` |
| File > Examples > NUCODE NU54VDK | `Blink`, `SerialEcho` |

## 3. Blink 업로드와 중단점

IDE에서 설치본의 Blink를 열어 Verify와 Upload를 실행하고, LED가 약 250 ms 간격으로 바뀌는지 확인한다. 업로드 로그에서 온보드 J-Link를 사용했는지 확인한다. CLI로 진행한 경우에는 IDE 화면 확인과 CLI 업로드를 각각 기록한다.

다음은 IDE와 같은 데이터 디렉터리를 쓰는 CLI로 Blink를 빌드하고 업로드하는 Bash 예다. IDE 전용 설정을 사용하면 두 명령 모두 같은 `--config-file`을 지정한다. 예제는 설치된 패키지에서 읽는다. 빌드 디렉터리는 디버그가 끝날 때까지 보존한다.

```bash
platform="$HOME/.arduino15/packages/nucode/hardware/zephyr/0.7.0-rc.1"
examples="$platform/libraries/NUCODE_NU54DK/examples"
fqbn='nucode:zephyr:nu54dk:feature_set=standard,upload_probe=dk_jlink'
work=$(mktemp -d)
arduino-cli compile --fqbn "$fqbn" --build-path "$work/blink" "$examples/Blink"
arduino-cli upload --fqbn "$fqbn" --build-path "$work/blink" "$examples/Blink"
realpath "$work/blink/Blink.ino.elf"
```

**하드웨어 중단점**은 SerialEcho를 올리기 전에 확인한다. Blink 업로드에 사용한 빌드의 ELF와 해당 보드를 사용한다.

1. 고정 Linux 툴체인의 SDK pyOCD로 GDB 서버를 연다. pyOCD 0.42.0의 `gdbserver` CLI는 프로브를 `SharedDebugProbeProxy`로 감싸며, 공개 RC1의 보호 스크립트는 래퍼를 `NU54:E_PROBE_BACKEND`로 거부한다. 아래 절차는 SDK의 `GDBServer` API에 해당 J-Link 세션을 전달하고 공개 RC1의 보호 스크립트를 그대로 실행한다. J-Link 일련번호는 선행 0을 제거해 해시한다. [패키지의 프로브 보호 코드](https://github.com/EIDOSDATA/NU54VDK_Arduino_Core/blob/4c2400979576fc0d864fef2aabf47bb389c68e2a/tools/nu54-builder/src/nu54_builder_impl/probe_guard.py)

   ```bash
   probe=$(printf '%d' "$((10#$NUCODE_PROBE_UID))")
   export NUCODE_SELECTED_PROBE_SHA256=$(printf '%s' "$probe" | sha256sum | cut -d' ' -f1)
   export NUCODE_ALLOW_JLINK_BACKEND=1 NUCODE_REQUIRE_JLINK_BACKEND=1
   sdk_bundle="$HOME/ncs/toolchains/197d1ad490"
   sdk_python="$sdk_bundle/usr/local/bin/python3"
   sdk_libraries="$sdk_bundle/lib:$sdk_bundle/lib/x86_64-linux-gnu:$sdk_bundle/usr/local/lib"
   jlink_libraries=/opt/SEGGER/JLink
   export LD_LIBRARY_PATH="$sdk_libraries:$jlink_libraries${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"
   guard="$platform/tools/nu54-builder/src/nu54_pyocd_guard.py"
   test -r "$guard" &&
     "$sdk_python" -I - "$guard" <<'PYTHON'
   import os
   import sys

   from pyocd.core.helpers import ConnectHelper
   from pyocd.gdbserver.gdbserver import GDBServer

   uid = str(int(os.environ['NUCODE_PROBE_UID']))
   guard = sys.argv[1]
   options = {
       'target_override': 'nrf54l', 'connect_mode': 'attach', 'auto_unlock': False,
       'resume_on_disconnect': True, 'serve_local_only': True, 'gdbserver_port': 3333,
       'persist': False, 'no_config': True, 'user_script': guard,
       'cache.read_code_from_elf': False, 'cache.enable_memory': False, 'cache.enable_register': False,
       'jlink.non_interactive': False, 'jlink.power': False,
   }
   session = ConnectHelper.session_with_chosen_probe(
       unique_id=uid, blocking=False, return_first=False, options=options
   )
   if session is None:
       raise SystemExit('Exact J-Link not found')
   with session:
       server = GDBServer(session, core=0)
       session.gdbservers[0] = server
       server.start()
       try:
           server.join()
       finally:
           server.stop()
   PYTHON
   ```

   서버의 `NU54_PROBE_GUARD`와 `NU54_PROBE_OPEN_GUARDED` 출력에서 `J-Link-via-pyOCD`와 선택한 프로브의 해시를 확인한다.

2. 두 번째 터미널에서 앞서 출력한 Blink ELF의 절대 경로를 입력한다. IDE로 업로드했다면 자세한 빌드 출력에서 그 ELF 경로를 확인한다.

   ```bash
   read -r -p 'Blink ELF: ' blink_elf
   sdk_tools="$HOME/ncs/toolchains/197d1ad490/opt/zephyr-sdk"
   arm_gdb=$(find "$sdk_tools" -name arm-zephyr-eabi-gdb -print -quit)
   "$arm_gdb" "$blink_elf"
   ```

3. GDB에서 아래 명령을 순서대로 실행한다. 중단점 번호와 적중한 함수, PC, 명령 바이트를 기록한다. 같은 ELF의 해당 주소 바이트와 대조하고, 중단점을 지운 뒤 LED가 다시 바뀌는지 확인한다.

   ```gdb
   target remote localhost:3333
   hbreak 'writeBuiltinLed(bool)'
   continue
   info breakpoints
   x/i $pc
   x/4bx $pc
   delete breakpoints
   detach
   quit
   ```

## 4. SerialEcho와 결과 기록

1. 디버그 세션을 닫고 같은 설정으로 설치본의 SerialEcho를 업로드한다. 위 CLI를 사용하면 두 명령의 스케치를 `"$examples/SerialEcho"`, 빌드 디렉터리를 `"$work/echo"`로 바꾼다.
2. 해당 DK의 VCOM1을 **115200 8N1, Newline**으로 연다. 서로 다른 문자열 3개를 보내고 각 줄의 `NUCODE_M6_ECHO:<보낸 문자열>` 응답을 대조한다. 포트를 닫았다 다시 열고 새로운 문자열 3개로 반복한다. 업로드 직후 첫 응답에 예상 밖 바이트가 섞이면 첫 송수신 원문과 실행 조건을 보존한다. 같은 이미지를 다시 올리고 각 포트를 연 뒤 LF 한 번과 그 응답으로 줄을 동기화한다. 동기화 뒤 세 입력을 별도로 시험하고, 동기화에 사용한 프레임은 여섯 응답 집계에서 제외한다.
3. 결과에 Ubuntu, IDE 및 CLI 버전, 패키지 버전과 소스, SDK와 툴체인, IDE 메뉴, 실제 업로드 경로와 프로브 SHA-256을 남긴다. 각 스케치의 HEX와 ELF 해시, Blink의 LED 및 중단점 적중과 재개, SerialEcho 두 세션의 여섯 입력 및 응답 일치 여부를 각각 기록한다. MCU에서 이미지를 읽어 대조했다면 주소 구간별 예상 및 실측 해시를 첨부한다. 실패한 시도와 복구 후 결과를 함께 보존하고 미실행 항목은 `NOT RUN`으로 둔다. [검증 기록 목차](<../04_검증 기록/README.md>)

비교 대상은 RC1 소스 `35877169a6cffdd77def244695b525c2281a13c3`, 코어 ZIP SHA-256 `98417326883dd9dd80ac042f388f3dbddb07c4d8581a51e45057e66be86f0c1a`다. 실제 macOS Apple Silicon에서도 같은 공개 RC1으로 장치 시험을 진행한다. [공개 자산 검증 기록](<../04_검증 기록/evidence/sdk-w05-public-rc1.json>)
