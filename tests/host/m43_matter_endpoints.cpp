/**
 * @file m43_matter_endpoints.cpp
 * @brief 실제 버튼, 접점, 조명과 모의 구동부를 호스트에서 시험합니다.
 */
#include "internal/MatterBackend.h"
#include "internal/models/Motion.hpp"
#include "NUCODE_MatterButton.h"
#include <cassert>
#include <optional>
#include <Arduino.h>
#include <internal/pin_description.h>

using namespace nucode::matter;

namespace
{
    using GpioError = nucode::arduino::internal::GpioError;
    GpioError gpioError;
    uint32_t tick;
    bool pressed;
    bool ready = true;
    uint32_t ticks;
    int pwmResult;
    bool powered;
    bool sensor;
    bool logOk;
    unsigned changes;
    unsigned writes;
    constexpr int CHIP_NO_ERROR = 0;
}

void pinMode(uint8_t pin, int mode)
{
    assert(pin == 9 && mode == INPUT_PULLUP);
}

int digitalRead(uint8_t pin)
{
    assert(pin == 9);
    return pressed ? LOW : HIGH;
}

uint32_t millis()
{
    return tick;
}

GpioError nucode::arduino::internal::lastGpioError()
{
    return gpioError;
}

struct pwm_dt_spec
{
    uint32_t period;
};

#define PWM_DT_SPEC_GET(node) pwm_dt_spec{20000000U}

bool pwm_is_ready_dt(const pwm_dt_spec *)
{
    return ready;
}

int pwm_set_pulse_dt(const pwm_dt_spec *, uint32_t value)
{
    ticks = value;
    return pwmResult;
}

namespace Nrf::Matter
{
    int GetPersistentStorageDelegate()
    {
        return 0;
    }
}

namespace chip
{
    template <typename T> struct Span
    {
        Span(T *, unsigned)
        {
        }
    };

    namespace System::Clock
    {
        using Milliseconds32 = uint32_t;
    }

    namespace app
    {
        struct ConcreteAttributePath
        {
            uint16_t mEndpointId;
            unsigned mClusterId;
            unsigned mAttributeId;
            ConcreteAttributePath(uint16_t id, unsigned cluster, unsigned attribute)
                : mEndpointId(id), mClusterId(cluster), mAttributeId(attribute)
            {
            }
        };

        struct DeferredAttribute
        {
            explicit DeferredAttribute(ConcreteAttributePath)
            {
            }
        };

        struct DefaultAttributePersistenceProvider
        {
            int Init(int value)
            {
                return value;
            }
        };

        struct DeferredAttributePersistenceProvider
        {
            DeferredAttributePersistenceProvider(DefaultAttributePersistenceProvider &,
                                                 Span<DeferredAttribute>, unsigned ms)
            {
                assert(ms == 5000);
            }
        };

        void SetAttributePersistenceProvider(DeferredAttributePersistenceProvider *)
        {
        }

        namespace DataModel
        {
            template <typename T> struct Nullable
            {
                T ValueOr(T fallback)
                {
                    return fallback;
                }
            };
        }
    }
}

namespace nucode::matter::internal
{
    constexpr uint16_t endpointId = 1;
    Endpoint state{};
    enum class IMStatus
    {
        Success
    };

    void publish(Endpoint)
    {
        ++changes;
    }

    int64_t now()
    {
        return tick;
    }

    namespace clusters::OnOff
    {
        constexpr unsigned Id = 6;
        namespace Attributes::OnOff
        {
            constexpr unsigned Id = 0;
            IMStatus Get(uint16_t, bool *out)
            {
                *out = powered;
                return IMStatus::Success;
            }
            IMStatus Set(uint16_t, bool on)
            {
                ++writes;
                powered = on;
                return IMStatus::Success;
            }
        }
    }

    namespace clusters::LevelControl
    {
        constexpr unsigned Id = 8;
        namespace Attributes::CurrentLevel
        {
            constexpr unsigned Id = 0;
            IMStatus Get(uint16_t, chip::app::DataModel::Nullable<uint8_t> &)
            {
                return IMStatus::Success;
            }
        }
    }

