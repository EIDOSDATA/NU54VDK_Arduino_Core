/**
 * @file Thermostat.hpp
 * @brief 온도, 난방과 냉방 설정을 구분하고 현재 제한과 최소 간격을 확인합니다.
 */
#pragma once

#include <app-common/zap-generated/ids/Attributes.h>
#include <app-common/zap-generated/ids/Clusters.h>
#include <app/clusters/bindings/BindingManager.h>
#include <app/server/Server.h>

namespace nucode::matter::internal
{
    namespace thermostat = clusters::Thermostat::Attributes;

    static bool readSettings()
    {
        int16_t heating;
        int16_t cooling;
        if (thermostat::OccupiedHeatingSetpoint::Get(endpointId, &heating) != IMStatus::Success ||
            thermostat::OccupiedCoolingSetpoint::Get(endpointId, &cooling) != IMStatus::Success)
        {
            return false;
        }
        state.heating = heating;
        state.cooling = cooling;
        publish(state);
        return true;
    }

    bool initEndpoint()
    {
        /** @brief 실외 센서가 없어도 바인딩 테이블의 저장소는 먼저 연결합니다. */
        auto &server = chip::Server::GetInstance();
        auto &manager = clusters::Binding::Manager::GetInstance();
        return manager.Init({&server.GetFabricTable(), server.GetCASESessionManager(),
                             &server.GetPersistentStorage(), false}) == CHIP_NO_ERROR &&
               thermostat::OutdoorTemperature::SetNull(endpointId) == IMStatus::Success &&
               thermostat::LocalTemperature::SetNull(endpointId) == IMStatus::Success &&
               readSettings();
    }

    bool supports(Command command, int32_t value)
    {
        if (command == Command::temperature)
        {
            return value == INT32_MIN || (value >= -27315 && value <= INT16_MAX);
        }
        return (command == Command::heating_setpoint || command == Command::cooling_setpoint) &&
               value >= INT16_MIN && value <= INT16_MAX;
    }

    /** @brief 설정값은 0.01 °C, 최소 간격은 0.1 °C이므로 비교 전에 단위를 맞춥니다. */
    static bool allowed(bool heat, int16_t value)
    {
        int16_t low;
        int16_t high;
        int16_t other;
        int8_t gap;
        if (thermostat::MinSetpointDeadBand::Get(endpointId, &gap) != IMStatus::Success || gap < 0)
        {
            return false;
        }
        if (heat)
        {
            return thermostat::MinHeatSetpointLimit::Get(endpointId, &low) == IMStatus::Success &&
                   thermostat::MaxHeatSetpointLimit::Get(endpointId, &high) == IMStatus::Success &&
                   thermostat::OccupiedCoolingSetpoint::Get(endpointId, &other) ==
                       IMStatus::Success &&
                   value >= low && value <= high && value + gap * 10 <= other;
        }
        return thermostat::MinCoolSetpointLimit::Get(endpointId, &low) == IMStatus::Success &&
               thermostat::MaxCoolSetpointLimit::Get(endpointId, &high) == IMStatus::Success &&
               thermostat::OccupiedHeatingSetpoint::Get(endpointId, &other) == IMStatus::Success &&
               value >= low && value <= high && value - gap * 10 >= other;
    }

    Error apply(Command command, int32_t value, int64_t deadline)
    {
        const bool heat = command == Command::heating_setpoint;
        if (!supports(command, value) ||
            (command != Command::temperature && !allowed(heat, static_cast<int16_t>(value))))
        {
            return Error::invalid_argument;
        }
        if (now() >= deadline)
        {
            return Error::timeout;
        }
        if (command == Command::temperature)
        {
            const bool valid = value != INT32_MIN;
            const auto result =
                valid ? thermostat::LocalTemperature::Set(endpointId, static_cast<int16_t>(value))
                      : thermostat::LocalTemperature::SetNull(endpointId);
            if (result != IMStatus::Success)
            {
                return Error::driver_error;
            }
            state.temperatureKnown = valid;
            state.temperature = valid ? static_cast<int16_t>(value) : 0;
            publish(state);
            return Error::none;
        }
        const auto result =
            heat
                ? thermostat::OccupiedHeatingSetpoint::Set(endpointId, static_cast<int16_t>(value))
                : thermostat::OccupiedCoolingSetpoint::Set(endpointId, static_cast<int16_t>(value));
        return result == IMStatus::Success ? Error::none : Error::driver_error;
    }
}

/** @brief 컨트롤러가 설정을 바꾼 뒤 두 설정값을 같은 시점에 읽습니다. */
void MatterPostAttributeChangeCallback(const chip::app::ConcreteAttributePath &path, uint8_t,
                                       uint16_t, uint8_t *)
{
    using namespace nucode::matter::internal;
    if (path.mEndpointId == endpointId && path.mClusterId == clusters::Thermostat::Id &&
        (path.mAttributeId == thermostat::OccupiedHeatingSetpoint::Id ||
         path.mAttributeId == thermostat::OccupiedCoolingSetpoint::Id))
    {
        readSettings();
    }
}
