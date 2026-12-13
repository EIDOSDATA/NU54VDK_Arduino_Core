# M42-W03 · Matter 메모리와 핀 실측

2026-12-13 · Windows 11 · [빌드별 원시 수치와 해시](<../04_검증 기록/evidence/m42-matter-layout-windows11.json>) · [W01의 비교 기준](<../00_사전 리서치/06_Matter_지원_사전조사.md#윈도우에서-실행한-sdk-빌드>) · [0.10.0 작업 순서](../TODO_v0.10.0.md#메모리-실측-순서)

**세 가지 배치에 두 샘플이 모두 들어갔다.** Arduino 통합 때는 외장 플래시 없이 시험 부팅과 복귀를 시도할 수 있는 내장 비압축 교환부터 확인할 것을 제안한다. 제약은 조명 샘플에 남은 **42,688 B**다. 코어와 스케치를 합친 뒤 여유를 다시 계산해야 한다.

**현재 업로드는 보류한다.** 세 배치 모두 기존 LittleFS와 Settings의 위치를 비워 둔다. 그러나 일반 스케치를 다시 올리면 Matter 공장 데이터와 등록 정보를 덮어쓸 수 있다. 반대 방향에서는 생성된 `flash_order`에 `matter_factory_data`가 포함된다. [W04의 보호 조건과 호스트 검증](18_M42_Matter_사용자_데이터_보호.md)을 확인한다. 내장 비압축은 수신 코드와 MCUboot의 시작 주소가 한 페이지 달라 현재 OTA를 차단한다.

## 무엇을 측정했나

- [고정한 NCS 3.4.2](../../tools/ci/ncs-3.4.2.lock.json)의 `nrf/samples/matter/template`과 `light_bulb`에 [Arduino용 보드 정의](https://github.com/Nucode01/NU54DK_Zephyr_DTS/tree/fe65f2f0880bd05b32e562d9bf1ee59142b4f4d3/boards/nucode/nu54dk/)와 시험용 오버레이를 적용했다. 두 앱 모두 `prj_release.conf`를 썼다. 빌드 대상은 `nrf54l15dk/nrf54l15/cpuapp/nu54dk`다.
- `template`은 Thread 최소 기능 기기(MTD), `light_bulb`는 전체 기능 기기(FTD)다. 둘 다 BLE 자동 등록 시작과 OTA 요청 기능을 켰다. 두 이미지 크기의 차이에는 Thread 역할, 클러스터, 조명 제어 코드가 모두 들어간다.
- Arduino 코어와 스케치를 링크하는 작업은 M43에 남아 있다. 아래 수치는 이 샘플들의 링크 시점 결과다. M44에서 등록, 구독, OTA 중 RAM 최대 사용량과 전원 차단 복구를 따로 측정한다. NU54VDK 실물 시험은 보류 상태다.

## 이미지와 두 슬롯의 여유

단위는 바이트다. 실행은 서명한 HEX를 주소순으로 읽은 실제 길이, 갱신은 OTA 안의 서명한 BIN 길이다. 실행·갱신 여유는 각각 유효 한도에서 서명본을 16 B 단위로 올림해 뺀 값이다. 두 여유를 합산할 수 없다.

| 조합 | 앱 FLASH | 앱 RAM | 부트 FLASH | 부트 RAM | 실행 | 갱신 | 실행 여유 | 갱신 여유 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 내장 비압축 · `template` | 566,940 | 163,860 | 33,280 | 20,160 | 567,148 | 567,148 | 112,784 | 112,784 |
| 내장 비압축 · `light_bulb` | 637,032 | 178,916 | 33,280 | 20,160 | 637,240 | 637,240 | 42,688 | 42,688 |
| 내장 압축 · `template` | 566,940 | 163,860 | 42,784 | 181,208 | 567,148 | 344,806 | 313,488 | 158,992 |
| 내장 압축 · `light_bulb` | 637,032 | 178,916 | 42,784 | 181,208 | 637,240 | 384,890 | 243,392 | 118,912 |
| 외장 교환 · `template` | 573,560 | 164,100 | 43,544 | 23,408 | 573,768 | 573,768 | 794,288 | 794,288 |
| 외장 교환 · `light_bulb` | 643,100 | 179,164 | 43,544 | 23,408 | 643,308 | 643,308 | 724,752 | 724,752 |

내장 두 구성은 앱의 실행 크기가 같았다. 압축 방식은 조명 갱신본을 637,240 B에서 384,890 B로 줄이지만 부트로더 RAM 사용량이 20,160 B에서 181,208 B로 늘었다. 부트로더와 앱은 서로 다른 시점에 실행하므로 두 RAM 수치를 더하지 않는다. 외장 구성은 슬롯 여유가 가장 크지만 SPI00과 외장 칩을 전제로 한다.

**첫 실패와 변경** — 내장 비압축 `light_bulb`의 첫 링크는 다음 줄에서 실패했다.

```text
nfc_t2t_lib_al.c:(.text.nrfx_nfct_evt_handler+0x6): undefined reference to `nfc_platform_event_handler'
```

조명 샘플은 `CONFIG_CHIP_NFC_ONBOARDING_PAYLOAD=y`였고 보드의 `nfct`는 꺼져 있었다. 조명 세 구성에만 `-Dlight_bulb_CONFIG_CHIP_NFC_ONBOARDING_PAYLOAD=n`을 지정해 NFC 태그로 등록 정보를 내보내는 기능을 뺐다. BLE·Thread·PWM은 유지했다. [검증 기록](<../04_검증 기록/evidence/m42-matter-layout-windows11.json>)에 최초 시도의 인수, 로그 해시와 수정 후 수치를 구분해 두었다.

## 파티션과 계산 기준

주소의 끝은 포함하지 않는다. 내부 RRAM은 1,524 KiB, RAM은 256 KiB다. 부트로더는 `[0x000000, 0x00D000)` 52 KiB다. 모든 실행 슬롯은 `0x00D000`에서 시작한다.

| 방식 · 도구 이름 | 실행 슬롯 | 갱신 슬롯 | 4 KiB 페이지 수 | 슬롯당 상태 예약 | 실행 / 갱신 유효 한도 |
| --- | ---: | --- | ---: | ---: | ---: |
| 내장 비압축 교환 · `off` | 676 KiB | 내부 `0x0B6000`부터 680 KiB | 169 / 170 | 12 KiB | 664 / 664 KiB |
| 내장 압축 덮어쓰기 · `zip` | 864 KiB | 내부 `0x0E5000`부터 496 KiB | 216 / 124 | 4 KiB | 860 / 492 KiB |
| 외장 교환 · `ext` | 1,360 KiB | DK의 MX25R64 `0x000000`부터 1,360 KiB | 340 / 340 | 20 KiB | 1,336 / 1,336 KiB |

유효 한도는 이 시험의 보수적인 예산이다. 앱과 MCUboot의 최종 DTS, 설정, 링커 맵·보고서, 바이너리를 대조했다. 헤더와 TLV는 서명본 길이에 들어가므로 다시 차감하지 않는다. 링커의 `CONFIG_ROM_END_OFFSET`과 아래 상태 예산도 중복 차감하지 않는다.

- **내장 비압축** — `SWAP_USING_OFFSET`은 보조 슬롯 첫 페이지를 교환에 쓴다. 170섹터에서 상태 크기 `32 × 170 + 96` B를 페이지 단위로 올리면 8 KiB다. 서명 도구의 계산까지 감안해 `48 × 170 + 80` B를 올린 12 KiB를 확보했다. 갱신 슬롯 뒤 `[0x160000, 0x161000)`의 4 KiB도 비워 뒀다.
- **내장 압축** — `OVERWRITE_ONLY`는 교환 페이지 없이 양쪽 끝 한 페이지씩을 예약했다. LZMA2와 ARM Thumb 필터를 쓰며 MCUboot 압축 해제는 실험 기능이다. 설치 후 이전 앱으로 자동 복귀할 수 없다.
- **외장 교환** — `SWAP_USING_MOVE`는 실행 슬롯 한 페이지를 이동에 쓴다. 상태 크기 `48 × 340 + 80` B를 4 KiB 단위로 올렸다. sysbuild의 갱신 예약량 `0x6000`에는 이 20 KiB와 이동 페이지 4 KiB가 모두 포함된다. 두 빌드에서 `Unable to determine erase size/total size of slot1 partition` 경고가 나왔다. 자동 계산한 상한 340은 내부 슬롯에서 나왔다. 외장 슬롯 크기와 양쪽의 SPI NOR 페이지 설정으로 계산한 340과 일치한다.
- **근거** — 고정 SDK의 `bootloader/mcuboot/boot/bootutil/src/` 아래 `bootutil_area.c`, `bootutil_area.h`, `swap_offset.c`, `swap_move.c` 및 `bootloader/mcuboot/scripts/imgtool/image.py`를 대조했다. RRAM의 DTS상 논리 페이지는 4 KiB, 쓰기는 16 B다. SPI NOR의 설정상 페이지는 4 KiB, 드라이버 쓰기 단위는 1 B다. 외장 칩의 실제 지우기·쓰기 동작은 보드에서 확인해야 한다.

## W04에서 보호할 데이터

| RRAM 범위 | 용도 | 전환·업로드 전에 확인할 조건 |
| --- | --- | --- |
| `[0x161000, 0x162000)` | Matter 공장 데이터 4 KiB | 최초 개발용 기록과 일반 업로드를 분리하고 기존 데이터 덮어쓰기를 차단한다. |
| `[0x162000, 0x16C000)` | Matter 설정 저장소 ZMS 40 KiB | 일반 앱의 최대 쓰기 범위에 포함된다. 프로필 전환 시 보존·이전 또는 거부를 결정한다. |
| `[0x16C000, 0x174000)` | LittleFS 32 KiB | 전후 내용과 보존 여부를 비교한다. |
| `[0x174000, 0x17D000)` | Arduino Settings 36 KiB | 전후 내용과 보존 여부를 비교한다. |

[일반 앱의 주소 범위](../../dts/nucode/nu54dk-arduino-storage.dtsi)는 `[0, 0x16C000)`이다. 부트로더부터 Matter 저장소까지 모두 포함한다. 이번 시험에서는 생성된 `domains.yaml`의 순서가 `mcuboot → matter_factory_data → 앱`이었다. 이 순서를 일반 업로드에 그대로 쓰면 공장 데이터가 다시 기록될 수 있다. W04에서 배치와 쓰기·지우기 범위가 불분명할 때의 거부 조건을 정했다. [W05](19_M42_Matter_보안과_시험_장비.md)에서 개발용 시험 키와 기기별 자격 증명의 경계를 정했다.

## 핀과 주변장치 소유권

- **조명** — `pwm-led1`과 기존 `pwm-led0`은 같은 `pwm_led1`을 가리킨다. PWM20 채널 0의 P1.10, 주기 20 ms, active high다. `led1` GPIO도 같은 핀을 쓰며 SDK의 조명 코드에서도 LED2를 제어한다. [Arduino 런타임](../../dts/nucode/nu54dk-arduino-runtime.dtsi)의 PWM22 초기 핀도 P1.10이다. M43에서는 초기화 순서와 소유자를 정하고 GPIO, PWM, Servo의 동시 점유를 차단해야 한다.
- **Nordic DK 외장 구성** — SPI00의 SCK P2.01, MOSI P2.02, MISO P2.04, CS P2.05, RESET P2.00이다. CS와 RESET은 active low, 최대 클록은 8 MHz다. 기본 Arduino SPI도 SPI00을 쓴다. 외장 구성을 선택하면 공유·재설정 제한을 먼저 설계해야 한다. 이 배치는 NU54VDK에 적용하지 않는다.

## 재현과 판정 범위

Windows x64에서 [빌드 및 검사 도구](../../tools/ci/m42_matter_layout.py)를 저장소 루트에서 실행한다. `--out`에는 SDK와 저장소 밖의 새 짧은 ASCII 경로를 지정한다. 각 조합은 순서대로 빌드된다. 출력 폴더에는 개발용 공장 데이터가 포함되므로 공개 자료에는 수치와 해시만 남긴다.

```powershell
$ncs = Join-Path $env:USERPROFILE 'ncs\v3.4.2'
$out = Join-Path $env:USERPROFILE 'm42-w03-new'
python -B tools/ci/m42_matter_layout.py --workspace $ncs --out $out `
    --case toff --case loff --case tzip --case lzip --case text --case lext
python -B tools/ci/m42_matter_layout.py --workspace $ncs --out $out --case loff --inspect-only
python -B -m unittest discover -s tests/host -p test_m42_matter_layout.py
```

`t`는 `template`, `l`은 `light_bulb`다. `--inspect-only`는 같은 출력 경로의 빌드 인수와 오버레이를 대조한 뒤 다시 검사한다. 첫 `toff`는 선행 빌드에서 병렬 작업 수 12, 나머지는 5를 썼다. SDK 프로젝트 리비전은 고정 파일과 일치했다. 로컬 SDK에 추적 파일 차이가 남아 있으므로 깨끗한 CI 환경의 재현성은 별도 확인 대상이다.

MCUboot 예제 Ed25519 키로 HEX와 BIN을 각각 검증했다. 압축본은 직접 풀어 코드, 복원 길이, SHA-512와 서명을 대조했다. DFU의 이미지 번호와 길이, OTA의 헤더·SHA-256 및 중첩된 본문도 확인했다. 실제 기기에서 신뢰하는 키, OTA 수신·설치, 첫 부팅과 복구는 아직 시험하지 않았다.
