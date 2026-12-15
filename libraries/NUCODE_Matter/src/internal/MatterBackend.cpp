/**
 * @file MatterBackend.cpp
 * @brief NCS 서버와 BLE 등록, Thread 복구의 단일 소유권을 유지합니다.
 */
#include "MatterBackend.h"

#if !defined(ARDUINO_LIBRARY_DISCOVERY_PHASE)
#include "app/matter_init.h"
#include <app/InteractionModelEngine.h>
#include <credentials/CHIPCert.h>
#include <crypto/CHIPCryptoPAL.h>
#include <platform/ConnectivityManager.h>
#include <hw_unique_key.h>
#include "MatterBoot.h"
#include <zephyr/kernel.h>
#include <cstring>
#include <nu54_attestation.h>

namespace nucode::matter::internal
{
    namespace
    {
        using namespace chip;
        using namespace chip::DeviceLayer;

        static_assert(!CHIP_DEVICE_CONFIG_CHIPOBLE_ENABLE_ADVERTISING_AUTOSTART);
        static_assert(!CHIP_DEVICE_CONFIG_ENABLE_PAIRING_AUTOSTART);

        K_MUTEX_DEFINE(queueMutex);
        K_SEM_DEFINE(started, 0, 1);
        K_THREAD_STACK_DEFINE(startStack, 6144);
        struct k_thread startThread;
        Error startup = Error::start_failed;

        /** @brief 이미 이전한 개발용 기기만 허용합니다. 미이전 키가 있으면 SDK의 자동 이전 전에 중단합니다. */
        bool provisioned()
        {
            InternalFlashFactoryData flash;
            FactoryData fields{};
            uint8_t *data = nullptr;
            size_t size = 0;
            constexpr uint8_t cleared[32]{};
            uint8_t digest[sizeof(kDacDigest)];
            return hw_unique_key_are_any_written() &&
                   flash.GetFactoryDataPartition(data, size) == CHIP_NO_ERROR && size == 4096 &&
                   ParseFactoryData(data, static_cast<uint16_t>(size), &fields) &&
                   fields.version == CONFIG_CHIP_FACTORY_DATA_VERSION && fields.vendorIdPresent &&
                   fields.vendor_id == 0xFFF1 && fields.productIdPresent &&
                   fields.product_id == 0x8000 && fields.dac_priv_key.data &&
                   fields.dac_priv_key.len == sizeof(cleared) &&
                   std::memcmp(fields.dac_priv_key.data, cleared, sizeof(cleared)) == 0 &&
                   fields.dac_cert.data && fields.dac_cert.len != 0 &&
                   Crypto::Hash_SHA256(static_cast<const uint8_t *>(fields.dac_cert.data),
                                       fields.dac_cert.len, digest) == CHIP_NO_ERROR &&
                   std::memcmp(digest, kDacDigest, sizeof(digest)) == 0;
        }

        /** @brief 공장 데이터 공급자가 현재 사용하는 키로 난수에 서명하고 고정된 DAC 공개키로 확인합니다. */
        bool verifyIdentity(Credentials::DeviceAttestationCredentialsProvider *provider)
        {
            Crypto::P256ECDSASignature signature;
            MutableByteSpan output(signature.Bytes(), signature.Capacity());
            uint8_t challenge[32];
            return provider &&
                   Crypto::DRBG_get_bytes(challenge, sizeof(challenge)) == CHIP_NO_ERROR &&
                   provider->SignWithDeviceAttestationKey(ByteSpan(challenge), output) ==
                       CHIP_NO_ERROR &&
                   output.size() == Crypto::kP256_ECDSA_Signature_Length_Raw &&
                   signature.SetLength(output.size()) == CHIP_NO_ERROR &&
                   Crypto::P256PublicKey(kDacPublicKey)
                           .ECDSA_validate_msg_signature(challenge, sizeof(challenge), signature) ==
                       CHIP_NO_ERROR;
        }

        /** @brief 서버가 네트워크 요청을 받기 전에 기기 증명을 끝냅니다. */
        class VerifiedProvider final : public FactoryDataProvider<InternalFlashFactoryData>
        {
          public:
            CHIP_ERROR Init() override
            {
                ReturnErrorOnFailure(FactoryDataProvider::Init());
                verified = verifyIdentity(this);
                return verified ? CHIP_NO_ERROR : CHIP_ERROR_INTEGRITY_CHECK_FAILED;
            }

