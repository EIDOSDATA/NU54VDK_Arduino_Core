/**
 * @file Motion.hpp
 * @brief 모의 동작 한 단계에서 목표를 넘지 않도록 0.01% 단위의 위치를 제한합니다.
 */
#pragma once

#include <stdint.h>

namespace nucode::matter::internal
{
    constexpr uint16_t advancePosition(uint16_t current, uint16_t target)
    {
        constexpr int step = 1000;
        if (target > current + step)
        {
            return current + step;
        }
        if (current > target + step)
        {
            return current - step;
        }
        return target;
    }
}
