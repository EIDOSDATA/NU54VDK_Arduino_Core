/**
 * @file TemperatureSensor.hpp
 * @brief 0.01 °C 단위의 온도와 센서 결측을 구분해 서버에 기록합니다.
 */
#pragma once

namespace nucode::matter::internal
{
    namespace sensor = clusters::TemperatureMeasurement::Attributes;
    static int16_t minimum;
    static int16_t maximum;

    bool initEndpoint()
    {
        chip::app::DataModel::Nullable<int16_t> low;
        chip::app::DataModel::Nullable<int16_t> high;
        if (sensor::MinMeasuredValue::Get(endpointId, low) != IMStatus::Success || low.IsNull() ||
            sensor::MaxMeasuredValue::Get(endpointId, high) != IMStatus::Success || high.IsNull() ||
            low.Value() > high.Value())
        {
            return false;
        }
        minimum = low.Value();
        maximum = high.Value();
        return sensor::MeasuredValue::SetNull(endpointId) == IMStatus::Success;
    }

    bool supports(Command command, int32_t value)
    {
        return command == Command::temperature &&
               (value == INT32_MIN || (value >= minimum && value <= maximum));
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
        const bool valid = value != INT32_MIN;
        const auto result =
            valid ? sensor::MeasuredValue::Set(endpointId, static_cast<int16_t>(value))
                  : sensor::MeasuredValue::SetNull(endpointId);
        if (result != IMStatus::Success)
        {
            return Error::driver_error;
        }
        state.temperatureKnown = valid;
        state.temperature = valid ? static_cast<int16_t>(value) : 0;
        publish(state);
        return Error::none;
    }
}
