/**
 * @file m42_migration_fault.cpp
 * @brief NCS 이전 관리자와 Matter의 패브릭별 이전 함수에 저장 오류를 주입합니다.
 * @details 저장 장치와 암호 연산은 숫자 표식으로 대체합니다. 실제 키와 보드를 사용하지 않습니다.
 */

#include <array>
#include <cassert>
#include <cstdio>

using CHIP_ERROR = int;
constexpr CHIP_ERROR CHIP_NO_ERROR = 0;
constexpr CHIP_ERROR CHIP_ERROR_INVALID_ARGUMENT = 1;
constexpr CHIP_ERROR CHIP_ERROR_INVALID_FABRIC_INDEX = 2;
constexpr CHIP_ERROR storage_failure = 3;
constexpr CHIP_ERROR migration_failure = 4;

#define LOG_MODULE_DECLARE(...)
#define LOG_ERR(...)
#define VerifyOrReturnError(condition, code) \
    do                                      \
    {                                       \
        if (!(condition))                   \
        {                                   \
            return (code);                  \
        }                                   \
    } while (false)
#define ReturnErrorOnFailure(expression)                    \
    do                                                      \
    {                                                       \
        const CHIP_ERROR result = (expression);             \
        VerifyOrReturnError(result == CHIP_NO_ERROR, result); \
    } while (false)

namespace chip
{
    using FabricIndex = unsigned;
    using P256SerializedKeypair = int;
    using Records = std::array<int, 3>;

    /** @brief 두 번째 패브릭의 읽기·기록·원본 삭제 중 하나를 실패시킵니다. */
    enum class Fault
    {
        None,
        Read,
        Write,
        Remove
    };

    bool IsValidFabricIndex(FabricIndex index)
    {
        return index >= 1 && index <= 3;
    }

    /** @brief 모의 디스크의 성공한 변경은 재시도할 때에도 유지합니다. */
    struct PersistentStorageDelegate
    {
        bool available = true;
        Records old{11, 22, 33};
        Records current{};
        Fault fault = Fault::None;

        bool Fail(FabricIndex index, Fault stage) const
        {
            return index == 2 && stage == fault;
        }
    };

    static PersistentStorageDelegate disk;

    namespace Crypto
    {
        /** @brief 가상 키의 존재 여부와 이전 인터페이스를 제공합니다. */
        struct OperationalKeystore
        {
            virtual bool HasOpKeypairForFabric(FabricIndex index) const = 0;
            virtual CHIP_ERROR MigrateOpKeypairForFabric(FabricIndex, OperationalKeystore &) const
            {
                return CHIP_ERROR_INVALID_ARGUMENT;
            }

            CHIP_ERROR ExportOpKeypairForFabric(FabricIndex index, P256SerializedKeypair &key)
            {
                if (disk.Fail(index, Fault::Read) || !HasOpKeypairForFabric(index))
                {
                    return migration_failure;
                }
                key = disk.old.at(index - 1);
                return CHIP_NO_ERROR;
            }

            CHIP_ERROR RemoveOpKeypairForFabric(FabricIndex index)
            {
                if (disk.Fail(index, Fault::Remove))
                {
                    return migration_failure;
                }
                disk.old.at(index - 1) = 0;
                return CHIP_NO_ERROR;
            }
        };

        /** @brief 실제 역직렬화 대신 모의 디스크에 같은 표식을 복사합니다. */
        struct PersistentP256Keypair
        {
            FabricIndex index;

            explicit PersistentP256Keypair(FabricIndex value) : index(value)
            {
            }

            CHIP_ERROR Deserialize(P256SerializedKeypair key)
            {
                if (disk.Fail(index, Fault::Write))
                {
                    return migration_failure;
                }
                assert(disk.current.at(index - 1) == 0);
                disk.current.at(index - 1) = key;
                return CHIP_NO_ERROR;
            }
        };

        struct PSAOperationalKeystore : OperationalKeystore
        {
            bool HasOpKeypairForFabric(FabricIndex index) const override
            {
                return disk.current.at(index - 1) != 0;
            }

            CHIP_ERROR MigrateOpKeypairForFabric(FabricIndex index, OperationalKeystore &legacy) const override;
        };

        /** @brief 고정 SDK의 함수 본문은 실행 중 임시 디렉터리에서만 참조합니다. */
#include "m42_psa_op.inc"
    }

    /** @brief 기존 저장소를 연결하거나 초기화 오류를 반환합니다. */
    struct PersistentStorageOperationalKeystore : Crypto::OperationalKeystore
    {
        CHIP_ERROR Init(PersistentStorageDelegate *value)
        {
            assert(value == &disk);
            if (!value->available)
            {
                return storage_failure;
            }
            return CHIP_NO_ERROR;
        }

        bool HasOpKeypairForFabric(FabricIndex index) const override
        {
            return disk.old.at(index - 1) != 0;
        }
    };

    struct FabricInfo
    {
        FabricIndex index;

        FabricIndex GetFabricIndex() const
        {
            return index;
        }
    };

    /** @brief 초기화 예약만 세고 실제 초기화는 하지 않습니다. */
    struct Server
    {
        std::array<FabricInfo, 3> fabrics{{{1}, {2}, {3}}};
        unsigned requests = 0;

        static Server &GetInstance()
        {
            static Server instance;
            return instance;
        }

        const auto &GetFabricTable() const
        {
            return fabrics;
        }

        void ScheduleFactoryReset()
        {
            ++requests;
        }
    };
}

#include "migration_manager.cpp"

/** @brief 장애별로 독립 실행하고 중간 상태, 재시도 결과와 초기화 요청을 검사합니다. */
int main()
{
    using namespace chip;
    using Nrf::Matter::Migration::MoveOperationalKeysFromKvsToIts;
    auto &server = Server::GetInstance();
    Crypto::PSAOperationalKeystore keys;
    const auto original = disk.old;
    assert(MoveOperationalKeysFromKvsToIts(nullptr, &keys) == CHIP_ERROR_INVALID_ARGUMENT);
    assert(MoveOperationalKeysFromKvsToIts(&disk, nullptr) == CHIP_ERROR_INVALID_ARGUMENT);
    disk.available = false;
    assert(MoveOperationalKeysFromKvsToIts(&disk, &keys) == storage_failure);
    assert(server.requests == 0 && disk.old == original);
    for (auto fault : {Fault::Read, Fault::Write, Fault::Remove})
    {
        server.requests = 0;
        disk = PersistentStorageDelegate{};
        disk.fault = fault;
        const auto result = MoveOperationalKeysFromKvsToIts(&disk, &keys);
        assert((disk.old == Records{0, 22, 33}));
        const int second = (fault == Fault::Remove) ? 22 : 0;
        assert((disk.current == Records{11, second, 0}));
#ifdef CONFIG_NCS_SAMPLE_MATTER_FACTORY_RESET_ON_KEY_MIGRATION_FAILURE
        assert(result == CHIP_NO_ERROR && server.requests == 1);
#else
        assert(result == migration_failure && server.requests == 0);
        disk.fault = Fault::None;
        assert(MoveOperationalKeysFromKvsToIts(&disk, &keys) == CHIP_NO_ERROR);
        assert(disk.current == original && disk.old == Records{});
        assert(server.requests == 0);
#endif
    }
#ifdef CONFIG_NCS_SAMPLE_MATTER_FACTORY_RESET_ON_KEY_MIGRATION_FAILURE
    std::puts("CONTROL_RESET_REQUESTED");
#else
    std::puts("ERROR_PROPAGATED_MOCK_RETRY_OK");
#endif
    return 0;
}
