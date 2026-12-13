# M42-W04 · Matter 업로드와 사용자 데이터 보호

2026-12-13 · Windows 11 · NCS 3.4.2 · [W03 메모리 실측](17_M42_Matter_메모리_실측.md) · [W04 검사 결과](<../04_검증 기록/evidence/m42-matter-storage-windows11.json>) · [개발 계획](../TODO_v0.10.0.md)

**현재 Matter 이미지를 보드에 올리지 않는다.** 일반 업로드는 W03의 여섯 빌드를 모두 거부한다. 각 빌드의 앱만 골라 가상 메모리에 기록했을 때 네 보호 영역의 전후 해시가 모두 일치했다. 이 판정은 호스트 검사에 한정한다. 보드에 이미 설치된 배치를 읽는 기능, Matter 전용 업로드와 실물 복구는 남아 있다.

## 무엇을 보존하는가

주소는 시작을 포함하고 끝은 제외한다. 아래는 CPUAPP 내부 RRAM 주소다.

| 범위 | 크기 | 소유자 | 일반 Matter 앱 교체 시 |
| --- | ---: | --- | --- |
| `[0x161000, 0x162000)` | 4 KiB | 기기 증명 등 공장 데이터 | 첫 부팅과 키 이전 완료 후 상태 보존 |
| `[0x162000, 0x16C000)` | 40 KiB | Matter 설정·패브릭·네트워크·신뢰 저장소의 ZMS | 프로그램 기록 중 보존 |
| `[0x16C000, 0x174000)` | 32 KiB | Arduino LittleFS | 내용과 위치 보존 |
| `[0x174000, 0x17D000)` | 36 KiB | Arduino Settings와 EEPROM | 내용과 위치 보존 |

비교 시점은 쓰기 직전과 **앱을 실행하기 전**이다. 부팅 후에는 키 이전, 패브릭 상태, 갱신 정보 등 정상적인 변경이 생길 수 있다. 하드웨어 검증 때는 이 두 시점과 첫 부팅 완료 시점을 따로 기록한다.

## 작업별 허용 영역

아래 표는 향후 전용 업로더와 실기 시험이 따라야 하는 조건이다. 장치 식별, 현재 배치, 유효한 서명, 페이지 단위 쓰기·지우기 범위, 진행 중인 갱신 여부 중 하나라도 확인할 수 없으면 중단한다.

| 작업 | 변경 가능한 부분 | 쓰기 전 판정과 복구 조건 |
| --- | --- | --- |
| 일반 스케치 → Matter, Matter → 일반 스케치 | 없음 | 양방향 모두 보류한다. 기존 데이터를 읽고 이전·복원한 뒤 수명과 내용을 검증하는 경로가 없다. |
| 개발용 최초 설치 | 새 보드에 한해 부트와 앱은 각자 지정된 파티션, 별도 절차에서 공장 데이터 한 페이지 | 시험 기기·키 출처와 미사용 KMU, 빈 공장 영역을 모두 확인한다. 하나의 기본 쓰기 순서로 합치지 않는다. 실제 주입은 보류한다. |
| 첫 부팅 | 이전 대상 KMU와 공장 데이터의 해당 키 필드, 초기 ZMS | DAC 개인 키 이전과 원래 필드 정리를 확인하고 보호 기준을 다시 잡는다. 실패 시 같은 키를 다시 주입하거나 자동 초기화하지 않는다. |
| 같은 배치에서 앱 교체 | 실행 슬롯 안의 서명된 앱과 해당 기록 페이지 | 같은 부트로더·배치, 키 이전 완료, 대기 중인 갱신 없음, 부팅 상태와 서명 확인이 전제다. 다른 도메인·공장 데이터·상태 페이지·전체 지우기는 거부한다. |
| OTA 수신 | 해당 장치의 보조 슬롯 본문과 필요한 상태 정보 | 아래 수신 주소를 대조한다. 외장 주소 0과 내부 부트 주소 0을 구별한다. 등록·갱신에 따라 ZMS가 바뀔 수 있다. |
| OTA 설치·확정 | 교환 방식은 두 슬롯의 교환·상태 영역, 덮어쓰기는 실행 슬롯 복원과 상태 처리 | 앱 확정과 데이터 초기화 성공을 별도로 추적한다. 설치 실패·전원 중단·첫 부팅 실패를 각각 검증하기 전에는 배포하지 않는다. |
| 공장 초기화·마지막 패브릭 제거 | Matter ZMS의 논리적 초기화 | 이전 관리자의 접근과 이전 망 재가입이 무효인지 확인한다. 증명 정보, KMU 키, LittleFS와 Arduino Settings의 보존을 별도 확인한다. |

