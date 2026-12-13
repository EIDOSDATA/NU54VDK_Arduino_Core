/**
 * @file LightSwitch.hpp
 * @brief 등록된 Binding에만 명령을 보내고 유니캐스트 응답과 그룹 전송 결과를 구별합니다.
 */
#pragma once

#include <app/clusters/bindings/BindingManager.h>
#include <app/server/Server.h>
#include <clusters/LevelControl/Commands.h>
#include <clusters/OnOff/Commands.h>
#include <controller/InvokeInteraction.h>

namespace nucode::matter::internal
{
    namespace binding = clusters::Binding;

    /** @brief 같은 바인딩의 미전송 요청이 새 요청으로 교체되지 않도록 한 건만 처리합니다. */
    static struct
    {
        uint32_t id;
        Command command;
        uint8_t level;
        size_t remaining;
        bool failed;
    } transfer;

    static void delivered(uint32_t id, bool success)
    {
        if (transfer.id != id || !transfer.remaining)
        {
            return;
        }
        transfer.failed |= !success;
        if (--transfer.remaining == 0)
        {
            transfer.id = 0;
            finishRequest(id, transfer.failed ? Error::driver_error : Error::none);
        }
    }

    /** @brief 그룹은 응답이 없어 전송 성공까지만 알립니다. 토글은 자동 재전송하지 않습니다. */
    template <class Request>
    static void send(const binding::TableEntry &entry, chip::OperationalDeviceProxy *device,
                     uint32_t id, const Request &command)
    {
        if (entry.type == binding::MATTER_MULTICAST_BINDING)
        {
            auto &exchange = chip::Server::GetInstance().GetExchangeManager();
            delivered(id, chip::Controller::InvokeGroupCommandRequest(&exchange, entry.fabricIndex,
                                                                      entry.groupId,
                                                                      command) == CHIP_NO_ERROR);
            return;
        }
        if (!device || !device->ConnectionReady() || !device->GetSecureSession().HasValue())
        {
            delivered(id, false);
            return;
        }
        const auto result = chip::Controller::InvokeCommandRequest(
            device->GetExchangeManager(), device->GetSecureSession().Value(), entry.remote, command,
            [id](const auto &, const auto &status, const auto &)
            {
                delivered(id, status.IsSuccess());
            },
            [id](CHIP_ERROR)
            {
                delivered(id, false);
            });
        if (result != CHIP_NO_ERROR)
        {
            delivered(id, false);
        }
    }

    /** @brief SDK에는 재사용하지 않는 요청 번호만 전달합니다. */
    static void connected(const binding::TableEntry &entry, chip::OperationalDeviceProxy *device,
                          void *context)
    {
        const auto id = static_cast<uint32_t>(reinterpret_cast<uintptr_t>(context));
        if (id != transfer.id || !activeRequest(id))
        {
            return;
        }
        if (transfer.command == Command::toggle)
        {
            send(entry, device, id, clusters::OnOff::Commands::Toggle::Type{});
        }
        else
        {
            clusters::LevelControl::Commands::MoveToLevel::Type level{};
            level.level = transfer.level;
            send(entry, device, id, level);
        }
    }

    bool initEndpoint()
    {
        auto &server = chip::Server::GetInstance();
        auto &manager = binding::Manager::GetInstance();
        if (manager.Init({&server.GetFabricTable(), server.GetCASESessionManager(),
                          &server.GetPersistentStorage()}) != CHIP_NO_ERROR)
        {
            return false;
        }
        manager.RegisterBoundDeviceChangedHandler(connected);
        manager.RegisterBoundDeviceContextReleaseHandler(
            [](void *)
            {
                /** @brief 번호는 별도 할당이 없으며 SDK의 문맥 해제와 명령 응답은 독립적입니다. */
            });
        return true;
    }

    bool supports(Command command, int32_t value)
    {
        return (command == Command::toggle && value == 0) ||
               (command == Command::level && value >= 1 && value <= 254);
    }

    void sendBound(uint32_t id, Command command, int32_t value)
    {
        if (transfer.id && activeRequest(transfer.id))
        {
            finishRequest(id, Error::busy);
            return;
        }
        const auto cluster =
            command == Command::toggle ? clusters::OnOff::Id : clusters::LevelControl::Id;
        size_t count = 0;
        for (const auto &entry : binding::Table::GetInstance())
        {
            if (entry.local == endpointId && entry.clusterId.value_or(cluster) == cluster &&
                (entry.type == binding::MATTER_UNICAST_BINDING ||
                 entry.type == binding::MATTER_MULTICAST_BINDING))
            {
                ++count;
            }
        }
        if (!count)
        {
            finishRequest(id, Error::not_ready);
            return;
        }
        if (!activeRequest(id))
        {
            return;
        }
        transfer = {id, command, static_cast<uint8_t>(value), count, false};
        const auto result = binding::Manager::GetInstance().NotifyBoundClusterChanged(
            endpointId, cluster, reinterpret_cast<void *>(static_cast<uintptr_t>(id)));
        if (result != CHIP_NO_ERROR && transfer.id == id)
        {
            transfer = {};
            finishRequest(id, Error::driver_error);
        }
    }

    /** @brief 스위치 명령은 응답을 기다려야 하므로 동기 완료 경로에서는 거부합니다. */
    Error apply(Command, int32_t, int64_t)
    {
        return Error::invalid_argument;
    }
}
