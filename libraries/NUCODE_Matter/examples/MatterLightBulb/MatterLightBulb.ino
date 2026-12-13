/** @nucode_example_setup_begin
 * @brief 이 블록은 `libraries/example-metadata.json`에서 생성한 Arduino IDE 설정 안내입니다.
 * @par 목적
 * 버튼으로 endpoint 1의 On/Off를 바꾸고 컨트롤러의 밝기를 PWM LED에 반영합니다.
 * @par Board
 * NU54VDK (nRF54L15, Zephyr)
 * @par Feature set
 * 기본 권장: Matter over Thread (build only) (`matter`)
 * 호환 대안: 없음
 * @par 보드와 역할
 * 1대 — 1) light_bulb 대상 Nordic nRF54L15 DK
 * @par Serial Monitor
 * 115200 baud
 * @par 필수 sidecar
 * 없음
 * @par Upload probe
 * 빌드 전용입니다. 프로브와 장치 기록을 사용하지 않습니다.
 * @par 추가 조건
 * P1.09 버튼과 PWM20 채널 0의 P1.10 LED
 * @par 준비물
 * - NCS 3.4.2와 Nordic nRF54L15 DK 대상 설정. 빌드에는 보드 연결이 필요 없습니다.
 * @par 설정
 * - Tools → Feature set에서 Matter over Thread (build only)를 선택합니다.
 * - Tools → Matter model에서 Light Bulb (`light_bulb`)을 선택합니다.
 * @par 실행 순서
 * - Verify로 컴파일합니다. 업로드와 디버거는 차단돼 있습니다.
 * @par 성공 출력
 * - 서명된 앱과 빌드 매니페스트의 모델 및 메모리 사용량을 확인합니다.
 * @par 흔한 오류
 * - 모델이 일치하지 않으면 해당 예제의 Matter model 메뉴를 확인합니다.
 * - 기기 키 확인 오류가 발생하면 공장 데이터를 재주입하지 않습니다.
 * @par 다음 예제
 * - `NUCODE_Matter/MatterLightSwitch`
 * - `NUCODE_Matter/MatterManufacturer`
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
 * identity `NUCODE_Matter/MatterLightBulb`, sha256 `c5d86157782817ad2042bab6c9d443c53d93f97233eec9b166f824997294f219`
 * @nucode_example_setup_end */

/**
 * @file MatterLightBulb.ino
 * @brief 버튼으로 endpoint 1의 On/Off를 바꾸고 컨트롤러의 밝기를 PWM LED에 반영합니다.
 * @details 조명 LED는 P1.10, 토글 버튼은 P1.09, 식별 표시등은 P2.09입니다.
 */
#include <NUCODE_Matter.h>
#include <NUCODE_MatterButton.h>

using nucode::Matter;
using namespace nucode::matter;

static Button button;
static bool running;
static bool buttonReady;
static uint8_t lastOutput;

/** @brief 등록과 토글의 실패 원인을 확인하고 연결 상태를 표시합니다. */
static void onMatter(const Event &event, void *)
{
    if (event.error != Error::none)
    {
        Serial.print("request error=");
        Serial.println(static_cast<unsigned>(event.error));
    }
    if (event.type != EventType::endpoint_changed)
    {
        Serial.print("thread=");
        Serial.print(event.status.network.attached);
        Serial.print(" fabric=");
        Serial.println(event.status.network.fabrics);
    }
}

/** @brief 입력과 출력을 준비하고 저장된 밝기는 서버 초기화 후에 읽습니다. */
void setup()
{
    Serial.begin(115200);
    pinMode(LED_BUILTIN, OUTPUT);
    buttonReady = button.begin(PIN_BUTTON1);
    if (!buttonReady)
    {
        Serial.println("button error");
    }
    running = Matter::begin<Model::light_bulb>();
    if (!running)
    {
        Serial.print("start error=");
        Serial.println(static_cast<unsigned>(Matter::lastError()));
    }
    Matter::onEvent(onMatter);
    if (!Matter::lightOutput(false, 0))
    {
        Serial.println("PWM init error");
        running = false;
    }
    Serial.println("c = open commissioning window, button = toggle");
}

/** @brief 콜백이 밀려도 마지막으로 관측한 상태를 출력합니다. */
void loop()
{
    Matter::poll();
    if (!running || Matter::status().state != State::running)
    {
        if (lastOutput && Matter::lightOutput(false, 0))
        {
            lastOutput = 0;
        }
        delay(100);
        return;
    }
    if (Serial.available() && Serial.read() == 'c' && !Matter::request(Command::open_commissioning))
    {
        Serial.println("commissioning rejected");
    }
    if (buttonReady)
    {
        const auto input = button.poll();
        if (input == ButtonEvent::error)
        {
            buttonReady = false;
            Serial.println("button read error");
        }
        else if (input == ButtonEvent::pressed && !Matter::request(Command::toggle))
        {
            Serial.println("toggle rejected");
        }
    }

    const auto light = Matter::status().endpoint;
    digitalWrite(LED_BUILTIN, light.identifying && (millis() / 250U) % 2U ? HIGH : LOW);
    const uint8_t level = light.on && light.levelKnown ? light.level : 0;
    if (level != lastOutput)
    {
        if (Matter::lightOutput(level != 0, level))
        {
            lastOutput = level;
            Serial.print("level=");
            Serial.println(level);
        }
        else
        {
            Serial.println("PWM error");
            delay(100);
        }
    }
    delay(10);
}
