# M43-W03~W05 · Matter 예제와 설치 검증

[실행 계획](../TODO_v0.10.0.md) · [런타임](21_M43_Matter_런타임.md)

## 구현 전 결정

- `feature_set=matter`와 고정 SDK 3.4.2의 개발용 VID/PID, MTD, 내부 비압축 교환, 자동 업로드·수신·확정 차단을 유지한다. `Matter model` 선택은 허용한 데이터 모델만 바꾸고 제품 인증서를 바꾸지 않는다. SDK 샘플마다 다른 절전·라우터 역할과 주변장치 설정은 이식 범위에서 분리한다.
- 공통 초기화는 기존 Arduino 진입점에 둔다. 명시적인 등록 요청을 포함해 공개 스케치에서 입력, 상태 변화, 요청 거절과 명령 결과를 처리한다. 등록 코드와 키를 출력하지 않는다.
- 조명은 endpoint 1의 On/Off와 Level Control 속성을 한 방향으로 읽어 PWM에 적용한다. 로컬 버튼은 CHIP 스레드의 속성 쓰기로 연결한다. P1.10은 조명에서만 PWM20 채널 0에 예약하고 PWM22와 GPIO 중복 점유를 차단한다.
- 모델마다 고정 크기 명령과 최신 상태를 사용한다. 장치 실물·센서·구독 통지의 성공 여부는 빌드와 분리한다. 설치 검증은 별도 로컬 후보와 격리한 디렉터리를 사용한다. 공개 태그와 인덱스는 변경하지 않는다.

## 사용 방법과 이식 범위

