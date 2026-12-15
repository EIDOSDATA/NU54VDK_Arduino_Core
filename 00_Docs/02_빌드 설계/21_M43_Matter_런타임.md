# M43-W02 · Arduino와 Matter 런타임

2026-12-13 · [작업 범위](../TODO_v0.10.0.md) · [빌드 기준선](20_M43_Matter_Arduino_빌드.md)

## 구현 전 결정

- Arduino 코어의 단일 `main()`과 `setup()/loop()`를 유지한다. Nordic의 `AppTask::StartApp()`은 무한 루프이고 `StartServer()`는 초기화를 무기한 기다릴 수 있다. 별도 시작 스레드에서 한 번만 초기화하고 스케치의 대기는 제한한다.
- 명령은 CHIP 작업 큐로 예약하고 결과와 망 변화는 값으로 복사한다. 고정 슬롯, 기한과 요청 번호로 늦은 완료를 차단한다. 스케치가 `poll()`을 호출할 때만 사용자 콜백을 실행한다.
- BLE 등록과 기존 Thread 데이터셋 복구는 SDK 한 곳에 맡긴다. 부분 초기화 후 스택 재진입은 금지하고 정상 재시작은 스케치 세션만 갱신한다.
- 서버 시작과 준비 이벤트, 기기 증명, 저장소, 제어 경로를 분리한다. W01의 다섯 조건은 후보를 판정하는 데만 쓰고 업로드, 실제 OTA 수신 및 자동 확정은 차단한다. Nordic DK 실기와 NU54VDK 실물 시험은 수행하지 않는다.

## 스케치에서 보이는 동작

공개 경계는 [NUCODE_Matter.h](../../libraries/NUCODE_Matter/src/NUCODE_Matter.h)다. 헤더에는 정수와 값 타입, 함수 포인터만 사용한다. [빌드용 스케치](../../tests/host/fixtures/MatterBuild/MatterBuild.ino)는 링크와 크기 측정에 쓴다. 공개 예제는 W03에서 작성한다.

| 호출 | 동작과 오류 처리 |
| --- | --- |
| `Matter::begin()` | `setup()`에서 호출한다. 최초 호출자가 스케치 소유자가 된다. 최대 15초 동안 준비·기기 증명·서버 시작 결과를 기다린다. 성공 후에도 등록과 Thread 가입을 별도로 확인한다. |
| `Matter::onEvent(callback, context)` | `begin()` 후 콜백을 연결한다. 실패한 시작의 오류도 받을 수 있다. `nullptr`로 해제한다. 컨텍스트는 스케치가 관리하고 이벤트 참조는 호출 중에만 유효하다. |
| `Matter::request(command, timeoutMs)` | 번호가 0이면 즉시 거부된 이유를 `lastError()`로 확인한다. 수락 시 1 이상인 요청 번호가 돌아온다. 기본 기한은 5초이며 0은 거부한다. |
| `Matter::poll()` | `loop()`에서 자주 호출한다. 한 번에 최대 8건을 처리한다. 콜백이 없으면 소비만 한다. 콜백 중에도 상태 조회와 새 요청이 가능하다. 재귀 호출과 콜백 안의 `end()`는 `busy`로 거부한다. |
| `Matter::status()` | 마지막에 관측한 망과 수명주기, 누락 횟수와 늦은 완료 횟수를 복사한다. 등록 창, SDK의 BLE 광고 상태, 데이터셋 유무, Thread 연결, 패브릭 수는 각각 독립적이다. |
| `Matter::end()` | 스케치의 대기 명령·이벤트·콜백을 버린다. 등록 창을 여는 도중에는 거부한다. 정상 분리 후 같은 스레드의 `begin()`은 서버를 유지하며 새 세션을 시작한다. |

### 실행 순서와 재시작

