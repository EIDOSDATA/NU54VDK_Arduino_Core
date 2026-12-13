/**
 * @file WindowCovering.hpp
 * @brief 높이와 기울기를 모의 이동합니다. 원격 정지와 동작 상태 처리는 SDK에 맡깁니다.
 */
#pragma once

#include "Motion.hpp"
#include <app/clusters/window-covering-server/window-covering-server.h>

namespace nucode::matter::internal
{
    namespace cover = clusters::WindowCovering;
    namespace attr = cover::Attributes;

    /** @brief SDK가 저장한 위치를 우선 사용하고 최초 결측만 열림으로 설정합니다. */
    static bool readCover(bool initialize)
    {
        cover::NPercent100ths lift;
        cover::NPercent100ths tilt;
        cover::NPercent100ths goal;
        cover::NPercent100ths angle;
        if (attr::CurrentPositionLiftPercent100ths::Get(endpointId, lift) != IMStatus::Success ||
            attr::CurrentPositionTiltPercent100ths::Get(endpointId, tilt) != IMStatus::Success)
        {
            return false;
        }
        if (initialize)
        {
            if (lift.IsNull())
            {
                lift.SetNonNull(0);
                cover::LiftPositionSet(endpointId, lift);
            }
            if (tilt.IsNull())
            {
                tilt.SetNonNull(0);
                cover::TiltPositionSet(endpointId, tilt);
            }
            if (attr::TargetPositionLiftPercent100ths::Set(endpointId, lift) != IMStatus::Success ||
                attr::TargetPositionTiltPercent100ths::Set(endpointId, tilt) != IMStatus::Success)
            {
                return false;
            }
            return readCover(false);
        }
        if (attr::TargetPositionLiftPercent100ths::Get(endpointId, goal) != IMStatus::Success ||
            attr::TargetPositionTiltPercent100ths::Get(endpointId, angle) != IMStatus::Success ||
            lift.IsNull() || tilt.IsNull() || goal.IsNull() || angle.IsNull() ||
            lift.Value() > 10000 || tilt.Value() > 10000 || goal.Value() > 10000 ||
            angle.Value() > 10000)
        {
            return false;
        }
        state.position = lift.Value();
        state.tilt = tilt.Value();
        state.target = goal.Value();
        state.targetTilt = angle.Value();
        state.moving = state.position != state.target || state.tilt != state.targetTilt;
        return true;
    }

    /** @brief 두 축을 함께 바꿀 때 로컬 중간 목표를 다시 알리지 않습니다. */
    static bool updating;

    static Error update(Command command, int32_t value);

    bool initEndpoint()
    {
        updating = true;
        const bool ready = readCover(true);
        updating = false;
        if (!ready)
        {
            return false;
        }
        publish(state);
        return true;
    }

    bool supports(Command command, int32_t value)
    {
        return ((command == Command::position || command == Command::tilt) && value >= 0 &&
                value <= 10000) ||
               ((command == Command::stop || command == Command::advance) && !value);
    }

    Error apply(Command command, int32_t value, int64_t deadline)
    {
        if (!supports(command, value) || !readCover(false))
        {
            return Error::driver_error;
        }
        if (command != Command::stop && cover::GetMotionLockStatus(endpointId) != IMStatus::Success)
        {
            return Error::not_ready;
        }
        if (now() >= deadline)
        {
            return Error::timeout;
        }
        updating = true;
        const auto result = update(command, value);
        updating = false;
        if (!readCover(false))
        {
            return Error::driver_error;
        }
        publish(state);
        return result;
    }

    static Error update(Command command, int32_t value)
    {
        if (command == Command::stop)
        {
            if (attr::TargetPositionLiftPercent100ths::Set(endpointId, state.position) !=
                    IMStatus::Success ||
                attr::TargetPositionTiltPercent100ths::Set(endpointId, state.tilt) !=
                    IMStatus::Success)
            {
                return Error::driver_error;
            }
        }
        else if (command == Command::advance)
        {
            const auto lift = advancePosition(state.position, state.target);
            const auto tilt = advancePosition(state.tilt, state.targetTilt);
            if (state.position != lift)
            {
                cover::LiftPositionSet(endpointId, cover::NPercent100ths(lift));
            }
            if (state.tilt != tilt)
            {
                cover::TiltPositionSet(endpointId, cover::NPercent100ths(tilt));
            }
            if (!readCover(false) || state.position != lift || state.tilt != tilt)
            {
                return Error::driver_error;
            }
        }
        else
        {
            const auto target = static_cast<uint16_t>(value);
            const auto result =
                command == Command::position
                    ? attr::TargetPositionLiftPercent100ths::Set(endpointId, target)
                    : attr::TargetPositionTiltPercent100ths::Set(endpointId, target);
            if (result != IMStatus::Success)
            {
                return Error::driver_error;
            }
        }
        return Error::none;
    }
}

/** @brief 원격 이동과 정지로 바뀐 목표를 스케치에 알립니다. */
void MatterPostAttributeChangeCallback(const chip::app::ConcreteAttributePath &path, uint8_t,
                                       uint16_t, uint8_t *)
{
    using namespace nucode::matter::internal;
    if (!updating && path.mEndpointId == endpointId && path.mClusterId == cover::Id &&
        (path.mAttributeId == attr::TargetPositionLiftPercent100ths::Id ||
         path.mAttributeId == attr::TargetPositionTiltPercent100ths::Id) &&
        readCover(false))
    {
        publish(state);
    }
}