    namespace clusters::BooleanState
    {
        struct Contact
        {
            bool GetStateValue()
            {
                return sensor;
            }
            std::optional<unsigned> SetStateValue(bool value)
            {
                sensor = value;
                ++writes;
                if (logOk)
                {
                    return 1;
                }
                return std::nullopt;
            }
        };

        Contact *FindClusterOnEndpoint(uint16_t)
        {
            static Contact contact;
            return &contact;
        }
    }
}

#if defined(TEST_CONTACT)
#include "internal/models/ContactSensor.hpp"
#else
#include "internal/models/LightBulb.hpp"
#endif

/** @brief 부팅 중 눌림, 떨림, 시각 순환과 읽기 실패를 구별합니다. */
static void testButton()
{
    Button button;
    gpioError = GpioError::failure;
    assert(!button.begin(9) && button.poll() == ButtonEvent::error);
    gpioError = GpioError::none;
    tick = UINT32_MAX - 49;
    pressed = true;
    assert(button.begin(9) && button.poll() == ButtonEvent::none);
    tick += 35;
    assert(button.poll() == ButtonEvent::none);
    pressed = false;
    assert(button.poll() == ButtonEvent::none);
    tick += 30;
    assert(button.poll() == ButtonEvent::none);
    pressed = true;
    assert(button.poll() == ButtonEvent::none);
    tick += 29;
    assert(button.poll() == ButtonEvent::none);
    pressed = false;
    assert(button.poll() == ButtonEvent::none);
    pressed = true;
    assert(button.poll() == ButtonEvent::none);
    tick += 30;
    assert(button.poll() == ButtonEvent::pressed && button.poll() == ButtonEvent::none);
    pressed = false;
    assert(button.poll() == ButtonEvent::none);
    tick += 30;
    assert(button.poll() == ButtonEvent::released);
    gpioError = GpioError::failure;
    assert(button.poll() == ButtonEvent::error);
    gpioError = GpioError::none;
    assert(button.poll() == ButtonEvent::error);
}

int main()
{
    using namespace nucode::matter::internal;
    testButton();
    static_assert(advancePosition(0, 10000) == 1000);
    static_assert(advancePosition(9900, 10000) == 10000);
    static_assert(advancePosition(10000, 0) == 9000);
    static_assert(advancePosition(300, 0) == 0);
    assert(initEndpoint() && changes == 1);
#if defined(TEST_CONTACT)
    assert(!supports(Command::contact, 2));
    assert(apply(Command::contact, 1, tick) == Error::timeout);
    assert(!writes);
    assert(apply(Command::contact, 1, tick + 1) == Error::driver_error);
    assert(state.contact && writes == 1 && changes == 2);
    assert(apply(Command::contact, 1, tick + 1) == Error::none && writes == 1);
    logOk = true;
    assert(apply(Command::contact, 0, tick + 1) == Error::none && !state.contact);
#else
    assert(!state.levelKnown && !state.on);
    assert(output(true, 1) && ticks == 78740);
    assert(output(true, 127) && ticks == 10000000);
    assert(output(true, 254) && ticks == 20000000);
    assert(!output(true, 255) && !output(true, 0) && ticks == 20000000);
    assert(output(false, 0) && !ticks);
    ready = false;
    assert(!output(true, 1));
    ready = true;
    pwmResult = -1;
    assert(!output(true, 1));
    assert(apply(Command::toggle, 0, tick) == Error::timeout && !writes);
    assert(apply(Command::toggle, 0, tick + 1) == Error::none && powered && writes == 1);
    uint8_t value = 1;
    MatterPostAttributeChangeCallback({2, 6, 0}, 0, 1, &value);
    MatterPostAttributeChangeCallback({1, 6, 0}, 0, 2, &value);
    MatterPostAttributeChangeCallback({1, 6, 0}, 0, 1, nullptr);
    assert(changes == 1 && !state.on);
    MatterPostAttributeChangeCallback({1, 6, 0}, 0, 1, &value);
    assert(changes == 2 && state.on && writes == 1);
    value = 127;
    MatterPostAttributeChangeCallback({1, 8, 0}, 0, 1, &value);
    assert(state.levelKnown && state.level == 127);
    value = 255;
    MatterPostAttributeChangeCallback({1, 8, 0}, 0, 1, &value);
    assert(!state.levelKnown && writes == 1);
#endif
}
