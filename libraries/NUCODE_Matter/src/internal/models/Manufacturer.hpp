/**
 * @file Manufacturer.hpp
 * @brief NordicDevKit의 LED 명령, 버튼 속성과 버튼 변경 이벤트를 연결합니다.
 */
#pragma once

#include <app-common/zap-generated/callback.h>
#include <app/EventLogging.h>
#include <zap-generated/PluginApplicationCallbacks.h>

namespace nucode::matter::internal
{
    namespace kit = clusters::NordicDevKit;

    bool initEndpoint()
    {
        if (kit::Attributes::UserLED::Get(endpointId, &state.on) != IMStatus::Success ||
            kit::Attributes::UserButton::Get(endpointId, &state.contact) != IMStatus::Success)
        {
            return false;
        }
        publish(state);
        return true;
    }

    bool supports(Command command, int32_t value)
    {
        return command == Command::button && (value == 0 || value == 1);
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
        if (state.contact == (value != 0))
        {
            return Error::none;
        }
        if (kit::Attributes::UserButton::Set(endpointId, value != 0) != IMStatus::Success)
        {
            return Error::driver_error;
        }
        state.contact = value != 0;
        publish(state);
        kit::Events::UserButtonChanged::Type event;
        chip::EventNumber number;
        return chip::app::LogEvent(event, endpointId, number) == CHIP_NO_ERROR
                   ? Error::none
                   : Error::driver_error;
    }
}

/** @brief 실제 출력은 loop에서 수행하고 명령 응답에는 속성 변경 결과를 담습니다. */
bool emberAfNordicDevKitClusterSetLEDCallback(
    chip::app::CommandHandler *handler, const chip::app::ConcreteCommandPath &path,
    const chip::app::Clusters::NordicDevKit::Commands::SetLED::DecodableType &data)
{
    using namespace nucode::matter::internal;
    bool target;
    switch (data.action)
    {
    case kit::LEDActionEnum::kOff:
        target = false;
        break;
    case kit::LEDActionEnum::kOn:
        target = true;
        break;
    case kit::LEDActionEnum::kToggle:
        target = !state.on;
        break;
    default:
        handler->AddStatus(path, IMStatus::ConstraintError);
        return true;
    }
    const auto result = path.mEndpointId == endpointId
                            ? kit::Attributes::UserLED::Set(endpointId, target)
                            : IMStatus::UnsupportedEndpoint;
    if (result == IMStatus::Success)
    {
        state.on = target;
        publish(state);
    }
    handler->AddStatus(path, result);
    return true;
}

/** @brief 생성 코드용 진입점입니다. 실제 속성은 서버 초기화 후 읽습니다. */
void MatterNordicDevKitPluginServerInitCallback()
{
}
