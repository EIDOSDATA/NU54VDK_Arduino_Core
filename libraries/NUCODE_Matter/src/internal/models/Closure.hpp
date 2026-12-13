/**
 * @file Closure.hpp
 * @brief 위치 기반 Closure Control의 이동과 정지, 가상 장애물 오류를 모의 처리합니다.
 */
#pragma once

#include "Motion.hpp"
#include <app/clusters/closure-control-server/closure-control-server.h>

namespace nucode::matter::internal
{
    namespace closure = clusters::ClosureControl;
    using Target = closure::TargetPositionEnum;

    class MotionDelegate final : public closure::DelegateBase
    {
      public:
        IMStatus HandleStopCommand() override;

        IMStatus HandleMoveToCommand(
            const chip::Optional<Target> &position, const chip::Optional<bool> &latch,
            const chip::Optional<clusters::Globals::ThreeLevelAutoEnum> &speed) override
        {
            if (!position.HasValue() || latch.HasValue() || speed.HasValue() ||
                (position.Value() != Target::kMoveToFullyOpen &&
                 position.Value() != Target::kMoveToFullyClosed))
            {
                return IMStatus::ConstraintError;
            }
            state.target = position.Value() == Target::kMoveToFullyOpen ? 0 : 10000;
            state.moving = true;
            publish(state);
            return IMStatus::Success;
        }

        IMStatus HandleCalibrateCommand() override
        {
            return IMStatus::UnsupportedCommand;
        }

        bool IsReadyToMove() override
        {
            return !state.blocked;
        }

        chip::ElapsedS GetCalibrationCountdownTime() override
        {
            return 0;
        }

        chip::ElapsedS GetMovingCountdownTime() override
        {
            const auto distance = state.position < state.target ? state.target - state.position
                                                                : state.position - state.target;
            return (distance + 999) / 1000;
        }

        chip::ElapsedS GetWaitingForMotionCountdownTime() override
        {
            return 0;
        }
    };

    static MotionDelegate motion;
    static closure::MatterContext context(endpointId);
    static closure::ClusterLogic logic(motion, context);
    static closure::Interface server(endpointId, logic);

    IMStatus MotionDelegate::HandleStopCommand()
    {
        if (logic.SetOverallTargetState(chip::app::DataModel::NullNullable) != CHIP_NO_ERROR)
        {
            return IMStatus::Failure;
        }
        state.target = state.position;
        state.moving = false;
        publish(state);
        return IMStatus::Success;
    }

    static closure::GenericOverallCurrentState currentPosition(uint16_t position)
    {
        using Current = closure::CurrentPositionEnum;
        closure::GenericOverallCurrentState current;
        const auto value = position == 0       ? Current::kFullyOpened
                           : position == 10000 ? Current::kFullyClosed
                                               : Current::kPartiallyOpened;
        current.position.SetValue(chip::app::DataModel::MakeNullable(value));
        return current;
    }

    bool initEndpoint()
    {
        closure::ClusterConformance options;
        options.FeatureMap().Set(closure::Feature::kPositioning);
        options.OptionalAttributes().Set(closure::OptionalAttributeEnum::kCountdownTime);
        closure::ClusterInitParameters initial;
        initial.mOverallCurrentState.SetNonNull(currentPosition(0));
        return logic.Init(options, initial) == CHIP_NO_ERROR && server.Init() == CHIP_NO_ERROR;
    }

    bool supports(Command command, int32_t value)
    {
        return (command == Command::position && (value == 0 || value == 10000)) ||
               (command == Command::obstruction && (value == 0 || value == 1)) ||
               ((command == Command::stop || command == Command::advance) && !value);
    }

    static CHIP_ERROR obstruction(bool blocked)
    {
        if (blocked == state.blocked)
        {
            return CHIP_NO_ERROR;
        }
        CHIP_ERROR result = CHIP_NO_ERROR;
        if (blocked)
        {
            if (logic.HandleStop() != IMStatus::Success)
            {
                return CHIP_ERROR_INCORRECT_STATE;
            }
            result = logic.AddErrorToCurrentErrorList(closure::ClosureErrorEnum::kBlockedBySensor);
        }
        else
        {
            logic.ClearCurrentErrorList();
            result = logic.SetMainState(closure::MainStateEnum::kStopped);
        }
        /** @brief 오류 이벤트 기록이 실패한 경우에도 실제 차단 목록을 반영합니다. */
        state.blocked = logic.GetState().mCurrentErrorCount != 0;
        publish(state);
        return result;
    }

    static CHIP_ERROR advance()
    {
        if (!state.moving || state.blocked)
        {
            return CHIP_NO_ERROR;
        }
        const auto next = advancePosition(state.position, state.target);
        ReturnErrorOnFailure(logic.SetOverallCurrentState(currentPosition(next)));
        state.position = next;
        ReturnErrorOnFailure(logic.SetCountdownTimeFromDelegate(motion.GetMovingCountdownTime()));
        if (state.position == state.target)
        {
            ReturnErrorOnFailure(logic.SetMainState(closure::MainStateEnum::kStopped));
            ReturnErrorOnFailure(logic.SetOverallTargetState(chip::app::DataModel::NullNullable));
            state.moving = false;
            publish(state);
            return logic.GenerateMovementCompletedEvent();
        }
        publish(state);
        return CHIP_NO_ERROR;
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
        if (command == Command::obstruction)
        {
            return obstruction(value != 0) == CHIP_NO_ERROR ? Error::none : Error::driver_error;
        }
        if (command == Command::advance)
        {
            return advance() == CHIP_NO_ERROR ? Error::none : Error::driver_error;
        }
        const auto target = value == 0 ? Target::kMoveToFullyOpen : Target::kMoveToFullyClosed;
        const auto result = command == Command::stop
                                ? logic.HandleStop()
                                : logic.HandleMoveTo(chip::MakeOptional(target), chip::NullOptional,
                                                     chip::NullOptional);
        return result == IMStatus::Success ? Error::none : Error::not_ready;
    }
}

/** @brief 서버는 변경 표시를 직접 처리하고 스케치에는 한 단계가 완료된 후에만 통지합니다. */
void MatterClosureControlClusterServerAttributeChangedCallback(
    const chip::app::ConcreteAttributePath &)
{
}
