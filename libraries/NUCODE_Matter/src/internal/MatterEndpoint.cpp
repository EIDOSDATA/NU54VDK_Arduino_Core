/**
 * @file MatterEndpoint.cpp
 * @brief 선택한 데이터 모델의 CHIP 전용 동작과 스케치 출력 경계를 연결합니다.
 */
#include "MatterBackend.h"

#if !defined(ARDUINO_LIBRARY_DISCOVERY_PHASE)
#if !defined(NUCODE_MATTER_TEMPLATE)
#include "app/matter_init.h"
#include <app-common/zap-generated/attributes/Accessors.h>
#include <app/ConcreteAttributePath.h>
#include <app-common/zap-generated/ids/Attributes.h>
#include <app-common/zap-generated/ids/Clusters.h>
#if !defined(NUCODE_MATTER_MANUFACTURER_SPECIFIC)
#include "clusters/identify.h"
#endif

namespace nucode::matter::internal
{
    namespace clusters = chip::app::Clusters;
    using IMStatus = chip::Protocols::InteractionModel::Status;
    constexpr chip::EndpointId endpointId = 1;

    /** @brief CHIP 스레드만 수정하며 스케치에는 잠금 아래 사본을 전달합니다. */
    static Endpoint state;

#if !defined(NUCODE_MATTER_MANUFACTURER_SPECIFIC)
    /** @brief SDK 보드 작업 루프 없이 식별 상태를 Arduino 쪽에 전달합니다. */
    class Indicator final : public clusters::IdentifyDelegate
    {
      public:
        void OnIdentifyStart(clusters::IdentifyCluster &) override
        {
            state.identifying = true;
            publish(state);
        }

        void OnIdentifyStop(clusters::IdentifyCluster &) override
        {
            state.identifying = false;
            publish(state);
        }

        bool IsTriggerEffectEnabled() const override
        {
            return false;
        }

        void OnTriggerEffect(clusters::IdentifyCluster &) override
        {
        }
    };

    static Indicator indicator;
    static chip::app::DefaultTimerDelegate timer;
    static Nrf::Matter::IdentifyCluster identify(endpointId, indicator, timer);
#endif
}
#endif

#if defined(NUCODE_MATTER_LIGHT_BULB)
#include "models/LightBulb.hpp"
#elif defined(NUCODE_MATTER_CONTACT_SENSOR)
#include "models/ContactSensor.hpp"
#elif defined(NUCODE_MATTER_TEMPERATURE_SENSOR)
#include "models/TemperatureSensor.hpp"
#elif defined(NUCODE_MATTER_LIGHT_SWITCH)
#include "models/LightSwitch.hpp"
#elif defined(NUCODE_MATTER_THERMOSTAT)
#include "models/Thermostat.hpp"
#elif defined(NUCODE_MATTER_WINDOW_COVERING)
#include "models/WindowCovering.hpp"
#elif defined(NUCODE_MATTER_CLOSURE)
#include "models/Closure.hpp"
#elif defined(NUCODE_MATTER_MANUFACTURER_SPECIFIC)
#include "models/Manufacturer.hpp"
#elif defined(NUCODE_MATTER_SMOKE_CO_ALARM)
#include "models/SmokeCOAlarm.hpp"
#elif defined(NUCODE_MATTER_TEMPLATE)
namespace nucode::matter::internal
{
    bool supports(Command, int32_t)
    {
        return false;
    }

    bool initEndpoint()
    {
        return true;
    }

    Error apply(Command, int32_t, int64_t)
    {
        return Error::invalid_argument;
    }
}
#else
#error "지원하는 Matter 모델을 선택해 주세요."
#endif

namespace nucode::matter::internal
{
    bool prepareEndpoint()
    {
#if defined(NUCODE_MATTER_TEMPLATE) || defined(NUCODE_MATTER_MANUFACTURER_SPECIFIC)
        return true;
#else
        return identify.Init() == CHIP_NO_ERROR;
#endif
    }

#if !defined(NUCODE_MATTER_LIGHT_BULB)
    bool output(bool, uint8_t)
    {
        return false;
    }
#endif
}
#endif
