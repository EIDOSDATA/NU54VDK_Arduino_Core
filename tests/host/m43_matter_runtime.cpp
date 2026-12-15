/**
 * @file m43_matter_runtime.cpp
 * @brief 실제 스케치 수명주기와 큐에 모의 시계, SDK 작업 예약과 망 관측값을 연결합니다.
 */
#include "internal/MatterBackend.h"
#include <atomic>
#include <cassert>
#include <cstring>
#include <mutex>
#include <string>
#include <thread>
#include <vector>

using nucode::Matter;
using namespace nucode::matter;

namespace
{
    std::mutex gate;
    thread_local uintptr_t threadId = 1;
    thread_local bool locked;
    int64_t timeMs;
    int starts;
    int executions;
    int32_t applied;
    uint32_t binding;
    unsigned outputs;
    bool canSchedule = true;
    bool earlyReady;
    Error startup;
    Error result;
    Network observation{false, false, true, true, 1};
    ImageCheck sample;
    std::vector<Event> received;
    std::vector<uint32_t> scheduled;
    void (*duringExecution)();

    /** @brief 계측 스케치에서 수신한 명령 한 글자와 직렬 출력 전체를 대조합니다. */
    struct TestSerial
    {
        int input = -1;
        std::string output;

        void begin(unsigned baud)
        {
            assert(baud == 115200);
        }

        int available() const
        {
            return input >= 0;
        }

        int read()
        {
            assert(available());
            const int value = input;
            input = -1;
            return value;
        }

        void print(char value)
        {
            output += value;
        }

        void print(const char *value)
        {
            output += value;
        }

        template <typename T> void print(T value)
        {
            output += std::to_string(value);
        }

        template <typename T> void println(T value)
        {
            assert(threadId == 1 && !locked);
            print(value);
            output += '\n';
        }

        void expect(const char *text)
        {
            assert(!available() && output == text);
            output.clear();
        }
    } Serial;

    /** @brief 기기와 같은 32비트 가동 시간을 돌려줍니다. */
    uint32_t millis()
    {
        return static_cast<uint32_t>(timeMs);
    }

    /** @brief 실제 대기 없이 스케치가 소비한 시간을 모의 시계에 반영합니다. */
    void delay(unsigned ms)
    {
        timeMs += ms;
    }
}

#include "../hil/nu54dk/m44/MatterAdvertising/MatterAdvertising.ino"

namespace
{
    /** @brief 사용자 함수의 문맥과 잠금 해제를 실제 재진입으로 검사합니다. */
    void collect(const Event &event, void *context)
    {
        assert(!locked && threadId == 1 && context == &received);
        assert(Matter::status().state != State::idle);
        received.push_back(event);
    }

    void startSketch()
    {
        assert(Matter::begin());
        assert(Matter::onEvent(collect, &received));
        Matter::poll();
        assert(received.at(0).type == EventType::started);
        assert(received.size() == (earlyReady ? 2U : 1U));
        if (earlyReady)
        {
            assert(received[1].type == EventType::ready);
        }
        received.clear();
    }

    void deliver(uint32_t id)
    {
        threadId = 2;
        internal::dispatch(id);
        threadId = 1;
    }

    /** @brief 뒤늦게 받은 광고 방향과 현재 광고·요청 상태 및 일반 망 변화를 구분합니다. */
    void advertising()
    {
        startSketch();
        timeMs = UINT32_MAX - 1;
        observation = {};
        observation.advertisingEnabled = true;
        internal::notify(EventType::network_changed, observation, AdvertisingChange::started);
        ++timeMs;
        observation.advertisingEnabled = false;
        observation.advertising = true;
        internal::notify(EventType::network_changed, observation);
        ++timeMs;
        internal::notify(EventType::network_changed, observation, AdvertisingChange::stopped);
        ++timeMs;
        observation.advertising = false;
        observation.attached = true;
        internal::notify(EventType::network_changed, observation);
        timeMs += 500;
        assert(received.empty() && Matter::status().advertisingChanges == 2);
        Matter::poll();
        assert(received.size() == 4);
        for (const auto &event : received)
        {
            assert(event.type == EventType::network_changed && !event.request);
        }
        const auto &first = received[0];
        assert(first.queuedAtMs == UINT32_MAX - 1 && first.status.advertisingChanges == 1);
        assert(first.advertisingChange == AdvertisingChange::started);
        assert(first.status.network.advertisingEnabled && !first.status.network.advertising);
        assert(received[1].queuedAtMs == UINT32_MAX && received[1].status.advertisingChanges == 1);
        assert(received[1].advertisingChange == AdvertisingChange::none);
        const auto &last = received[2];
        assert(last.queuedAtMs == 0 && last.status.advertisingChanges == 2);
        assert(last.advertisingChange == AdvertisingChange::stopped);
        assert(!last.status.network.advertisingEnabled && last.status.network.advertising);
        assert(received[3].queuedAtMs == 1 && received[3].status.advertisingChanges == 2);
        assert(received[3].advertisingChange == AdvertisingChange::none);
        assert(received[3].status.network.attached && !received[3].status.network.advertising);
    }

