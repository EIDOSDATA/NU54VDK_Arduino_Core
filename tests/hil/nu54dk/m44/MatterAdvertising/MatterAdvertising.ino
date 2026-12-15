/**
 * @file MatterAdvertising.ino
 * @brief BLE 광고 전환과 등록 상태를 스케치 문맥에서만 출력하는 전용 시험입니다.
 * @details r은 새 상태를 요청합니다. c는 미등록 기기에서만 등록 창을 요청합니다.
 * 자동 등록·초기화·키 준비·이미지 확정 명령은 제공하지 않습니다.
 */
#include <NUCODE_Matter.h>

using nucode::Matter;
using namespace nucode::matter;

static uint32_t sequence;
static bool running;
static uint32_t pending;
static bool checkedIdle;
static uint32_t checkedAt;

/** @brief 한 번도 광고하지 않았고 유실과 지연이 없는 미등록 상태를 요구합니다. */
static bool idleForTrial(const Status &state)
{
    const auto &net = state.network;
    return state.serverReady && state.identityVerified && !net.windowOpen && !net.advertisingEnabled &&
           !net.advertising && !net.provisioned && !net.attached && net.fabrics == 0 &&
           state.advertisingChanges == 0 && state.droppedEvents == 0 && state.lateCallbacks == 0;
}

/** @brief 광고 시작·정지는 SDK 이벤트로만 판별하고 상태 조회와 구별합니다. */
static const char *label(const Event &event)
{
    if (event.advertisingChange == AdvertisingChange::started)
    {
        return "start";
    }
    if (event.advertisingChange == AdvertisingChange::stopped)
    {
        return "stop";
    }
    switch (event.type)
    {
    case EventType::command_complete:
        return event.command == Command::refresh ? "refresh" : "open";
    case EventType::commissioning_complete:
        return "complete";
    case EventType::commissioning_failed:
        return "failed";
    case EventType::error:
        return "error";
    default:
        return "state";
    }
}

/** @brief 설정 코드·주소·키 원문 없이 유실과 재광고를 구별할 값만 보냅니다. */
static void observe(const Event &event, void *)
{
    const auto &status = event.status;
    const auto &net = status.network;
    if (event.type == EventType::command_complete && pending != 0 && event.request == pending)
    {
        pending = 0;
        checkedIdle = event.command == Command::refresh && event.error == Error::none && idleForTrial(status);
        checkedAt = event.queuedAtMs;
    }
    else if (!idleForTrial(status) || event.type == EventType::error)
    {
        checkedIdle = false;
    }
    Serial.print("ADV1 ");
    Serial.print(++sequence);
    Serial.print(' ');
    Serial.print(event.queuedAtMs);
    Serial.print(' ');
    Serial.print(label(event));
    Serial.print(' ');
    Serial.print(event.request);
    Serial.print(' ');
    Serial.print(status.serverReady);
    Serial.print(status.identityVerified);
    Serial.print(net.windowOpen);
    Serial.print(net.advertisingEnabled);
    Serial.print(net.advertising);
    Serial.print(net.provisioned);
    Serial.print(net.attached);
    Serial.print(' ');
    Serial.print(net.fabrics);
    Serial.print(' ');
    Serial.print(status.advertisingChanges);
    Serial.print(' ');
    Serial.print(status.droppedEvents);
    Serial.print(' ');
    Serial.print(status.lateCallbacks);
    Serial.print(' ');
    Serial.println(static_cast<unsigned>(event.error));
}

/** @brief 서버 초기화에 실패하면 기기 상태를 임의로 복구하지 않습니다. */
void setup()
{
    Serial.begin(115200);
    running = Matter::begin<Model::light_bulb>() && Matter::onEvent(observe);
    if (!running)
    {
        Serial.println("ADV1 unavailable");
    }
}

/** @brief 명시적으로 받은 한 글자 명령만 처리합니다. */
void loop()
{
    Matter::poll();
    if (checkedIdle && static_cast<uint32_t>(millis() - checkedAt) > 5000)
    {
        checkedIdle = false;
    }
    if (running && Serial.available())
    {
        const int input = Serial.read();
        if (input == 'r' || input == 'c')
        {
            const bool allowed = input == 'r' || (checkedIdle && idleForTrial(Matter::status()));
            checkedIdle = false;
            if (pending || !allowed)
            {
                Serial.println("ADV1 rejected");
            }
            else
            {
                pending = Matter::request(input == 'c' ? Command::open_commissioning : Command::refresh);
                if (!pending)
                {
                    Serial.println("ADV1 rejected");
                }
            }
        }
    }
    delay(5);
}
