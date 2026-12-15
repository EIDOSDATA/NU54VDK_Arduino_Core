/**
 * @file NUCODE_Matter.cpp
 * @brief 스케치와 CHIP 스레드 사이에서 고정 크기 큐와 요청 수명을 관리합니다.
 */
#include "NUCODE_Matter.h"

#if !defined(ARDUINO_LIBRARY_DISCOVERY_PHASE)
#include "internal/MatterBackend.h"
#include <matter_guard.h>

namespace nucode
{
    using namespace matter;

    namespace
    {
        namespace backend = matter::internal;

        /** @brief 잠금은 상태를 복사하는 동안만 유지합니다. */
        struct Guard
        {
            Guard()
            {
                backend::lock();
            }
            ~Guard()
            {
                backend::unlock();
            }
        };

        /** @brief 번호가 0인 슬롯은 비어 있습니다. 만료한 번호는 부팅 중 재사용하지 않습니다. */
        struct Pending
        {
            uint32_t id;
            int64_t deadline;
            Command command;
            int32_t value;
            bool executing;
        };

        constexpr uint8_t eventCapacity = 8;
        constexpr uint8_t commandCapacity = 4;
        Pending commands[commandCapacity];
        Event events[eventCapacity];
        uint8_t head;
        uint8_t count;
        uint8_t reserved;
        bool overflow;
        bool polling;
        bool opening;
        uint32_t sequence;
        uintptr_t owner;
        Status current;
        Error last;
        EventCallback handler;
        void *handlerContext;

        bool reject(Error error)
        {
            last = error;
            return false;
        }

        bool owned()
        {
            if (!owner)
            {
                return reject(Error::not_started);
            }
            if (owner != backend::caller())
            {
                return false;
            }
            last = Error::none;
            return true;
        }

        /** @brief 수락한 명령마다 완료나 시간 초과를 알릴 한 자리를 남겨 둡니다. */
        void enqueue(Event event)
        {
            if (count + reserved >= eventCapacity)
            {
                ++current.droppedEvents;
                overflow = true;
                return;
            }
            event.status = current;
            event.queuedAtMs = static_cast<uint32_t>(backend::now());
            events[(head + count) % eventCapacity] = event;
            ++count;
        }

        void signal(EventType type, Error error = Error::none,
                    AdvertisingChange change = AdvertisingChange::none)
        {
            Event event{};
            event.type = type;
            event.advertisingChange = change;
            event.error = error;
            enqueue(event);
        }

        Pending *findRequest(uint32_t id)
        {
            for (auto &item : commands)
            {
                if (item.id == id)
                {
                    return &item;
                }
            }
            return nullptr;
        }

        void complete(Pending &item, Error error, ImageCheck image = {})
        {
            Event event{};
            event.type = EventType::command_complete;
            event.request = item.id;
            event.command = item.command;
            event.error = error;
            event.image = image;
            item = {};
            --reserved;
            enqueue(event);
        }

        /** @brief 대기 중이거나 이미 시작한 명령도 기한이 지나면 한 번만 종료합니다. */
        void expire()
        {
            const auto time = backend::now();
            for (auto &item : commands)
            {
                if (item.id != 0 && time >= item.deadline)
                {
                    complete(item, Error::timeout);
                }
            }
        }

        void attach()
        {
            current.state = State::running;
            signal(EventType::started);
            if (current.serverReady)
            {
                signal(EventType::ready);
            }
        }

        void clearQueues()
        {
            for (auto &item : commands)
            {
                item = {};
            }
            reserved = 0;
            head = 0;
            count = 0;
            overflow = false;
        }
    }

    bool Matter::begin()
    {
        if (!backend::caller())
        {
            return false;
        }
        {
            Guard guard;
            if (!owner)
            {
                owner = backend::caller();
            }
            if (!owned())
            {
                return false;
            }
            if (current.state == State::failed)
            {
                return reject(Error::reboot_required);
            }
            if (current.state == State::detached)
            {
                attach();
                return true;
            }
            if (current.state != State::idle)
            {
                return reject(Error::already_started);
            }
            current.state = State::starting;
        }

        const auto result = backend::start();
        Guard guard;
        if (current.state == State::failed)
        {
            return reject(Error::reboot_required);
        }
        if (result != Error::none)
        {
            current = {};
            current.state = State::failed;
            signal(EventType::error, result);
            return reject(result);
        }
        current.identityVerified = true;
        attach();
        return true;
    }

