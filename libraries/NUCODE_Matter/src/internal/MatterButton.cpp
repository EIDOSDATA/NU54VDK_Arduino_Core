/**
 * @file MatterButton.cpp
 * @brief Arduino GPIO의 읽기 실패를 눌림으로 오인하지 않도록 상태를 확인합니다.
 */
#include "NUCODE_MatterButton.h"

#if !defined(ARDUINO_LIBRARY_DISCOVERY_PHASE)
#include <Arduino.h>
#include <internal/pin_description.h>

namespace nucode::matter
{
    namespace gpio = nucode::arduino::internal;

    bool Button::begin(uint8_t pin)
    {
        *this = {};
        input = pin;
        pinMode(input, INPUT_PULLUP);
        started = gpio::lastGpioError() == gpio::GpioError::none;
        changed = millis();
        return started;
    }

    ButtonEvent Button::poll()
    {
        if (!started)
        {
            return ButtonEvent::error;
        }
        const bool pressed = digitalRead(input) == LOW;
        if (gpio::lastGpioError() != gpio::GpioError::none)
        {
            started = false;
            return ButtonEvent::error;
        }
        const uint32_t time = millis();
        if (sampled != pressed)
        {
            sampled = pressed;
            changed = time;
        }
        if (time - changed < 30)
        {
            return ButtonEvent::none;
        }
        if (!armed)
        {
            armed = !pressed;
            return ButtonEvent::none;
        }
        if (active == pressed)
        {
            return ButtonEvent::none;
        }
        active = pressed;
        return active ? ButtonEvent::pressed : ButtonEvent::released;
    }
}
#endif
