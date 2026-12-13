/**
 * @file NUCODE_MatterButton.h
 * @brief 풀업 버튼의 튐과 부팅 중 눌림을 걸러내며 읽기 오류를 구분합니다.
 */
#pragma once

#include <stdint.h>

namespace nucode::matter
{
    /** @brief 누름과 해제를 각각 한 번씩 전달합니다. */
    enum class ButtonEvent : uint8_t
    {
        none,
        pressed,
        released,
        error
    };

    /** @brief 최초 해제를 관측하기 전에는 누름을 명령으로 처리하지 않습니다. */
    class Button
    {
      public:
        bool begin(uint8_t pin);
        ButtonEvent poll();

      private:
        uint8_t input = 0;
        uint32_t changed = 0;
        bool started = false;
        bool sampled = false;
        bool armed = false;
        bool active = false;
    };
}
