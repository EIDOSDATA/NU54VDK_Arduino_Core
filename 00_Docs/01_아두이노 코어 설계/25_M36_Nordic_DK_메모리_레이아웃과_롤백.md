# M36 Nordic DK 메모리 레이아웃과 롤백

NCS 3.4.2의 Nordic nRF54L15 DK용 개발 레이아웃이다. 기존 LittleFS와 Settings/ZMS의 시작 주소와 크기를 보존한다. 신규 레이아웃의 업데이트 단위는 TF-M Secure와 Zephyr Non-secure를 함께 담은 **단일 ECDSA P-256 서명 이미지**다. 두 영역을 같은 버전으로 시험 부팅하고 함께 되돌린다. 주소와 서명 크기 한계를 확인한 뒤 Nordic DK에서 세 전송 경로의 시험 부팅·롤백, 저장소·본딩 보존과 전원 차단 복구를 검증했다. [M36 마감 판정](#m36-마감-판정) [M35 저장소 인계](24_M35_TF-M_보안_영역_및_리소스_소유권.md#kmu와-저장소-이전-정책) · [레이아웃 검증 원장](<../04_검증 기록/evidence/m36-nrf54l15dk-layout.json>)

## RRAM 배치

시작 주소를 포함하고 끝 주소를 제외한다. CPUAPP RRAM은 `[0x000000, 0x17D000)` 1,524 KiB다. Zephyr에서 지우기 블록은 4 KiB, 쓰기 블록은 16 B다. MCUboot는 DK의 62 KiB 보호 영역에 넣고, 나머지 2 KiB는 다음 4 KiB 경계까지 비운다. 기존 Loaderless의 LittleFS와 Settings 주소는 저장소 DTS와 대조했다. [검증용 DTS overlay](../../tests/hil/nu54dk/m36_layout/mcuboot.overlay) · [기존 Loaderless 저장소 DTS](../../dts/nucode/nu54dk-arduino-storage.dtsi)

| 영역 | 반열린 주소 범위 | 크기 | 용도 |
| --- | --- | ---: | --- |
| MCUboot | `[0x000000, 0x00F800)` | 62 KiB | 부팅과 서명 검증 |
| 부트 정렬 여유 | `[0x00F800, 0x010000)` | 2 KiB | 예약 |
| TF-M PS | `[0x010000, 0x014000)` | 16 KiB | Secure Protected Storage |
| TF-M ITS | `[0x014000, 0x018000)` | 16 KiB | Secure Internal Trusted Storage |
| TF-M OTP/NV 예약 | `[0x018000, 0x01A000)` | 8 KiB | Secure 플랫폼 예약 RRAM |
| MCUboot slot 0 | `[0x01A000, 0x0B8000)` | 632 KiB | 실행 중인 서명 이미지와 trailer |
| MCUboot slot 1 | `[0x0B8000, 0x157000)` | 636 KiB | swap 작업 섹터, 서명 이미지, trailer |
| 이전 스테이징 | `[0x157000, 0x16C000)` | 84 KiB | 이전 저널과 보존용 데이터 사본 |
| 기존 LittleFS | `[0x16C000, 0x174000)` | 32 KiB | Loaderless에서 사용하던 파일시스템 범위 |
| 기존 Settings/ZMS | `[0x174000, 0x17D000)` | 36 KiB | EEPROM, 앱 설정, BLE identity 및 본딩 |

### 슬롯 내부와 서명 예산

| 구성 | 주소 범위 | 예산 |
| --- | --- | ---: |
| slot 0 이미지 헤더와 시작 정렬 | `[0x01A000, 0x01B000)` | 4 KiB |
| slot 0 Secure 실행·로드 이미지 | `[0x01B000, 0x03A000)` | 124 KiB |
| slot 0 Non-secure 실행·로드 이미지 | `[0x03A000, 0x0B5000)` | 492 KiB |
| slot 0 서명 TLV 여유 | `[0x0B5000, 0x0B6000)` | 4 KiB |
| slot 0 trailer | `[0x0B6000, 0x0B8000)` | 8 KiB |
| slot 1 swap 작업 섹터 | `[0x0B8000, 0x0B9000)` | 4 KiB |
| slot 1 헤더·payload·TLV 저장 | `[0x0B9000, 0x155000)` | 624 KiB |
| slot 1 trailer | `[0x155000, 0x157000)` | 8 KiB |

Non-secure 실행 경계는 `0x03A000`이다. 두 실행 이미지는 slot 0 기준으로 링크하고, 서명 payload에서 Secure와 Non-secure 사이의 패딩까지 인증한다. TLV 표의 범위는 두 이미지가 링크 예산을 모두 사용하는 경우의 여유다. 실제 TLV는 이미지의 payload 끝에 이어지며, 헤더부터 마지막 TLV까지의 상한은 624 KiB다. 파일 전송 경로는 slot 1의 두 번째 섹터 `0x0B9000`부터 기록한다. slot 1은 slot 0보다 4 KiB 크게 잡아 MCUboot의 swap-using-offset에 필요한 작업 섹터를 둔다. [MCUboot swap-using-offset](https://docs.mcuboot.com/design.html#swap-using-offset-without-using-scratch) · [MCUboot imgtool](https://docs.mcuboot.com/imgtool.html)

슬롯은 158/159섹터이고 설정 상한은 160섹터다. 16 B 정렬과 암호화 없는 서명 이미지에서 MCUboot의 offset trailer 예산은 5,216 B다. 고정 `imgtool`은 크기 검사에 섹터당 3개 상태 레코드를 적용해 7,760 B를 계산한다. 두 값 모두 슬롯별 8,192 B 안에 든다. 이미지 암호화나 정렬·키 형식을 바꾸면 이 경계를 다시 검사한다. [고정 MCUboot trailer 계산](https://github.com/nrfconnect/sdk-mcuboot/blob/5d8736c1fd98959f9a607f59fe1a2d82c7e37bde/boot/bootutil/src/bootutil_area.c) · [고정 imgtool 계산](https://github.com/nrfconnect/sdk-mcuboot/blob/5d8736c1fd98959f9a607f59fe1a2d82c7e37bde/scripts/imgtool/image.py)

## TF-M과 MCUboot 통합 조건

고정 SDK 기본 `/ns`는 TF-M을 주소 `0x0`에 링크하고 Non-secure 코드에 `[0x08A000, 0x175000)`을 배정한다. 그 범위가 기존 LittleFS 전체와 Settings 앞 4 KiB를 덮는다. Nordic nRF54L15용 TF-M의 `flash_layout.h`는 `BL2`를 명시적으로 거부한다. 공통 DTS만으로 Secure 링크 주소, Secure 저장소와 SAU/MPC 경계를 바꿀 수 없으므로, 이 보드에 한정한 TF-M 플랫폼 레이아웃과 서명 컨테이너 조립 경로를 사용했다. [고정 Zephyr `/ns` 파티션](https://github.com/nrfconnect/sdk-zephyr/blob/9133dab6b066f9d43a04aa6f645473f499d97522/dts/vendor/nordic/nrf54l15_cpuapp_ns_partition.dtsi) · [고정 TF-M 플랫폼 헤더](https://github.com/nrfconnect/sdk-trusted-firmware-m/blob/c8e4fc8d79d2b6f2a4bbd2080a8dc3dc7c53d4ff/platform/ext/target/nordic_nrf/common/nrf54l15/partition/flash_layout.h)

SDK의 TF-M Hello World에 MCUboot와 offset swap을 켠 기본 sysbuild는 CMake 구성을 마쳤지만 서명 단계에서 실패했다. 병합 주소 범위를 유지한 이미지 `0x90E18` B와 trailer `0x1850` B가 SDK 기본 슬롯 `0x80000` B를 넘었다. 기존 SDK `/ns`로 만든 PS·ITS 데이터의 물리 주소는 이번 후보와 다르므로 PS·ITS를 실제로 사용하던 구성에는 별도 이전 검증이 필요하다. [SDK 기본 빌드 결과](<../04_검증 기록/evidence/m36-nrf54l15dk-layout.json>)

- Secure·Non-secure ELF의 로드 주소와 벡터, TF-M NSC 경계, PS·ITS·OTP 주소를 생성 DTS·링커·HEX와 대조한다. SRAM의 128 KiB씩 분할하는 M35 경계를 사용하고 각 이미지의 실제 사용량을 확인한다.
- MCUboot 보호 범위와 Secure 저장소·이전 스테이징의 접근 제한을 확인한다. Non-secure 실행 영역은 실행·읽기 경로를 제공하고 쓰기 보호를 시험한다. 전체 영역을 기본 `/ns`의 단일 Non-secure override로 열면 스테이징과 slot 0 trailer 보호가 깨지므로 SAU/MPC와 업데이트 호출 권한을 함께 검증한다.
- 수신 전송은 slot 1의 허용 범위 안에만 쓸 수 있어야 한다. 확정은 실제 시험 부팅과 데이터 검증 후 통제된 경로에서 slot 0 trailer에 기록한다. 파티션 경계, 부팅 확인 레코드, 코드와 저장소 쓰기 권한을 각각 검사한다.

## 저장소 이전과 롤백

스테이징의 `[0x157000, 0x159000)`은 4 KiB 저널 두 장이다. `[0x159000, 0x161000)`은 LittleFS 32 KiB, `[0x161000, 0x16A000)`은 Settings/ZMS 36 KiB의 사본에 배정한다. `[0x16A000, 0x16C000)` 8 KiB에 레이아웃 ID, 백업 범위·크기·해시, 장치 내부 인증 정보와 포맷 메타데이터를 둔다. 저널은 기존 유효 레코드를 유지한 채 다음 레코드의 검증을 끝내고 유효 표식을 마지막에 쓴다. 복구는 유효한 레코드 중 가장 최근 것을 사용한다.

1. **기존 레이아웃에서 준비.** 프로필과 실제 ELF·HEX 범위, MCUboot의 확정 상태, 대기 업데이트, 기존 저장소 형식을 확인한다. Loaderless의 코드 상한과 기존 `secure_ble_dfu`의 slot 1은 새 스테이징에 겹칠 수 있다. 해당 주소의 미사용과 이전 부팅 경로를 입증하기 전에는 스테이징을 쓰지 않는다. 처음 레이아웃을 바꾸는 복구 경로에는 정확히 일치하는 기존 펌웨어와 검증된 주소 제한 복원 절차가 필요하다.
2. **원본과 사본 확인.** trial 동안 기존 앱 데이터 쓰기를 막고 원본 구간을 보존한다. 필요할 때 새 레이아웃의 Secure 스테이징에 사본을 저장하고, 길이와 해시·인증을 확인한 뒤 다음 상태를 기록한다. 키나 BLE 비밀값은 기기 밖으로 내보내지 않는다. 원본 보존과 기기 내 인증 사본을 확보할 수 없는 변경은 거부한다.
3. **시험 부팅.** 같은 ZMS 파티션과 호환 형식이면 EEPROM·설정을 제자리에서 읽는다. LittleFS도 원래 볼륨을 포맷 없이 확인한다. `secure_ble_dfu`의 이전 slot 1 바이트는 LittleFS로 가져오지 않는다. 형식이 달라지는 경로는 이전 펌웨어가 해석한 논리 레코드를 기기 안에서 옮기고 검증한다. 새 저장 형식으로 기존 원본을 바꾸기 전에는 현재 롤백 펌웨어가 데이터를 읽을 수 있어야 한다.
4. **서비스와 키 확인 후 확정.** 같은 peer와 보존된 identity·본딩으로 암호화 재연결을 확인한다. KMU 슬롯 128은 이전 암호문·nonce·AAD 인증이 성공해야 재사용이 입증된다. 재배정이 필요하면 기존 펌웨어가 키를 사용할 수 있을 때 기기 안에서 복호화 후 새 키·고유 nonce로 다시 암호화한다. 시험 통과와 확정 상태가 영속화되기 전에는 기존 슬롯과 원본을 유지한다.
5. **실패 복구.** 같은 레이아웃의 시험 이미지가 확정 전 실패하면 MCUboot가 이전 서명 이미지를 복원한다. 처음 주소 체계를 바꾸는 도중의 실패는 검증된 유선 복원 경로로 같은 기기에서 기존 이미지를 회복한다. 시험 부팅 중에는 이전 서명 이미지가 수용되는 보안 카운터를 유지한다. 확정 후 카운터를 올리는 경로는 전원 차단 뒤의 재시도와 다운그레이드 거부를 별도로 확인한다.

## 합격 기준

| 확인 | 합격 조건 |
| --- | --- |
| 최대 크기와 주소 | Secure·Non-secure 최대 링크 범위, 서명 파일·slot 1 쓰기 범위, 양 슬롯 trailer와 스테이징이 각각 해당 파티션 안에 든다. 초과 이미지와 저장소·예약 영역에 걸치는 HEX 및 쓰기 요청을 거부한다. |
| 서명과 시험 부팅 | 승인된 서명 이미지에서 Secure·Non-secure가 같은 버전으로 부팅한다. 잘못된 키·변조·낮은 보안 카운터를 거부한 뒤 기존 이미지가 계속 부팅한다. 부팅 확인 전 재시작하면 이전 이미지가 복원되고, 확인 후에는 새 이미지가 유지된다. |
| 앱 데이터 | EEPROM 원본과 버전 1 레코드의 길이·CRC, `nucode/` 값, LittleFS 파일 목록·길이·해시가 보존된다. 이전 실패나 롤백 뒤에도 옛 코드가 같은 데이터를 읽고 변경된 파티션 범위를 기록한다. |
| BLE 및 KMU | 기존 peer와 다시 페어링하지 않고 암호화 재연결한다. 슬롯 128로 기존 인증 암호문을 복호화하며 틀린 AAD·태그가 거부된다. 옮긴 키가 필요하면 새 암호문의 복호화와 기존 슬롯의 롤백 보존을 확인한다. |
| 전원 차단 | 사본 기록 중, 유효 표식 확정 직후, swap 중, 새 버전 시험 중, 확정 직후에 전원을 끊는다. 전원 재인가 뒤 이전 버전의 읽을 수 있는 데이터와 정상 부팅, 또는 검증된 저널이 가리키는 재개 중 하나를 확인한다. 같은 단계를 재시도해도 데이터가 중복 이전되거나 원본이 조기에 삭제되지 않는다. |
| 레이아웃 간 복구와 전송별 검증 | 처음 주소 체계를 바꾸다 실패해도 승인된 복원 경로가 원본 저장소와 기존 부팅을 회복한다. 이후 지원을 선언할 BLE·시리얼·외부 전송 경로별로 서명 거부, 범위 초과, 중단 재개와 롤백을 검증한다. |

## 레이아웃 착수 때 확인한 범위

- **주소와 부트 빌드 PASS.** 후보 overlay로 Nordic DK용 ECDSA P-256 MCUboot를 sysbuild 하위 이미지로 빌드했다. 생성 DTS를 기존 파티션과 대조했고, 부트 HEX는 `[0x000000, 0x00725C)`에 들었다.
- **서명 크기 검사 PASS.** Secure·Non-secure 코드 예산을 채운 합성 payload를 고정 `imgtool`로 서명·검증했다. payload 1바이트 변조와 초과 크기는 거부됐다. [재현용 검사기](../../tests/hil/nu54dk/m36_layout/validate_layout.py) · [실행 근거](<../04_검증 기록/evidence/m36-nrf54l15dk-layout.json>)
- **최초 호스트 검사 범위.** 이 검사에서는 주소와 부트 빌드를 확인했다. 이어진 Nordic DK 실기에서는 결합 이미지 설치, 저장 데이터 대조와 롤백을 확인했다. [결합 이미지 실기 결과](#nordic-dk-실기-결과)

### 호스트 검사 재현

고정 NCS 워크스페이스에서 SDK 3.4.2의 툴체인을 활성화한다. `fixture`는 저장소의 `tests/hil/nu54dk/m36_layout` 절대 경로, `scratch`는 SDK 밖의 작업 경로다. `stock`은 기본 `/ns`가 생성하는 DTS를 확인하는 빌드다. `candidate`의 일반 Hello World는 MCUboot 하위 이미지를 구성하는 용도로 사용한다.

```sh
west build --sysbuild --cmake-only -b nrf54l15dk/nrf54l15/cpuapp/ns \
  -d "$scratch/stock" nrf/samples/tfm/tfm_hello_world -- \
  -DSB_CONFIG_BOOTLOADER_MCUBOOT=y -DSB_CONFIG_MCUBOOT_MODE_SWAP_USING_OFFSET=y
west build --sysbuild --cmake-only -b nrf54l15dk/nrf54l15/cpuapp \
  -d "$scratch/candidate" zephyr/samples/hello_world -- \
  -DSB_CONFIG_BOOTLOADER_MCUBOOT=y -DSB_CONFIG_MCUBOOT_MODE_SWAP_USING_OFFSET=y \
  -DSB_CONFIG_BOOT_SIGNATURE_TYPE_ECDSA_P256=y \
  "-Dmcuboot_EXTRA_CONF_FILE=$fixture/mcuboot.conf" \
  "-Dmcuboot_DTC_OVERLAY_FILE=$fixture/mcuboot.overlay"
cmake --build "$scratch/candidate/mcuboot"
python3 "$fixture/validate_layout.py" --sdk "$PWD" \
  --boot-build "$scratch/candidate/mcuboot" --stock-ns-build "$scratch/stock/tfm_hello_world" \
  --report "$scratch/candidate-layout.json"
```

## 결합 서명 시험 이미지

검증용 포트는 NCS 3.4.2의 TF-M을 작업 폴더에 복사한다. 고정 소스의 SHA-256을 대조한 뒤 Secure·Non-secure 링크 주소와 SAU/MPC 범위를 적용한다. 외부 MCUboot가 Secure 벡터로 진입하며 TF-M은 자체 BL2 없이 Non-secure로 제어를 넘긴다. Secure 슬롯 trailer와 보조 슬롯, 스테이징은 Secure 영역으로 둔다. 기존 LittleFS·Settings 주소만 Non-secure 데이터 영역으로 열어 검사한다. [TF-M 준비 스크립트](../../tests/hil/nu54dk/m36_layout/prepare_tfm.py) · [시험 앱](../../tests/hil/nu54dk/m36_layout/app/main.c)

`sign_combined.py`는 두 벡터와 HEX 기록 범위를 먼저 검사한다. Secure·Non-secure 사이의 빈 공간을 포함한 payload를 한 번 서명하며, 슬롯의 크기·trailer·확정 바이트를 확인한다. 기준 이미지 `2.0.0+0`은 slot 0에 확정 상태로 설치한다. 시험 이미지 `2.0.1+0`은 slot 1의 두 번째 섹터부터 기록하고 시험 부팅만 요청한다. 기기에서는 두 이미지의 Secure·Non-secure 표시, 기존 EEPROM의 전체 CRC와 시험 구간 CRC, 저장된 BLE 키 레코드의 수, PSA 난수를 확인할 수 있다. [서명 도구](../../tests/hil/nu54dk/m36_layout/sign_combined.py)

시험 이미지의 Secure 초기화에서 기존 Settings/ZMS 36 KiB를 기기 내부 Secure 스테이징에 복사해 원본과 바이트 단위로 확인한다. 크기·CRC와 마지막에 기록한 유효 표식을 Secure 코드가 검증한다. 옛 이미지로 돌아오면 사본을 다시 확인한다. 시험 앱은 기존 ZMS 주소를 계속 사용하므로 형식 변환 없이 원본과 사본을 대조할 수 있다. [Secure 스테이징 계측](../../tests/hil/nu54dk/m36_layout/secure_stage.h)

### Nordic DK 실기 결과

| 단계 | 실기에서 확인한 내용 |
| --- | --- |
| 기준판 `2.0.0+0` | MCUboot가 사전 확정된 서명 이미지를 `0x01A000`에서 부팅했다. 두 콘솔에서 기준판을 확인했다. 기존 EEPROM 전체 CRC `1c2cbc7b`와 32바이트 시험 구간 CRC `5b7ae884`, 본딩 설정 레코드 1개 및 PSA 난수 성공을 확인했다. |
| 시험판 `2.0.1+0` | slot 1에 배치한 서명 이미지를 MCUboot가 offset swap으로 시험 부팅했다. Secure 코드가 Settings/ZMS 36 KiB를 스테이징으로 복사해 원본과 바이트 단위로 대조했다. 두 콘솔의 시험판 표시, EEPROM CRC 두 값, 본딩 레코드 수와 PSA 응답이 기준판 결과와 일치했다. |
| 확정 전 롤백 | 리셋 요청 전에 활성 슬롯의 `image_ok`가 `0xff`임을 읽었다. 확정 호출 없이 소프트웨어 리셋하자 MCUboot가 `revert`를 수행했다. 두 콘솔이 기준판으로 돌아왔고, 부팅 이미지의 읽기 해시, EEPROM, 본딩 레코드 수 및 Secure 스테이징 사본이 일치했다. |

첫 실기는 MCUboot가 기준판을 검증하고 넘긴 뒤 TF-M에서 SecureFault로 중단됐다. nRF54L15의 SAU는 네 영역을 지원한다. 재시험에서는 기존 저장소부터 FICR까지를 SAU 한 영역으로 처리하면서 MPC 설정은 별도로 유지했다. Secure 부팅 중 NS 실행·기존 저장소와 Secure trailer·slot 1·스테이징의 속성을 확인했다. 기존 ZMS 형식이 빌드에서 실제로 선택됐는지도 서명 전에 검사했다. [Nordic CPU 설정](https://docs.nordicsemi.com/r/bundle/ps_nrf54l15/page/cpu.html-reference_ns1_fkb_2r) · [실기 원장과 ELF·HEX 해시](<../04_검증 기록/evidence/m36-nrf54l15dk-combined-runtime.json>)

호스트는 실행 이미지와 복원용 RRAM을 대조했으며, 기존 Settings/ZMS와 복사된 키 레코드는 기기 안에서만 비교했다. 이번 롤백은 같은 M36 레이아웃의 기준판으로 되돌아가는 경로다. 장비 반납에서는 4 KiB 섹터 104개를 복원했고, 확인한 RRAM 1,490,944바이트의 SHA-256과 시험 전 M34 `1.0.1+1`의 EEPROM 응답이 일치했다. 기존 M34 `secure_ble_dfu`에 있던 데이터는 EEPROM과 Settings/ZMS로 확인했다. 후속 실기에서 LittleFS 보존, BLE 암호화 재연결과 전원 차단 복구를 확인했다. 세 통합 프로파일은 KMU 슬롯 128의 기존 할당을 그대로 사용한다. [LittleFS와 본딩](#littlefs와-기존-l4-본딩의-롤백-시험) · [KMU 슬롯 배정](#통합-feature-set의-kmu-슬롯-128-배정)

### 결합 이미지 빌드 재현

고정 SDK에서 시험 전용 키를 만들고 공개 검증 키를 MCUboot sysbuild에 지정한다. `scratch`와 `fixture`는 위 절과 동일하게 지정한다. 비밀 키는 별도의 로컬 작업 자료로 관리한다.

```sh
(
set -e
umask 077
python3 bootloader/mcuboot/scripts/imgtool.py keygen --type ecdsa-p256 \
  --key "$scratch/hil-signing.private.pem"
openssl pkey -in "$scratch/hil-signing.private.pem" -pubout \
  -out "$scratch/hil-verification.pem"

west build --sysbuild --cmake-only -b nrf54l15dk/nrf54l15/cpuapp \
  -d "$scratch/boot" zephyr/samples/hello_world -- \
  -DSB_CONFIG_BOOTLOADER_MCUBOOT=y -DSB_CONFIG_MCUBOOT_MODE_SWAP_USING_OFFSET=y \
  -DSB_CONFIG_BOOT_SIGNATURE_TYPE_ECDSA_P256=y \
  "-DSB_CONFIG_BOOT_SIGNATURE_KEY_FILE=\"$scratch/hil-verification.pem\"" \
  "-Dmcuboot_EXTRA_CONF_FILE=$fixture/mcuboot.conf" \
  "-Dmcuboot_DTC_OVERLAY_FILE=$fixture/mcuboot.overlay"
cmake --build "$scratch/boot/mcuboot"

for role in baseline trial; do
  if test "$role" = trial; then
    set -- --trial
  else
    set --
  fi
  python3 "$fixture/prepare_tfm.py" "$PWD" "$scratch/$role-src" "$@"
  EXTRA_ZEPHYR_MODULES="$scratch/$role-src/trusted-firmware-m" \
    west build --sysbuild -b nrf54l15dk/nrf54l15/cpuapp/ns \
      -d "$scratch/$role" "$fixture/app" -- \
      "-DEXTRA_DTC_OVERLAY_FILE=$scratch/$role-src/nonsecure.overlay"
  python3 "$fixture/sign_combined.py" --sdk "$PWD" --build "$scratch/$role/app" \
    --key "$scratch/hil-signing.private.pem" --result "$scratch/$role-signed" "$@"
done
)
```

## LittleFS와 기존 L4 본딩의 롤백 시험

파일 보존에는 LittleFS의 Nordic DK 기본 블록 구성으로 만든 32 KiB 볼륨을 사용한다. `seed_littlefs.c`가 만든 4,321바이트 `retained.bin`을 빈 시험 파티션에 먼저 배치한다. 기준판·시험판·롤백 후 기준판은 `READ_ONLY | NO_FORMAT`으로 마운트하고 파일 길이와 SHA-256을 UART에 출력한다. 각 부팅에서 이미지 바깥에 있는 32 KiB 파티션 전체의 해시도 대조한다. 시험 종료 후 시험 전 파티션의 바이트를 복원한다. [파일 생성기](../../tests/hil/nu54dk/m36_layout/seed_littlefs.c) · [시험용 저장소·BLE 앱](../../tests/hil/nu54dk/m36_layout/app/fs_ble.c)

같은 SDK의 LittleFS를 사용해 호스트에서 시험 볼륨을 만든다. 위 빌드에서 `west`의 CMake 인자에 `"-DEXTRA_CONF_FILE=$fixture/app/ble.conf;$fixture/app/fs_ble.conf"`를 추가하고, `sign_combined.py`에 `--fs-ble`을 지정하면 기준판 `2.1.0+0`과 시험판 `2.1.1+0`이 생성된다.

```sh
lfs="$PWD/modules/fs/littlefs"
cc -std=c11 -DLFS_NO_ASSERT -I "$lfs" "$fixture/seed_littlefs.c" \
  "$lfs/lfs.c" "$lfs/lfs_util.c" "$lfs/bd/lfs_rambd.c" -o "$scratch/seed-lfs"
"$scratch/seed-lfs" > "$scratch/littlefs.img"
```

BLE 시험에서는 M34에서 이미 본딩한 같은 Mac과 Nordic DK를 사용한다. 앱이 기존 Settings/ZMS에서 본딩을 불러온 뒤 새 페어링을 거부한다. Mac은 이미 알고 있는 장치 식별자로 연결해 `fc93a761-cafd-480f-b6a7-8e4843156802` 특성을 읽는다. DK가 기존 peer의 해시와 16바이트 키의 보안 레벨 L4를 함께 확인해야 읽기가 성공한다. 읽기 값인 `m36-baseline` 또는 `m36-trial`을 실행 중인 서명 이미지와 대조한다. 각 부팅에서 연결을 별도로 열고 닫는다. [BLE 시험 설정](../../tests/hil/nu54dk/m36_layout/app/ble.conf)

Zephyr는 `BT_SMP_SC_PAIR_ONLY`, `BT_SIGNING`, `BT_KEYS_OVERWRITE_OLDEST`를 본딩 레코드의 형식에 기록한다. 시험 이미지의 해당 옵션을 M34와 같게 유지하고 서명 전에 확인한다. 연결 보안은 GATT와 연결 콜백에서 L4로 요구한다. 시험 앱은 Settings 쓰기 대상을 읽기 전용으로 두어 본딩 처리와 GATT 캐시가 원본을 수정하지 못하게 한다. [고정 Zephyr 본딩 저장 구현](https://github.com/nrfconnect/sdk-zephyr/blob/9133dab6b066f9d43a04aa6f645473f499d97522/subsys/bluetooth/host/keys.c)

| Nordic DK 부팅 | MCUboot `image_ok` | LittleFS 파일·볼륨 | 같은 본딩의 L4 GATT 값 |
| --- | --- | --- | --- |
| 기준판 `2.1.0+0` | `0x01` | SHA-256 일치 | `m36-baseline` |
| 시험판 `2.1.1+0` | `0xff` | SHA-256 일치 | `m36-trial` |
| 리셋으로 롤백한 `2.1.0+0` | `0x01` | SHA-256 일치 | `m36-baseline` |

첫 이미지의 본딩 형식 옵션이 M34와 달라 Zephyr가 시험 본딩을 삭제했다. 보드 안에서 그 레코드를 복원하고 M34의 기존 L4 연결로 확인했다. 다음 시도에서는 SWD 해시 읽기 뒤 Mac이 광고를 찾지 못했다. 최종 시험은 각 부팅의 GATT 검증과 연결 종료를 먼저 수행하고, 그 뒤 SWD로 전체 LittleFS 구간과 실행 이미지를 읽었다. 세 단계의 연결에서 사용한 암호화 키는 16바이트였고 새 페어링은 0건이었다. 최종 복원 후 원래 M34 펌웨어·EEPROM과 같은 본딩의 L4 재연결을 확인했다. [실기 원장과 ELF·HEX 해시](<../04_검증 기록/evidence/m36-nrf54l15dk-littlefs-bond-runtime.json>)

## KMU 슬롯 128의 기존 키로 롤백 확인

기존 `/cpuapp` 경로에서 슬롯 128의 키 정책을 확인한다. 슬롯이 비어 있으면 M34와 같은 보호형 AES-128-GCM 키를 한 번 생성하고, 기기 난수에서 얻은 12바이트 nonce로 16바이트 시험 평문을 암호화한다. 이때 생성한 nonce, 암호문, 16바이트 태그를 새 레이아웃의 기준판과 시험판, 롤백 후 기준판에 같은 입력으로 전달한다. 기존 슬롯에 유효한 키가 있으면 시험용으로 확인할 수 있는 기존 암호문만 사용한다. [M34 슬롯 128 원장](<../04_검증 기록/evidence/m34-standard-kmu-aes-128-runtime.json>) · [Nordic KMU 명세](https://docs.nordicsemi.com/r/bundle/ps_nrf54l15/page/kmu.html)

세 부팅에서 Non-secure 앱이 TF-M PSA를 호출한다. 키의 KMU 위치·영속성·AES 128비트·GCM 권한을 확인한 뒤, 같은 프레임에서 평문 16바이트가 일치해야 한다. 같은 nonce·AAD·암호문을 두고 태그 마지막 바이트의 한 비트만 뒤집었을 때 `PSA_ERROR_INVALID_SIGNATURE`가 반환되고 출력 길이는 0이어야 한다. Non-secure 시험 앱은 키를 만들거나 삭제하는 명령을 제공하지 않는다. [시험 앱](../../tests/hil/nu54dk/m36_layout/app/kmu.c) · [고정 NCS의 KMU 접근 정책](https://github.com/nrfconnect/sdk-nrf/blob/f0b8ad4c737745efc407b294d99fbc2279ea09a1/subsys/nrf_security/src/drivers/cracen/cracenpsa/src/cracen_psa_builtin_key_policy.c)

위 결합 이미지 빌드의 CMake 인자에 `"-DEXTRA_CONF_FILE=$fixture/app/kmu.conf;$fixture/app/kmu_tfm.conf"`를 추가하고 서명 도구에 `--kmu`를 지정한다. `kmu_tfm.conf`는 키 관리와 AEAD Secure 서비스를 활성화한다. 기존 부팅 경로에서 시험 키를 준비하고 정리하는 이미지는 Nordic DK의 `/cpuapp` 대상으로 `kmu.conf`와 `kmu_seed.conf`를 `CONF_FILE`에 지정해 빌드한다. [Secure 서비스 구성](../../tests/hil/nu54dk/m36_layout/app/kmu_tfm.conf)

| Nordic DK 부팅 | MCUboot `image_ok` | 정상 복호화 | 태그 변조 |
| --- | --- | --- | --- |
| 기준판 `2.2.0+0` | `0x01` | 16바이트 일치 | `-149`, 출력 길이 0 |
| 시험판 `2.2.1+0` | `0xff` | 16바이트 일치 | `-149`, 출력 길이 0 |
| 리셋으로 롤백한 `2.2.0+0` | `0x01` | 16바이트 일치 | `-149`, 출력 길이 0 |

이 DK의 슬롯 128은 시작 시 비어 있었다. 기존 부팅 경로에서 시험 키 하나와 암호문 하나를 만들었다. 첫 UART 시도의 긴 명령은 응답이 없어 한 바이트씩 간격을 두고 전송했다. NCS가 ENCRYPT·DECRYPT 메타데이터에서 WRAP·UNWRAP 플래그도 반환하므로 기존 M34와 같은 권한 마스크를 적용했다. 키와 입력 프레임은 재시험과 세 부팅에서 그대로 사용했다. 모든 시험을 마친 뒤 시험 키를 삭제하고 리셋 후 슬롯이 비었음을 확인했다. 원래 M34 펌웨어와 EEPROM 응답도 복원했다. [KMU 실기 원장](<../04_검증 기록/evidence/m36-nrf54l15dk-kmu-rollback-runtime.json>)

## 최초 레이아웃 전환 중 전원 차단과 유선 복원

Nordic DK의 기존 M34 `secure_ble_dfu` `1.0.1+1`이 확정 상태이고 대기 중인 업데이트가 없음을 SMP에서 확인했다. 기기에서 읽어 낸 활성 이미지의 ECDSA 서명을 기존 공개 키로 검증했다. 참조 파일과 기기의 서명 TLV 바이트가 달라, 서명으로 인증된 부분의 SHA-256과 SMP가 보고한 이미지 다이제스트를 대조했다. J-Link로 Settings/ZMS 직전까지의 RRAM `[0x000000, 0x174000)`을 복원용으로 보존했다. 기존 Settings/ZMS의 EEPROM과 BLE 본딩은 각각 앱 응답과 실제 암호화 연결로 확인했다.

새 MCUboot와 결합 이미지 `2.2.0+0`의 맨 앞 두 섹터 `[0x01A000, 0x01C000)`를 기록하고 읽어 확인했다. 첫 섹터에는 헤더, 두 번째 섹터에는 Secure 이미지의 시작이 들어 있다. 나머지 서명 이미지와 slot 0 확정 trailer는 기록하지 않았다. 이 지점에서 USB와 다른 보드 전원을 모두 차단했다. 호스트는 J-Link USB 장치와 같은 VCOM1이 사라졌다가 다시 나타난 것을 관찰했다. 재인가 뒤 불완전한 배치를 읽어 확인했고, 진단 리셋에서 MCUboot가 `Unable to find bootable image`를 출력했다. [MCUboot 이미지 검증](https://docs.mcuboot.com/design.html)

재연결한 동일 J-Link에서 시험 중 바뀐 섹터에 원본을 기록했다. 복원 범위 전체의 SHA-256이 시험 전과 일치했다. M34 `1.0.1+1`가 확정 상태로 다시 부팅했고, EEPROM의 기존 32바이트 시험값과 1 KiB 미러 CRC `1c2cbc7b`가 일치했다. 같은 Mac 본딩으로 다시 페어링하지 않고 L4 암호화 연결을 열어 SMP 읽기가 성공했다. 이 시험의 전원 차단 지점은 부트로더와 일부 이미지 기록을 마친 경계다. 저장소 사본 기록 중 전원 차단은 아래 절에 기록했다. 개별 쓰기 연산 도중, swap 및 확정 시점의 전원 차단은 별도 검증 범위다. [전원 차단과 복원 실기 원장](<../04_검증 기록/evidence/m36-nrf54l15dk-relayout-power-loss-runtime.json>)

## Settings/ZMS 사본 기록 중 전원 차단

결합 이미지의 기준판 `2.3.0+0`과 시험판 `2.3.1+0`은 `app/ble.conf`로 기존 L4 본딩을 읽는다. 기준판의 TF-M은 기존 절차로 준비하고, 시험판만 `prepare_tfm.py --trial --stage-cut`으로 준비한다. 위 서명 절차에서 두 빌드에 `--settings-cut`을 적용하며 시험판에만 `--trial`을 추가한다. [시험 이미지 준비](../../tests/hil/nu54dk/m36_layout/prepare_tfm.py) · [Secure 계측 코드](../../tests/hil/nu54dk/m36_layout/secure_stage.h)

미확정 시험판의 Secure 코드가 36 KiB 원본의 길이와 CRC를 저널에 먼저 기록하고 사본의 첫 4 KiB를 쓴다. 다음 쓰기 전에 멈춘다. 대기 진입 전 Secure 안에서 첫 4 KiB가 원본과 같고, 나머지 32 KiB와 저널 유효 표식이 지워진 상태인지 확인했다. SWD에서는 시험판과 `image_ok=0xff`, 저널 길이와 유효 표식 값 `0xffffffff`만 확인했다. [Nordic RRAM 쓰기 동작](https://docs.nordicsemi.com/r/bundle/ps_nrf54l15/page/rramc.html-rram_write)

앞선 두 시도에서는 USB 분리를 감지하지 못해 각각 원상복원했다. 같은 서명 이미지로 재시험하면서 DK의 전원을 모두 끊었고, USB와 두 UART가 사라졌다가 같은 장치로 돌아오는 것을 확인했다.

전원 재인가 뒤 별도 리셋이나 플래시 쓰기 전에, MCUboot가 기준판 `2.3.0+0`으로 자동 롤백했음을 슬롯의 서명 범위와 `image_ok=0x1`로 확인했다. 저널 유효 표식은 `0xffffffff`였다. 이 물리 부팅의 Non-secure UART에서 기존 EEPROM의 1 KiB 미러 CRC `1c2cbc7b`와 32바이트 시험 구간 CRC `5b7ae884`가 일치했고, 같은 Mac 본딩으로 L4 암호화 GATT 읽기에 성공했다.

이어 캡처한 진단 리셋에서 TF-M Secure가 원본 CRC와 부분 사본을 대조해 `STAGE_REJECTED_PARTIAL`을 출력했다. EEPROM CRC가 다시 일치했고 새 페어링 없이 L4로 재연결했다. 시험 후 원래 M34 이미지와 복원 범위의 해시, EEPROM, 기존 BLE 본딩을 재확인했다. [사본 기록 중 전원 차단 실기 원장](<../04_검증 기록/evidence/m36-nrf54l15dk-settings-copy-power-loss-runtime.json>)

## Settings/ZMS 유효 표식 기록 직후 전원 차단

기준판 `2.4.0+0`과 시험판 `2.4.1+0`에 위의 `app/ble.conf`를 사용한다. 시험판에 `prepare_tfm.py --trial --stage-valid-cut`을 지정한다. 서명할 때는 두 이미지에 `sign_combined.py --settings-valid-cut`을 적용하고 시험판에만 `--trial`을 더한다.

시험판의 Secure 코드가 사본 36 KiB 전체와 길이·CRC를 기록한 다음 마지막 32비트 유효 표식 `0x4d333653`을 쓴다. 원본과 사본이 바이트 단위로 일치하고 저널이 유효한지 확인한 뒤 `STAGE_VALID_CUT_READY`를 출력하고 멈춘다. 이 지점에서 Nordic DK의 모든 전원을 차단했다. SWD에서 확인한 시험판의 상태는 미확정 `image_ok=0xff`였다.

재인가 후 별도 리셋이나 플래시 쓰기 전에 확정 기준판으로의 자동 롤백과 같은 저널 유효 표식을 확인했다. TF-M은 기준판 부팅 때마다 Secure RAM의 시험용 값 `m36_retained_receipt`을 초기화하고 완전한 사본을 검증했을 때만 유효 표식 값을 남긴다. 스테이징이 비어 있을 때 0이었던 값이 물리 재인가 후 `0x4d333653`이었고, 이어진 진단 리셋의 Secure UART에서 `STAGE_RETAINED`를 확인했다.

앱은 기존 ZMS에서 EEPROM과 본딩을 읽었다. 물리 재부팅의 Non-secure UART에서 1 KiB EEPROM 미러 CRC `1c2cbc7b`와 32바이트 시험 구간 CRC `5b7ae884`가 전원 차단 전과 일치했다. 기존 Mac 본딩으로 새 페어링 없이 L4 암호화 GATT를 읽었다. 시험 후 원래 M34 펌웨어를 복원했고 복원 범위의 SHA-256과 EEPROM 및 기존 본딩을 다시 확인했다. [유효 표식 기록 후 전원 차단 실기 원장](<../04_검증 기록/evidence/m36-nrf54l15dk-settings-validity-power-loss-runtime.json>)

## MCUboot offset swap 중 전원 차단

NCS 3.4.2의 MCUboot를 `python3 "$fixture/prepare_mcuboot_swap_cut.py" "$PWD" "$scratch/mcuboot"`로 복사하고, 위 MCUboot sysbuild 명령에서 `EXTRA_ZEPHYR_MODULES="$scratch/mcuboot"`를 설정한다. 기준판과 시험판은 `app/ble.conf`를 사용하고 `sign_combined.py --swap-cut`으로 각각 `2.5.0+0`, `2.5.1+0`을 서명한다. 시험판에만 TF-M 준비와 서명 명령의 `--trial`을 추가한다. [MCUboot 계측 준비](../../tests/hil/nu54dk/m36_layout/prepare_mcuboot_swap_cut.py)

0부터 세는 섹터 8에서 현재 기본 슬롯의 섹터를 보조 슬롯에 백업하고, 기본 슬롯 trailer에 진행 상태 `0x01`을 기록한 뒤 멈췄다. SWD로 다음 단계의 상태가 지워져 있고, 이미 교환된 두 헤더와 아직 교환되지 않은 이미지 조각이 각 서명 이미지와 일치하는 것을 확인한 뒤 DK의 모든 전원을 차단했다. [MCUboot offset swap과 복구 설계](https://docs.mcuboot.com/design.html#swap-using-offset-without-using-scratch)

재인가 후 MCUboot UART에서 `SWAP_RESUMED sector=8 status_idx=9 phase=2`를 포착했다. USB 재열거 후 UART를 읽을 수 있도록 계측용 부트로더는 해당 재개 지점에서 5초간 기다린 뒤 실제 swap을 이어간다. 별도 리셋이나 플래시 쓰기 전에 시험판이 정상 부팅했고, 기본 슬롯 서명 범위의 SHA-256과 trailer의 `copy_done=0x01`, `image_ok=0xff`를 확인했다.

시험판의 1 KiB EEPROM 미러 CRC `1c2cbc7b`와 32바이트 시험 구간 CRC `5b7ae884`가 차단 전과 같았다. 기존 Mac 본딩으로 새 페어링 없이 L4 암호화 GATT를 읽었다. 원래 M34 펌웨어를 복원한 뒤 복원 범위의 SHA-256, EEPROM과 기존 본딩을 확인했다. [MCUboot swap 중 전원 차단 실기 원장](<../04_검증 기록/evidence/m36-nrf54l15dk-mcuboot-swap-power-loss-runtime.json>)

## MCUboot 시험판 부팅 확정 직후 전원 차단

위 새 TF-M 레이아웃에 NCS 3.4.2의 offset swap MCUboot를 사용한다. 기준판과 시험판은 `app/ble.conf`를 사용한다. 시험판만 `prepare_tfm.py --trial --confirm-cut`으로 준비하고 `app/confirm.conf`를 추가한다. `sign_combined.py --confirm-cut`으로 기준판 `2.6.0+0`을 서명하고, `--trial`을 더해 미확정 시험판 `2.6.1+0`을 만든다. [시험판 설정](../../tests/hil/nu54dk/m36_layout/app/confirm.conf) · [Secure 시험 서비스](../../tests/hil/nu54dk/m36_layout/secure_stage.h)

시험판이 부팅한 뒤 기존 EEPROM과 L4 본딩을 읽고, J-Link로 기본 슬롯 서명 범위와 `copy_done=0x01`, `image_ok=0xff`를 확인했다. UART 요청과 코어를 멈춘 상태에서 읽은 첫 RAM 요청에서는 확정 응답을 얻지 못해 각각 원상복원했다. 최종 재시험에서는 코어를 실행 상태로 유지하며 J-Link로 ELF에서 확인한 Non-secure RAM의 시험용 변수 한 워드만 설정했다. 그 값을 받은 시험판이 Secure 확정 서비스를 호출했다. Secure 서비스는 시험 swap의 완료 상태를 확인하고 기본 슬롯의 `image_ok`를 `0x01`로 기록한 뒤 다시 읽었다. SWD에서 8 KiB trailer를 확정 전후로 비교해 해당 1바이트만 바뀐 것을 확인하고 DK의 전원을 모두 차단했다. [MCUboot 이미지 trailer](https://docs.mcuboot.com/design.html#image-trailer)

재인가 후 추가 리셋이나 확정 요청 전에 같은 `2.6.1+0` 시험판이 부팅했다. 기본 슬롯 서명 범위, 확정 trailer 전체, 보조 슬롯 기준판 헤더의 SHA-256이 차단 전과 일치했다. 기존 EEPROM의 1 KiB 미러 CRC `1c2cbc7b`와 32바이트 시험 구간 CRC `5b7ae884`가 같았고, 다시 페어링하지 않고 L4 암호화 GATT를 읽었다. 시험 후 원래 M34 펌웨어와 복원 범위의 SHA-256, EEPROM 및 기존 BLE 본딩을 재확인했다. [부팅 확정 전원 차단 실기 원장](<../04_검증 기록/evidence/m36-nrf54l15dk-mcuboot-confirm-power-loss-runtime.json>)

## 새 TF-M 레이아웃의 BLE 서명 업데이트

NCS 3.4.2의 offset swap MCUboot를 사용했다. 기준판 `2.7.0+0`은 `prepare_tfm.py --ble-update`로 준비하고 `app/ble.conf`와 `app/ble_update.conf`를 적용한다. 시험판 `2.7.1+0`은 `prepare_tfm.py --trial`과 `app/ble.conf`를 사용한다. 두 이미지는 `sign_combined.py --ble-update`로 서명하고 시험판에 `--trial`을 추가한다. [BLE 실기 설정](../../tests/hil/nu54dk/m36_layout/app/ble_update.conf)

기준판의 실기 GATT는 기존 Mac 본딩의 L4·16바이트 암호화 연결에서 업데이트를 받는다. Secure 서비스는 offset swap의 보조 슬롯 둘째 섹터부터 순서대로 기록하고, 선언된 데이터를 모두 받은 뒤에 시험 부팅 표식을 쓴다. 호스트 실기 클라이언트는 각 블록의 쓰기 응답을 기다린다. [실기 BLE 클라이언트](../../tests/hil/nu54dk/m36_layout/ble_update_client.py) · [MCUboot offset swap 배치](https://docs.mcuboot.com/design.html#swap-using-offset-without-using-scratch)

ECDSA 서명 TLV의 한 바이트만 바꾼 이미지를 BLE로 전송했다. 보조 슬롯에서 전송한 바이트의 SHA-256을 확인한 뒤 BLE로 재부팅을 요청했다. MCUboot가 보조 슬롯 이미지를 거부했고, 같은 확정 기준판이 부팅했다.

정상 이미지의 첫 16 KiB를 전송한 뒤 Mac에서 BLE 연결을 끊었다. 보조 슬롯에 같은 앞부분과 지워진 시험 부팅 표식이 남았다. 같은 본딩으로 다시 연결해 오프셋 0부터 전송했고, 재부팅 후 서명 시험판의 기본 슬롯 SHA-256이 일치했다. EEPROM의 1 KiB 미러 CRC `1c2cbc7b`와 32바이트 시험 구간 CRC `5b7ae884`가 유지됐고, 새 페어링 없이 L4 암호화 GATT를 읽었다. 시험 뒤 원래 M34 펌웨어, EEPROM, 기존 BLE 본딩을 복원 확인했다. [BLE 서명 업데이트 실기 원장](<../04_검증 기록/evidence/m36-nrf54l15dk-ble-signed-update-runtime.json>)

## 새 TF-M 레이아웃의 UART 서명 업데이트

Nordic DK의 온보드 J-Link와 연결된 UART20/VCOM1을 115200 8N1로 열고 MCUboot의 콘솔 SMP 복구 기능을 사용했다. MCUboot 진단은 UART30/VCOM0에서 수집했다. 위 결합 이미지 빌드에서 MCUboot에 `mcuboot_uart.conf`와 `mcuboot_uart.overlay`를 추가한다. 앱은 기준판과 시험판 모두 `app/ble.conf`를 적용하고, `sign_combined.py --uart-update`로 서명한다. 기준판은 `2.8.0+0`, 시험판은 `--trial`을 추가한 `2.8.1+0`이다. [MCUboot UART 설정](../../tests/hil/nu54dk/m36_layout/mcuboot_uart.conf) · [UART 배정](../../tests/hil/nu54dk/m36_layout/mcuboot_uart.overlay) · [MCUboot 시리얼 복구](https://docs.mcuboot.com/serial_recovery.html)

호스트 실기 클라이언트는 리셋 직후 MCUboot가 응답한 두 슬롯의 크기와 업로드 번호를 확인한다. 업로드 번호 2로 보조 슬롯의 둘째 섹터부터 서명 컨테이너를 전송하고, 각 블록의 응답 오프셋을 대조한다. 전체 이미지 수신 이후 검증된 이미지의 SHA-256으로 시험 부팅을 요청한다. [UART 실기 클라이언트](../../tests/hil/nu54dk/m36_layout/uart_update_client.py)

| 단계 | Nordic DK 실기 결과 |
| --- | --- |
| 서명 변조본 | ECDSA 서명 TLV에서 1비트만 바꾼 파일을 전송했다. 보조 슬롯의 읽기 해시가 일치했지만 MCUboot의 검증된 이미지 목록에 후보가 나타나지 않았고, 해시를 지정한 시험 부팅 요청은 `rc=5`로 거부됐다. 리셋 후 확정 기준판이 부팅했다. |
| 전송 중단 | 정상 이미지의 16 KiB 응답을 받은 뒤 Mac에서 UART를 닫았다. 보조 슬롯의 앞부분은 일치했고, 전송하지 않은 뒷부분은 직전 거부 이미지와 일치했다. 시험 부팅 표식은 비어 있었다. UART를 다시 열어 리셋했고 기준판이 부팅했다. |
| 재전송과 보존 | 오프셋 0부터 정상 이미지를 다시 전송했다. MCUboot가 시험 부팅 요청을 수락하고 swap 후 `2.8.1+0`을 부팅했다. EEPROM의 두 CRC가 일치했고 새 페어링 없이 기존 L4 본딩으로 보호된 GATT를 읽었다. |

첫 실행에서는 전송하지 않은 RRAM이 지워져 있어야 한다는 호스트 단언에서 검사가 멈췄다. NCS의 RRAM 드라이버는 명시적 지우기를 요구하지 않으므로, 같은 이미지로 재시험해 전송하지 않은 영역이 직전 거부 이미지와 일치하고 시험 부팅 요청이 걸리지 않은 것을 확인했다.

시험 후 원래 M34 펌웨어를 복원했다. 복원 범위의 SHA-256과 EEPROM 응답, 기존 L4 본딩을 시험 전과 대조했다. 복원 점검의 마지막 `STOP` 명령은 M34 시험 앱을 중지한다. 다음 실기에서 M34 앱을 다시 확인할 때에는 소프트웨어 리셋으로 재개한다. [UART 서명 업데이트 실기 원장](<../04_검증 기록/evidence/m36-nrf54l15dk-uart-signed-update-runtime.json>)

## 새 TF-M 레이아웃의 외장 SPI NOR 서명 업데이트

Nordic DK의 온보드 MX25R6435F에서 JEDEC ID `c22817`과 4 KiB 섹터를 확인했다. MCUboot 보조 슬롯은 칩의 오프셋 `[0x700000, 0x79F000)` 636 KiB에 배정했다. 이미지 시작은 둘째 섹터 `0x701000`이다. 내부 RRAM의 기본 슬롯, TF-M 실행 주소, 이전 스테이징, LittleFS, Settings/ZMS는 기존 주소를 사용한다. [외장 슬롯 DTS](../../tests/hil/nu54dk/m36_layout/mcuboot_external.overlay) · [Nordic DK 외장 메모리](https://docs.nordicsemi.com/r/bundle/ug_nrf54l15_dk/page/ug/nrf54l15_dk/hw_desription/external_memory.html)

Mac은 가드가 적용된 온보드 J-Link로 서명 이미지를 MCUboot 실기용 SRAM 버퍼에 전송한다. DK는 SPIM00을 통해 외장 슬롯에 기록하고 읽어 준다. MCUboot는 외장 슬롯에서 이미지를 읽어 기존 ECDSA 검증과 offset swap을 수행한다. UART는 부팅 로그에 사용한다. MCUboot 빌드의 `mcuboot_EXTRA_CONF_FILE`과 `mcuboot_DTC_OVERLAY_FILE`에 각각 `mcuboot_external.conf`와 `mcuboot_external.overlay`를 추가한다. `mcuboot_EXTRA_ZEPHYR_MODULES`에는 `external_stage`의 절대 경로를 지정한다. 앱 두 개는 `app/ble.conf`를 적용해 만들고 `sign_combined.py --external-update`로 `2.9.0+0`과 `2.9.1+0`으로 서명한다. 시험판에는 `--trial`을 추가한다. [실기용 외장 플래시 모듈](../../variants/nu54dk/signed_update/external_stage.c) · [호스트 전송 코드](../../tests/hil/nu54dk/m36_layout/external_stage_client.py)

| 단계 | Nordic DK 실기 결과 |
| --- | --- |
| 서명 변조본 | ECDSA 서명의 1비트를 바꾼 파일을 외장 슬롯에 전송했다. 읽기 해시가 일치했고, MCUboot는 외장 슬롯 이미지를 거부한 뒤 확정판 `2.9.0+0`을 부팅했다. |
| 전송 중단 | 정상 이미지의 첫 16 KiB 기록 뒤 J-Link 전송 세션을 닫았다. 다시 연결해 그 앞부분이 일치하고 미전송 구간과 시험 부팅 표식이 비어 있음을 확인했다. 불완전 이미지의 시험 부팅 요청은 거부됐고 확정판이 부팅했다. |
| 정상 재전송 | 오프셋 0부터 정상 이미지를 다시 보내고 외장 슬롯 읽기 SHA-256을 대조했다. MCUboot가 시험판 `2.9.1+0`을 부팅했다. 기존 EEPROM의 두 CRC가 일치했고 새 페어링 없이 기존 BLE L4 본딩으로 보호된 GATT를 읽었다. |
| 확정 전 롤백 | 시험판을 확정하기 전에 리셋하자 MCUboot가 외장 슬롯의 이전 이미지로 롤백했다. 확정판에서 기존 EEPROM의 두 CRC와 BLE L4 암호화 재연결을 확인했다. |

시험 시작 전 외장 슬롯의 전체 시험 구간이 비어 있는 것을 확인했다. 시험 후 그 구간만 지우고 다시 비어 있는지 확인했다. 원래 M34 펌웨어는 내부 플래시 읽기 SHA-256, EEPROM 응답과 기존 본딩까지 대조했다. [외장 SPI NOR 실기 원장](<../04_검증 기록/evidence/m36-nrf54l15dk-external-signed-update-runtime.json>)

## Arduino Feature set

Nordic nRF54L15 DK와 NCS 3.4.2에서 아래 개발용 프로파일을 선택할 수 있다. Arduino의 기본값은 기존 loaderless `Standard peripherals`다. `TF-M /ns`와 `Secure BLE DFU`도 기존 메뉴에서 선택할 수 있다.

| 선택 ID | Non-secure 앱에 추가되는 기능 | MCUboot에 추가되는 기능 | 보조 슬롯 |
| --- | --- | --- | --- |
| `tfm_dfu_ble` | 기존 L4 본딩을 사용하는 GATT 업데이트, Settings/ZMS | 공통 MCUboot | 내부 RRAM |
| `tfm_dfu_uart` | 공통 TF-M 앱 설정 | UART20/VCOM1 직렬 복구 | 내부 RRAM |
| `tfm_dfu_spi_nor` | 공통 TF-M 앱 설정 | SPIM00, SPI NOR, SWD 전송용 SRAM mailbox | DK의 MX25R6435F 예약 구간 |

세 프로파일은 한 앱 설정과 레이아웃을 공유한다. Secure와 Non-secure를 한 ECDSA P-256 MCUboot 컨테이너로 서명한다. 앱의 링크 구간은 492 KiB Flash와 128 KiB RAM이다. MCUboot의 두 슬롯과 스테이징 주소는 위 레이아웃을 따르며 LittleFS·Settings 주소는 기존 보드와 같다. UART와 SPI NOR에서 Blink는 BLE와 Settings를 링크하지 않는다.

CLI나 IDE 프로세스의 환경에 저장소 외부 ECDSA P-256 PEM 경로를 `NUCODE_DFU_SIGNING_KEY`로 지정한다. `Nordic DK onboard J-Link (exact serial)`과 `NUCODE_PROBE_UID`를 사용해 MCUboot 및 확정 기본 슬롯을 담은 설치용 HEX를 업로드한다. 별도의 `*.update.bin`은 해당 프로파일과 같은 키로 서명된 전송용 파일이다. BLE에는 미리 등록된 L4 본딩이 필요하다. UART는 리셋 후 3.5초 복구 창을 제공한다. SPI NOR는 리셋 후 4.5초 동안 예약된 보조 슬롯을 다루는 SWD mailbox를 제공한다.

개발 보드의 첫 설치는 해당 레이아웃에 준비된 빈 보조 슬롯에서 한다. 시험 펌웨어의 부팅 확정은 시험 서비스의 별도 절차로 다룬다. 초기 Arduino Feature set 실기에서는 동일 Blink의 빌드·설치·부팅을 확인했다. 변조 거부와 전송 중단 후 재시도는 앞 절의 전송별 실기에 기록했다. [Feature set 실기 원장](<../04_검증 기록/evidence/m36-nrf54l15dk-feature-sets-runtime.json>)

동일 Blink를 빌드한 링커의 실사용량이다. 표의 모든 값은 바이트이며 각 셀은 Flash / RAM이다.

| Feature set | Arduino 앱 | TF-M Secure | MCUboot |
| --- | ---: | ---: | ---: |
| Standard | 81,884 / 29,424 | — | — |
| TF-M BLE | 155,116 / 49,300 | 62,452 / 30,140 | 29,276 / 16,984 |
| TF-M UART | 42,968 / 21,648 | 57,972 / 30,132 | 37,864 / 20,600 |
| TF-M 외장 SPI NOR | 42,968 / 21,648 | 57,972 / 30,132 | 37,220 / 25,480 |

MCUboot의 RAM은 앱으로 넘긴 뒤 재사용된다. 표의 Flash는 링크된 이미지 크기이며 업데이트 슬롯·서명 패딩 예약량은 위 레이아웃에서 확인한다.

### 통합 Feature set 서명 전송

NCS 3.4.2와 Nordic DK 한 대에서 Feature set별 Arduino 시험 스케치의 기준판과 시험판을 빌드했다. 두 이미지의 버전은 `0.8.0+0`이며 앱 역할, SHA-256, 기본 슬롯 확정 표식으로 구분했다. 초기 기준판은 온보드 J-Link로 설치하고, 시험판의 `update.bin`은 선택한 전송으로 보조 슬롯에 보냈다. 세 경로에서 전송 바이트가 보조 슬롯과 일치했다. 시험 부팅에서는 실행 역할, 기본 슬롯의 시험판 바이트와 미확정 표식을 확인했다. 리셋 후에는 기준판 역할, 기준판 바이트와 확정 표식을 확인했다. MCUboot의 swap 로그를 수신한 경우에는 원장에 함께 남겼다.

시험 스케치는 모든 프로파일에서 기존 EEPROM 프레임과 BLE 본딩 레코드를 읽었다. UART·외장 SPI NOR는 BLE를 추가하지 않고 본딩 레코드의 동일성을 확인했다. BLE는 기존 L4 연결의 보호된 GATT 값도 기준판·시험판·롤백 뒤에 각각 확인했다. 시험 뒤 기존 펌웨어·LittleFS·EEPROM을 대조하고 같은 BLE 본딩으로 재연결했다. [시험 스케치](../../tests/hil/nu54dk/m36_layout/arduino_transfer/README.md) · [전송·롤백 원장](<../04_검증 기록/evidence/m36-nrf54l15dk-feature-sets-transfer-runtime.json>)

### 통합 BLE Feature set의 두 번째 swap 상태 기록 직후 전원 차단

NCS 3.4.2의 Nordic DK `tfm_dfu_ble` 기준판과 시험판을 다시 사용했다. 기존 L4 본딩으로 시험판을 보조 슬롯에 전송했다. Arduino가 빌드한 MCUboot에 하드웨어 중단점을 걸어, 0부터 세는 섹터 45의 두 번째 상태 기록 함수가 성공 반환한 직후 코어를 멈췄다. 기본 슬롯 trailer의 섹터 45 상태 `0x01`과 `0x02`, 그리고 다음 섹터의 지워진 상태를 확인했다. 앞선 실기의 중단 지점은 섹터 8의 첫 번째 상태 기록 직후였다.

DK의 모든 전원을 차단했다가 재인가했다. 추가 리셋이나 프로그램 쓰기 전에 서명 시험판이 부팅했다. 섹터 45의 보조 슬롯 기준판 백업은 그대로였고, 차단 전 기본 슬롯에 기준판 데이터가 있던 섹터 46은 시험판과 일치했다. 기본 슬롯 서명 이미지 전체와 미확정 표식, 기존 EEPROM CRC와 같은 L4 본딩의 보호된 GATT 읽기를 확인했다. 초기 MCUboot UART 배너는 미수집으로 기록했다. 재개 판정은 차단 전후의 슬롯 바이트와 실행 이미지에 근거했다. 개별 플래시 쓰기 연산 중의 전원 차단은 별도 검증 항목이다. [MCUboot 재개 설계](https://docs.mcuboot.com/design.html#resumed-swaps) · [실기 원장](<../04_검증 기록/evidence/m36-nrf54l15dk-feature-set-swap-second-phase-power-loss-runtime.json>)

### 통합 Feature set의 KMU 슬롯 128 배정

Nordic DK용 `tfm_dfu_ble`, `tfm_dfu_uart`, `tfm_dfu_spi_nor`의 기본 구성에서는 기존 보호형 AES-128 키의 슬롯 128을 재배정할 필요가 없다. NCS 3.4.2로 기본 Blink를 세 번 빌드해 Secure ELF를 확인했다. 세 빌드 모두 Secure PSA의 AES-GCM·KMU 경로를 링크했고, 이전 Nordic DK 실기에서 사용한 기준판·시험판과 KMU 접근 정책 테이블이 바이트 단위로 일치했다. 기본 Non-secure 호출자는 슬롯 0–179에 접근할 수 있으며, 보호형 AES-128 키는 물리 슬롯 하나를 사용한다. 슬롯 180 이상은 NCS 예약 범위다. [NCS 3.4.2 CRACEN 접근 정책](https://github.com/nrfconnect/sdk-nrf/blob/f0b8ad4c737745efc407b294d99fbc2279ea09a1/subsys/nrf_security/src/drivers/cracen/cracenpsa/src/cracen_psa_builtin_key_policy.c)

KMU의 키 데이터는 CPUAPP 이미지 영역 밖의 SICR에 있다. 설치 HEX의 기록 범위는 CPUAPP의 MCUboot와 기본 슬롯에 들어갔다. swap의 보조 슬롯은 BLE와 UART에서 CPUAPP RRAM에, 외장 SPI NOR 프로파일에서 DK의 SPI NOR에 있다. MCUboot는 ELF에 포함된 ECDSA P-256 공개키로 이미지 서명을 검증한다. [Nordic nRF54L15 KMU 명세](https://docs.nordicsemi.com/r/bundle/ps_nrf54l15/page/kmu.html) · [빌드·주소·정책 대조 원장](<../04_검증 기록/evidence/m36-nrf54l15dk-feature-sets-kmu-slot-audit.json>)

앞선 DK 실기에서는 TF-M 전환 전 펌웨어에서 슬롯 128 키를 한 번 생성했다. TF-M 기준판, 시험 부팅, 미확정 롤백 뒤 기준판에서 각각 같은 암호문을 복호화했고, 변조 태그를 거부했다. 이번에는 슬롯 재배정 조건이 성립하지 않아 DK에서 키 이전이나 복호화를 다시 실행하지 않았다. 호출자별 키 정책을 켜거나 다른 키 스킴·예약 범위를 적용하면 별도로 호환성을 확인한다. 번들 `NUCODE_Crypto`의 지원 범위는 `standard`와 `ble`이다. [기존 KMU 실기 원장](<../04_검증 기록/evidence/m36-nrf54l15dk-kmu-rollback-runtime.json>) · [라이브러리 지원 설정](../../libraries/NUCODE_Crypto/zephyr/feature.yml)

## M36 마감 판정

검증 범위는 NCS 3.4.2와 Nordic DK 한 대의 개발용 TF-M 프로파일이다. 합격 기준별 결과와 공개 전 확인할 범위는 마감 원장에서 확인한다. 기기 내 저장소 원본을 읽는 경로, 검증용 사본과 J-Link 복원에는 각각의 실기 근거를 연결했다. [M36 마감 원장](<../04_검증 기록/evidence/m36-closure.json>)

통합 프로파일의 MCUboot에서 새 시험·영구 업데이트를 요청할 때 기본 슬롯과 보조 슬롯의 서명된 보안 카운터를 비교하도록 했다. 보조 슬롯의 값이 낮거나 누락된 경우 MCUboot가 업데이트를 거부한다. 미확정 시험판의 자동 롤백은 MCUboot의 별도 경로로 실행된다. Arduino 빌드의 `NUCODE_DFU_SECURITY_COUNTER` 기본값은 `1`이다. M37에서는 시험 키 A·카운터 1에서 키 B·카운터 2로 교체하고 낮은 카운터 거부와 승인 이미지 유선 복구를 확인했다. [카운터와 복구 이미지 선택](../05_릴리스/v0.8.0/SIGNING_RECOVERY.md) [MCUboot 공통 설정](../../variants/nu54dk/signed_update/mcuboot.conf)

UART 개발 프로파일은 MCUboot의 슬롯 선택형 유선 복구 기능을 사용한다. 검증용 클라이언트는 보조 슬롯의 payload 한도를 검사한다. M37에서는 UART 보조 슬롯의 쓰기 한도와 기본 슬롯 쓰기 거부, Non-secure 코드·Secure 스테이징의 쓰기 보호를 기기에서 확인했다. [M37 실기 원장](<../04_검증 기록/evidence/m37-nrf54l15dk-release-boundaries-runtime.json>) [UART 설정](../../variants/nu54dk/signed_update/mcuboot_uart.conf) · [검증용 UART 클라이언트](../../tests/hil/nu54dk/m36_layout/uart_update_client.py)