    bool Matter::end()
    {
        if (!backend::caller())
        {
            return false;
        }
        Guard guard;
        if (!owned())
        {
            return false;
        }
        if (opening || polling)
        {
            return reject(Error::busy);
        }
        if (current.state != State::running)
        {
            return reject(Error::not_started);
        }
        current.state = State::detached;
        handler = nullptr;
        handlerContext = nullptr;
        clearQueues();
        return true;
    }

    bool Matter::onEvent(EventCallback callback, void *context)
    {
        if (!backend::caller())
        {
            return false;
        }
        Guard guard;
        if (!owned())
        {
            return false;
        }
        if (current.state == State::detached)
        {
            return reject(Error::not_started);
        }
        handler = callback;
        handlerContext = context;
        return true;
    }

    uint32_t Matter::request(Command command, uint32_t timeoutMs)
    {
        if (command != Command::refresh && command != Command::check_image &&
            command != Command::open_commissioning && command != Command::toggle &&
            command != Command::self_test_complete && command != Command::stop &&
            command != Command::advance && command != Command::user_active)
        {
            if (backend::caller())
            {
                Guard guard;
                if (owned())
                {
                    reject(Error::invalid_argument);
                }
            }
            return 0;
        }
        return write(command, 0, timeoutMs);
    }

    uint32_t Matter::write(Command command, int32_t value, uint32_t timeoutMs)
    {
        if (!backend::caller())
        {
            return 0;
        }
        uint32_t id;
        {
            Guard guard;
            if (!owned())
            {
                return 0;
            }
            if (current.state != State::running)
            {
                reject(Error::not_started);
                return 0;
            }
            bool common = command == Command::refresh || command == Command::check_image ||
                          command == Command::open_commissioning;
#if defined(CONFIG_CHIP_ICD_UAT_SUPPORT)
            common = common || command == Command::user_active;
#endif
            if (timeoutMs == 0 || (common ? value != 0 : !backend::supports(command, value)))
            {
                reject(Error::invalid_argument);
                return 0;
            }
            expire();
            auto *slot = findRequest(0);
            if (!slot || count + reserved >= eventCapacity)
            {
                reject(Error::queue_full);
                return 0;
            }
            if (sequence == INT32_MAX)
            {
                reject(Error::reboot_required);
                return 0;
            }
            id = ++sequence;
            *slot = {id, backend::now() + timeoutMs, command, value, false};
            ++reserved;
        }
        if (!backend::schedule(id))
        {
            Guard guard;
            if (auto *item = findRequest(id))
            {
                *item = {};
                --reserved;
            }
            reject(Error::schedule_failed);
            return 0;
        }
        return id;
    }

    bool Matter::lightOutput(bool on, uint8_t level)
    {
        if (!backend::caller())
        {
            return false;
        }
        {
            Guard guard;
            if (!owned())
            {
                return false;
            }
            if (on && (level == 0 || level == UINT8_MAX))
            {
                return reject(Error::invalid_argument);
            }
            if (on && current.state != State::running)
            {
                return reject(Error::not_started);
            }
        }
        if (backend::output(on, level))
        {
            return true;
        }
        Guard guard;
        return reject(Error::driver_error);
    }

    void Matter::poll()
    {
        if (!backend::caller())
        {
            return;
        }
        {
            Guard guard;
            if (!owned())
            {
                return;
            }
            if (polling)
            {
                reject(Error::busy);
                return;
            }
            polling = true;
            expire();
        }
        for (uint8_t i = 0; i < eventCapacity; ++i)
        {
            Event event{};
            EventCallback callback;
            void *context;
            {
                Guard guard;
                if (count)
                {
                    event = events[head];
                    head = (head + 1) % eventCapacity;
                    --count;
                }
                else if (overflow)
                {
                    overflow = false;
                    event.type = EventType::error;
                    event.error = Error::event_overflow;
                    event.queuedAtMs = static_cast<uint32_t>(backend::now());
                    event.status = current;
                }
                else
                {
                    break;
                }
                callback = handler;
                context = handlerContext;
            }
            if (callback)
            {
                callback(event, context);
            }
        }
        Guard guard;
        polling = false;
    }

