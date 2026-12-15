/**
 * @file NUCODE_Matter.h
 * @brief Matter 서버와 Arduino 스케치 사이의 비동기 명령과 이벤트입니다.
 */
#pragma once

#include <stdint.h>

namespace nucode::matter
{
    /** @brief Tools의 Matter model 메뉴와 일치해야 하는 데이터 모델입니다. */
    enum class Model : uint8_t
    {
        basic,
        light_bulb,
        contact_sensor,
        temperature_sensor,
        light_switch,
        thermostat,
        window_covering,
        closure,
        manufacturer_specific,
        smoke_co_alarm
    };

    /** @brief 서버는 한 번만 시작하며 분리된 스케치는 다시 연결할 수 있습니다. */
    enum class State : uint8_t
    {
        idle,
        starting,
        running,
        detached,
        failed
    };

    /** @brief 즉시 거부한 원인 또는 비동기 명령의 완료 결과입니다. */
    enum class Error : uint8_t
    {
        none,
        invalid_context,
        already_started,
        not_started,
        invalid_argument,
        credentials,
        prepare_failed,
        start_failed,
        reboot_required,
        queue_full,
        schedule_failed,
        timeout,
        not_ready,
        driver_error,
        event_overflow,
        busy
    };

    /** @brief CHIP 스레드에 전달할 작업입니다. */
    enum class Command : uint8_t
    {
        refresh,
        open_commissioning,
        check_image,
        toggle,
        contact,
        temperature,
        heating_setpoint,
        cooling_setpoint,
        position,
        button,
        smoke,
        carbon_monoxide,
        self_test_complete,
        stop,
        level,
        tilt,
        advance,
        obstruction,
        user_active
    };

    /** @brief 센서 값이 없음을 나타냅니다. 0 °C와 구분해 전송합니다. */
    constexpr int32_t missingTemperature = INT32_MIN;

    /** @brief 등록 창, BLE 광고, Thread 연결과 패브릭을 각각 나타냅니다. */
    struct Network
    {
        bool windowOpen;
        bool advertising;
        bool provisioned;
        bool attached;
        uint8_t fabrics;
        /** @brief 광고 요청 상태입니다. 실제 스택의 광고 상태와 다를 수 있습니다. */
        bool advertisingEnabled = false;
    };

    /** @brief endpoint 1에서 마지막으로 읽은 출력과 센서 값입니다. 온도 단위는 0.01 °C입니다. */
    struct Endpoint
    {
        bool identifying;
        bool on;
        uint8_t level;
        bool levelKnown;
        bool contact;
        int16_t temperature;
        bool temperatureKnown;
        int16_t heating;
        int16_t cooling;
        uint16_t position;
        uint16_t target;
        uint16_t tilt;
        uint16_t targetTilt;
        bool moving;
        bool blocked;
        bool testing;
        uint8_t smoke;
        uint8_t carbonMonoxide;
    };

    /** @brief 가장 최근에 관측한 상태입니다. 서버 준비와 등록 완료는 서로 독립적입니다. */
    struct Status
    {
        State state;
        bool serverReady;
        bool identityVerified;
        Network network;
        uint32_t droppedEvents;
        uint32_t lateCallbacks;
        Endpoint endpoint;
        /** @brief 큐에 넣지 못한 경우도 포함한 SDK 광고 전환 관측 누계입니다. */
        uint32_t advertisingChanges = 0;
    };

    /** @brief check_image 실행 시점의 읽기 전용 판정입니다. 이미지를 확정하지 않습니다. */
    struct ImageCheck
    {
        bool trial;
        bool storageVerified;
        bool controlVerified;
        bool eligible;
    };

    /** @brief 명령 결과에는 요청 번호가 있고 나머지 이벤트의 요청 번호는 0입니다. */
    enum class EventType : uint8_t
    {
        started,
        ready,
        network_changed,
        commissioning_complete,
        commissioning_failed,
        command_complete,
        error,
        endpoint_changed
    };

    /** @brief SDK가 통지한 논리적 광고 전환입니다. 무선 송출 여부와 구별합니다. */
    enum class AdvertisingChange : uint8_t
    {
        none,
        started,
        stopped
    };

    /** @brief 콜백이 반환된 뒤에도 필요하면 이벤트 전체를 복사합니다. */
    struct Event
    {
        EventType type;
        Error error;
        Status status;
        uint32_t request;
        Command command;
        ImageCheck image;
        /** @brief 광고 전환을 알리는 network_changed 이외에는 none입니다. */
        AdvertisingChange advertisingChange = AdvertisingChange::none;
        /** @brief 큐에 넣은 기기 가동 시간의 하위 32비트입니다. 단위는 밀리초입니다. */
        uint32_t queuedAtMs = 0;
    };

    /** @brief 사용자 함수는 poll()을 실행한 스케치 문맥에서만 호출됩니다. */
    using EventCallback = void (*)(const Event &event, void *context);
}

namespace nucode
{
    /** @brief Nordic 개발용 Matter over Thread 서버의 단일 스케치 연결입니다. */
    class Matter
    {
      public:
        /** @brief 서버 시작을 최대 15초 기다립니다. 성공은 등록이나 제어 성공을 뜻하지 않습니다. */
        static bool begin();

        /** @brief 선택한 데이터 모델이 스케치와 다르면 컴파일을 중단합니다. */
        template <matter::Model expected> static bool begin()
        {
#if defined(NUCODE_MATTER_MODEL)
            static_assert(static_cast<uint8_t>(expected) == NUCODE_MATTER_MODEL,
                          "Tools > Matter model에서 스케치와 같은 모델을 선택해 주세요.");
#endif
            return begin();
        }

        /** @brief 명령과 콜백을 해제합니다. BLE와 Thread를 소유한 서버는 계속 실행됩니다. */
        static bool end();

        /** @brief begin()을 호출한 스레드에 콜백을 등록합니다. nullptr로 해제합니다. */
        static bool onEvent(matter::EventCallback callback, void *context = nullptr);

        /** @brief 대기 중인 이벤트를 한 번에 최대 8개 전달합니다. 재귀 호출은 거부합니다. */
        static void poll();

        /** @brief 비동기 요청 번호를 반환합니다. 수락할 수 없으면 0과 lastError()를 확인합니다. */
        static uint32_t request(matter::Command command, uint32_t timeoutMs = 5000);

        /** @brief 기기 입력과 설정값을 복사하여 CHIP 스레드로 전달합니다. */
        static uint32_t write(matter::Command command, int32_t value, uint32_t timeoutMs = 5000);

        /** @brief 조명 전용 LED를 제어합니다. 켜진 상태의 밝기는 1~254입니다. */
        static bool lightOutput(bool on, uint8_t level);

        /** @brief 큐 유실과 늦은 콜백을 포함하여 현재 상태의 사본을 반환합니다. */
        static matter::Status status();

        /** @brief 마지막 동기 호출의 오류를 반환합니다. 비동기 결과는 콜백에서 확인합니다. */
        static matter::Error lastError();
    };
}
