/**
 * @file ContactSensor.hpp
 * @brief 접점 입력을 Boolean State로 전달하고 변경 이벤트는 서버에서 생성합니다.
 */
#pragma once

#include <app/clusters/boolean-state-server/CodegenIntegration.h>

namespace nucode::matter::internal
{
    bool initEndpoint()
    {
        auto *cluster = clusters::BooleanState::FindClusterOnEndpoint(endpointId);
        if (!cluster)
        {
            return false;
        }
        state.contact = cluster->GetStateValue();
        publish(state);
        return true;
    }

    bool supports(Command command, int32_t value)
    {
        return command == Command::contact && (value == 0 || value == 1);
    }

    Error apply(Command command, int32_t value, int64_t deadline)
    {
        auto *cluster = clusters::BooleanState::FindClusterOnEndpoint(endpointId);
        if (!cluster || !supports(command, value))
        {
            return Error::not_ready;
        }
        if (now() >= deadline)
        {
            return Error::timeout;
        }
        if (cluster->GetStateValue() == (value != 0))
        {
            return Error::none;
        }
        const auto event = cluster->SetStateValue(value != 0);
        state.contact = cluster->GetStateValue();
        publish(state);
        return event.has_value() && state.contact == (value != 0) ? Error::none
                                                                  : Error::driver_error;
    }
}
