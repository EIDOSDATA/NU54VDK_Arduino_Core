# Arduino Feature set 서명 전송 실기

`TransferProbe`는 Nordic nRF54L15 DK 한 대의 EEPROM 프레임과 기존 BLE 본딩 레코드를 읽는다. BLE 프로파일의 보호된 GATT 특성은 기존 L4 본딩과 16바이트 암호화 키를 검증한 뒤 부팅 역할을 돌려준다. UART와 외장 SPI NOR 프로파일의 앱에는 BLE를 추가하지 않는다. UART에 출력하는 본딩 지문은 로컬 비교에만 사용한다.

기준판과 시험판용으로 각각 스케치를 작업 폴더에 복사한다. 기준판의 `role.h`에 아래 정의를 넣고 시험판에서는 문자열을 `"m36-trial"`로 바꾼다. NCS 3.4.2와 같은 ECDSA P-256 시험 키를 사용해 `tfm_dfu_ble`, `tfm_dfu_uart`, `tfm_dfu_spi_nor`에서 각각 두 이미지를 빌드한다.

```cpp
#define M36_TRANSFER_ROLE "m36-baseline"
```

기준판 설치 HEX만 온보드 J-Link로 쓴다. 시험판의 `*.update.bin`은 선택한 전송으로 보조 슬롯에 쓴다. 시험 부팅 확정 표식은 미기록 상태로 두고 리셋한다. 호스트는 실제 기본 슬롯의 서명 이미지와 확정 표식을 각 부팅에서 대조한다.