1. [코어 진입점](../../cores/arduino/main.cpp)이 기존 순서로 `setup()`, 반복 `loop()`와 루프 후처리를 호출한다. SDK의 `main`, 보드 버튼·LED 처리와 `DispatchNextTask()` 루프는 가져오지 않는다.
2. [백엔드](../../libraries/NUCODE_Matter/src/internal/MatterBackend.cpp)의 일회성 시작 스레드는 6,144 B 스택을 사용한다. 미리 준비한 HUK와 이미 이전된 개발용 DAC를 확인하고 `PrepareServer()`와 `StartServer()`를 실행한다. SDK의 실제 서버 초기화와 이벤트 처리는 CHIP 스레드에서 이루어진다.
3. `started`는 시작 함수 성공, `ready`는 SDK의 DNS-SD 준비 이벤트를 뜻한다. 이벤트가 먼저 도착하면 `started` 다음에 `ready`를 전달한다. 분리 중에도 서버의 최신 망 상태만 보존한다. 등록 완료·등록 중단과 Thread 연결 여부를 따로 전달한다.
4. 시작 실패나 기한 초과 이후에는 `failed`를 유지한다. SDK가 늦게 깨어나더라도 스케치 상태를 성공으로 바꾸지 않는다. 부분 초기화된 서버의 작업을 강제 종료하거나 두 번째 스택을 만들지 않는다. 원인을 해결하고 장치를 재부팅해야 한다. 라이브러리가 재부팅을 실행하지 않는다.

### M44-W01 이후의 광고 통지

[광고 계측](29_M44_W01_BLE_광고_종료_계측.md)에서 `Network::advertisingEnabled`는 광고 요청, `Network::advertising`은 SDK가 보고한 광고 상태다. `network_changed` 중 광고 전환만 `Event::advertisingChange`에 `started` 또는 `stopped`를 담는다. `Status::advertisingChanges`는 코어에 도착한 전환 누계이고 `Event::queuedAtMs`는 큐에 넣은 기기 가동 밀리초의 하위 32비트다. 기존 콜백 수와 큐 용량은 유지했다. 후보 4에는 없는 필드이므로 라이브러리와 스케치를 함께 재빌드한다.

### 두 큐와 시간 초과

[명령·이벤트 처리](../../libraries/NUCODE_Matter/src/NUCODE_Matter.cpp)는 요청 4건과 이벤트 8건을 정적 배열에 보관한다. 큐의 잠금은 상태를 복사할 때만 잡는다. 사용자 콜백, SDK 호출과 서버 시작 대기는 잠금 밖에서 실행한다.

- 명령마다 결과용 이벤트 한 자리를 예약한다. 작업 예약이 실패하면 명령 슬롯과 결과 자리를 즉시 돌려준다. 대기 슬롯이나 결과 공간이 모자라면 `queue_full`, SDK의 `ScheduleWork`가 실패하면 `schedule_failed`다.
- 망 이벤트가 예약 공간에 닿으면 새 알림을 버리고 `droppedEvents`를 올린다. 마지막 상태는 갱신한다. 큐를 비우면 `event_overflow`를 알린다. 상태를 다시 읽으려면 `refresh`를 요청한다.
- 부팅 중 재사용하지 않는 양의 번호만 SDK에 전달한다. 단조 증가하는 64비트 시계로 대기·실행 중인 명령의 기한을 확인한다. 만료는 다음 폴링, 요청 또는 CHIP 작업에서 처리한다. 이미 완료했거나 취소한 번호는 `lateCallbacks`만 올린다. 취소·분리 전 이미 시작된 SDK 동작을 되돌리지는 않는다.
- `open_commissioning`은 증명을 재검사하고 패브릭이 없으며 등록 창이 닫혀 있고 등록 변경이 진행 중이지 않을 때만 실행한다. 기한을 다시 검사한 뒤 SDK의 기본 등록 창을 요청한다. 이미 등록한 장치에 두 번째 관리자를 추가할 때는 기존 관리자의 권한을 거치는 절차가 필요하다.

## 보존과 이미지 확정 조건