Arduino IDE의 보드는 NU54VDK (nRF54L15, Zephyr), **Feature set**은 **Matter over Thread (build only)**, **Matter model**은 예제별 두 번째 열의 값으로 선택한다. SDK의 원본 모델·공통 초기화·클러스터 구현을 그대로 빌드 입력으로 사용한다. 코어 패키지에는 Arduino 스케치와 연결 코드가 들어간다. [원본 모델별 Thread 역할](<../00_사전 리서치/06_Matter_지원_사전조사.md#샘플별-이식-순서>)과 달리 열 가지 모두 MTD 구성이다. 접점·온도·모의 경보 세 모델은 생성 코드가 요구하는 ICD 서버와 LIT, Check-In, 사용자 활성화(UAT)를 사용하고 나머지는 상시 대기한다. 라우터, 외부 플래시와 압축 업데이트, 실물 절전과 소비 전력 검증은 제외했다.

[설치 예제 목록](../../libraries/EXAMPLES.md)에서 각 스케치를 열 수 있다. 시리얼은 115200 baud이며 `c`는 등록 창을 요청한다. 진입 조건을 만족하지 못하면 시작 실패가 정상이다. 컨트롤러 없이 등록 창 상태나 이벤트 출력만으로 패브릭 가입을 판정할 수 없다. 등록·페어링 정보는 출력하지 않는다.

| 스케치 | SDK 모델 | 속성·명령·이벤트 | 입력과 출력, 실기에서 남은 항목 |
| --- | --- | --- | --- |
| MatterTemplate | `template` | endpoint 0의 초기화, 등록 창·BLE 광고·패브릭 수·Thread 상태. `s`로 새로 조회 | 시리얼만 사용. 가입과 재부팅 유지 미검증 |
| MatterLightBulb | `light_bulb` | OnOff와 CurrentLevel을 읽고 변경 알림을 출력에 적용. 로컬 토글은 현재 속성을 읽어 서버에 기록 | P1.09 버튼, P1.10 PWM. 실제 밝기와 구독 전달 미검증. FTD 원본과 역할 차이 |
| MatterContactSensor | `contact_sensor` | Boolean State의 StateValue, 값 변경 시 StateChange 이벤트. 이벤트 기록 실패를 명령 오류로 구분 | P1.09 누름·해제 또는 `1/0`. 물리 접점 센서와 재접속 후 구독 미검증 |
| MatterTemperatureSensor | `temperature_sensor` | Temperature Measurement의 MeasuredValue, 최소·최대 및 null 처리 | 시리얼로 −10·21.5·30 °C와 결측·범위 밖 입력. 외부 센서는 미사용 |
| MatterLightSwitch | `light_switch` | Binding을 통해 OnOff.Toggle, LevelControl.MoveToLevel 요청. 그룹은 전송 접수만 확인 | P1.09 또는 `t`, `1/2/3` 밝기. 두 번째 조명과 바인딩, 일부 대상 무응답 실기 필요 |
| MatterThermostat | `thermostat` | LocalTemperature, 난방·냉방 목표 및 최소 간격 확인. Binding 저장소를 초기화하고 실외 온도는 null 유지 | 시리얼로 온도 및 0.5 °C 단위 설정 변경. 원격 실외 센서 구독과 냉난방 장치는 미구현 |
| MatterWindowCovering | `window_covering` | 높이·기울기 목표와 현재값, 이동·정지. 두 축의 변경을 읽고 상태를 전달 | `o/d/s/t`로 0.01% 단위 모의 위치 변경. 모터·한계 스위치 없음 |
| MatterClosure | `closure` | Closure Control 이동·정지, 카운트다운, 이동 완료와 장애물 오류 목록, 해제 | `o/d/s/b/r` 모의 입력. 실제 구동부·장애물 센서 없음. FTD 원본과 역할 차이 |
| MatterManufacturer | `manufacturer_specific` | NordicDevKit의 SetLED, UserLED·UserButton, UserButtonChanged. 별도 ZAP 헤더와 기기 정보 확장 사용 | P1.09 버튼과 P1.10 GPIO. 동일 확장을 해석하는 컨트롤러 필요 |
| MatterSmokeCOAlarm | `smoke_co_alarm` | SmokeState, COState, 우선순위에 따른 ExpressedState 및 자가 시험 요청·종료 | 시리얼 `0/1/2`와 `3/4/5` 모의 상태만 사용. 실제 감지·경보·안전 용도로 사용할 수 없음 |

ICD 모델은 P1.08(PIN_BUTTON2)을 눌러 활성 모드를 요청한다. 동작은 CHIP 스레드에서 처리한다. SIT의 느린 폴링 상한은 SDK 예제와 같은 5초다. 등록된 클라이언트 확인과 실제 수면·복귀 시험은 남아 있다.

템플릿을 제외한 각 모델은 endpoint 1을 사용한다. Identify가 있는 모델에서는 LED_BUILTIN(P2.09)으로 식별 중임을 표시한다. 제조사 모델에는 별도의 Identify 서버를 추가하지 않는다. 센서나 모터가 필요한 동작은 소프트웨어로만 모의한다. DK B를 RCP로 사용하는 동안에는 같은 DK를 바인딩 상대 조명으로 사용할 수 없다.

### 조명과 비동기 처리

- 버튼은 풀업·활성 낮음이며 30 ms 동안 입력이 유지되고 최초 해제를 관측한 뒤 눌림을 한 번 전달한다. GPIO 읽기 오류는 입력을 정지하고 사용자에게 알린다.
- PWM20 채널 0의 주기는 20,000,000 ns다. 유효한 밝기 1~254에 대해 주기에 밝기를 곱한 뒤 254로 나눈 정수 펄스 폭을 사용한다. 꺼짐과 결측은 0 ns다. P1.10의 일반 Arduino 경로는 조명 모델에서만 예약한다.
- 속성 변경 콜백은 엔드포인트·클러스터·속성과 길이를 확인하고 값만 복사한다. PWM은 스케치에서 갱신한다. 이벤트가 누락되어도 마지막 목표값은 `Matter::status()`로 조회한다. 밝기 기록은 마지막 변경 후 5초 지연한다.
- 스위치의 바인딩 요청은 하나씩 처리한다. 기한이 지난 연결 작업과 이전 스케치 세션의 응답을 폐기한다. 이미 전달한 명령의 취소는 보장되지 않는다. 그룹 전송과 부분 실패 후 자동 토글 재시도는 하지 않는다.
- 일반 프로필에서 이전 Matter model 메뉴가 남아도 서버를 포함하지 않는다. 명시적인 Matter 프로필과 FQBN이 불일치하거나 모델이 중복될 경우 거부한다. 스케치의 `Matter::begin<Model::…>()`은 선택된 모델과 다른 경우 한국어 컴파일 오류를 낸다.

### 소스와 라이선스

열 가지 모두 새 Arduino 코드에는 [저장소 MIT 라이선스](../../LICENSE)를 적용한다. SDK 샘플과 공통 코드에는 [Nordic 5-Clause](https://github.com/nrfconnect/sdk-nrf/blob/f0b8ad4c737745efc407b294d99fbc2279ea09a1/LICENSE), Matter 구현과 생성 파일에는 해당 파일의 [Apache 2.0 고지](https://github.com/nrfconnect/sdk-connectedhomeip/blob/1206d45da3271670e676f2371670a30154d4429e/LICENSE)를 확인한다. 제조사 확장의 `basic_information_extension.cpp`도 Nordic 원본을 SDK에서 참조한다. 개발용 시험 인증서와 서명 키는 제품 자격 증명이 아니다. 실제 배포 전에는 부트로더, 링크한 모듈과 도구를 포함해 파일별 고지를 재검토한다.

### Windows 제조사 확장 경로

고정한 GNU ar에서 동일 오브젝트로 절대 경로 259자 성공, 260자와 275자 실패를 재현했다. 제조사 확장만 GN이 SDK의 절대 경로를 `obj/ABS_PATH` 아래 다시 포함한다. Windows 빌더는 이 모델을 구성하기 전에 UTF-16 경로 길이를 계산한다. `E_MATTER_PATH`가 나오면 오류에서 안내하는 만큼 짧은 **로컬 빌드 전용** 디렉터리를 `NUCODE_BUILD_CACHE_ROOT`에 지정해 CLI 또는 IDE를 다시 시작한다. SDK 경로, 서명 키나 생성 소스는 바꾸지 않는다. 이 PC의 SDK 경로에서는 캐시 루트 길이 상한이 12자였다. 사용자 데이터나 DK의 이동식 드라이브는 캐시로 사용하지 않는다.

## 검증 방식

설치본을 검사할 때는 개발 폴더의 라이브러리를 검색 경로에 넣지 않는다. 등록·기록·지우기 명령은 실행하지 않는다. 아래 예는 설치한 ZIP에서 조명 예제를 검증할 때 사용한다. `$config`는 격리된 CLI 설정, `$platform`은 설치된 플랫폼 디렉터리, `$output`은 별도 빌드 디렉터리다.

```powershell
$fqbn = 'nucode:zephyr:nu54dk:feature_set=matter,matter_model=light_bulb'
& $cli compile --config-file $config --fqbn $fqbn --build-path $output `
    "$platform/libraries/NUCODE_Matter/examples/MatterLightBulb"
& $python -I -B -X utf8 tools/ci/m43_matter_build_check.py `
    --matter "$output/MatterLightBulb.ino.nu54-build.json" --test-rejections `
    --installed $platform --archive $archive --revision $revision
```

`$python`은 고정 도구 모음의 Python이다. `$archive`와 `$revision`에는 각각 설치에 사용한 ZIP과 해당 소스 커밋을 지정한다. 검사기는 생성 모델, 보호 옵션, 서명된 앱 및 공장 데이터 지문을 대조한다. [실기 준비](23_M44_Matter_컨트롤러와_실기_준비.md)와 [쓰기를 거부할 조건](18_M42_Matter_사용자_데이터_보호.md)은 별도로 적용한다.

## 2026-12-14 설치본의 실측값과 판정

Windows 11 Pro x64의 격리된 Arduino CLI 1.6.0에서 [개발 소스 78e40be2](https://github.com/EIDOSDATA/NU54VDK_Arduino_Core/commit/78e40be2acc114574a70e264e4880f1e359833cb)를 패키지로 만들고 설치했다. 이 표에는 **같은 로컬 후보 `0.10.0-rc.3`의 최초 빌드 10건만** 포함한다. [검증 원장](<../04_검증 기록/evidence/m43-matter-examples-windows11.json>)은 두 후보, 예제별 산출물과 공장 데이터 HEX의 SHA-256을 구분한다.

| 설치 예제 | CLI FLASH (B) | 서명 앱 (B) | 정렬 후 앱 여유 (B) | 정적 RAM (B) | RAM 여유 (B) | 거부 건수 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| MatterTemplate | 570,736 | 570,952 | 108,976 | 221,572 | 40,572 | 40 |
| MatterLightBulb | 599,196 | 599,416 | 80,512 | 226,613 | 35,531 | 42 |
| MatterContactSensor | 596,888 | 597,104 | 82,832 | 229,293 | 32,851 | 42 |
| MatterTemperatureSensor | 596,472 | 596,692 | 83,232 | 229,264 | 32,880 | 42 |
| MatterLightSwitch | 603,964 | 604,180 | 75,744 | 227,196 | 34,948 | 40 |
| MatterThermostat | 600,172 | 600,400 | 79,536 | 227,132 | 35,012 | 40 |
| MatterWindowCovering | 589,376 | 589,592 | 90,336 | 226,456 | 35,688 | 40 |
| MatterClosure | 592,952 | 593,168 | 86,768 | 226,499 | 35,645 | 40 |
| MatterManufacturer | 577,844 | 578,068 | 101,856 | 226,392 | 35,752 | 40 |
| MatterSmokeCOAlarm | 598,344 | 598,572 | 81,360 | 229,461 | 32,683 | 42 |

- **빌드 10/10, 변조·잘못된 설정 거부 408/408**이다. 처음 388/388을 확인한 뒤 MTD 비활성화와 FTD 동시 활성화를 각각 독립적으로 주입했다. 동일 산출물에 대한 최종 검사에는 기존 388건이 포함된다. 모델당 공통 거부 조건은 40건이다. `missing_mtd`는 MTD 누락, `conflicting_ftd`는 FTD 동시 활성화, `duplicate_thread`는 별도 Arduino OpenThread 초기화를 켠 설정을 검사한다. 조명에서 GPIO 충돌과 기본 PWM 핀 변경 2건, ICD 세 모델에서 Check-In 및 UAT 해제 각 2건을 추가했다. 실제 무선 응답과 디바이스 동작은 이 분모에 포함하지 않았다.
- 서명 앱 한도는 679,936 B이며 MCUboot는 각 33,280 B / 53,248 B다. RAM 전체는 262,144 B다. CLI 표시와 서명된 이미지 크기를 구분한다. 앱은 `0xD000`부터 시작하고 서명·정렬 및 업데이트용 예약 영역을 제외한 값으로 여유를 계산한다. 외부로 내보낸 네 파일에 부트로더와 공장 데이터는 합치지 않는다.
- [W02](21_M43_Matter_런타임.md)의 서명 앱 562,692 B, 정적 RAM 218,987 B에 비해 템플릿은 각각 8,260 B, 2,585 B 늘었다. 조명은 36,724 B, 7,626 B 늘었다. W01 대비 현재 템플릿은 11,016 B, 8,908 B 늘었다. 모델별 데이터, 시리얼과 예제 코드가 함께 바뀌었다.
- 모든 Matter 빌드에서 정적 메모리 경고를 확인했다. 최소 RAM 여유 32,683 B는 모의 경보 모델에서 관측했다. 부팅·등록·구독·업데이트 중 스택과 힙 최대치는 측정 전이다. SDK 작업 사본에 기존 변경이 있어 깨끗한 CI 재현도 별도다.
- 319개 호스트 시험을 통과했다. 모의 출력은 밝기 1·127·254에 각각 78,740·10,000,000·20,000,000 ns, 꺼짐은 0 ns였다. 0·255를 켜짐 밝기로 전달하면 거부했다. 실제 핀 파형은 측정하지 않았다.

### 실패와 재시험

| 시점 | 관측한 실패 | 교정과 재시험 |
| --- | --- | --- |
| 초기 호스트 시험 | 모의 SDK 파일을 존재 검사보다 늦게 준비해 7/8 | 입력 준비와 실제 해시 계산을 분리해 8/8, 이후 경로 경계 시험까지 추가 |
| 개발용 조명 | 다른 모델의 매크로를 추가해도 검사를 통과 | 생성된 모델 매크로 집합을 일치시키고 PWM 기본 핀 그룹을 확인해 40/40 거부 |
| 로컬 후보 2 설치 직후 | 별도 빈 상태 경로를 지정해 준비 파일 누락으로 `E_HOST_JSON` | 시험용 경로 지정만 제거했다. 설치본의 nu54-python으로 기존 NCS 3.4.2를 읽어 `ready` 확인 |
| 후보 2 제조사 모델 | 275자 경로의 입력이 실제로 있었지만 GNU ar가 읽지 못함 | 후보 3의 기존 경로에서 `E_MATTER_PATH`와 16자 단축 안내 확인. 10자 전용 캐시에서 오브젝트 경로 257자, 빌드·거부 38건 성공 |
| 후보 2 모의 경보와 온도 센서 | `zephyr_pre0` 링크에서 ICD RegisterClient·UnregisterClient 함수 누락 | 접점도 같은 생성 코드를 사용해 구 후보의 중복 실행은 생략했다. 세 모델에서만 원본 ICD 설정과 P1.08 입력을 활성화해 후보 3에서 각각 빌드·거부 40건 성공 |

후보 2의 6건 성공, 3건 실패와 접점 1건 미실행은 그대로 남겼다. 후보 3에서는 전 모델을 처음부터 다시 빌드했다. 제품별 기기 키 준비·전력 모드 동작과 안전한 실물 기록 조건은 이 빌드로 확인할 수 없다.

### 설치·회귀 범위

- 로컬 후보 두 버전은 각각 별도 경로에서 두 번 생성했다. ZIP·인덱스·다섯 부속 파일의 바이트가 일치했다. 후보 3 ZIP의 SHA-256은 `88e5693e7fe13eb4b1e25502da810417966753f2f9a2ae22b9ec5e69788272bb`이다. Git 태그나 공개 배포물은 생성하지 않았다.
- 각 후보에서 새 설치 및 정식 0.9.0을 먼저 설치한 뒤 `core upgrade`로 갱신했다. 기존 시험 스케치 보존, 이전 패키지 경로 해제와 설치 파일 1,060개 일치를 확인했다. SDK 변경을 피하려고 `--skip-post-install`을 사용하고 설치된 런타임의 `nordic.py verify`로 기존 SDK를 검증했다. 자동 설치기와 빈 PC에서의 설치는 검증 범위 밖이다.
- 설치본의 예제 발견은 26개 라이브러리와 215개 예제 모두 성공했다. 기존 18개 프로필·25개 라이브러리·205개 예제에 프로필 1개, 라이브러리 1개, 예제 10개가 추가됐다. 기존 예제 전체 빌드는 M45의 별도 항목이다. 정식 0.9.0 ZIP의 문서 21개에서 내부 링크 488건 중 끊긴 21건을 재현했다. 후보 3에서 내부 링크 488건과 고정 커밋 연결 21건의 경로를 대조해 미해결 0건을 확인했다.
- 설치된 조명 예제의 SDK 입력을 복사하고 ZAP·IDL·콜백 스텁·엔드포인트 헤더를 하나씩 바꾸자 캐시 키가 각각 달라졌다. 복원하면 원래 키로 돌아왔다. 설치본 코드에서 스케치의 설정·배치 덮어쓰기 5종을 거부했고, 템플릿의 실제 ARM 컴파일 옵션으로 조명 스케치를 검사하자 모델 불일치를 한국어로 거부했다.
- `matter_model=light_bulb`를 유지한 채 다른 프로필로 바꿨다. Standard Blink의 FLASH/RAM은 81,868/29,443 B, BLE NUSPeripheral은 348,508/138,935 B, OpenThread MTD ThreadCliHil은 293,429/81,894 B였다. 앞 두 스케치는 설치 예제, 마지막은 저장소의 시험 스케치다. 세 빌드 모두 설치본을 사용했으며 Matter·MCUboot와 생성 소스가 섞이지 않았다.
- Matter로 돌아온 후 템플릿과 조명의 빌드 단계는 각각 9.3초와 7.8초였다. 두 캐시를 재사용했고 각 최초 빌드와 ELF·MAP·HEX·BIN과 별도 공장 데이터 HEX의 SHA-256이 일치했다. 이 시간은 전체 IDE 실행 시간이 아니다.
- 설치본 템플릿 복사본에서 `app.overlay`로 슬롯을 덮어쓰려는 CLI 입력도 실제로 거부했다. 한국어 진단 `E_MATTER_OVERRIDE`를 출력했고 빌드 종료 코드는 1이었다.
- 패키지·선행 조건·코어·핀·보드 회귀 시험을 추가로 57개 실행해 56개가 통과했다. 네이티브 Ubuntu/macOS의 POSIX 설치 스크립트 인자·종료 코드 확인 1건은 Windows에서 건너뛰었다. 앞의 319개와 별도 집계다.
- 정식 0.9.0 ZIP과 후보 3 설치본을 비교했다. 기존 스케치 205개는 파일 바이트와 메타데이터가 전부 일치했다. 비교한 기존 라이브러리 파일 357개 중 차이는 BLE Mesh Management의 아키텍처 표기와 NU54DK의 SDK 버전 조회·라이브러리 탐색 처리 두 파일이었다. 비교 확장자는 원장에 남겼다.
- 변경된 두 라이브러리를 사용한 설치본 예제를 추가로 빌드했다. Standard의 BoardInfo는 FLASH 81,612 B, RAM 29,540 B였다. ELF에서 `ncsVersion()`이 `0x12501`의 `3.4.2`를 반환하는 것을 확인했다. BLE의 MeshLargeCompositionDataClient는 FLASH 372,968 B, RAM 101,638 B였다. 두 빌드 모두 해당 설치 라이브러리 소스가 포함됐고 Matter와 MCUboot가 링크되지 않았다.
- 기존 호스트 시험 중 런타임 15건은 후보 3 설치 폴더의 소스와 헤더를 대상으로 다시 실행해 모두 통과했다. SDK 예약과 플래시를 모의했다. 중복 `Matter::begin()`은 `already_started`로 거부하고 `end()` 후 다시 연결해도 서버 초기화 횟수는 1회였다. 기존 319건과 합산하지 않는다.
- 열 가지 모델의 공장 데이터 HEX 지문이 같다. 앱의 모델과 서명된 이미지 지문은 개별 대조한다. 실물의 키·파티션 상태까지 동일하다고 가정하지 않는다.

### Arduino IDE 2.3.11 첫 실행

Windows에서 별도 사용자 설정·데이터 경로로 설치본의 `MatterTemplate.ino`를 열었다. 한글 안내가 표시됐다. IDE 첫 실행이 자동으로 설치한 별도 `arduino:avr@1.8.8`의 드라이버 권한 요청은 승인하지 않았다. 설치 과정에서 gRPC의 잘못된 UTF-8 진단이 나왔고 이후 데몬에는 AVR 패키지가 설치된 것으로 표시됐다. 드라이버 상태는 확인하지 않았다.

Windows 보안이 `mdns-discovery.exe`의 네트워크 접근을 물어 보드 선택 전에 멈췄다. 이 과정에서 방화벽 접근을 승인하지 않았다. 사용자가 창을 닫은 뒤 동일 설치본에서 검증을 이어갔다.

### IDE Verify 재시험 완료

- 포트 없이 `NU54VDK (nRF54L15, Zephyr)`를 선택하고 **Feature set → Matter over Thread (build only)**, **Matter model → Template**을 확인했다. **Verify**로 컴파일과 링크를 마쳤다. 한글 스케치 안내와 빌드 진행 메시지가 표시됐다. 업로드는 실행하지 않았다.
- IDE는 CLI에서 지정한 두 옵션에 `upload_probe=pyocd`와 `debug_ui=arduino`를 더해 전달했다. 실제 장치와 연결하지 않았다. 캐시 키가 달라 새로 구성했고 빌더의 빌드 단계는 1,219.0초였다. 설치 ZIP과 1,060개 파일, 소스 커밋, 스케치와 생성 모델, 서명과 메모리 검증을 통과했다. 40개 거부 시험은 위의 408개와 중복이므로 별도로 집계한다.
- IDE 메모리 출력은 FLASH 570,736 B, 정적 RAM 221,572 B, RAM 여유 40,572 B다. 서명 앱은 570,952 B다. RAM 경고가 있었다. CLI와 앱 HEX·BIN, 공장 데이터 HEX, MCUboot HEX, OTA와 DFU 파일의 SHA-256이 각각 같다.
- ELF와 MAP의 원본 SHA-256은 다르다. [ELF 검사기](../../tools/ci/host_artifact_semantics.py)로 비교한 PT_LOAD 지문, 진입점과 할당 섹션 33개는 일치했다. MAP에서 두 빌드·캐시 경로와 임시 LTO 오브젝트 이름을 정규화한 뒤 남은 차이는 모두 `.debug_info` 안의 8자리 16진 접미사 570건이었다.
- IDE 로그에 언어 서버 시작 제한시간 20초 초과와 `python.exe` 컴파일러 분석 경고가 남았다. Verify의 빌드 성공과 편집기 자동완성은 별도 항목이다. 자동완성은 검증하지 않았다. 검증 전용 IDE 창은 종료했다.
