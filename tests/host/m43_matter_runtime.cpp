/**
 * @file m43_matter_runtime.cpp
 * @brief 실제 스케치 수명주기와 큐에 모의 시계, SDK 작업 예약과 망 관측값을 연결합니다.
 */
#include "internal/MatterBackend.h"
#include <atomic>
#include <cassert>
#include <cstring>
#include <mutex>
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
    if (!std::strcmp(name, "endpoint"))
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
