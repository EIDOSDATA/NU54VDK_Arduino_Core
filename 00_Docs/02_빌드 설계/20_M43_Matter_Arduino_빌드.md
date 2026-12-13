# M43-W01 · Windows에서 Arduino와 Matter 함께 빌드하기

2026-12-13 · [실행 계획](../TODO_v0.10.0.md) · [장비와 보안](19_M42_Matter_보안과_시험_장비.md) · [검증 원장](<../04_검증 기록/evidence/m43-matter-build-windows11.json>)

**사용 범위는 스케치 컴파일과 산출물 검사까지다.** 개발 브랜치의 `Matter over Thread (build only)`는 NCS 3.4.2의 `template` 데이터 모델과 Thread MTD 역할을 사용한다. `Standard peripherals`가 여전히 첫 번째 기본 선택이다. 공개 0.9.0의 패키지나 인덱스는 변경하지 않았다.

W01 수치는 [기준 커밋 2ef2aa59](https://github.com/EIDOSDATA/NU54VDK_Arduino_Core/commit/2ef2aa59a58e939cf1b074a9c3e550dbbef620f1)에서 재현한다. 이후의 스케치 API, 부트 판정과 메모리 변화는 [W02 런타임](21_M43_Matter_런타임.md)에서 확인한다.

## 검증 결과

| Windows 11에서 확인한 항목 | 측정값 |
| --- | --- |
| Matter 서명 앱 | 559,936 B / 679,936 B · 16 B 정렬 후 120,000 B 여유 |
| MCUboot 본체 | 33,280 B / 53,248 B · `CONFIG_FPROTECT=y` |
| Matter 정적 RAM | 212,664 B / 262,144 B · Arduino CLI 기준 49,480 B 여유 |
| Standard Blink | 프로그램 81,868 B, 정적 RAM 29,443 B · Matter·MCUboot·생성 모델 미포함 |
| 재빌드 | 동일한 캐시 키, 서명 BIN의 SHA-256 일치 |
| 호스트 검사 | 246개 통과. 수정한 Arduino 결과의 복사본에서 잘못된 입력 27건 모두 거부 |

앱의 허용 크기는 MCUboot 헤더와 서명을 포함한 값이다. Arduino CLI의 프로그램 크기 559,712 B와 링커가 차지한 영역 559,728 B는 계산 기준이 다르다. RAM 여유는 실행 중의 최대 사용량을 보장하지 않는다. `template`의 수치이며 LED 조명 예제의 공간은 M43-W03에서 다시 측정한다.

[검증 원장](<../04_검증 기록/evidence/m43-matter-build-windows11.json>)은 작업 기준 커밋과 실제 소스 해시를 함께 보존한다. M42의 보존 이미지와 새 설정을 사용한 거부 시험 28건은 별도 집계했다. 여기에는 압축 이미지도 포함된다. 호스트 시험에서 작업자 수를 고정한 환경변수가 자동 계산 시험에 개입한 첫 실패를 보존했다. 해당 시험 프로세스의 고정값을 해제하고 전체를 재실행했다.

## Windows에서 재검사

Arduino CLI가 이 브랜치의 코어와 보드 서브모듈을 읽는지 확인한다. 기존 0.9.0 설치를 그대로 유지하려면 별도 데이터 디렉터리에 소스 코어를 연결한다. 이번에는 격리한 Arduino 설정에서 로컬 소스 디렉터리를 연결했다. Boards Manager ZIP 설치와 IDE 시험은 M43-W05에 남겨 둔다.

```powershell
arduino-cli board details --config-file $config -b nucode:zephyr:nu54dk:feature_set=matter
arduino-cli compile --config-file $config --fqbn nucode:zephyr:nu54dk:feature_set=matter `
    --build-path "$work/matter" tests/host/fixtures/MatterBuild
arduino-cli compile --config-file $config --fqbn nucode:zephyr:nu54dk:feature_set=standard `
    --build-path "$work/standard" libraries/NUCODE_NU54DK/examples/Blink

$py = Join-Path $env:USERPROFILE 'ncs\toolchains\5f5ef0cea0\opt\bin\python.exe'
& $py -I -B -X utf8 tools/ci/m43_matter_build_check.py `
    --matter "$work/matter/MatterBuild.ino.nu54-build.json" `
    --test-rejections --standard "$work/standard/Blink.ino.nu54-build.json"
```

[호스트 단위 시험](../../tests/host/test_m43_matter.py)은 별도로 실행한다.

```powershell
$env:CC = 'C:/msys64/ucrt64/bin/gcc.exe'
$env:NU54_TEST_NCS_342 = Join-Path $env:USERPROFILE 'ncs\v3.4.2'
python -B -m unittest discover -s tests/host -p test_m43_matter.py
```

`NU54_TEST_NCS_342`를 설정하면 SDK의 `dfu_target.c`를 직접 컴파일하고 저장장치와 하위 MCUboot 함수만 모의 구현으로 대체한다. 변수가 없으면 수신 제한 코드만 단독으로 시험한다.

`$config`는 로컬 개발용 CLI 설정 파일, `$work`는 쓰기 가능한 임시 경로다. [재검사 도구](../../tools/ci/m43_matter_build_check.py)는 원래의 빌드 캐시까지 읽는다. 공유할 때에는 검증 결과만 사용하고 캐시, 등록 코드, 공장 HEX, 앱 설정 원문을 첨부하지 않는다.

## 빌드에 포함되는 것

1. [전용 프로필](../../variants/nu54dk/profiles/matter/profile.json)은 [NUCODE_Matter](../../libraries/NUCODE_Matter/src/NUCODE_Matter.h)를 선택한다. 스케치의 `prj.conf`, `app.overlay`, `sysbuild.conf`, `sysbuild`와 `nucode-build.json`을 거부한다. 기존 18개 프로필은 전용 라이브러리를 거부한다. 전용 프로필은 Arduino가 기록한 소스와 헤더 검색 경로를 대조해 외부 라이브러리와 미등록 라이브러리를 거부한다. 스케치 안에 직접 쓴 코드를 격리하는 기능은 없다.
2. [데이터 모델 설정](../../variants/nu54dk/profiles/matter/matter.cmake)은 SDK의 `common`과 `template/src/default_zap`을 사용한다. SDK의 샘플 `main.cpp`와 `AppTask::StartApp()`을 가져오지 않는다. [Arduino 진입점](../../cores/arduino/main.cpp)이 [시험 스케치](../../tests/host/fixtures/MatterBuild/MatterBuild.ino)의 `setup()`과 `loop()`를 소유한다. `begin()`은 서버 준비·시작 결과만 반환한다. 실제 장치에서의 초기화와 이벤트 처리는 미검증이다.
3. [빌더](../../tools/nu54-builder/src/nu54_builder_impl/matter_build.py)는 NCS의 고정 Matter·MCUboot 커밋과 공통 소스·ZAP·생성 파일·도구 입력의 내용 해시를 Matter 캐시에 반영한다. sysbuild의 `app`, `mcuboot`, `matter_factory_data`가 같은 캐시 안에 있는지, 두 이미지의 DTS와 실제 앱 링크 영역이 고정 배치와 일치하는지 확인한다.
4. 앱 HEX와 BIN의 서명을 SDK 개발용 Ed25519 키로 각각 검증한다. 두 형식이 같은 앱을 담고 있는지, OTA의 제품 정보·SHA-256과 DFU 내부 이미지 0의 길이·본문이 맞는지 검사한다. 앱 ELF·맵·서명 HEX·서명 BIN만 내보낸다. 부트로더·공장 데이터·업데이트 파일의 길이와 해시는 로컬 빌드 기록에서 추적한다.
5. [M42-W05](19_M42_Matter_보안과_시험_장비.md)에서 정한 대로 HUK 자동 생성, 기존 운영 키 이전과 이전 실패 시 초기화를 끈다. 개발용 DAC의 KMU 이전 설정과 HUK 기반 저장소는 유효하다. 이 설정만으로 빈 보드를 안전하게 부팅할 수 있다고 판단하지 않는다.

## 업로드와 업데이트 경계

| 경로 | 적용한 제한 | 남은 검증 |
| --- | --- | --- |
| 로컬 기록 | 기본 `flash_order`가 부트로더 → 공장 데이터 → 앱을 포함하므로 사용하지 않는다. 앱 단독 계획에는 `app/zephyr/zephyr.signed.hex`와 시작·끝·해시만 선택한다. | 장치별 배치, 키 상태와 미확정 갱신을 직접 확인하기 전에는 실제 쓰기를 거부한다. |
| 디버거 | IDE의 기본 디버거와 Ozone 모두 Matter 프로필의 시작을 거부한다. 이전 스케치의 세션 ELF를 재사용하거나 덮어쓰지 않는다. | 설치본에서 프로필 전환과 IDE 메시지를 다시 확인한다. |
| OTA 수신 | [수신 검사](../../variants/nu54dk/profiles/matter/matter_stream.h)를 SDK의 `dfu_target_mcuboot.c`에만 적용한다. `0xB6000`부터 첫 4 KiB가 비었는지 확인하고 `[0xB7000, 0x15D000)`에 최대 679,936 B를 허용한다. 뒤쪽 12 KiB는 상태 저장에 남긴다. | 실제 RRAM 쓰기·중단·교환·복귀는 미검증이다. 첫 페이지가 비어 있지 않으면 지우지 않고 거부한다. |
| 부팅 확정 | 공장 데이터 검증 전 SDK가 실행하는 조기 확정과 서버 준비 이벤트의 자동 OTA 시작을 보류한다. [호스트 시험](../../tests/host/m43_matter_stream.c)에서 시험 부팅·서버 준비·기기 증명·저장소·제어 확인 5조건의 조합 32개 중 모두 참일 때만 확정 후보로 판정한다. | 실제 앱에서의 자동 확정과 OTA 수신 시작은 꺼져 있다. 상태 확인과 연결은 후속 런타임에서 구현하고 장비로 검증한다. |

## 빌드 과정에서 수정한 문제

- 첫 구성은 `Arduino String requires a bounded positive CONFIG_COMMON_LIBC_MALLOC_ARENA_SIZE`에서 멈췄다. SDK 샘플의 가변 크기 `-1`을 전용 프로필에서 49,152 B로 제한했다. 이는 시험 값이다. 런타임 최대 사용량은 M44에서 확인한다.
- 두 번째 빌드에서는 `NU54DK Arduino Core-owned 31핀 DTS map이 필요합니다.`가 발생했다. [앱 오버레이](../../variants/nu54dk/profiles/matter/app.overlay)에 코어의 커넥터와 핀 정의를 포함하고, 일반 스케치의 저장소 배치는 제외했다. 최종 DTS에서 31개 핀을 대조했다.
- 기존 서명본의 검사기 개발 과정에서 고정 주소 플래그 `IMAGE_F_ROM_FIXED`를 누락한 탓에 정상 헤더를 거부했다. MCUboot의 고정 주소 표시 `0x100`과 주소 `0xD000`을 함께 확인하도록 고쳤다.

- 세 번째 빌드는 Arduino 링크와 산출물 검사를 통과했지만 MCUboot가 SDK 공통 `prj.conf`를 읽었다. 이전 Matter 샘플에서 사용한 `CONFIG_FPROTECT=y`가 빠진 것을 확인했다. `mcuboot_CONF_FILE`을 샘플의 `sysbuild/mcuboot/prj.conf`로 지정하고 보드별 `_internal.conf`를 추가하는 방식을 유지했다. 보완한 검사기는 당시 결과를 거부했다. 초기 세 건의 처리와 최종 입력을 원장에서 구분한다.
- MCUboot 대상의 초기화가 실패하면 SDK는 대상 선택을 기억한다. 열린 스트림이 없어도 `reset`이 선택을 해제하도록 고쳤다. 첫 페이지가 비어 있지 않아 실패한 후 같은 이미지의 초기화와 쓰기가 가능한지 확인했다. 열린 스트림을 정리하지 못하면 쓰기를 거부한다.
- SDK가 공장 데이터 생성 명령에 등록 인수를 넣는다. [로그 처리](../../tools/nu54-builder/src/nu54_builder_impl/progress.py)에서 해당 행을 가린 뒤 로그와 IDE 오류에 보낸다. 합성 인수를 사용해 자식 프로세스가 실패할 때 두 출력에 값이 남지 않는지 확인했다. SDK 캐시에는 원본이 남으므로 배포하지 않는다.

## 이번 검증의 범위

SDK와 빌더의 선택은 NCS 3.4.2로 고정했다. [W03](17_M42_Matter_메모리_실측.md)에서 사용한 로컬 SDK에 기존 변경이 남아 있다. 이 기록은 Windows 개발 PC의 결과다. SDK에서 `NRF_PLATFORM_LUMOS` 폐기 예정 경고가 나왔다. 앱의 `PRINTK`가 요청한 비활성 설정과 달리 켜졌고, 앱의 검증문은 활성 상태지만 사전 빌드된 OpenThread 라이브러리의 검증문은 비활성 상태다. 실기 전에 진단 출력과 동작을 다시 대조한다.

기본 개발용 서명 키·인증서와 템플릿 버전 `3.4.2+0`을 사용했다. 이 버전은 Arduino 코어의 릴리스 버전과 별개이며, 단조 증가하는 OTA 버전 정책은 아직 적용하지 않았다.

- 보드 정의에서 LED0은 P2.09이고 LED1과 PWM20 채널 0은 P1.10을 공유한다. 템플릿의 `CONFIG_PWM`은 꺼져 있다. M43-W03의 조명 예제에서 P1.10을 GPIO와 PWM에 동시에 할당하지 않는다.
- OTA 범위와 시작 실패 후 재시도는 호스트 검사다. 시험용 키의 서명과 인증서 대조는 호스트 메모리에서 수행했다. DK 키 읽기·기록, BLE 등록, Thread 가입, 전력 차단과 복귀는 수행하지 않았다.
- M43-W02에서는 서버 시작과 사용 가능한 상태를 구분한다. Arduino와 Matter의 이벤트 큐를 분리하고, 초기화 실패·큐 포화·시간 초과·늦은 콜백·재시작을 시험한다. 기기 증명·저장소·제어 상태를 확인하기 전까지 부팅 이미지 확정을 보류한다. Windows에서 이어가며 장비 연결 변경은 필요 없다.
