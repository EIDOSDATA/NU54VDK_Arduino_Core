# OpenThread 라우터와 자식 실기

Nordic nRF54L15 DK 두 대와 NCS 3.4.2를 사용한다. A는 FTD, B는 수면형 MTD다. 각 DK의 VCOM1(UART20)을 같은 USB 장치의 온보드 J-Link와 대조한다. Zephyr의 OpenThread 셸이 115200 baud로 UART20을 사용한다.

## 이미지와 데이터 영역

같은 [ThreadCliHil 스케치](ThreadCliHil/ThreadCliHil.ino)를 서로 다른 Feature set으로 컴파일한다. 각 빌드에서 ELF와 HEX, 보드·프로파일 매니페스트를 보존한다. 아래 명령은 개발 체크아웃을 보드 플랫폼으로 사용하는 Arduino CLI를 기준으로 한다. 별도 CLI 설정 파일을 쓰는 경우 빌드와 업로드에 같은 파일을 지정한다.

```sh
fixture=tests/hil/nu54dk/m40/ThreadCliHil
arduino-cli compile --fqbn nucode:zephyr:nu54dk:feature_set=openthread_ftd,upload_probe=dk_jlink --build-path build-ftd "$fixture"
arduino-cli compile --fqbn nucode:zephyr:nu54dk:feature_set=openthread_mtd,upload_probe=dk_jlink --build-path build-mtd "$fixture"
```

[시험 전용 오버레이](ThreadCliHil/app.overlay)는 `zephyr,settings-partition`을 `0xd0000`부터 `0xd8000` 직전까지의 32 KiB에 둔다. 두 이미지가 그 앞에서 끝나고 이 영역이 시험 전용인지 확인한다. 기존 펌웨어·데이터가 있는 DK는 시험으로 바뀌는 페이지를 먼저 보존한다. 시험 영역을 비워 시작하고, A에 FTD 이미지를, B에 MTD 이미지를 각 보드의 VCOM1을 지정해 올린다. 실행 뒤 기존 펌웨어와 보존한 시험 영역을 복원하고 실제 RRAM을 대조한다.

## 실기 실행

Mac에서 pySerial을 사용할 수 있는 Python으로 실행한다. `--reset-child`에는 B에 연결된 J-Link만 선택해 CPU를 재설정하고 성공 시 0을 반환하는 실행 파일의 절대 경로를 지정한다. J-Link를 통한 CPU 리셋 동안 USB UART는 계속 열려 있다. 매 실행마다 새 증거 파일을 사용한다.

```sh
python3 tests/hil/nu54dk/m40/thread_pair.py \
  --parent-port "$FTD_VCOM1" --child-port "$MTD_VCOM1" \
  --reset-child "$RESET_CHILD_EXECUTABLE" --output thread-two-dk.json
```

1. FTD가 새 Active Operational Dataset을 만들고, 호스트가 로컬 USB UART로 MTD에 한 번 전달한다. 시험은 사전 제공된 자격 증명을 사용한 Thread 가입을 검증한다. MeshCoP Joiner·Commissioner 절차는 별도 시험이다.
2. 이 2대 구성에서 유일한 라우터는 파티션의 `leader`가 되고 MTD는 `child`가 된다. FTD의 자식 표, MTD가 보고한 부모, 라우터 ID, 파티션 및 활성 데이터셋을 대조한다.
3. 서로 다른 Mesh-Local EID에 보낸 UDP 데이터의 송신 주소·포트·바이트 길이와 본문을 수신 측에서 확인한다. 수면형 자식이 유휴 상태인 동안 양쪽 MAC 데이터 폴 카운터가 증가하는지 확인한 뒤 하향 UDP를 전송한다.
4. FTD에서 Thread와 IPv6 인터페이스를 정지하고 MTD가 스스로 `detached`로 전환하는지 본다. 같은 FTD를 다시 시작해 자식이 재가입하면 양방향 UDP를 반복한다.
5. J-Link로 MTD를 재부팅하고 스택 가동 시간이 새로 시작하는지 확인한다. 저장된 데이터셋으로 자동 재가입한 뒤 세 번째 양방향 UDP를 검증한다.
6. 부모 재부팅도 검사할 때는 위 명령에 `--reset-parent "$RESET_PARENT_EXECUTABLE"`를 추가한다. 이 실행 파일은 A의 J-Link만 선택한다. FTD의 가동 시간 감소, 저장된 데이터셋으로 복귀한 `leader`와 자식 표를 확인한 뒤 네 번째 양방향 UDP를 검증한다. 이 단계의 자식 역할은 관측한 상태만 기록한다.
7. 참여한 두 보드에서 Thread를 종료하고 시험 데이터셋을 지운다. 각 보드에 시험용 데이터셋이 사라졌는지 확인한다. 결과 JSON에는 비교 결과·시험 데이터와 해시를 기록한다. 네트워크 키·PSKc·전체 데이터셋과 원본 장치 식별자는 기록하지 않는다.
