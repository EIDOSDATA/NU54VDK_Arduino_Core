/** @nucode_example_setup_begin
 * @brief 이 블록은 `libraries/example-metadata.json`에서 생성한 Arduino IDE 설정 안내입니다.
 * @par 목적
 * 모의 온도와 난방·냉방 목표를 입력하고 설정 범위와 최소 간격을 확인합니다.
 * @par Board
 * NU54VDK (nRF54L15, Zephyr)
 * @par Feature set
 * 기본 권장: Matter over Thread (build only) (`matter`)
 * 호환 대안: 없음
 * @par 보드와 역할
 * 1대 — 1) thermostat 대상 Nordic nRF54L15 DK
 * @par Serial Monitor
 * 115200 baud
 * @par 필수 sidecar
 * 없음
 * @par Upload probe
 * 빌드 전용입니다. 프로브와 장치 기록을 사용하지 않습니다.
 * @par 추가 조건
 * 실내 온도 모의 입력, 냉난방 출력 없음
 * @par 준비물
 * - NCS 3.4.2와 Nordic nRF54L15 DK 대상 설정. 빌드에는 보드 연결이 필요 없습니다.
 * @par 설정
 * - Tools → Feature set에서 Matter over Thread (build only)를 선택합니다.
 * - Tools → Matter model에서 Thermostat (`thermostat`)을 선택합니다.
 * @par 실행 순서
 * - Verify로 컴파일합니다. 업로드와 디버거는 차단돼 있습니다.
 * @par 성공 출력
 * - 서명된 앱과 빌드 매니페스트의 모델 및 메모리 사용량을 확인합니다.
 * @par 흔한 오류
 * - 모델이 일치하지 않으면 해당 예제의 Matter model 메뉴를 확인합니다.
 * - 기기 키 확인 오류가 발생하면 공장 데이터를 재주입하지 않습니다.
 * @par 다음 예제
 * - `NUCODE_Matter/MatterWindowCovering`
 * - `NUCODE_Matter/MatterClosure`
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
 * identity `NUCODE_Matter/MatterThermostat`, sha256 `43d44e76af534e77ccc7c9dd4c87bfbe679e7e0bd3889bd78bb7fa1b5a409718`
 * @nucode_example_setup_end */

/**
 * @file MatterThermostat.ino
 * @brief 모의 온도와 난방·냉방 목표를 입력하고 설정 범위와 최소 간격을 확인합니다.
 * @details 빌드 전용입니다. 등록 창은 시리얼에서 c를 요청할 때만 엽니다.
 */
#include <NUCODE_Matter.h>

using nucode::Matter;
using namespace nucode::matter;

static bool running;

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
        if (device.temperatureKnown)
        {
            Serial.print("temperature (0.01 C)=");
            Serial.println(device.temperature);
        }
        else
        {
            Serial.println("temperature unavailable");
        }
        Serial.print("heat=");
        Serial.print(device.heating);
        Serial.print(" cool=");
        Serial.println(device.cooling);
    }
}

void setup()
{
    Serial.begin(115200);
    pinMode(LED_BUILTIN, OUTPUT);

    running = Matter::begin<Model::thermostat>();
    if (!running)
    {
        Serial.print("start error=");
        Serial.println(static_cast<unsigned>(Matter::lastError()));
    }
    Matter::onEvent(onMatter);
    Serial.println(
        "c = commissioning, t = 21 C, n = missing, h/H = heat +/-, k/K = cool +/-, x = invalid");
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
    const int key = Serial.available() ? Serial.read() : -1;
    if (key == 'c')
    {
        accepted(Matter::request(Command::open_commissioning));
    }
    else if (key == 't' || key == 'n')
    {
        accepted(Matter::write(Command::temperature, key == 't' ? 2100 : missingTemperature));
    }
    else if (key == 'h' || key == 'H')
    {
        accepted(
            Matter::write(Command::heating_setpoint, device.heating + (key == 'h' ? 50 : -50)));
    }
    else if (key == 'k' || key == 'K')
    {
        accepted(
            Matter::write(Command::cooling_setpoint, device.cooling + (key == 'k' ? 50 : -50)));
    }
    else if (key == 'x')
    {
        accepted(Matter::write(Command::heating_setpoint, device.cooling));
    }

    delay(10);
}