### 프로필 전환을 막은 이유

- [일반 스케치](../../dts/nucode/nu54dk-arduino-storage.dtsi)의 앱 범위는 `[0, 0x16C000)`이다. 부트로더와 Matter 데이터가 이 안에 있다. 작은 HEX도 주소 0의 부트로더를 덮을 수 있다.
- [기존 BLE DFU](<../01_아두이노 코어 설계/23_M34_저장소와_암호화_지원_및_검증.md>)의 보조 슬롯은 LittleFS와 겹친다. [TF-M](<../01_아두이노 코어 설계/24_M35_TF-M_보안_영역_및_리소스_소유권.md>)과 [기존 서명 업데이트](<../01_아두이노 코어 설계/25_M36_Nordic_DK_메모리_레이아웃과_롤백.md>)에도 독립적인 저장소와 복구 계약이 있다. 특히 M36의 `[0x161000, 0x16C000)`은 설정 사본과 메타데이터 영역이다.
- 세 Matter 배치 간 전환, 위 프로필과의 양방향 전환 및 출처 미확인 조합을 합해 **48건**을 호스트 모델에서 거부했다. 기존 Arduino 업로더의 파일 검사는 보드 내부 배치를 알아낼 수 없다. 실물에서 전환을 허용하려면 M43에서 장치별 상태를 판별하고 M44에서 읽기·복구를 증명해야 한다.

## 일반 업로드에서 차단하는 경로