일반 업로드·디버거, 자동 OTA 수신과 실제 확정 차단은 [W01의 보호 경로](20_M43_Matter_Arduino_빌드.md#업로드와-업데이트-경계)를 유지한다. `check_image`의 `eligible`은 해당 요청이 실행된 순간의 진단값이다. 이전 이벤트를 근거로 기기에 쓰지 않는다.

| W01 조건 | 런타임에서 확인하는 근거 |
| --- | --- |
| 시험 부팅 | MCUboot의 다음 동작이 `REVERT`이고 [두 슬롯의 상태](../../libraries/NUCODE_Matter/src/internal/MatterBoot.c)가 정상적인 시험 부팅과 일치한다. |
| 서버 | 서버 시작이 성공하여 명령을 받을 수 있고 `kServerReady`를 관측했다. |
| 기기 증명 | 고정한 개발용 DAC 지문과 공장 데이터가 일치한다. 서버 초기화 중과 후보 판정 시 공급자에게 새로운 난수 서명을 요청하고 같은 DAC의 공개키로 검증한다. |
| 저장소 | 등록 변경이 끝났고 저장된 부팅 횟수가 양수다. 등록된 모든 패브릭의 루트와 운영 인증서를 읽고 운영 키 존재를 검사한다. |
| 제어 | Thread에 연결돼 있고 등록된 패브릭의 활성 CASE 세션과 같은 상대의 활성 구독이 있다. PASE만 있거나 등록만 마친 경우는 제외한다. |

**부트 상태를 읽지 못하면 후보에서 제외한다.** Zephyr의 `boot_is_img_confirmed()`는 미확정과 판독 오류에 모두 거짓을 돌려준다. 또한 MCUboot는 손상된 교환 정보 일부를 `NONE`으로 변환한다. 두 슬롯을 각각 다시 읽고 이미지 번호 0, 주 슬롯의 `TEST`·정상 매직·복사 완료·미확정, 보조 슬롯의 비어 있는 매직·완료 표시와 교환 정보를 요구한다. 보조 슬롯의 교환 정보는 원래 바이트도 매체의 소거값과 대조한다. 읽기 실패는 `driver_error`로 보고한다.

고정 SDK의 PSA 구성은 X.509 추출 기능을 기본으로 끈다. [빌더](../../tools/nu54-builder/src/nu54_builder_impl/matter_build.py)가 고정한 시험용 공개 인증서의 SHA-256을 확인하고 지문과 P-256 공개키를 빌드 폴더에서 생성한다. 인증서 변경은 거부한다. 이 경로는 시험 VID/PID `0xFFF1/0x8000` 전용이다. 생산용 인증서 검증이나 실제 조명 제어의 증거로 쓸 수 없다.

**최초 설치는 여전히 보류한다.** 기존 CRACEN 시드, 예상 버전과 제품, 0으로 정리된 32 B DAC 개인 키 필드를 확인하지 못하면 SDK의 자동 이전 경로에 진입하지 않는다. KMU 슬롯 176의 키에 대한 실제 난수 서명은 서버가 요청을 받기 전에 검증한다. 공장 페이지에 개인 키가 남은 새 개발용 이미지는 그대로 시작할 수 없다. 최초 주입·이전·보존 검증은 별도 작업이며 실패 시 재주입하지 않는다.

Thread는 SDK가 관리하는 MTD 하나만 사용한다. Zephyr 자동 시작과 기존 코어의 `openthread_resume.c`를 제외하고 데이터셋에 따른 시작·재가입을 SDK에 맡긴다. 일반 BLE 스택 초기화와 별도 CLI는 허용하지 않는다. 마지막 패브릭 삭제 시 자동 초기화, 시험 트리거, 부팅 시 등록 창 자동 개방과 저장소 전체 삭제 옵션을 끈다. W02에는 초기화 API가 없다.

## Windows 11 검증 결과

[검증 원장](<../04_검증 기록/evidence/m43-matter-runtime-windows11.json>) · NCS 3.4.2 · 도구 묶음 `5f5ef0cea0` · Arduino CLI 1.6.0 · Nordic nRF54L15 DK 대상. 아래 값의 단위는 B다.

| 항목 | W01 | W02 | 변화 |
| --- | ---: | ---: | ---: |
| 앱 FLASH (CLI) | 559,712 | 562,476 | +2,764 |
| 서명 앱 / 679,936 B | 559,936 | 562,692 | +2,756 |
| 16 B 정렬 후 앱 여유 | 120,000 | 117,232 | -2,768 |
| 정적 RAM / 262,144 B | 212,664 | 218,987 | +6,323 |
| 정적 RAM 잔여 | 49,480 | 43,157 | -6,323 |
| MCUboot / 53,248 B | 33,280 | 33,280 | 0 |

CLI의 FLASH는 앱의 코드와 초기값이다. 서명 앱은 헤더와 서명을 포함한다. 앱 여유는 서명 앱 길이를 16 B로 올림한 뒤 교환 가능한 한도에서 뺐다. RAM은 정적 합계다. 최종 ELF를 `arm-zephyr-eabi-nm -S --defined-only`로 확인했다. 시작 스레드 스택 6,144 B, 스레드 객체 136 B, 명령 4칸 96 B, 이벤트 8칸 256 B가 포함된다. W01과 사용 설정도 달라져 이 값의 합과 전체 증감량은 다르다. CLI의 메모리 여유 경고가 남았다. 등록·복구·OTA 중 스택과 힙의 최대 사용량은 측정하지 않았다.

| 빌드 검증 | 결과 |
| --- | --- |
| Matter `template` | 새 캐시와 기존 캐시 빌드 성공. ELF·MAP·HEX·BIN의 SHA-256이 각각 일치했다. |
| Standard Blink · BLE NUSPeripheral · OpenThread MTD ThreadCliHil | 3개 모두 실제 CLI로 빌드했다. Matter 소스·MCUboot가 들어가지 않고 기존 BLE와 Thread의 실행 경로가 유지된다. |
| 산출물 거부 시험 | W01의 27건과 등록 자동 시작, Settings 삭제, DAC 슬롯, Thread 자동 시작·중복 소유, 마지막 패브릭 삭제 정책, 시험 트리거 변경 7건을 모두 거부했다. |
| 중간 빌드 | 설정만 바꾼 비교용 앱은 557,940 B, 초기 런타임 앱은 562,548 B였다. 두 값 모두 최종 결과에서 제외했다. |

고정 SDK 작업 사본에 기존 변경이 있어 깨끗한 환경의 재현은 남아 있다. 개발 서명 키, `NRF_PLATFORM_LUMOS` 폐기 예정, `PRINTK` 설정 차이, 캐시 경로의 Git 버전 조회 실패, 앱과 사전 빌드된 OpenThread의 검증문 설정 차이를 기록했다. 설치 ZIP과 IDE, DK 기록·무선 등록·제어·복구, OTA와 롤백, NU54VDK 실물은 모두 미실행이다.

## 호스트 시험과 수정 기록

실제 [큐 구현](../../libraries/NUCODE_Matter/src/NUCODE_Matter.cpp)과 [부트 판정](../../libraries/NUCODE_Matter/src/internal/MatterBoot.c)을 Windows에서 컴파일했다. [C++ 시험](../../tests/host/m43_matter_runtime.cpp)이 시계·스케줄러·증명·망 상태를, [C 시험](../../tests/host/m43_matter_boot.c)이 SDK와 저장장치를 대신한다. DK의 실제 서명이나 Thread 복구를 측정한 결과로 해석할 수 없다.

| 순서 | 관측 결과 | 조치와 재시험 |
| --- | --- | --- |
| 1 | 291건 중 디버그 실행기의 두 경우에서 SDK Python 자식 프로세스가 `_socket`을 못 찾았다. 작업자 잠금 시험도 `ctypes` 오류로 중단됐다. | Windows CPython 3.12.10에서 고정 도구의 패키지 경로를 추가했다. 해당 시험 2건 통과. |
| 2 | 291건 중 격리된 자식 프로세스의 업로드 검사에서 `yaml`을 못 찾았다. 부모 프로세스의 추가 경로가 전달되지 않았다. | 전용 가상환경의 `.pth`에 같은 도구 패키지 경로를 넣었다. 해당 시험 3건 통과. |
| 3 | 전체 291/291 통과 후 MCUboot의 판독 실패 처리에 빈틈을 발견했다. | 주·보조 슬롯의 상태와 교환 정보 원본을 추가 확인한다. 처음 링크한 런타임은 비교용으로만 보존했다. |
| 4 | 호스트 **292/292 통과**, 건너뜀 0건. 이 중 W02 런타임 시험은 13건이다. | 각 슬롯의 판독 실패와 추가 열기·읽기 실패, 다음 동작 257가지, 디코딩한 10개 필드와 원본 1바이트를 각각 256가지로 바꿔 확인했다. |

- 스케치 소유권, 큐 포화, 예약 거부, 32비트 시각 경계, 실행 도중의 만료·분리, 콜백 재진입, 시작 실패와 재연결을 시험했다. 준비·증명·저장소·제어·시험 부팅·Thread·패브릭의 128조합 중 모두 충족한 한 경우만 후보가 됐다.
- 스레드 두 개로 요청 1,000건과 망 알림을 섞는 시험을 별도로 25회 반복했다. 완료 번호의 순서와 횟수가 일치했다. 기존 18개 프로필에서 Matter를, Matter에서 기존 25개 라이브러리를 각각 거부했다.
- [예제 검사](../../tools/ci/m31_example_audit.py)는 **실패**다. 기존 25개 라이브러리의 예제 205개가 모두 보였고 유일한 사유는 W01부터 공개 예제가 없는 `NUCODE_Matter`의 `NO_EXAMPLES`였다. 예외를 추가하지 않았다. W03의 첫 공개 예제에서 다시 검사한다. 205개 전체 빌드는 M45 범위다.
- clang-format 22.1.8의 기본 네임스페이스 닫기 주석이 한국어 주석과 충돌했다. 저장소의 서식 정책은 유지하고 변경 파일 검사에서만 `FixNamespaceComments=false`를 적용해 닫기 주석 없이 Allman·4칸·중괄호를 확인했다.

## Windows 재검사

격리한 CLI 설정의 플랫폼 경로를 이 저장소에 연결한다. `$config`는 그 설정 파일, `$work`는 로컬 출력 경로다. 아래 명령은 저장소 루트에서 실행한다. 캐시와 원본 공장 데이터는 공유하지 않는다.

```powershell
$ncs = Join-Path $env:USERPROFILE 'ncs/v3.4.2'
$tc = Join-Path $env:USERPROFILE 'ncs/toolchains/5f5ef0cea0'
$env:NUCODE_NCS_ROOT = $ncs
$env:NUCODE_TOOLCHAIN_ROOT = $tc
$cli = 'C:/Program Files/Arduino IDE/resources/app/lib/backend/resources/arduino-cli.exe'
& $cli compile --config-file $config --fqbn nucode:zephyr:nu54dk:feature_set=matter `
    --build-path "$work/runtime" tests/host/fixtures/MatterBuild
& $cli compile --config-file $config --fqbn nucode:zephyr:nu54dk:feature_set=standard `
    --build-path "$work/standard" libraries/NUCODE_NU54DK/examples/Blink
& $cli compile --config-file $config --fqbn nucode:zephyr:nu54dk:feature_set=ble `
    --build-path "$work/ble" libraries/NUCODE_BLE/examples/NUSPeripheral
& $cli compile --config-file $config --fqbn nucode:zephyr:nu54dk:feature_set=openthread_mtd `
    --build-path "$work/openthread_mtd" tests/hil/nu54dk/m40/ThreadCliHil
```

처음 만든 Matter 매니페스트를 별도 보관하고 같은 명령과 빌드 경로로 다시 컴파일한다. 두 매니페스트의 `cache.key`, 캐시 재사용 여부와 `artifacts`의 네 SHA-256을 대조한다. 최초 빌드와 같은 캐시를 유지한 상태에서 [산출물 검사기](../../tools/ci/m43_matter_build_check.py)를 실행한다.

```powershell
& "$tc/opt/bin/python.exe" -I -B -X utf8 tools/ci/m43_matter_build_check.py `
    --matter "$work/runtime/MatterBuild.ino.nu54-build.json" --test-rejections `
    --standard "$work/standard/Blink.ino.nu54-build.json" `
    --ble "$work/ble/NUSPeripheral.ino.nu54-build.json" `
    --openthread-mtd "$work/openthread_mtd/ThreadCliHil.ino.nu54-build.json"
```

호스트 시험은 Windows CPython 3.12.10과 같은 버전 계열의 고정 도구 패키지를 이용한다. 이미 구성한 CLI의 데이터와 사용자 경로를 환경변수로 넘기고 작업자 수는 시험 프로세스에서 고정하지 않는다. `$work/hostenv`는 새 가상환경이다.

```powershell
python -I -B -m venv --without-pip "$work/hostenv"
Set-Content "$work/hostenv/Lib/site-packages/ncs342.pth" "$tc/opt/bin/Lib/site-packages" -Encoding ascii
$env:CC = 'C:/msys64/ucrt64/bin/gcc.exe'
$env:CXX = 'C:/msys64/ucrt64/bin/g++.exe'
$env:NU54_TEST_NCS_342 = $ncs
$env:NUCODE_M13_CLI_DISCOVERY = '1'
$env:Path = (Split-Path $cli) + ';C:/msys64/ucrt64/bin;' + $env:Path
$env:ARDUINO_DIRECTORIES_DATA = $data
$env:ARDUINO_DIRECTORIES_USER = $userDirectory
$evidence = '00_Docs/04_검증 기록/evidence/m43-matter-runtime-windows11.json'
$modules = (Get-Content -Raw -Encoding utf8 $evidence | ConvertFrom-Json).tests.modules
& "$work/hostenv/Scripts/python.exe" -I -B -X utf8 -c `
    "import sys,unittest;sys.path.insert(0,'tests/host');unittest.main(module=None,verbosity=2)" @modules
```
