/** @nucode_example_setup_begin
 * @brief 이 블록은 `libraries/example-metadata.json`에서 생성한 Arduino IDE 설정 안내입니다.
 * @par 목적
 * 연기·일산화탄소 경보와 자가 시험을 모의 입력으로만 처리합니다. 실제 감지용으로 사용할 수 없습니다.
 * @par Board
 * NU54VDK (nRF54L15, Zephyr)
 * @par Feature set
 * 기본 권장: Matter over Thread (build only) (`matter`)
 * 호환 대안: 없음
 * @par 보드와 역할
 * 1대 — 1) smoke_co_alarm 대상 Nordic nRF54L15 DK
 * @par Serial Monitor
 * 115200 baud
 * @par 필수 sidecar
 * 없음
 * @par Upload probe
 * 빌드 전용입니다. 프로브와 장치 기록을 사용하지 않습니다.
 * @par 추가 조건
 * 모의 경보만 사용, 실제 안전 감지 용도로 사용 금지; P1.08 버튼으로 ICD 활성 모드를 요청합니다.
 * @par 준비물
 * - NCS 3.4.2와 Nordic nRF54L15 DK 대상 설정. 빌드에는 보드 연결이 필요 없습니다.
 * @par 설정
 * - Tools → Feature set에서 Matter over Thread (build only)를 선택합니다.
 * - Tools → Matter model에서 Smoke Co Alarm (`smoke_co_alarm`)을 선택합니다.
 * @par 실행 순서
 * - Verify로 컴파일합니다. 업로드와 디버거는 차단돼 있습니다.
 * @par 성공 출력
 * - 서명된 앱과 빌드 매니페스트의 모델 및 메모리 사용량을 확인합니다.
 * @par 흔한 오류
 * - 모델이 일치하지 않으면 해당 예제의 Matter model 메뉴를 확인합니다.
 * - 기기 키 확인 오류가 발생하면 공장 데이터를 재주입하지 않습니다.
 * @par 다음 예제
 * - `NUCODE_Matter/MatterTemperatureSensor`
 * - `NUCODE_Matter/MatterTemplate`
 * @par 종료와 재시작
 * - 빌드 산출물 검사에서 종료합니다.
 * - 실물 시작과 재부팅 후 상태 복구는 별도 검증 대상입니다.
 * @par 보안
 * - development_credentials_build_only
 * - 개발용 인증서 전용입니다. 등록 코드와 개인 키를 출력하거나 공장 데이터를 다시 쓰지 않습니다.
 * @par 제한
 * - BLE 등록, Thread 연결, 출력과 구독의 실물 동작은 미검증입니다.
 * - 실제 OTA 수신과 자동 확정은 차단됩니다.
 * @par Negative
 * - 잘못된 프로필 또는 모델
 * - 장치 정보나 키를 확인할 수 없는 상태
 * @par Traceability
 * Matter over Thread 예제의 내부 증거 ID는 metadata에서 관리합니다.
 * 이 프로젝트에서 작성한 예제의 원본 기준은 NCS `f0b8ad4c737745efc407b294d99fbc2279ea09a1`, Zephyr `9133dab6b066f9d43a04aa6f645473f499d97522`입니다.
 * build `clean_installed_compile_required`, runtime `procedure_documented_not_physical_pass`
 * @par Metadata
 * identity `NUCODE_Matter/MatterSmokeCOAlarm`, sha256 `0e189a74463ad6eaa3f73fed539e257356314bd6dc0122a4bff032afc726c360`
 * @nucode_example_setup_end */

/**
 * @file MatterSmokeCOAlarm.ino
 * @brief 연기·일산화탄소 경보와 자가 시험을 모의 입력으로만 처리합니다. 실제 감지용으로 사용할 수 없습니다.
 * @details 빌드 전용입니다. 등록 창은 시리얼에서 c를 요청할 때만 엽니다.
 */
#include <NUCODE_Matter.h>
#include <NUCODE_MatterButton.h>

using nucode::Matter;
using namespace nucode::matter;

static bool running;
static Button activeButton;
static bool activeButtonReady;
static bool testing;
static uint32_t started;

/** @brief 즉시 거부와 비동기 완료를 구분합니다. */
static void accepted(uint32_t id)
{
    if (!id)
    {
        Serial.print("rejected=");
        Serial.println(static_cast<unsigned>(Matter::lastError()));
    }
}

/** @brief 스케치 스레드에서만 명령 결과와 구독 대상의 상태를 표시합니다. */
static void onMatter(const Event &event, void *)
{
    if (event.error != Error::none)
    {
        Serial.print("request error=");
        Serial.println(static_cast<unsigned>(event.error));
    }
    if (event.type == EventType::started || event.type == EventType::network_changed)
    {
        Serial.print("thread=");
        Serial.print(event.status.network.attached);
        Serial.print(" fabric=");
        Serial.println(event.status.network.fabrics);
    }
    if (event.type == EventType::endpoint_changed || event.type == EventType::started)
    {
        const auto &device = event.status.endpoint;
        Serial.print("simulation smoke=");
        Serial.print(device.smoke);
        Serial.print(" CO=");
        Serial.print(device.carbonMonoxide);
        Serial.print(" testing=");
        Serial.println(device.testing);
    }
}

void setup()
{
    Serial.begin(115200);
    pinMode(LED_BUILTIN, OUTPUT);
    activeButtonReady = activeButton.begin(PIN_BUTTON2);
    if (!activeButtonReady)
    {
        Serial.println("ICD button error");
    }

    running = Matter::begin<Model::smoke_co_alarm>();
    if (!running)
    {
        Serial.print("start error=");
        Serial.println(static_cast<unsigned>(Matter::lastError()));
    }
    Matter::onEvent(onMatter);
    Serial.println("c = commissioning, SIMULATION ONLY, 0/1/2 = smoke, 3/4/5 = CO");
}

/** @brief 상태 변경은 공개 API로 요청하고 응답을 기다리는 동안에도 이벤트를 처리합니다. */
void loop()
{
    Matter::poll();
    const auto status = Matter::status();
    if (!running || status.state != State::running)
    {
        delay(100);
        return;
    }
    const auto &device = status.endpoint;
    digitalWrite(LED_BUILTIN, device.identifying && (millis() / 250U) % 2U ? HIGH : LOW);
    if (activeButtonReady)
    {
        const auto input = activeButton.poll();
        if (input == ButtonEvent::error)
        {
            activeButtonReady = false;
            Serial.println("ICD button read error");
        }
        else if (input == ButtonEvent::pressed)
        {
            accepted(Matter::request(Command::user_active));
        }
    }
    const int key = Serial.available() ? Serial.read() : -1;
    if (key == 'c')
    {
        accepted(Matter::request(Command::open_commissioning));
    }
    else if (key >= '0' && key <= '2')
    {
        accepted(Matter::write(Command::smoke, key - '0'));
    }
    else if (key >= '3' && key <= '5')
    {
        accepted(Matter::write(Command::carbon_monoxide, key - '3'));
    }

    if (device.testing && !testing)
    {
        started = millis();
    }
    testing = device.testing;
    if (testing && static_cast<uint32_t>(millis()) - started >= 5000)
    {
        accepted(Matter::request(Command::self_test_complete));
        started = millis();
    }
    delay(10);
}
