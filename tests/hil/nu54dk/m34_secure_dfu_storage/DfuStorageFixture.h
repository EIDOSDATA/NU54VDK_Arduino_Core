/** @file @brief Secure BLE DFU 이미지 교체 전후의 EEPROM과 본딩을 대조합니다.
 * SPDX-License-Identifier: MIT
 */
#pragma once

#include <EEPROM.h>
#include <NUCODE_BLE_DFU.h>
#include <stdint.h>
#include <stdlib.h>
#include <string.h>
#include <zephyr/bluetooth/gatt.h>
#include <zephyr/settings/settings.h>
#include <zephyr/sys/crc.h>

namespace m34::dfu
{
    using namespace nucode::ble;
    constexpr char device_name[] = "NU54-M34-DFU";
    constexpr char digits[] = "0123456789abcdef";
    constexpr char marker[] = "m34-dfu-lesc";
    constexpr size_t test_bytes = 32U;
    constexpr size_t maximum_offset = EEPROMClass::maximum_size - test_bytes;
    inline struct bt_uuid_128 marker_service_uuid = BT_UUID_INIT_128(
        BT_UUID_128_ENCODE(0xfc93a761, 0xcafd, 0x480f, 0xb6a7, 0x8e4843156701ULL));
    inline struct bt_uuid_128 marker_value_uuid = BT_UUID_INIT_128(
        BT_UUID_128_ENCODE(0xfc93a761, 0xcafd, 0x480f, 0xb6a7, 0x8e4843156702ULL));
    inline bool baseline = false;
    inline bool ready = false;
    inline ssize_t initial_eeprom_record_length = -1;
    inline bool retention_checked = false;
    inline bool allow_pairing = false;
    inline uint32_t pairing_deadline = 0U;
    inline uint32_t numeric_value = 0U;
    inline BLEConnectionHandle pending_pairing{};
    inline BLEConnectionHandle verified_bond{};
    inline char command[96]{};
    inline size_t command_length = 0U;
    inline bool discarding = false;

    inline ssize_t readMarker(struct bt_conn *conn, const struct bt_gatt_attr *attr, void *buffer,
                             uint16_t length, uint16_t offset)
    {
        return bt_gatt_attr_read(conn, attr, buffer, length, offset, marker, sizeof(marker) - 1U);
    }

    BT_GATT_SERVICE_DEFINE(m34_dfu_marker, BT_GATT_PRIMARY_SERVICE(&marker_service_uuid.uuid),
                           BT_GATT_CHARACTERISTIC(&marker_value_uuid.uuid, BT_GATT_CHRC_READ,
                                                  BT_GATT_PERM_READ_LESC, readMarker, nullptr,
                                                  nullptr));

    inline bool check(const char *name, bool passed)
    {
        Serial.print(passed ? "M34 PASS " : "M34 FAIL ");
        Serial.println(name);
        return passed;
    }

    inline void status()
    {
        const auto version = BLESecureDfu.version();
        Serial.print("M34 IMAGE version=");
        Serial.print(static_cast<unsigned>(version.major));
        Serial.print('.');
        Serial.print(static_cast<unsigned>(version.minor));
        Serial.print('.');
        Serial.print(version.revision);
        Serial.print('+');
        Serial.print(version.build);
        Serial.print(" confirmed=");
        Serial.print(BLESecureDfu.confirmed() ? 1 : 0);
        Serial.print(" bonds=");
        Serial.println(BLESecurity.bondCount());
    }

    inline void printPeer(const PeerAddress &peer)
    {
        Serial.print("M34 PEER ");
        Serial.print(static_cast<unsigned>(peer.type));
        for (uint8_t byte : peer.value)
        {
            Serial.write(digits[byte >> 4U]);
            Serial.write(digits[byte & 15U]);
        }
        Serial.println();
    }

    inline bool verifiedSecureBond()
    {
        return verified_bond.valid() && verified_bond == BLEConnection.handle(BLELinkRole::peripheral) &&
               BLESecurity.bonded(verified_bond) &&
               BLESecurity.currentLevel(verified_bond) == SecurityLevel::secure_connections;
    }

    inline void recordVerifiedBond(const SecurityEventRecord &event)
    {
        if (event.level == SecurityLevel::secure_connections && event.bonded &&
            event.connection != verified_bond)
        {
            verified_bond = event.connection;
            check("BOND_VERIFIED_L4", true);
            printPeer(event.peer);
        }
    }

