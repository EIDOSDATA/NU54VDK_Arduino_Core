# nRF54L15에서 Matter를 지원하기 위한 사전 조사

2026-12-13 · [v0.10.0 실행 계획](../TODO_v0.10.0.md) · [조사 원장과 샘플별 구성](<../04_검증 기록/evidence/m42-matter-sdk-survey-windows11.json>) · [SDK 고정 정보](../../tools/ci/ncs-3.4.2.lock.json)

**권장 시작점은 Nordic nRF54L15 DK에서 BLE로 등록하고 Thread로 동작하는 기기다.** 먼저 공장 데이터, 사용자 저장소, 펌웨어 갱신 공간이 함께 들어가는지 확인한다. 그 다음 `template`을 Arduino 실행 구조에 결합하고 `light_bulb`로 양방향 제어를 검증한다. NU54VDK는 메모리와 빌드 적합성부터 판정하며 실물 시험은 보류한다. 0.9.0에 Matter 메뉴는 없다.

**후속 결과** — [W03에서 Arduino용 보드 정의로 빌드한 여섯 구성](<../02_빌드 설계/17_M42_Matter_메모리_실측.md>)은 아래 W01의 원본 SDK 배치를 조정했다. 기존 사용자 영역 68 KiB를 남긴 뒤 서명 이미지가 들어가는지 확인했다. [W04](<../02_빌드 설계/18_M42_Matter_사용자_데이터_보호.md>)에서 프로필 간 전환을 거부하는 조건을 정했다. [W05](<../02_빌드 설계/19_M42_Matter_보안과_시험_장비.md>)에서 시험 키와 자동 초기화 설정, Windows 장비를 대조했다. [M43-W01](<../02_빌드 설계/20_M43_Matter_Arduino_빌드.md>)에서 전용 프로필의 내장 비압축 OTA 수신 주소를 고치고 모의 저장장치로 확인했다. 기기에서의 교환과 복귀는 미검증이다.

## 확인한 기준선