    /** @brief 큐가 가득 차 잃은 광고 전환도 누계에 포함하고 오류는 한 번만 전달합니다. */
    void advertisingOverflow()
    {
        startSketch();
        for (int i = 0; i < 8; ++i)
        {
            internal::notify(EventType::network_changed, observation);
        }
        observation.advertising = true;
        internal::notify(EventType::network_changed, observation, AdvertisingChange::started);
        observation.advertising = false;
        internal::notify(EventType::network_changed, observation, AdvertisingChange::stopped);
        assert(Matter::status().droppedEvents == 2 && Matter::status().advertisingChanges == 2);
        Matter::poll();
        assert(received.size() == 8);
        for (const auto &event : received)
        {
            assert(event.advertisingChange == AdvertisingChange::none);
            assert(!event.status.advertisingChanges && !event.status.droppedEvents);
        }
        timeMs = 91;
        Matter::poll();
        Matter::poll();
        assert(received.size() == 9);
        const auto &overflow = received.back();
        assert(overflow.error == Error::event_overflow && overflow.queuedAtMs == 91);
        assert(overflow.advertisingChange == AdvertisingChange::none);
        assert(overflow.status.advertisingChanges == 2 && overflow.status.droppedEvents == 2);
    }

    /** @brief 분리 중에도 전환을 세며 이전 콜백을 재연결 뒤에 재생하지 않습니다. */
    void advertisingDetach()
    {
        startSketch();
        observation.advertising = true;
        internal::notify(EventType::network_changed, observation, AdvertisingChange::started);
        assert(Matter::end());
        observation.advertising = false;
        observation.advertisingEnabled = true;
        internal::notify(EventType::network_changed, observation, AdvertisingChange::stopped);
        assert(Matter::status().state == State::detached && Matter::status().advertisingChanges == 2);
        timeMs = 93;
        assert(Matter::begin() && Matter::onEvent(collect, &received));
        Matter::poll();
        assert(starts == 1 && received.size() == 1);
        const auto &event = received.front();
        assert(event.type == EventType::started && event.queuedAtMs == 93);
        assert(event.advertisingChange == AdvertisingChange::none);
        assert(event.status.advertisingChanges == 2 && event.status.droppedEvents == 0);
        assert(event.status.network.advertisingEnabled && !event.status.network.advertising);
    }

    /** @brief 미조회, 처리 중인 이중 명령, 만료된 조회로는 등록 창을 열지 않습니다. */
    void advertisingGuards()
    {
        observation = {};
        timeMs = 5;
        setup();
        internal::notify(EventType::ready, observation);
        Serial.input = 'c';
        loop();
        Serial.expect("ADV1 1 5 state 0 0100000 0 0 0 0 0\n"
                      "ADV1 2 5 state 0 1100000 0 0 0 0 0\nADV1 rejected\n");
        assert(scheduled.empty());
        Serial.input = 'r';
        loop();
        Serial.input = 'r';
        loop();
        Serial.input = 'c';
        loop();
        Serial.expect("ADV1 rejected\nADV1 rejected\n");
        assert(scheduled.size() == 1);
        deliver(scheduled.front());
        timeMs += 5001;
        Serial.input = 'c';
        loop();
        Serial.expect("ADV1 3 25 refresh 1 1100000 0 0 0 0 0\nADV1 rejected\n");
        assert(scheduled.size() == 1 && executions == 1);
    }

