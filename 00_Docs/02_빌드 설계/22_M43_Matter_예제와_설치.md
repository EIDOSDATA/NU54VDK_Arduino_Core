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