- `main` `5be29b8a`의 SDK 검증 도구로 이 PC의 활성 West 프로젝트 53개와 매니페스트를 대조했다. NCS 3.4.2 `f0b8ad4c`, Zephyr 4.4.2 `9133dab6`, Matter `1206d45d`, OpenThread `0fe68ff2`, 보드 `fe65f2f0`, Windows 도구 번들 `5f5ef0cea0`을 사용한다.
- [NCS의 west.yml](https://github.com/nrfconnect/sdk-nrf/blob/f0b8ad4c737745efc407b294d99fbc2279ea09a1/west.yml#L161-L178)이 `modules/lib/matter`에 Nordic의 `sdk-connectedhomeip`을 지정한다. 버전 태그는 SDK의 `v3.4.2`다. 이 숫자만 보고 Matter 규격 버전이나 인증 상태를 표시하지 않는다. 설치본에서 `nlio`, `nlassert`, `pigweed`, `jsoncpp`와 GN·Ninja를 확인했다.
- 고정 SDK의 `nrf/doc/nrf/protocols/matter/getting_started/hw_requirements.rst`와 [Nordic 하드웨어 요구 사항](https://nrfconnectdocs.nordicsemi.com/addons/ncs-matter/latest/matter/getting_started/hw_requirements.html)을 대조했다. nRF54L15의 경로는 Thread이며 기본 업데이트 구성은 1.5 MB 이상 외장 메모리를 전제한다. Wi-Fi 실드 예제는 이 보드의 근거에서 제외했다. 아래 수치와 샘플 목록은 설치한 3.4.2에서 가져왔다.
- [당시 3.4.0의 M17 실패](../../coverage/ncs-v3.4.0/records/nrf.matter-template.json)는 보존한다. [M40의 DK 두 대 시험](<../04_검증 기록/evidence/m40-ncs342-thread-two-dk.json>)은 UART로 Thread 데이터셋을 넣고 UDP·재가입을 확인했다. BLE 등록, Border Router를 통한 제어 및 Matter 패브릭 인증은 이번에 새로 시험해야 한다.

## 저장소 충돌과 업데이트 선택

CPUAPP의 RRAM은 1,524 KiB, RAM은 256 KiB다. 아래는 3.4.2 [Matter 파티션 정의](https://github.com/nrfconnect/sdk-nrf/tree/f0b8ad4c737745efc407b294d99fbc2279ea09a1/dts/samples/matter)와 [Arduino 저장소 DTS](../../dts/nucode/nu54dk-arduino-storage.dtsi)를 비교한 값이다. 단위는 KiB이며 주소의 끝은 포함하지 않는다.

| 구성 | 부트로더 | 실행 슬롯 | 업데이트 슬롯 | 영속 저장소 |
| --- | ---: | ---: | --- | --- |
| 일반 Arduino | 없음 | 1,456 | 없음 | LittleFS 32 + Settings 36 |
| SDK Matter 기본 | 52 | 1,428 | 외장 MX25R64에 1,428 | 공장 데이터 4 + storage 40 |
| SDK Matter 내부 압축 | 52 | 864 | 내부 564 | 공장 데이터 4 + storage 40 |

기존 LittleFS `[0x16C000, 0x174000)` 중 앞 24 KiB가 SDK의 이미지 영역, 다음 4 KiB가 `factory-data`, 마지막 4 KiB가 `storage`와 겹친다. 기존 Settings `[0x174000, 0x17D000)`도 전부 SDK의 `storage` 범위다. 실제 쓰기 전부터 파티션이 충돌한다. 내부 압축으로 바꿔도 이 문제는 남는다.

**첫 계산안** — 기존 사용자 영역 68 KiB와 별도 공장 데이터·저장소 44 KiB, 부트로더 52 KiB를 모두 확보하면 두 내부 슬롯에 쓸 수 있는 합계는 `1,524 − 68 − 44 − 52 = 1,360 KiB`다. 실행 슬롯을 864 KiB로 두면 업데이트 슬롯 상한은 496 KiB다. 이는 추가 정렬·트레일러와 다른 예약 공간을 빼기 전의 값이다. 서명 후 크기는 이보다 작아야 하며 앱 변경에 따라 압축률도 바뀐다. 기존 `storage` 공유는 키 충돌·초기화·공간 고갈 검증 전까지 가정하지 않는다.

- **Nordic DK** — 외장 슬롯을 대조군으로 사용한다. 서명·설치와 시험 부팅·복귀 지원 여부를 실제 부트 모드별로 판정한다. [M36의 TF-M 레이아웃](<../01_아두이노 코어 설계/25_M36_Nordic_DK_메모리_레이아웃과_롤백.md>)은 별도 설계다. M40 실기의 임시 Settings 주소도 재사용하지 않는다.
- **NU54VDK** — 외장 NOR가 없다. `template/sysbuild_internal.conf`는 `OVERWRITE_ONLY`와 압축을 함께 켠다. [Nordic MCUboot 압축 설명](https://nrfconnectdocs.nordicsemi.com/ncs/latest/nrf/app_dev/bootloaders_dfu/mcuboot_image_compression.html)에 따라 설치 후 이전 이미지 자동 복귀는 지원되지 않는다. 서명 불일치 거부, 전원 중단 후 복구, 새 펌웨어 최초 부팅 실패 후 복구는 각각 별도 판정한다.
- **프로필 전환** — 일반 앱은 0번 주소에서 시작하고 Matter 부트로더·데이터 영역을 모른다. 양방향 전환에서 대상 섹터와 기존 레이아웃을 확인하고, 앱·부트로더·공장 데이터 각각의 쓰기를 분리한다. 영역 중첩, 크기 초과, 복구 경로 미확인 시 업로드를 차단하는 설계를 먼저 검토한다.

**비압축 비교안** — 내부 압축 빌드에서 얻은 `template`의 실행용 서명 이미지는 573,708 B다. 이 크기라면 내부에서 시험 부팅과 복귀를 지원하는 구성도 검토할 가치가 있다. 예를 들어 1,360 KiB 중 실행 676 KiB와 갱신 680 KiB를 배치하면 4 KiB가 남는다. [MCUboot의 offset 교환 방식](https://docs.mcuboot.com/design.html)은 같은 섹터 크기와 갱신 쪽의 추가 섹터를 사용할 수 있다. W03은 이 계산안으로 부트로더·트레일러·교환 공간을 포함해 FTD 조명 샘플까지 대조했다. Arduino 통합 후 크기와 전원 차단 복구는 후속 검증 항목이다. DK 원본 외장 구성의 교환 방식과 구분한다.

## 윈도우에서 실행한 SDK 빌드

Windows 11 Pro 빌드 26300에서 Nordic의 `nrf54l15dk/nrf54l15/cpuapp` 대상으로 `sample.yaml`의 Release 두 구성을 각각 빈 디렉터리에 빌드했다. Arduino 보드 정의, Arduino 패치, 프로브, 컨트롤러를 사용하지 않았다. [빌드별 명령 인수·SHA-256·설정·이미지 길이](<../04_검증 기록/evidence/m42-matter-sdk-survey-windows11.json>)를 남겼다.

| 측정 항목 | 내부 압축 `release.internal` | 외장 `release` |
| --- | ---: | ---: |
| SDK 원본 빌드 | 성공 | 성공 |
| MCUboot 설정 | `OVERWRITE_ONLY` | `SWAP_USING_MOVE` |
| 앱 링크 FLASH / RAM (B) | 573,500 / 164,828 | 573,516 / 164,092 |
| 부트로더 링크 FLASH / RAM (B) | 42,704 / 181,208 | 43,464 / 23,680 |
| 실행용 서명 HEX의 실제 주소 범위 크기 (B) | 573,708 | 573,724 |
| 갱신용 서명 BIN (B) | 349,071 | 573,724 |
| `matter.ota` (B) | 349,180 | 573,833 |

**판정** — 내부 압축 파일은 496 KiB 가정에서 158,833 B가 남는다. 이 값은 `template`의 서명 BIN만 뺀 수치다. 트레일러·정렬과 Arduino 런타임·조명 앱은 포함하지 않았다. 부트로더와 앱은 다른 시점에 실행하므로 표의 RAM을 합산하지 않는다. 등록 중 RAM 최고 사용량과 기기 제어·업데이트는 실측 전이다.

두 구성의 `OPENTHREAD_MTD`, `CHIP_OTA_REQUESTOR`, `SETTINGS_ZMS`와 기본 개발 인증서를 확인했다. 외장 구성에는 운영 키 이전 옵션이 추가된다. 두 결과의 크기 차이를 압축 효과만으로 해석하지 않는다. 내부 이미지의 헤더에서 LZMA2 플래그를 확인하고 `matter.ota` 안의 업데이트 묶음 및 그 안의 서명 BIN을 실제 파일과 대조했다.

**빌드 경고와 판정 범위**

- 내부 구성에서 `BOOT_DECOMPRESSION`이 실험 단계라는 경고가 있었다. 두 구성 모두 MCUboot 개발 키를 사용했고 사전 빌드한 Thread 라이브러리와 assertion 옵션이 달랐다.
- 외장 구성에서는 `Unable to determine erase size/total size of slot1 partition` 경고가 나왔다. 계산된 최대 섹터 수 357은 외장 플래시 실측 근거로 사용할 수 없다. W03에서 변경한 배치의 섹터 수와 슬롯 끝 주소를 설정과 대조했다. 외장 칩의 지우기·쓰기는 실기에서 확인해야 한다.
- 빌드 이후 첫 별도 서명 검사에서 SDK 실행 환경이 빠져 Python `ctypes` 오류가 났다. 빌드 때와 같은 도구 환경을 적용해 동일 산출물을 `imgtool verify`로 재검사했다. 내부·외장 두 구성의 서명 HEX와 BIN 네 파일이 모두 통과했다.

### 빌드 재현

고정 SDK 도구 환경을 적용한 뒤 West 작업공간 루트에서 실행한다. 출력 폴더는 각각 빈 경로를 사용한다. 이 명령은 빌드만 수행한다.

```powershell
python -m west build -b nrf54l15dk/nrf54l15/cpuapp --sysbuild -d build-int nrf/samples/matter/template -o=-j5 -- -DFILE_SUFFIX=internal -Dtemplate_EXTRA_CONF_FILE=prj_release.conf
python -m west build -b nrf54l15dk/nrf54l15/cpuapp --sysbuild -d build-ext nrf/samples/matter/template -o=-j5 -- -DFILE_SUFFIX=release -DCONFIG_NCS_SAMPLE_MATTER_OPERATIONAL_KEYS_MIGRATION_TO_ITS=y
```

각 출력의 `zephyr/.config`, `template/zephyr/{.config,zephyr.dts,zephyr.map}`, `mcuboot/zephyr/.config`, `domains.yaml`을 함께 확인한다. 실행 이미지 길이는 `zephyr.signed.hex`의 마지막 데이터 주소에서 첫 주소를 빼고 1을 더한다. 업데이트 길이는 `zephyr.signed.bin`의 바이트 수다. 두 길이를 MCUboot 헤더·본문·보호 TLV·서명 TLV 합계와 대조한다. 개발용 공장 데이터·QR·서명 키를 공유하지 않는다.

## 샘플별 이식 순서

고정한 [NCS Matter 샘플](https://github.com/nrfconnect/sdk-nrf/tree/f0b8ad4c737745efc407b294d99fbc2279ea09a1/samples/matter)의 `sample.yaml`에서 `platform_allow`에 `nrf54l15dk/nrf54l15/cpuapp` 또는 그 `/ns`가 정확히 들어간 `sysbuild`·`build_only` 항목을 셌다. 일반 33개와 TF-M용 `/ns` 6개다. 이 숫자는 허용된 빌드 정의 수다. 실제 빌드 결과, CI가 선택하는 `integration_platforms`, 실물 호환성은 따로 센다. FTD는 Full Thread Device, MTD는 Minimal Thread Device를 뜻하며 표는 샘플 기본 설정을 따른다.

| 순서 | 샘플 | 역할 | 일반 / ns | Arduino에서 확인할 동작 |
| --- | --- | --- | ---: | --- |
| 1 | `template` | MTD | 7 / 2 | 공통 초기화, 등록 창, 기기 정보와 재부팅 유지. 기본 ZAP은 endpoint 0만 갖는다. |
| 2 | `light_bulb` | FTD | 4 / 1 | endpoint 1의 On/Off·Level Control, LED와 로컬 버튼의 양방향 상태 반영 |
| 3 | `contact_sensor` | MTD | 2 / 0 | Boolean State 변경과 구독, 입력 튐과 재접속 |
| 4 | `temperature_sensor` | MTD | 2 / 0 | Temperature Measurement 단위·경계·결측 처리 |
| 5 | `light_switch` | MTD | 3 / 1 | Binding 설정과 두 번째 기기의 조명 제어, 연결 해제 |
| 6 | `thermostat` | MTD | 2 / 1 | 온도 입력과 설정값 범위, 잘못된 쓰기 거부 |
| 7 | `window_covering` | MTD | 7 / 0 | 위치·정지 명령과 상태 보고, 모의 경로와 실물 분리 |
| 8 | `closure` | FTD | 2 / 0 | Closure Control의 명령·진행·오류 상태 |
| 9 | `manufacturer_specific` | MTD | 1 / 1 | NordicDevKit 확장 클러스터와 생성 코드의 일치 |
| 10 | `smoke_co_alarm` | MTD | 3 / 0 | 모의 상태·경보 이벤트 전달만 시험. 감지 성능과 안전 인증은 범위 밖 |

`FILE_SUFFIX=internal`은 이 DK의 `template` 두 구성에서만 명시됐다. 두 개는 일반 7개에 포함된다. 따라서 조명 등 다른 예제는 내부 압축 적합성을 각각 새로 확인한다. `lock`은 별도 Door Lock and Access Control Add-on으로 옮겨졌고 `common`은 공통 소스다. `applications/matter_bridge`와 `applications/matter_weather_station`의 빌드 정의에는 대상 DK가 없다.

## Arduino 통합에서 먼저 바꿀 부분

1. **패키지의 SDK 선택 · W02 수정 완료** — [W01 당시 함수](https://github.com/EIDOSDATA/NU54VDK_Arduino_Core/blob/5be29b8ad8d5d42e1f56321786c10fc4ff478557/packaging/boards-manager/nu54_package_impl/native.py)는 `0.9.0`에서 3.4.2를, 새 버전 `0.10.0-rc.1`과 `0.10.0`에서 3.4.0을 골랐다. [수정한 함수](../../packaging/boards-manager/nu54_package_impl/native.py)는 버전에 관계없이 3.4.2를 선택한다. [설치본·ELF 검증](<../04_검증 기록/evidence/m42-ncs342-only-windows11.json>)을 마쳤다. M45에서는 [실제 배포 소스](../../tools/ci/host_native_package.py)와 [설치 소비자 검사](../../tools/ci/host_native_package_consumer.py)에 공개할 버전과 예제 수를 확정하고 공개 경로로 다시 시험한다.
2. **빌드와 저장소** — [보드 메뉴](../../boards.txt)의 실제 Arduino 대상은 `nrf54l15dk/nrf54l15/cpuapp/nu54dk`다. [프로필](../../variants/nu54dk/profiles)에 Matter 전용 구성을 추가한다. [빌더](../../tools/nu54-builder/src/nu54_builder_impl)의 `common.py`, `configuration.py`, `build.py`, `cache.py`와 `signed_update.py`에서 SDK·허용 기능, sysbuild, 최종 DTS·Kconfig와 산출물을 검증한다. 스케치 설정으로 부팅·서명·공장 영역을 바꿀 수 없어야 한다.
3. **보드와 LED** — 업로드 프로브를 Nordic DK로 설정해도 `/nu54dk` 대상은 그대로다. [보드 정의](../../board_package/NU54DK_Zephyr_DTS/boards/nucode/nu54dk/nu54dk_common.dtsi)는 `mx25r64` 노드가 없고 `pwm-led0`이 PWM20 채널 0에 연결된다. [SDK 조명 오버레이](https://github.com/nrfconnect/sdk-nrf/blob/f0b8ad4c737745efc407b294d99fbc2279ea09a1/samples/matter/light_bulb/boards/nrf54l15dk_nrf54l15_cpuapp.overlay)는 `mx25r64`와 `pwm-led1`, PWM20 채널 1을 사용한다. 두 PWM 출력 모두 P1.10을 쓰므로 핀만 대조하면 차이를 놓친다. DK 전용 대상 또는 오버레이를 선택하고 최종 DTS의 별칭·핀·채널 및 Arduino의 PWM 소유권을 대조한다.
4. **생성 코드** — SDK의 `common/cmake/data_model.cmake`는 `BYPASS_IDL`과 사전 생성된 `zap-generated`를 쓴다. 첫 단계에서는 ZAP 입력과 생성 소스를 함께 고정한다. 생성 도구 버전과 해시를 남기고 생성물·파티션·SDK 변경에 캐시를 무효화한다. [ZIP 입력 목록](../../packaging/boards-manager/nu54_package_impl/inputs.py) 안의 `tools/nu54-builder/templates` 등을 사용하고 새 코드를 배포할 때 출처·고지·재배포 조건을 확인한다.
5. **실행 흐름** — SDK의 `AppTask::StartApp()`은 초기화 후 `DispatchNextTask()`를 계속 호출한다. 이를 `setup()`에서 호출하면 `loop()`로 돌아오지 않는다. [Arduino 진입점](../../cores/arduino/main.cpp)을 하나만 남기고 Matter 작업에서 나온 속성 변화를 복사해 스케치에 전달한다. 스케치의 속성 갱신은 스택이 허용하는 작업 문맥으로 보낸다. 초기화 실패·큐 포화·해제 뒤 콜백과 로컬/원격 이벤트 순환을 시험한다.
6. **무선 소유권** — 기존 [OpenThread 자동 재개](../../zephyr/openthread_resume.c)와 별도 BLE 초기화를 함께 켜지 않는다. Matter 등록 창과 네트워크 복구가 수명 주기를 소유한다. M40의 UART CLI와 Arduino Serial, 일반 BLE 기능이 충돌하는 조합을 명시적으로 거부하고 프로필 왕복 후 기존 동작도 확인한다.

## 공장 데이터와 업데이트

- `nrf/sysbuild/Kconfig.matter`에서 공장 데이터 병합 옵션은 기본 활성화된다. 이 시험에서 전체 HEX 병합은 꺼져 있었고 `domains.yaml`의 기록 순서는 `mcuboot → matter_factory_data → template`이었다. `merged.hex`가 없어도 여러 이미지를 한 번에 기록하는 경로에서는 공장 정보가 교체될 수 있다. 일반 업로드는 공장 영역에 쓰지 않도록 하고 최초 주입·일반 갱신·공장 초기화의 허용 범위를 각각 검증한다. [Nordic 공장 데이터 안내](https://nrfconnectdocs.nordicsemi.com/addons/ncs-matter/latest/matter/end_product/factory_provisioning.html)
- 개발용 VID/PID, 기기 증명서(DAC)·중간 인증서(PAI), 설정 코드와 QR을 생산 절차에서 분리한다. 생산용 기기별 개인 키, 펌웨어 서명 키, Thread 데이터셋, QR·설정 코드 원문, 관리자 데이터를 Git·CI 로그·공개 ZIP에 싣지 않는다. [기기 증명 절차](https://nrfconnectdocs.nordicsemi.com/addons/ncs-matter/latest/matter/end_product/attestation.html)
- **키 이전 실패 시 초기화 주의** — W01의 외장 `release` 명령은 운영 키를 PSA ITS로 옮기는 기능을 명시적으로 켰고 기본값에 따라 `CONFIG_NCS_SAMPLE_MATTER_FACTORY_RESET_ON_KEY_MIGRATION_FAILURE=y`가 켜졌다. [SDK 이전 처리](https://github.com/nrfconnect/sdk-nrf/blob/f0b8ad4c737745efc407b294d99fbc2279ea09a1/samples/matter/common/src/migration/migration_manager.cpp#L34-L51)는 패브릭별 키 이전 실패 시 공장 초기화를 예약하고 성공 코드를 반환한다. W01 내부와 W03 여섯 구성은 모두 해당 이전 기능이 꺼져 있다. 일반 갱신에 이 동작을 그대로 가져오지 않는다. 실패를 주입한 뒤 초기화 호출 여부, 패브릭 수, 양쪽 관리자의 재접속과 사용자 데이터까지 검사한다.
- 일반 재부팅과 서명 업데이트는 패브릭·접근 권한·기존 앱 데이터를 보존해야 한다. 사용자가 요청한 기기 초기화는 해당 네트워크·관리자 상태를 비우고 기기 증명 정보는 유지해야 한다. 앱 저장소와 공장 데이터가 함께 지워지는지 별도 시험한다.
- `matter.ota`는 전송용 컨테이너다. 슬롯 적합성은 실제 슬롯에 기록되는 서명 이미지와 부트로더가 쓰는 끝 영역으로 판단한다. BLE SMP 전송 시험과 Matter OTA 제공자 → 요청자 시험은 분리한다. [SDK의 업데이트 안내](https://github.com/nrfconnect/sdk-nrf/blob/f0b8ad4c737745efc407b294d99fbc2279ea09a1/doc/nrf/includes/matter/configuration/advanced/dfu.txt)

## 실기 구성

| 준비물 | 역할 | 사전 점검 |
| --- | --- | --- |
| Nordic nRF54L15 DK와 USB | Matter 기기 | 시험용 보드·이미지·파티션 일치, LED와 버튼, 이전 데이터 보존 경로 |
| Windows 11 PC와 BLE 어댑터 | 컨트롤러의 등록·제어·구독 경로 확인 | BLE 권한, IPv6·mDNS, 프로그램 버전과 독립된 관리자 A/B 저장소 |
| Thread Border Router | Thread와 PC의 IP 연결 | 이미 있는 장비를 쓰거나 OTBR 호스트와 별도 802.15.4 RCP를 준비. 시험망의 데이터셋 접근과 양방향 탐색 확인 |
| OTA 제공자와 전원 제어 | 업데이트·중단 복구 | 시험용 서명본·변조본, 전원 중단 지점과 복구 경로, 재접속 기한 |

[CHIP Tool 지침](https://project-chip.github.io/connectedhomeip-doc/development_controllers/chip-tool/chip_tool_guide.html)과 [OpenThread Border Router 안내](https://openthread.io/guides/border-router)를 기준으로 잡았다. [Windows에서 먼저 장비와 도구를 확인](<../02_빌드 설계/19_M42_Matter_보안과_시험_장비.md#windows에서-먼저-확인할-것>)한다. 필요하면 Ubuntu 한 대가 컨트롤러와 OTBR 호스트를 겸할 수 있다. 이 경우에도 RCP와 시험 대상 DK는 분리한다.

실기 순서는 BLE 탐색 → 설정 코드 기반 보안 연결(PASE) → 기기 증명·운영 자격 증명 및 Thread 설정 → Thread에서 운영 세션(CASE) → 속성 읽기·쓰기·구독 → 관리자 추가·제거 → 전원 재인가와 업데이트다. 중간 단계마다 성공과 첫 오류를 따로 남긴다. [실기 판정 기준](../TODO_v0.10.0.md#m44--실제-장비-시험)을 적용한다. 시험용 컨트롤러에서 통과해도 상용 생태계 호환과 [CSA 제품 인증](https://csa-iot.org/certification/why-certify/)은 별도 확인이 필요하다.