    /** @brief 실제 계측 스케치의 명령 거부, 요청 번호, 시각과 상태 비트를 대조합니다. */
    void advertisingSketch()
    {
        observation = {};
        timeMs = 10;
        setup();
        assert(Serial.output.empty() && scheduled.empty());
        Serial.input = 'c';
        loop();
        Serial.expect("ADV1 1 10 state 0 0100000 0 0 0 0 0\nADV1 rejected\n");
        assert(scheduled.empty());
        internal::notify(EventType::ready, observation);
        Serial.input = 'r';
        loop();
        Serial.expect("ADV1 2 15 state 0 1100000 0 0 0 0 0\n");
        assert(scheduled.size() == 1);
        deliver(scheduled[0]);
        assert(Serial.output.empty());
        Serial.input = 'c';
        loop();
        Serial.expect("ADV1 3 20 refresh 1 1100000 0 0 0 0 0\n");
        assert(scheduled.size() == 2);
        observation.advertisingEnabled = true;
        observation.windowOpen = true;
        deliver(scheduled[1]);
        Serial.input = 'c';
        loop();
        Serial.expect("ADV1 4 25 open 2 1111000 0 0 0 0 0\nADV1 rejected\n");
        assert(scheduled.size() == 2);
        internal::notify(EventType::network_changed, observation, AdvertisingChange::started);
        ++timeMs;
        observation.advertisingEnabled = false;
        observation.advertising = true;
        internal::notify(EventType::network_changed, observation, AdvertisingChange::stopped);
        ++timeMs;
        observation = {false, false, true, true, 1};
        internal::notify(EventType::commissioning_complete, observation);
        timeMs += 250;
        assert(Serial.output.empty());
        Serial.input = 'c';
        loop();
        Serial.expect("ADV1 5 30 start 0 1111000 0 1 0 0 0\n"
                      "ADV1 6 31 stop 0 1110100 0 2 0 0 0\n"
                      "ADV1 7 32 complete 0 1100011 1 2 0 0 0\nADV1 rejected\n");
        assert(scheduled.size() == 2 && executions == 2);
        Serial.input = 'r';
        loop();
        assert(scheduled.size() == 3);
        deliver(scheduled.back());
        loop();
        Serial.expect("ADV1 8 292 refresh 3 1100011 1 2 0 0 0\n");
    }

    /** @brief 값과 상태가 이벤트 유실이나 스케치 재연결 뒤에도 올바르게 구별됩니다. */
    void endpointChanges()
    {
        startSketch();
        assert(!Matter::write(Command::refresh, 1));
        assert(!Matter::write(Command::contact, 2));
        assert(!Matter::request(Command::user_active));
        const auto id = Matter::write(Command::temperature, missingTemperature);
        assert(id);
        deliver(id);
        assert(applied == missingTemperature);
        Matter::poll();
        assert(received.size() == 1 && received[0].request == id);
        Endpoint endpoint{};
        for (uint8_t level = 1; level <= 10; ++level)
        {
            endpoint.level = level;
            internal::publish(endpoint);
        }
        assert(Matter::status().endpoint.level == 10);
        assert(Matter::status().droppedEvents == 2);
        Matter::poll();
        assert(received.at(1).type == EventType::endpoint_changed);
        assert(received.at(1).status.endpoint.level == 1);
        assert(!Matter::lightOutput(true, 0) && !Matter::lightOutput(true, UINT8_MAX));
        assert(!outputs && Matter::lightOutput(true, 254));
        assert(Matter::end());
        assert(!Matter::lightOutput(true, 1));
        assert(Matter::lightOutput(false, 0) && outputs == 2);
        endpoint.level = 127;
        internal::publish(endpoint);
        assert(Matter::begin() && Matter::status().endpoint.level == 127);
    }