    inline void onSecurity(const SecurityEventRecord &event, void *)
    {
        switch (event.event)
        {
        case SecurityEvent::passkey_confirmation_requested:
            if (allow_pairing && baseline &&
                static_cast<int32_t>(pairing_deadline - millis()) > 0)
            {
                allow_pairing = false;
                pending_pairing = event.connection;
                numeric_value = event.passkey;
                Serial.print("M34 NUMERIC ");
                Serial.println(numeric_value);
            }
            else
            {
                static_cast<void>(BLESecurity.confirmPasskey(event.connection, false));
                check("UNEXPECTED_PAIRING", false);
            }
            break;
        case SecurityEvent::pairing_requested:
            static_cast<void>(BLESecurity.acceptPairing(event.connection, false));
            check("UNAUTHENTICATED_PAIRING", false);
            break;
        case SecurityEvent::paired:
            check("NEW_PAIRING", baseline && event.level == SecurityLevel::secure_connections &&
                                     event.bond_state == BondState::persistence_pending);
            printPeer(event.peer);
            break;
        case SecurityEvent::bond_verified:
            recordVerifiedBond(event);
            break;
        case SecurityEvent::security_changed:
            Serial.print("M34 SECURITY_LEVEL ");
            Serial.println(static_cast<unsigned>(event.level));
            recordVerifiedBond(event);
            break;
        case SecurityEvent::pairing_failed:
        case SecurityEvent::pairing_cancelled:
        case SecurityEvent::bond_metadata_rejected:
        case SecurityEvent::timeout:
        case SecurityEvent::error:
            Serial.print("M34 FAIL SECURITY_EVENT ");
            Serial.print(static_cast<unsigned>(event.event));
            Serial.print(" reason=");
            Serial.println(static_cast<unsigned>(event.reason));
            break;
        default:
            break;
        }
    }

    inline void onGap(const BLEEventInfo &event, void *)
    {
        if (event.event == BLEEvent::connected)
        {
            check("CONNECTED", true);
            if (!BLESecurity.requestSecurity(event.connection))
            {
                Serial.print("M34 SECURITY_REQUEST driver=");
                Serial.println(BLESecurity.lastDriverError());
            }
        }
        else if (event.event == BLEEvent::disconnected)
        {
            verified_bond = {};
            pending_pairing = {};
            Serial.print("M34 DISCONNECT reason=");
            Serial.println(static_cast<unsigned>(event.reason));
        }
        else if (event.event == BLEEvent::error)
        {
            Serial.print("M34 FAIL GAP_ERROR ");
            Serial.println(event.driver_error);
        }
    }

    inline bool decode(const char *text, uint8_t (&bytes)[test_bytes])
    {
        if (strlen(text) != 2U * sizeof(bytes))
        {
            return false;
        }
        for (size_t i = 0U; i < sizeof(bytes); ++i)
        {
            const char *high = strchr(digits, text[2U * i]);
            const char *low = strchr(digits, text[2U * i + 1U]);
            if (high == nullptr || low == nullptr)
            {
                return false;
            }
            bytes[i] = static_cast<uint8_t>((high - digits) * 16 + (low - digits));
        }
        return true;
    }

    inline bool matches(size_t offset, const uint8_t (&bytes)[test_bytes])
    {
        uint8_t observed[test_bytes]{};
        EEPROM.get(static_cast<int>(offset), observed);
        return EEPROM.lastError() == EEPROMError::none &&
               memcmp(bytes, observed, sizeof(observed)) == 0;
    }

    inline void printMirror(size_t offset)
    {
        uint32_t crc = 0U;
        for (int i = 0; i < EEPROM.length(); ++i)
        {
            const uint8_t byte = EEPROM.read(i);
            crc = crc32_ieee_update(crc, &byte, 1U);
        }
        Serial.print("M34 EEPROM offset=");
        Serial.print(offset);
        Serial.print(" mirror_crc32=");
        Serial.println(crc, HEX);
    }