            bool verified = false;
        };

        VerifiedProvider provider;

        /** @brief CHIP 스레드 안에서만 서버와 네트워크 객체를 읽습니다. */
        Network networkState()
        {
            auto &server = Server::GetInstance();
            auto &link = ConnectivityMgr();
            return {server.GetCommissioningWindowManager().IsCommissioningWindowOpen(),
                    link.IsBLEAdvertising(), link.IsThreadProvisioned(), link.IsThreadAttached(),
                    static_cast<uint8_t>(server.GetFabricTable().FabricCount()),
                    link.IsBLEAdvertisingEnabled()};
        }

        /** @brief 패브릭 삭제가 망 분리 이벤트를 일으키지 않아도 관리자의 수를 갱신합니다. */
        class FabricObserver final : public FabricTable::Delegate
        {
          public:
            void OnFabricRemoved(const FabricTable &, FabricIndex) override
            {
                notify(EventType::network_changed, networkState());
            }

            void OnFabricCommitted(const FabricTable &, FabricIndex) override
            {
                notify(EventType::network_changed, networkState());
            }
        };

        /** @brief 준비 이벤트가 StartServer 반환보다 앞서더라도 초기 상태를 보존합니다. */
        CHIP_ERROR afterInit()
        {
            if (!initEndpoint())
            {
                return CHIP_ERROR_INCORRECT_STATE;
            }
            static FabricObserver observer;
            ReturnErrorOnFailure(
                Server::GetInstance().GetFabricTable().AddFabricDelegate(&observer));
            notify(EventType::network_changed, networkState());
            return CHIP_NO_ERROR;
        }

        /** @brief SDK 기본 처리와 OTA 차단을 그대로 유지하고 필요한 변경만 값으로 복사합니다. */
        void deviceEvent(const ChipDeviceEvent *event, intptr_t arg)
        {
            Nrf::Matter::DefaultEventHandler(event, arg);
            switch (event->Type)
            {
            case DeviceEventType::kServerReady:
                notify(EventType::ready, networkState());
                break;
            case DeviceEventType::kCHIPoBLEAdvertisingChange:
            {
                /** @brief 대기 중 재광고가 가능하므로 현재 상태에서 전환 방향을 추정하지 않습니다. */
                const auto result = event->CHIPoBLEAdvertisingChange.Result;
                AdvertisingChange change = AdvertisingChange::none;
                if (result == kActivity_Started)
                {
                    change = AdvertisingChange::started;
                }
                else if (result == kActivity_Stopped)
                {
                    change = AdvertisingChange::stopped;
                }
                notify(EventType::network_changed, networkState(), change);
                break;
            }
            case DeviceEventType::kCHIPoBLEConnectionEstablished:
            case DeviceEventType::kCHIPoBLEConnectionClosed:
            case DeviceEventType::kThreadConnectivityChange:
            case DeviceEventType::kThreadStateChange:
            case DeviceEventType::kOperationalNetworkEnabled:
                notify(EventType::network_changed, networkState());
                break;
            case DeviceEventType::kCommissioningComplete:
                notify(EventType::commissioning_complete, networkState());
                break;
            case DeviceEventType::kFailSafeTimerExpired:
                notify(EventType::commissioning_failed, networkState());
                break;
            case DeviceEventType::kFactoryReset:
                invalidate();
                break;
            default:
                break;
            }
        }

        /** @brief 무기한 대기할 수 있는 SDK 시작 작업을 Arduino 및 시스템 작업 큐에서 분리합니다. */
        void initialize(void *, void *, void *)
        {
            Nrf::Matter::InitData init;
            init.mFactoryDataProvider = &provider;
            init.mEventHandler = deviceEvent;
            init.mPostServerInitClbk = afterInit;
            if (!provisioned())
            {
                startup = Error::credentials;
            }
            else if (Nrf::Matter::PrepareServer(init) != CHIP_NO_ERROR || !prepareEndpoint())
            {
                startup = Error::prepare_failed;
            }
            else if (Nrf::Matter::StartServer() == CHIP_NO_ERROR)
            {
                startup = provider.verified ? Error::none : Error::credentials;
            }
            k_sem_give(&started);
        }