    /** @brief 바인딩 연결 대기 중 만료와 이전 세션의 콜백을 새 요청과 구별합니다. */
    void boundCommands()
    {
        startSketch();
        auto id = Matter::write(Command::level, 127, 3);
        assert(id && !internal::activeRequest(id));
        deliver(id);
        assert(binding == id && applied == 127 && internal::activeRequest(id));
        timeMs += 3;
        assert(!internal::activeRequest(id));
        internal::finishRequest(id, Error::none);
        Matter::poll();
        assert(received.size() == 1 && received.front().error == Error::timeout);
        auto old = Matter::request(Command::toggle);
        deliver(old);
        assert(internal::activeRequest(old) && Matter::end());
        assert(!internal::activeRequest(old));
        received.clear();
        startSketch();
        auto fresh = Matter::request(Command::toggle);
        deliver(fresh);
        internal::finishRequest(old, Error::driver_error);
        assert(fresh && internal::activeRequest(fresh));
        internal::finishRequest(fresh, Error::none);
        internal::finishRequest(fresh, Error::driver_error);
        Matter::poll();
        assert(received.size() == 1 && received.front().request == fresh);
        assert(received.front().error == Error::none && !internal::activeRequest(fresh));
    }

    void startupFailure(Error error)
    {
        startup = error;
        earlyReady = true;
        assert(!Matter::begin() && Matter::lastError() == error);
        assert(Matter::onEvent(collect, &received));
        internal::notify(EventType::ready, observation);
        Matter::poll();
        assert(received.size() == 1 && received.front().error == error);
        assert(!Matter::status().identityVerified && !Matter::status().serverReady);
        assert(!Matter::begin() && Matter::lastError() == Error::reboot_required);
        assert(starts == 1 && Matter::request(Command::refresh) == 0);
    }

    /** @brief 완료 자리를 네 개 선점한 상태에서 망 이벤트를 넘치게 합니다. */
    void saturation()
    {
        startSketch();
        for (int i = 0; i < 4; ++i)
        {
            assert(Matter::request(Command::refresh));
        }
        assert(!Matter::request(Command::refresh) && Matter::lastError() == Error::queue_full);
        for (int i = 0; i < 7; ++i)
        {
            observation.fabrics = i;
            internal::notify(EventType::network_changed, observation);
        }
        assert(Matter::status().droppedEvents == 3 && Matter::status().network.fabrics == 6);
        for (auto id : scheduled)
        {
            deliver(id);
        }
        assert(received.empty());
        assert(!Matter::request(Command::refresh) && Matter::lastError() == Error::queue_full);
        Matter::poll();
        assert(received.size() == 8);
        for (int i = 0; i < 4; ++i)
        {
            assert(received[i].status.network.fabrics == i);
            assert(received[i + 4].request == scheduled[i]);
        }
        Matter::poll();
        assert(received.size() == 9 && received.back().error == Error::event_overflow);
        assert(Matter::request(Command::refresh));
    }

    /** @brief 마감 시각의 대기 명령과 이미 시작한 명령을 한 번만 종료합니다. */
    void timeout()
    {
        startSketch();
        timeMs = UINT32_MAX - 1;
        auto first = Matter::request(Command::open_commissioning, 3);
        timeMs += 3;
        Matter::poll();
        assert(received.size() == 1 && received.front().request == first);
        assert(received.front().error == Error::timeout);
        auto second = Matter::request(Command::check_image, 10);
        deliver(first);
        assert(!executions && Matter::status().lateCallbacks == 1);
        duringExecution = []
        {
            timeMs += 10;
        };
        deliver(second);
        deliver(second);
        Matter::poll();
        assert(executions == 1 && Matter::status().lateCallbacks == 3);
        assert(received.size() == 2 && received.back().request == second);
        assert(received.back().error == Error::timeout && !received.back().image.eligible);
    }

    void restart()
    {
        earlyReady = true;
        startSketch();
        assert(!Matter::begin() && Matter::lastError() == Error::already_started);
        auto old = Matter::request(Command::open_commissioning);
        internal::notify(EventType::commissioning_complete, observation);
        assert(Matter::end());
        observation.attached = false;
        internal::notify(EventType::network_changed, observation);
        assert(!Matter::request(Command::refresh) && Matter::lastError() == Error::not_started);
        assert(Matter::begin());
        Matter::poll();
        assert(received.empty() && starts == 1 && !Matter::status().network.attached);
        assert(Matter::onEvent(collect, &received));
        auto fresh = Matter::request(Command::refresh);
        assert(old && fresh && old != fresh);
        deliver(old);
        deliver(fresh);
        Matter::poll();
        assert(executions == 1 && received.size() == 1 && received[0].request == fresh);
        assert(Matter::status().lateCallbacks == 1);
    }