    inline void seed(const char *data)
    {
        uint8_t bytes[test_bytes]{};
        if (!check("EEPROM_SEED_ALLOWED", baseline && BLESecureDfu.confirmed()) ||
            !check("EEPROM_FRAME_VALID", decode(data, bytes)))
        {
            return;
        }
        uint8_t blank[test_bytes];
        memset(blank, 0xff, sizeof(blank));
        for (int offset = static_cast<int>(maximum_offset); offset >= 0;
             offset -= static_cast<int>(test_bytes))
        {
            if (!matches(static_cast<size_t>(offset), blank))
            {
                continue;
            }
            EEPROM.put(offset, bytes);
            if (check("EEPROM_COMMITTED", EEPROM.lastError() == EEPROMError::none && EEPROM.commit()) &&
                check("EEPROM_READBACK", matches(static_cast<size_t>(offset), bytes)))
            {
                printMirror(static_cast<size_t>(offset));
            }
            return;
        }
        check("EEPROM_UNUSED_REGION", false);
    }

    inline void verify(const char *args)
    {
        char *end = nullptr;
        const auto offset = strtoul(args, &end, 10);
        uint8_t bytes[test_bytes]{};
        retention_checked = false;
        if (check("EEPROM_FRAME_VALID", end != args && *end == ' ' && offset <= maximum_offset &&
                                           decode(end + 1, bytes)))
        {
            retention_checked = check("EEPROM_PRESERVED", matches(offset, bytes));
            if (retention_checked)
            {
                printMirror(offset);
            }
        }
    }

    inline void handleCommand()
    {
        if (strcmp(command, "READY") == 0)
        {
            check("READY", ready);
            Serial.print("M34 EEPROM_STORED_LENGTH ");
            Serial.println(static_cast<long>(initial_eeprom_record_length));
            status();
        }
        else if (ready && strcmp(command, "ARM") == 0)
        {
            allow_pairing = baseline;
            pairing_deadline = millis() + 90000U;
            check("PAIRING_ARMED", allow_pairing);
        }
        else if (ready && strncmp(command, "PAIR ", 5U) == 0)
        {
            char *end = nullptr;
            const auto answer = strtoul(command + 5, &end, 10);
            if (check("NUMERIC_MATCH", baseline && pending_pairing.valid() &&
                                       strspn(command + 5, "0123456789") == 6U && *end == '\0' &&
                                       answer == numeric_value))
            {
                check("NUMERIC_ACCEPTED", BLESecurity.confirmPasskey(pending_pairing, true));
                pending_pairing = {};
            }
        }
        else if (ready && strcmp(command, "ADVERTISE") == 0)
        {
            check("ADVERTISE", BLEAdvertising.start());
        }
        else if (ready && strcmp(command, "CONFIRM") == 0)
        {
            check("CONFIRMED", (baseline || (retention_checked && verifiedSecureBond())) &&
                               BLESecureDfu.confirm());
            status();
        }
        else if (ready && strncmp(command, "SEED ", 5U) == 0)
        {
            seed(command + 5);
        }
        else if (ready && strncmp(command, "VERIFY ", 7U) == 0)
        {
            verify(command + 7);
        }
        else if (ready && strcmp(command, "STOP") == 0)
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

    inline void setup(bool seed_image)
    {
        Serial.begin(115200);
        baseline = seed_image;
        SecurityConfig security;
        security.minimum_level = SecurityLevel::secure_connections;
        security.io_capability = SecurityIoCapability::display_yes_no;
        security.response_timeout_ms = 90000U;
        BLESecurity.onEvent(onSecurity);
        BLEDevice.onEventInfo(onGap);
        const bool boot_ready = BLESecureDfu.begin();
        const bool eeprom_ready = EEPROM.begin(EEPROMClass::maximum_size);
        if (eeprom_ready)
        {
            initial_eeprom_record_length = settings_get_val_len("arduino/eeprom");
        }
        ready = boot_ready && eeprom_ready && BLESecurity.begin(security) && BLEDevice.begin(device_name) &&
                BLEAdvertising.clear() && BLEAdvertising.setScanResponseName(true) &&
                BLEAdvertising.addServiceUuid(BLESecureDfu.serviceUuid());
    }

    inline void poll()
    {
        BLEDevice.poll();
        BLESecurity.poll();
        for (int value; (value = Serial.read()) >= 0;)
        {
            if (value == '\n')
            {
                if (!discarding && command_length > 0U)
                {
                    command[command_length] = '\0';
                    handleCommand();
                }
                discarding = false;
                command_length = 0U;
            }
            else if (value != '\r' && !discarding)
            {
                if (command_length < sizeof(command) - 1U)
                {
                    command[command_length++] = static_cast<char>(value);
                }
                else
                {
                    discarding = true;
                }
            }
        }
        delay(5);
    }
}