        /** @brief 등록 변경이 끝난 뒤 설정과 각 패브릭의 인증서 두 개 및 운영 키를 읽기 전용으로 점검합니다. */
        bool storageVerified()
        {
            auto &server = Server::GetInstance();
            auto &table = server.GetFabricTable();
            uint32_t boots = 0;
            if (!server.GetFailSafeContext().IsFailSafeFullyDisarmed() || !table.FabricCount() ||
                ConfigurationMgr().GetRebootCount(boots) != CHIP_NO_ERROR || !boots)
            {
                return false;
            }
            uint8_t buffer[Credentials::kMaxCHIPCertLength];
            for (const auto &fabric : table)
            {
                auto index = fabric.GetFabricIndex();
                MutableByteSpan root(buffer);
                MutableByteSpan noc(buffer);
                if (!table.HasOperationalKeyForFabric(index) ||
                    table.FetchRootCert(index, root) != CHIP_NO_ERROR || root.empty() ||
                    table.FetchNOCCert(index, noc) != CHIP_NO_ERROR || noc.empty())
                {
                    return false;
                }
            }
            return true;
        }

        /** @brief 연결된 CASE 세션과 같은 패브릭·노드의 활성 구독이 있어야 제어 경로로 인정합니다. */
        bool subscribed()
        {
            auto &server = Server::GetInstance();
            bool found = false;
            server.GetSecureSessionManager().GetSecureSessions().ForEachSession(
                [&](Transport::SecureSession *session)
                {
                    if (session->IsActiveSession() && session->IsCASESession())
                    {
                        const auto peer = session->GetPeer();
                        if (server.GetFabricTable().FindFabricWithIndex(peer.GetFabricIndex()) &&
                            app::InteractionModelEngine::GetInstance()
                                ->SubjectHasActiveSubscription(peer.GetFabricIndex(),
                                                               peer.GetNodeId()))
                        {
                            found = true;
                            return Loop::Break;
                        }
                    }
                    return Loop::Continue;
                });
            return found;
        }
    }

    uintptr_t caller()
    {
        return k_is_in_isr() ? 0 : reinterpret_cast<uintptr_t>(k_current_get());
    }

    int64_t now()
    {
        return k_uptime_get();
    }

    void lock()
    {
        k_mutex_lock(&queueMutex, K_FOREVER);
    }

    void unlock()
    {
        k_mutex_unlock(&queueMutex);
    }

    Error start()
    {
        k_thread_create(&startThread, startStack, K_THREAD_STACK_SIZEOF(startStack), initialize,
                        nullptr, nullptr, nullptr, K_PRIO_PREEMPT(5), 0, K_NO_WAIT);
        return k_sem_take(&started, K_SECONDS(15)) == 0 ? startup : Error::timeout;
    }

    bool schedule(uint32_t request)
    {
        return chip::DeviceLayer::PlatformMgr().ScheduleWork(dispatch, request) == CHIP_NO_ERROR;
    }

    Error execute(Command command, int32_t value, int64_t deadline, Network &network,
                  ImageCheck &image)
    {
        network = networkState();
        auto &server = chip::Server::GetInstance();
#if defined(CONFIG_CHIP_ICD_UAT_SUPPORT)
        /** @brief 사용자 입력은 CHIP 스레드에서만 ICD의 활성 모드를 요청합니다. */
        if (command == Command::user_active)
        {
            if (now() >= deadline)
            {
                return Error::timeout;
            }
            server.GetICDManager().OnNetworkActivity();
            return Error::none;
        }
#endif
        if (command != Command::refresh && command != Command::check_image &&
            command != Command::open_commissioning)
        {
            return apply(command, value, deadline);
        }
        if (command != Command::refresh && !verifyIdentity(&provider))
        {
            return Error::credentials;
        }
        if (command == Command::open_commissioning)
        {
            if (network.fabrics || network.windowOpen ||
                !server.GetFailSafeContext().IsFailSafeFullyDisarmed())
            {
                return Error::not_ready;
            }
            if (now() >= deadline)
            {
                return Error::timeout;
            }
            const auto result =
                server.GetCommissioningWindowManager().OpenBasicCommissioningWindow();
            network = networkState();
            return result == CHIP_NO_ERROR ? Error::none : Error::driver_error;
        }
        if (command == Command::check_image)
        {
            const int trial = nu54MatterTrialState();
            if (trial < 0)
            {
                return Error::driver_error;
            }
            image.trial = trial == 1;
            image.storageVerified = storageVerified();
            image.controlVerified = network.attached && subscribed();
        }
        return Error::none;
    }
}
#endif
