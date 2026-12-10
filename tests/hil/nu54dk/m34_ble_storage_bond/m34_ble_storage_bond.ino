/**
 * @file m34_ble_storage_bond.ino
 * @brief 앱 Settings/ZMS 값과 BLE bond의 독립적인 수명을 실기로 검증합니다.
 * SPDX-License-Identifier: MIT
 */

#include <NUCODE_BLE_Security.h>
#include <NUCODE_NU54DK.h>

#if !defined(ARDUINO_LIBRARY_DISCOVERY_PHASE)

#include <zephyr/bluetooth/gatt.h>
#include <string.h>

namespace
{
    using namespace nucode::ble;
    using StorageError = nucode::nu54dk::Error;

    enum class Phase : uint8_t
    {
        idle,
        seed,
        restore,
        after_delete,
    };

    constexpr char name[] = "NU54-M34-Storage";
    constexpr char app_key[] = "hil.m34-ble-storage.value";
    constexpr char service_uuid[] = "e0aa5a9b-f412-41a5-8e71-6b34a4497201";
    constexpr char gatt_value[] = "m34-link-ok";
    constexpr size_t tag_length = 32U;
    constexpr char hex_digits[] = "0123456789abcdef";
    static struct bt_uuid_128 test_service_uuid = BT_UUID_INIT_128(
        BT_UUID_128_ENCODE(0xe0aa5a9b, 0xf412, 0x41a5, 0x8e71, 0x6b34a4497201ULL));
    static struct bt_uuid_128 test_value_uuid = BT_UUID_INIT_128(
        BT_UUID_128_ENCODE(0xe0aa5a9b, 0xf412, 0x41a5, 0x8e71, 0x6b34a4497202ULL));

    Phase phase = Phase::idle;
    bool ready = false;
    bool seeded_this_boot = false;
    bool link_reported = false;
    bool persistence_pending = false;
    bool bond_verified = false;
    bool restored_once = false;
    bool app_deleted = false;
    bool allow_pairing = false;
    PeerAddress link_peer{};
    char line[sizeof("DELETE ") + tag_length]{};
    size_t line_length = 0U;
    bool overflow = false;

    ssize_t readEncryptedMarker(struct bt_conn *connection, const struct bt_gatt_attr *attribute,
                                void *output, uint16_t length, uint16_t offset)
    {
        return bt_gatt_attr_read(connection, attribute, output, length, offset, gatt_value,
                                 sizeof(gatt_value) - 1U);
    }

    // 하드웨어 시험에만 쓰는 특성입니다. 앱 데이터는 무선으로 전송하지 않습니다.
    BT_GATT_SERVICE_DEFINE(storage_bond_service, BT_GATT_PRIMARY_SERVICE(&test_service_uuid.uuid),
                           BT_GATT_CHARACTERISTIC(&test_value_uuid.uuid, BT_GATT_CHRC_READ,
                                                  BT_GATT_PERM_READ_ENCRYPT, readEncryptedMarker,
                                                  nullptr, nullptr));

    bool check(const char *test, bool passed)
    {
        Serial.print(passed ? "M34 PASS " : "M34 FAIL ");
        Serial.println(test);
        return passed;
    }

    bool readAbsent()
    {
        uint8_t value = 0xa5U;
        size_t length = 1U;
        return NU54DK.storageGet(app_key, &value, sizeof(value), length) == StorageError::not_found &&
               length == 0U && value == 0xa5U;
    }

    bool readMatches(const char *tag)
    {
        char value[tag_length]{};
        size_t length = 0U;
        return NU54DK.storageGet(app_key, value, sizeof(value), length) == StorageError::none &&
               length == sizeof(value) && memcmp(value, tag, sizeof(value)) == 0;
    }

    bool validTag(const char *tag)
    {
        if (strlen(tag) != tag_length)
        {
            return false;
        }
        for (size_t i = 0U; i < tag_length; ++i)
        {
            if (strchr(hex_digits, tag[i]) == nullptr)
            {
                return false;
            }
        }
        return true;
    }

    void printLink(const char *test, BLEConnectionHandle handle)
    {
        Serial.print("M34 LINK ");
        Serial.print(test);
        Serial.print(" level=");
        Serial.print(static_cast<unsigned int>(BLESecurity.currentLevel(handle)));
        Serial.print(" bonds=");
        Serial.println(BLESecurity.bondCount());
        // 호스트는 이 시험 peer를 해시로 대조하고 공유 로그에는 해시만 기록합니다.
        Serial.print("M34 PEER ");
        Serial.print(static_cast<unsigned int>(link_peer.type));
        for (const uint8_t byte : link_peer.value)
        {
            Serial.write(hex_digits[byte >> 4U]);
            Serial.write(hex_digits[byte & 0x0fU]);
        }
        Serial.println();
    }