    void scheduling()
    {
        assert(!Matter::request(Command::refresh) && Matter::lastError() == Error::not_started);
        startSketch();
        assert(!Matter::request(Command::refresh, 0) &&
               Matter::lastError() == Error::invalid_argument);
        assert(!Matter::request(static_cast<Command>(99)) &&
               Matter::lastError() == Error::invalid_argument);
        canSchedule = false;
        for (int i = 0; i < 10; ++i)
        {
            assert(!Matter::request(Command::refresh) &&
                   Matter::lastError() == Error::schedule_failed);
        }
        canSchedule = true;
        auto id = Matter::request(Command::open_commissioning);
        result = Error::not_ready;
        deliver(id);
        Matter::poll();
        assert(received.size() == 1 && received[0].error == result);
        assert(received[0].command == Command::open_commissioning && received[0].request == id);
    }

    /** @brief 준비 전후, 미확정 여부, 증명 실패, 저장소·제어와 망 단절을 독립적으로 바꿉니다. */
    void imageCheck()
    {
        startSketch();
        for (unsigned mask = 0; mask < 128; ++mask)
        {
            if (mask == 64)
            {
                internal::notify(EventType::ready, observation);
                Matter::poll();
                assert(received.back().type == EventType::ready);
            }
            sample.trial = mask & 1;
            result = (mask & 2) ? Error::none : Error::credentials;
            sample.storageVerified = mask & 4;
            sample.controlVerified = mask & 8;
            observation.fabrics = (mask & 16) ? 1 : 0;
            observation.attached = mask & 32;
            auto id = Matter::request(Command::check_image);
            deliver(id);
            Matter::poll();
            const auto &event = received.back();
            assert(id && event.request == id && event.error == result);
            assert(event.status.identityVerified == (result == Error::none));
            assert(event.image.eligible == (mask == 127));
        }
        internal::invalidate();
        Matter::poll();
        assert(received.back().error == Error::reboot_required);
        assert(!Matter::status().identityVerified && !Matter::begin());
    }

    void callbacks()
    {
        startSketch();
        assert(Matter::onEvent(
            [](const Event &event, void *context)
            {
                collect(event, context);
                Matter::poll();
                assert(Matter::lastError() == Error::busy);
                assert(!Matter::end() && Matter::lastError() == Error::busy);
                assert(Matter::request(Command::refresh));
                assert(Matter::onEvent(collect, context));
            },
            &received));
        std::thread chip(
            []
            {
                threadId = 2;
                assert(!Matter::begin() && Matter::lastError() == Error::invalid_context);
                internal::notify(EventType::commissioning_complete, observation);
                Matter::poll();
                assert(!Matter::end() && !Matter::request(Command::refresh));
                threadId = 0;
                assert(!Matter::begin() && Matter::lastError() == Error::invalid_context);
            });
        chip.join();
        assert(received.empty());
        Matter::poll();
        assert(received.size() == 1 && received[0].type == EventType::commissioning_complete);
        deliver(scheduled.at(0));
        Matter::poll();
        assert(received.size() == 2 && received.back().type == EventType::command_complete);
    }

    /** @brief 다른 스레드가 명령을 처리하는 동안 스케치가 큐를 비우며 번호와 횟수를 대조합니다. */
    void concurrent()
    {
        startSketch();
        constexpr unsigned total = 1000;
        std::atomic<unsigned> submitted{0};
        std::atomic<bool> done{false};
        std::thread chip(
            [&]
            {
                threadId = 2;
                for (unsigned id = 1; id <= total; ++id)
                {
                    while (submitted.load() < id)
                    {
                        std::this_thread::yield();
                    }
                    internal::notify(EventType::network_changed, observation);
                    internal::dispatch(id);
                }
                done = true;
            });
        while (!done)
        {
            if (submitted.load() < total)
            {
                const auto id = Matter::request(Command::refresh);
                if (id)
                {
                    assert(id == submitted.load() + 1);
                    submitted = id;
                }
                else
                {
                    assert(Matter::lastError() == Error::queue_full);
                }
            }
            Matter::poll();
            std::this_thread::yield();
        }
        chip.join();
        Matter::poll();
        unsigned completed = 0;
        for (const auto &event : received)
        {
            if (event.type == EventType::command_complete)
            {
                ++completed;
                assert(event.request == completed && event.error == Error::none);
            }
        }
        assert(completed == total && executions == total);
        assert(Matter::status().lateCallbacks == 0);
    }

