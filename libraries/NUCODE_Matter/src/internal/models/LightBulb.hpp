/**
 * @file LightBulb.hpp
 * @brief endpoint 1의 조명 속성과 DK의 전용 PWM 출력을 연결합니다.
 */
#pragma once

#include <app/persistence/AttributePersistenceProviderInstance.h>
#include <app/persistence/DefaultAttributePersistenceProvider.h>
#include <app/persistence/DeferredAttributePersistenceProvider.h>
#include <zephyr/drivers/pwm.h>

namespace nucode::matter::internal
{
    namespace power = clusters::OnOff::Attributes::OnOff;
    namespace brightness = clusters::LevelControl::Attributes::CurrentLevel;

    /** @brief 밝기 전환 중에 매 단계마다 저장하지 않고 마지막 변경 후 5초를 기다립니다. */
    bool initEndpoint()
    {
        static chip::app::DeferredAttribute pending(chip::app::ConcreteAttributePath(
            endpointId, clusters::LevelControl::Id, brightness::Id));
        static chip::app::DefaultAttributePersistenceProvider storage;
        static chip::app::DeferredAttributePersistenceProvider deferred(
            storage, chip::Span<chip::app::DeferredAttribute>(&pending, 1),
            chip::System::Clock::Milliseconds32(5000));
        if (storage.Init(Nrf::Matter::GetPersistentStorageDelegate()) != CHIP_NO_ERROR)
        {
            return false;
        }
        chip::app::SetAttributePersistenceProvider(&deferred);
        chip::app::DataModel::Nullable<uint8_t> level;
        if (power::Get(endpointId, &state.on) != IMStatus::Success ||
            brightness::Get(endpointId, level) != IMStatus::Success)
        {
            return false;
        }
        state.level = level.ValueOr(0);
        state.levelKnown = state.level > 0 && state.level < UINT8_MAX;
        publish(state);
        return true;
    }

    bool supports(Command command, int32_t value)
    {
        return command == Command::toggle && value == 0;
    }

    /** @brief 토글은 큐에 넣은 시점이 아닌 실행 시점의 실제 속성을 기준으로 합니다. */
    Error apply(Command command, int32_t value, int64_t deadline)
    {
        bool on = false;
        if (!supports(command, value) || power::Get(endpointId, &on) != IMStatus::Success)
        {
            return Error::driver_error;
        }
        if (now() >= deadline)
        {
            return Error::timeout;
        }
        return power::Set(endpointId, !on) == IMStatus::Success ? Error::none : Error::driver_error;
    }

    /** @brief 출력은 스케치 문맥에서만 갱신합니다. 꺼짐과 최소 밝기를 구별합니다. */
    bool output(bool on, uint8_t level)
    {
        static const pwm_dt_spec led = PWM_DT_SPEC_GET(DT_ALIAS(pwm_led0));
        if (!pwm_is_ready_dt(&led) || (on && (level == 0 || level == UINT8_MAX)))
        {
            return false;
        }
        const uint32_t pulse = on ? static_cast<uint64_t>(led.period) * level / 254U : 0U;
        return pwm_set_pulse_dt(&led, pulse) == 0;
    }
}

/** @brief 로컬 쓰기와 원격 변경을 동일한 알림으로 처리하며 속성을 다시 쓰지 않습니다. */
void MatterPostAttributeChangeCallback(const chip::app::ConcreteAttributePath &path, uint8_t,
                                       uint16_t size, uint8_t *value)
{
    using namespace nucode::matter::internal;
    if (path.mEndpointId != endpointId || !value || size != 1)
    {
        return;
    }
    if (path.mClusterId == clusters::OnOff::Id && path.mAttributeId == power::Id)
    {
        state.on = *value != 0;
    }
    else if (path.mClusterId == clusters::LevelControl::Id && path.mAttributeId == brightness::Id)
    {
        state.level = *value;
        state.levelKnown = *value > 0 && *value < UINT8_MAX;
    }
    else
    {
        return;
    }
    publish(state);
}