[NCS의 고정 소스](https://github.com/nrfconnect/sdk-nrf/blob/f0b8ad4c737745efc407b294d99fbc2279ea09a1/sysbuild/matter.cmake)는 공장 데이터 생성 시 별도 `matter_factory_data` 도메인을 등록한다. 병합 HEX 옵션만 꺼도 이 도메인은 남을 수 있다. W03의 실제 순서는 `mcuboot → matter_factory_data → 앱`이었다.

- [빌드 산출물 검사](../../tools/nu54-builder/src/nu54_builder_impl/artifacts.py)는 일반 빌드에 남은 `domains.yaml`, 공장 데이터 도메인·설정·DTS 표식을 거부한다. 부트로더 없는 앱은 링크 영역을 다시 확인하고 HEX의 데이터 레코드를 매니페스트로 검증한 BIN의 같은 주소와 비교한다. 기존 앱의 최대 크기는 유지한다.
- [러너 선택](../../tools/nu54-builder/src/nu54_builder_impl/upload.py)은 단일 이미지에서 검증한 HEX를 명시한다. 고정 SDK에서 pyOCD의 `--hex-file`과 J-Link의 `--file`이 W02 BoardInfo HEX를 선택하는지 인자 해석까지 확인했다. 기존 `secure_ble_dfu`는 앱·부트 각각의 경로와 주소 한도를 검사한다. 메타데이터에 숨은 별도 파일·지우기 옵션을 거부한다.
- W02 설치본의 프로필 18개를 외부 패키지 없이 읽었고, BoardInfo의 일반 업로드 매니페스트와 HEX는 통과했다. 빌드 캐시·세션·업로드에서 선택한 프로필과 설치된 프로필 정의가 일치해야 한다. 공장 주소 `0x161000`의 1바이트 레코드를 붙인 뒤 원본·내보낸 HEX와 매니페스트 해시까지 다시 맞춘 시험은 앱 BIN 대조에서 거부됐다. W03의 실제 빌드 루트 6개와 앱 하위 디렉터리 6개도 각각 거부했다.

## OTA 수신 주소와 복구

| 구성 | 실제 수신 코드와 설정 | 결과 |
| --- | --- | --- |
| 내장 비압축 `off` | 보조 슬롯 `0xB6000`부터 쓰도록 링크됐다. 첫 페이지를 비우고 `0xB7000`부터 써야 한다. | **차단**. 시작 주소와 최대 길이를 고친 뒤 첫 페이지·트레일러·시험 부팅 복귀를 다시 검사한다. |
| 내장 압축 `zip` | 내부 `0xE5000`에서 압축본 수신. 실행 슬롯을 덮어쓴다. | **보류**. 이전 앱으로 자동 복귀할 수 없다. 별도 복구 절차가 필요하다. |
| 외장 교환 `ext` | Nordic DK의 MX25R64 상대 주소 0, 설정상 4 KiB 페이지 | **보류**. 지우기 단위와 섹터 수, SPI00 소유권, 전원 차단 후 복구를 실물에서 확인해야 한다. |

[W03 실행 파일](<../04_검증 기록/evidence/m42-matter-layout-windows11.json>)의 `dfu_target_mcuboot_init`을 역어셈블했다. `template`의 `0x23322`, `light_bulb`의 `0x29AE2`에서 모두 `0xB6000`을 사용한다. 수신 길이는 보조 슬롯 전체 `0xAA000`이다. 서명 BIN은 MCUboot 매직으로 시작한다. 고정 SDK에서 다음 경로를 대조했다.

1. `modules/lib/matter/src/platform/nrfconnect/OTAImageProcessorImpl.cpp`는 이미지 0을 DFU 대상으로 넘긴다. `nrf/subsys/dfu/dfu_target/src/dfu_target_mcuboot.c`와 `dfu_target_stream.c`는 해당 슬롯 시작 주소를 사용한다.
2. `bootloader/mcuboot/boot/bootutil/src/loader.c`의 offset 교환은 첫 섹터에 이미지 매직이 있으면 시험·영구 갱신을 거부한다. 실제 설치를 시도한 결과는 아직 없다.
3. `nrf/samples/matter/common/src/app/matter_init.cpp`는 공장 데이터 초기화보다 먼저 OTA 이미지 확정을 호출한다. 초기화 실패 시 자동 복귀를 가정할 수 없다.

## 첫 부팅과 초기화

여섯 빌드 모두 DAC 개인 키를 암호화된 KMU로 이전하도록 설정됐다. SDK의 `modules/lib/matter/src/platform/nrfconnect/FactoryDataProvider.cpp`는 키 저장 후 속성을 확인하고 RRAM의 원본 필드를 0으로 덮는다. **최초 기록 직후의 공장 페이지 해시를 영구 기준으로 쓰면 정상 이전도 손상으로 오판한다.** 이 처리는 [W05에서 실패를 주입한 운영 키의 ITS 이전](19_M42_Matter_보안과_시험_장비.md#운영-키-이전과-오류-주입)과 별개다.

마지막 패브릭을 제거하면 초기화 후 재시작하도록 설정됐다. `modules/lib/matter/src/platform/Zephyr/ConfigurationManagerImpl.cpp`는 ZMS를 사용하면 `zms_clear()`를 호출한다. 설정 파티션은 `[0x162000, 0x16C000)`의 10페이지다. 논리적인 초기화를 검증하므로 전체 바이트가 `0xFF`인지로 판정하지 않는다. M44에서는 마지막 패브릭 제거와 명시적인 공장 초기화를 따로 시험한다.

## 재검사

[검사 도구](../../tools/ci/m42_matter_storage.py)는 보존된 W02·W03 빌드를 읽고 JSON을 출력한다. 기존 W03의 파일 해시 108개와 다른 입력은 거부한다. 새 빌드는 그 빌드의 원장을 따로 만들어야 한다. 아래 경로 변수는 보존된 각 결과 폴더를 가리킨다.

```powershell
$toolchain = Join-Path $env:USERPROFILE 'ncs\toolchains\5f5ef0cea0'
python -B tools/ci/m42_matter_storage.py --toolchain $toolchain `
    --builds $w03Cases --toff $w03FirstTemplate --standard $w02BoardInfo
python -B -m unittest discover -s tests/host -p test_m42_matter_storage.py
```

`--builds` 아래에는 `loff`, `tzip`, `lzip`, `text`, `lext`가 있다. 같은 폴더에 `toff`가 있으면 `--toff`를 생략한다. `--standard`는 W02의 `BoardInfo.ino.nu54-build.json`과 캐시를 사용한다.

관련 호스트 테스트 130개를 통과했다. 검사 대상은 `test_m42_matter_storage`, `test_m42_matter_layout`, `test_m8_flash`, `test_m9_safety`, `test_ac03_storage_contract`, `test_dk_upload_selection`, `test_host_upload_process`, `test_host_validation`, `test_r06_builder_modules`다.

가상 RRAM에는 합성 데이터만 채우고 앱 시험에는 실제 서명 HEX를 사용했다. 별도 최초 기록 시험은 공장 데이터의 주소만 읽고 가짜 바이트를 사용했다. 초기화 시험은 ZMS 안의 변화를 주입해 경계 검사만 수행했다. [호스트 테스트](../../tests/host/test_m42_matter_storage.py)는 보호 범위 밖 1바이트 변경, 장치 혼동, 교환 페이지·경계 초과를 검출한다. 실제 공장 키, 관리자 등록, 전원 중단, 하드웨어의 물리 삭제와 복구는 이 검사에서 다루지 않는다.
