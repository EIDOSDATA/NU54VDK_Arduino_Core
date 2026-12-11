# Nordic DK 두 대의 무선 송수신 시험

NCS 3.4.2와 이 체크아웃을 사용하는 Arduino CLI에서 빌드한다. 각 DK의 J-Link와 같은 USB 장치에 속한 UART20(VCOM1)을 확인한다. 아래의 `PORT_A`, `PORT_B`는 서로 다른 두 보드의 VCOM1이다. 포트는 115200 baud로 사용한다.

| 시험 | A에 올릴 스케치 | B에 올릴 스케치 | A의 Feature set | B의 Feature set |
| --- | --- | --- | --- | --- |
| IEEE 802.15.4 단독 | standalone154 | standalone154 | radio_ieee802154 | radio_ieee802154 |
| IEEE 802.15.4와 BLE | M39Coexistence154 | standalone154 | coexistence_ble_154 | radio_ieee802154 |
| ESB 단독 | standaloneesb | standaloneesb | radio_esb | radio_esb |
| ESB와 BLE | M39CoexistenceEsb | standaloneesb | coexistence_ble_esb | radio_esb |

저장소 루트에서 다음 형식으로 빌드한다. `$FIX`는 `tests/hil/nu54dk/m39`이며, `$HELPER`는 단독 스케치에서 `standalone_common`, 공존 스케치에서 `M39CoexistenceFixture`이다. 스케치마다 빌드 디렉터리를 따로 둔다. CLI에 별도의 보드 데이터 설정을 쓰면 컴파일과 업로드에 같은 `--config-file`을 지정한다.

```sh
arduino-cli compile --fqbn "nucode:zephyr:nu54dk:feature_set=$PROFILE,upload_probe=dk_jlink" \
  --library "$FIX/$HELPER" --build-path "$BUILD" "$FIX/$SKETCH"
arduino-cli upload --fqbn "nucode:zephyr:nu54dk:feature_set=$PROFILE,upload_probe=dk_jlink" \
  --port "$PORT" --build-path "$BUILD" "$FIX/$SKETCH"
```

단독 시험에는 pySerial이 필요하다. Mac 공존 시험에는 Bleak과 Bluetooth 접근 권한도 필요하다. 각 실행은 새 JSON 파일에 기록한다.

```sh
python3 "$FIX/standalone_run.py" --protocol 154 --port-a "$PORT_A" --port-b "$PORT_B" --output standalone-154.json
python3 "$FIX/coexistence.py" 154 --dut-port "$PORT_A" --peer-port "$PORT_B" --output coexistence-154.json
```

ESB 시험은 프로토콜 인자를 `ESB`로 바꾼다. 단독 시험은 프레임 순번과 페이로드, 수신 큐, 송신기의 ACK와 실패 재시도 횟수를 대조하고 두 DK의 역할을 바꾼다. 공존 시험에서 Mac은 NUS central, A는 BLE peripheral 겸 무선 수신기, B는 무선 송신기다. Mac이 보낸 바이트를 알림으로 돌려받는 사이에 A의 UART에서 B가 보낸 프레임을 확인한다.

종료 시 실행기는 두 DK의 무선 역할이 정지했는지, 공존 모니터의 활성 상태가 해제됐는지, Mac에서 BLE 연결 해제가 관측됐는지도 확인한다. ESB 채널 분리 대조는 수신 채널 40과 송신 채널 70을 사용한다. 같은 배치에서 송신 채널 41은 수신기 40에 데이터가 전달된 이력이 있다.
