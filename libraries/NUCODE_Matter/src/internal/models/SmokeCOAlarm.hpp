/**
 * @file SmokeCOAlarm.hpp
 * @brief 모의 경보 상태와 자가 시험 요청만 다룹니다. 감지용으로 사용할 수 없습니다.
 */
#pragma once

#include <app/clusters/smoke-co-alarm-server/smoke-co-alarm-server.h>

namespace nucode::matter::internal
{
    using Alarm = SmokeCoAlarmServer;
    using Reason = Alarm::ExpressedStateEnum;
    constexpr std::array<Reason, Alarm::kPriorityOrderLength> priorities = {
        Reason::kSmokeAlarm,        Reason::kCOAlarm,       Reason::kHardwareFault,
        Reason::kTesting,           Reason::kEndOfService,  Reason::kBatteryAlert,
        Reason::kInterconnectSmoke, Reason::kInterconnectCO};

    bool initEndpoint()
    {
        auto &alarm = Alarm::Instance();
        Alarm::AlarmStateEnum smoke;
        Alarm::AlarmStateEnum co;
        if (!alarm.GetSmokeState(endpointId, smoke) || !alarm.GetCOState(endpointId, co) ||
            !alarm.GetTestInProgress(endpointId, state.testing))
        {
            return false;
        }
        state.smoke = static_cast<uint8_t>(smoke);
        state.carbonMonoxide = static_cast<uint8_t>(co);
        publish(state);
        return true;
    }

    bool supports(Command command, int32_t value)
    {
        return ((command == Command::smoke || command == Command::carbon_monoxide) && value >= 0 &&
                value <= 2) ||
               (command == Command::self_test_complete && value == 0);
    }

    Error apply(Command command, int32_t value, int64_t deadline)
    {
        if (!supports(command, value))
        {
            return Error::invalid_argument;
        }
        if (now() >= deadline)
        {
            return Error::timeout;
        }
        auto &alarm = Alarm::Instance();
        bool ok;
        if (command == Command::self_test_complete)
        {
            if (!state.testing)
            {
                return Error::not_ready;
            }
            ok = alarm.SetTestInProgress(endpointId, false);
        }
        else
        {
            const auto level = static_cast<Alarm::AlarmStateEnum>(value);
            ok = command == Command::smoke ? alarm.SetSmokeState(endpointId, level)
                                           : alarm.SetCOState(endpointId, level);
        }
        if (!ok)
        {
            return Error::driver_error;
        }
        alarm.SetExpressedStateByPriority(endpointId, priorities);
        return initEndpoint() ? Error::none : Error::driver_error;
    }
}

/** @brief 모의 자가 시험 시간은 스케치가 관리합니다. */
void emberAfPluginSmokeCoAlarmSelfTestRequestCommand(chip::EndpointId endpoint)
{
    using namespace nucode::matter::internal;
    if (endpoint == endpointId)
    {
        state.testing = true;
        publish(state);
    }
}