    void onSecurity(const SecurityEventRecord &event, void *)
    {
        switch (event.event)
        {
        case SecurityEvent::pairing_requested:
        {
            const bool approve = phase == Phase::seed && allow_pairing;
            allow_pairing = false;
            const bool answered = BLESecurity.acceptPairing(event.connection, approve);
            check("PAIRING_APPROVED_ONCE", approve && answered);
            break;
        }
        case SecurityEvent::paired:
            check("NEW_PAIRING", phase == Phase::seed &&
                                     event.bond_state == BondState::persistence_pending);
            break;
        case SecurityEvent::bond_persistence_pending:
            persistence_pending = phase == Phase::seed &&
                                  event.bond_state == BondState::persistence_pending;
            link_peer = event.peer;
            break;
        case SecurityEvent::bond_restored_candidate:
            if (phase == Phase::restore || phase == Phase::after_delete)
            {
                check("RESTORED_CANDIDATE", true);
            }
            break;
        case SecurityEvent::bond_verified:
            bond_verified = phase == Phase::restore || phase == Phase::after_delete;
            link_peer = event.peer;
            break;
        case SecurityEvent::pairing_failed:
        case SecurityEvent::pairing_cancelled:
        case SecurityEvent::bond_metadata_rejected:
        case SecurityEvent::timeout:
        case SecurityEvent::error:
            Serial.print("M34 FAIL SECURITY_EVENT ");
            Serial.print(static_cast<unsigned int>(event.event));
            Serial.print(" reason=");
            Serial.println(static_cast<unsigned int>(event.reason));
            break;
        default:
            break;
        }
    }

    void onGap(const BLEEventInfo &event, void *)
    {
        if (event.event == BLEEvent::connected)
        {
            check("LINK_CONNECTED", true);
            if (!BLESecurity.requestSecurity(event.connection))
            {
                Serial.print("M34 FAIL SECURITY_REQUEST driver=");
                Serial.println(BLESecurity.lastDriverError());
            }
        }
        else if (event.event == BLEEvent::disconnected)
        {
            check("LINK_DISCONNECTED", true);
        }
    }

    bool advertise(Phase next)
    {
        phase = next;
        link_reported = false;
        persistence_pending = false;
        bond_verified = false;
        allow_pairing = next == Phase::seed;
        return BLEAdvertising.start();
    }

    void handleLine()
    {
        if (strcmp(line, "READY") == 0)
        {
            check("READY", ready);
            Serial.print("M34 BONDS ");
            Serial.println(BLESecurity.bondCount());
        }
        else if (ready && phase == Phase::idle && strncmp(line, "SEED ", 5U) == 0 &&
                 validTag(line + 5U))
        {
            if (check("APP_ABSENT_BEFORE_WRITE", readAbsent()) &&
                check("APP_WRITE", NU54DK.storagePut(app_key, line + 5U, tag_length) == StorageError::none) &&
                check("APP_READ_BEFORE_POWER", readMatches(line + 5U)))
            {
                seeded_this_boot = true;
                check("ADVERTISE_FOR_PAIRING", advertise(Phase::seed));
            }
        }
        else if (ready && phase == Phase::idle && strncmp(line, "CHECK ", 6U) == 0 &&
                 validTag(line + 6U))
        {
            if (check("FRESH_BOOT", !seeded_this_boot) &&
                check("APP_READ_AFTER_POWER", readMatches(line + 6U)))
            {
                check("ADVERTISE_FOR_RESTORE", advertise(Phase::restore));
            }
        }
        else if (ready && phase == Phase::restore && restored_once &&
                 strncmp(line, "DELETE ", 7U) == 0 && validTag(line + 7U))
        {
            app_deleted =
                check("APP_BEFORE_DELETE", readMatches(line + 7U)) &&
                check("APP_DELETE", NU54DK.storageRemove(app_key) == StorageError::none) &&
                check("APP_DELETED_READ_REJECTED", readAbsent());
        }
        else if (ready && phase == Phase::restore && app_deleted && strcmp(line, "AGAIN") == 0)
        {
            check("ADVERTISE_AFTER_DELETE", advertise(Phase::after_delete));
        }
        else if (ready && strcmp(line, "STOP") == 0)
        {
            BLEDevice.end();
            ready = false;
            check("STOP", true);
        }
        else
        {
            check("COMMAND", false);
        }
        Serial.println("M34 END");
    }
}

void setup()
{
    Serial.begin(115200);
    SecurityConfig security;
    security.io_capability = SecurityIoCapability::no_input_output;
    security.minimum_level = SecurityLevel::encrypted;
    BLESecurity.onEvent(onSecurity);
    BLEDevice.onEventInfo(onGap);
    ready = NU54DK.storageBegin() == StorageError::none && BLESecurity.begin(security) &&
            BLEDevice.begin(name) && BLEAdvertising.clear() &&
            BLEAdvertising.addServiceUuid(BLEUuid(service_uuid));
}

void loop()
{
    BLEDevice.poll();
    BLESecurity.poll();
    const BLEConnectionHandle handle = BLEConnection.handle(BLELinkRole::peripheral);
    if (!link_reported && handle.valid() &&
        BLESecurity.currentLevel(handle) >= SecurityLevel::encrypted)
    {
        if (phase == Phase::seed && persistence_pending)
        {
            printLink("PAIRED", handle);
            link_reported = true;
        }
        else if (bond_verified && BLESecurity.bonded(handle))
        {
            printLink(phase == Phase::restore ? "RESTORED" : "RESTORED_AFTER_DELETE", handle);
            restored_once = true;
            link_reported = true;
        }
    }
    while (Serial.available() > 0)
    {
        const int incoming = Serial.read();
        if (incoming == '\n')
        {
            if (!overflow && line_length > 0U)
            {
                line[line_length] = '\0';
                handleLine();
            }
            line_length = 0U;
            overflow = false;
        }
        else if (incoming >= 0 && incoming != '\r' && !overflow)
        {
            if (line_length < sizeof(line) - 1U)
            {
                line[line_length++] = static_cast<char>(incoming);
            }
            else
            {
                overflow = true;
            }
        }
    }
    delay(5);
}

#endif