    Status Matter::status()
    {
        if (!backend::caller())
        {
            return {};
        }
        Guard guard;
        return current;
    }

    Error Matter::lastError()
    {
        if (!backend::caller())
        {
            return Error::invalid_context;
        }
        Guard guard;
        return owner && owner != backend::caller() ? Error::invalid_context : last;
    }

    namespace matter::internal
    {
        /** @brief SDK는 부팅 동안 하나만 유지합니다. 분리 중의 망 상태도 최신 값으로 보관합니다. */
        void notify(EventType type, Network network, AdvertisingChange change)
        {
            Guard guard;
            if (current.state == State::failed || current.state == State::idle)
            {
                return;
            }
            current.network = network;
            if (change != AdvertisingChange::none)
            {
                ++current.advertisingChanges;
            }
            if (type == EventType::ready)
            {
                current.serverReady = true;
            }
            if (current.state == State::running)
            {
                signal(type, Error::none, change);
            }
        }

        /** @brief 큐가 찬 경우에도 loop()가 가장 최근의 목표 출력을 복구할 수 있습니다. */
        void publish(Endpoint endpoint)
        {
            Guard guard;
            if (current.state == State::starting || current.state == State::running ||
                current.state == State::detached)
            {
                current.endpoint = endpoint;
                if (current.state == State::running)
                {
                    signal(EventType::endpoint_changed);
                }
            }
        }

        /** @brief SDK의 초기화 요청을 관측하면 이전 세션의 작업과 증명을 모두 무효화합니다. */
        void invalidate()
        {
            Guard guard;
            clearQueues();
            current = {};
            current.state = State::failed;
            signal(EventType::error, Error::reboot_required);
        }

#if defined(NUCODE_MATTER_LIGHT_SWITCH)
        /** @brief 연결 대기 중에 기한이 지났거나 스케치가 분리된 명령을 전송하지 않습니다. */
        bool activeRequest(uint32_t id)
        {
            Guard guard;
            expire();
            auto *item = findRequest(id);
            return id && item && item->executing;
        }

        void finishRequest(uint32_t id, Error result)
        {
            Guard guard;
            expire();
            auto *item = findRequest(id);
            if (id && item && item->executing)
            {
                complete(*item, result);
            }
            else
            {
                ++current.lateCallbacks;
            }
        }
#endif

        /** @brief CHIP 작업은 요청 번호만 받으며 스케치 버퍼와 사용자 콜백에 접근하지 않습니다. */
        void dispatch(intptr_t request)
        {
            Command command;
            int32_t value;
            int64_t deadline;
            {
                Guard guard;
                expire();
                auto *item = findRequest(request);
                if (request <= 0 || !item || item->executing)
                {
                    ++current.lateCallbacks;
                    return;
                }
                command = item->command;
                value = item->value;
                deadline = item->deadline;
                item->executing = true;
                opening = command == Command::open_commissioning;
            }

#if defined(NUCODE_MATTER_LIGHT_SWITCH)
            if (command == Command::toggle || command == Command::level)
            {
                sendBound(request, command, value);
                return;
            }
#endif
            Network network{};
            ImageCheck image{};
            const Error result = execute(command, value, deadline, network, image);

            Guard guard;
            opening = false;
            expire();
            auto *item = findRequest(request);
            if (!item)
            {
                ++current.lateCallbacks;
                return;
            }
            current.network = network;
            if (result == Error::credentials)
            {
                current.identityVerified = false;
            }
            else if (result == Error::none &&
                     (command == Command::open_commissioning || command == Command::check_image))
            {
                current.identityVerified = true;
            }
            if (result == Error::none && command == Command::check_image)
            {
                image.eligible = nu54MatterCanConfirm(
                    image.trial, current.serverReady, current.identityVerified,
                    image.storageVerified,
                    network.attached && network.fabrics != 0 && image.controlVerified);
            }
            complete(*item, result, image);
        }
    }
}
#endif