    /** @brief CHIP 처리 중 세션을 교체해도 새 스케치에 옛 결과가 전달되지 않아야 합니다. */
    void inFlight()
    {
        startSketch();
        auto id = Matter::request(Command::refresh);
        duringExecution = []
        {
            threadId = 1;
            assert(Matter::end());
            startSketch();
            threadId = 2;
        };
        deliver(id);
        assert(Matter::status().lateCallbacks == 1 && received.empty());
        duringExecution = []
        {
            threadId = 1;
            assert(!Matter::end() && Matter::lastError() == Error::busy);
            threadId = 2;
        };
        deliver(Matter::request(Command::open_commissioning));
        assert(Matter::end());
    }
}

namespace nucode::matter::internal
{
    uintptr_t caller()
    {
        return threadId;
    }

    int64_t now()
    {
        return timeMs;
    }

    void lock()
    {
        assert(!locked);
        gate.lock();
        locked = true;
    }

    void unlock()
    {
        assert(locked);
        locked = false;
        gate.unlock();
    }

    Error start()
    {
        assert(!locked);
        ++starts;
        if (earlyReady)
        {
            notify(EventType::ready, observation);
        }
        return startup;
    }

    bool schedule(uint32_t request)
    {
        assert(!locked && threadId == 1);
        if (canSchedule)
        {
            scheduled.push_back(request);
        }
        return canSchedule;
    }

    bool supports(Command command, int32_t)
    {
        return command == Command::toggle || command == Command::level ||
               command == Command::temperature;
    }

    bool output(bool, uint8_t)
    {
        assert(!locked && threadId == 1);
        ++outputs;
        return true;
    }

    void sendBound(uint32_t id, Command, int32_t value)
    {
        assert(!locked && threadId == 2);
        binding = id;
        applied = value;
    }

    Error execute(Command command, int32_t value, int64_t deadline, Network &network,
                  ImageCheck &image)
    {
        assert(!locked && threadId == 2);
        assert(timeMs < deadline);
        applied = value;
        ++executions;
        if (duringExecution)
        {
            duringExecution();
        }
        network = observation;
        if (command == Command::check_image)
        {
            image = sample;
        }
        return result;
    }
}

/** @brief 각 시나리오는 독립 프로세스에서 새 부팅 상태로 실행합니다. */
int main(int argc, char **argv)
{
    assert(argc == 2);
    const char *name = argv[1];
    if (!std::strcmp(name, "advertising"))
    {
        advertising();
    }
    else if (!std::strcmp(name, "advertising_overflow"))
    {
        advertisingOverflow();
    }
    else if (!std::strcmp(name, "advertising_detach"))
    {
        advertisingDetach();
    }
    else if (!std::strcmp(name, "advertising_guards"))
    {
        advertisingGuards();
    }
    else if (!std::strcmp(name, "advertising_sketch"))
    {
        advertisingSketch();
    }
    else if (!std::strcmp(name, "endpoint"))
    {
        endpointChanges();
    }
    else if (!std::strcmp(name, "bound"))
    {
        boundCommands();
    }
    else if (!std::strcmp(name, "saturation"))
    {
        saturation();
    }
    else if (!std::strcmp(name, "timeout"))
    {
        timeout();
    }
    else if (!std::strcmp(name, "restart"))
    {
        restart();
    }
    else if (!std::strcmp(name, "scheduling"))
    {
        scheduling();
    }
    else if (!std::strcmp(name, "image"))
    {
        imageCheck();
    }
    else if (!std::strcmp(name, "callbacks"))
    {
        callbacks();
    }
    else if (!std::strcmp(name, "concurrent"))
    {
        concurrent();
    }
    else if (!std::strcmp(name, "in_flight"))
    {
        inFlight();
    }
    else if (!std::strcmp(name, "credentials"))
    {
        startupFailure(Error::credentials);
    }
    else if (!std::strcmp(name, "prepare_failed"))
    {
        startupFailure(Error::prepare_failed);
    }
    else if (!std::strcmp(name, "start_failed"))
    {
        startupFailure(Error::start_failed);
    }
    else if (!std::strcmp(name, "startup_timeout"))
    {
        startupFailure(Error::timeout);
    }
    else
    {
        return 1;
    }
}
