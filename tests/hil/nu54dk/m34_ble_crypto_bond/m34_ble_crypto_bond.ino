/**
 * @file m34_ble_crypto_bond.ino
 * @brief 저장된 BLE 본딩으로 연결한 동안 PSA 연산과 KMU 키 수명을 검증합니다.
 * SPDX-License-Identifier: MIT
 */

#include <NUCODE_BLE_Security.h>
#include <NUCODE_Crypto.h>

#if !defined(ARDUINO_LIBRARY_DISCOVERY_PHASE)

#include "CracenTrace.h"
#include "../m34_psa_kmu/KmuLifecycle.h"
#include <string.h>
#include <zephyr/bluetooth/gatt.h>

namespace
{
    using namespace nucode::ble;
    using namespace nucode::crypto;
    namespace kmu = m34::kmu;

    // 직전 본딩 시험에서 Mac이 발견한 서비스와 특성 UUID를 유지합니다.
    constexpr char device_name[] = "NU54-M34-Storage";
    constexpr char service_uuid[] = "e0aa5a9b-f412-41a5-8e71-6b34a4497201";
    constexpr char marker[] = "m34-link-ok";
    constexpr char hex_digits[] = "0123456789abcdef";
    struct bt_uuid_128 test_service = BT_UUID_INIT_128(
        BT_UUID_128_ENCODE(0xe0aa5a9b, 0xf412, 0x41a5, 0x8e71, 0x6b34a4497201ULL));
    struct bt_uuid_128 test_marker = BT_UUID_INIT_128(
        BT_UUID_128_ENCODE(0xe0aa5a9b, 0xf412, 0x41a5, 0x8e71, 0x6b34a4497202ULL));
    bool ready = false;
    BLEConnectionHandle verified_link{};
    char command[2 + kmu::frameSize * 2 + 1]{};
    size_t command_length = 0U;
    bool command_overflow = false;

    ssize_t readMarker(struct bt_conn *conn, const struct bt_gatt_attr *attr, void *output,
                       uint16_t length, uint16_t offset)
    {
        return bt_gatt_attr_read(conn, attr, output, length, offset, marker, sizeof(marker) - 1U);
    }

    BT_GATT_SERVICE_DEFINE(m34_crypto_service, BT_GATT_PRIMARY_SERVICE(&test_service.uuid),
                           BT_GATT_CHARACTERISTIC(&test_marker.uuid, BT_GATT_CHRC_READ,
                                                  BT_GATT_PERM_READ_ENCRYPT, readMarker, nullptr,
                                                  nullptr));

    template <size_t size>
    Bytes view(const uint8_t (&value)[size])
    {
        return {value, size};
    }

    bool check(const char *name, bool passed)
    {
        Serial.print(passed ? "M34 PASS " : "M34 FAIL ");
        Serial.println(name);
        return passed;
    }

    bool encryptedBond(BLEConnectionHandle handle)
    {
        return handle.valid() && handle == verified_link &&
               handle == BLEConnection.handle(BLELinkRole::peripheral) &&
               BLESecurity.bonded(handle) && BLESecurity.currentLevel(handle) >= SecurityLevel::encrypted;
    }

    bool rejectWithoutPlaintext(KeyId key, const AesGcmNonce &nonce, Bytes aad, Bytes ciphertext)
    {
        uint8_t output[17];
        memset(output, 0xa5, sizeof(output));
        const uint8_t zeros[16]{};
        size_t written = sizeof(output);
        return aes128GcmDecrypt(key, nonce, aad, ciphertext, output, sizeof(output), written) ==
                   Status::authenticationFailed &&
               written == 0U && memcmp(output, zeros, sizeof(zeros)) == 0 && output[16] == 0xa5U;
    }

    void testGcm()
    {
        const uint8_t message[16] = {1, 2, 3, 4, 5};
        const uint8_t aad[] = {6, 7, 8};
        const uint8_t changed_aad[] = {6, 7, 9};
        KeyId key = invalidKey;
        AesGcmNonce nonce{};
        if (!check("AES_KEY_GENERATED", generateAes128GcmKey(key) == Status::ok))
        {
            return;
        }
        uint8_t ciphertext[sizeof(message) + aesGcmTagSize]{};
        uint8_t plaintext[sizeof(message)]{};
        size_t written = 0U;
        if (check("AES_RANDOM_NONCE", randomBytes(nonce, sizeof(nonce)) == Status::ok) &&
            check("AES_ENCRYPT",
                  aes128GcmEncrypt(key, nonce, view(aad), view(message), ciphertext, sizeof(ciphertext),
                                   written) == Status::ok && written == sizeof(ciphertext)))
        {
            check("AES_DECRYPT", aes128GcmDecrypt(key, nonce, view(aad), view(ciphertext), plaintext,
                  sizeof(plaintext), written) == Status::ok && written == sizeof(plaintext) &&
                  memcmp(message, plaintext, sizeof(message)) == 0);
            ciphertext[0] ^= 1U;
            check("AES_CIPHERTEXT_REJECTED_NO_PLAINTEXT",
                  rejectWithoutPlaintext(key, nonce, view(aad), view(ciphertext)));
            ciphertext[0] ^= 1U;
            ciphertext[sizeof(ciphertext) - 1U] ^= 1U;
            check("AES_TAG_REJECTED_NO_PLAINTEXT",
                  rejectWithoutPlaintext(key, nonce, view(aad), view(ciphertext)));
            ciphertext[sizeof(ciphertext) - 1U] ^= 1U;
            check("AES_AAD_REJECTED_NO_PLAINTEXT",
                  rejectWithoutPlaintext(key, nonce, view(changed_aad), view(ciphertext)));
        }
        check("AES_KEY_DESTROYED", destroyKey(key) == Status::ok && key == invalidKey);
    }

    void testEcdsa()
    {
        const uint8_t message[] = {1, 3, 5, 7, 9};
        const uint8_t changed_message[] = {1, 3, 5, 7, 8};
        KeyId signer = invalidKey;
        KeyId verifier = invalidKey;
        EcdsaP256PublicKey public_key{};
        EcdsaP256Signature signature{};
        if (!check("ECDSA_KEY_GENERATED", generateEcdsaP256Key(signer) == Status::ok))
        {
            return;
        }
        if (check("ECDSA_SIGN", ecdsaP256Sign(signer, view(message), signature) == Status::ok) &&
            check("ECDSA_PUBLIC_KEY_EXPORT", exportEcdsaP256PublicKey(signer, public_key) == Status::ok &&
                  public_key[0] == 0x04U) &&
            check("ECDSA_PUBLIC_KEY_IMPORT", importEcdsaP256PublicKey(public_key, verifier) == Status::ok))
        {
            check("ECDSA_VERIFY", ecdsaP256Verify(verifier, view(message), signature) == Status::ok);
            check("ECDSA_MESSAGE_REJECTED",
                  ecdsaP256Verify(verifier, view(changed_message), signature) == Status::authenticationFailed);
            signature[sizeof(signature) - 1U] ^= 1U;
            check("ECDSA_SIGNATURE_REJECTED",
                  ecdsaP256Verify(verifier, view(message), signature) == Status::authenticationFailed);
            check("ECDSA_PUBLIC_KEY_DESTROYED", destroyKey(verifier) == Status::ok && verifier == invalidKey);
        }
        check("ECDSA_PRIVATE_KEY_DESTROYED", destroyKey(signer) == Status::ok && signer == invalidKey);
    }

    void reportTrace(const CracenResult counts[cracen_operation_count])
    {
        constexpr const char *names[] = {"GCM_ENCRYPT", "GCM_DECRYPT", "ECDSA_SIGN", "ECDSA_VERIFY"};
        constexpr unsigned int rejections[] = {0U, 3U, 0U, 2U};
        for (size_t i = 0U; i < cracen_operation_count; ++i)
        {
            Serial.print("M34 CRACEN ");
            Serial.print(names[i]);
            Serial.print(" ok=");
            Serial.print(counts[i].success);
            Serial.print(" invalid_signature=");
            Serial.print(counts[i].rejected);
            Serial.print(" other=");
            Serial.println(counts[i].other);
            check(names[i], counts[i].success == 1U && counts[i].rejected == rejections[i] &&
                                counts[i].other == 0U);
        }
    }

    void runCrypto()
    {
        const auto handle = verified_link;
        if (!check("BONDED_BEFORE_CRYPTO", encryptedBond(handle)) ||
            !check("CRYPTO_INIT", nucode::crypto::begin() == Status::ok))
        {
            return;
        }
        CracenResult counts[cracen_operation_count]{};
        m34CracenBegin();
        testGcm();
        if (check("SAME_BONDED_LINK_AFTER_AES", encryptedBond(handle)))
        {
            testEcdsa();
            check("SAME_BONDED_LINK_AFTER_ECDSA", encryptedBond(handle));
        }
        m34CracenEnd(counts);
        reportTrace(counts);
    }

    void runKmu(const char *line, size_t length)
    {
        const auto handle = verified_link;
        if (!check("BONDED_BEFORE_KMU", encryptedBond(handle)) ||
            !check("KMU_CRYPTO_INIT", nucode::crypto::begin() == Status::ok))
        {
            return;
        }
        if (line[0] == 'S')
        {
            kmu::seed();
        }
        else if (line[0] == 'V')
        {
            kmu::verifyAfterPower(line + 2, length - 2U);
        }
        else
        {
            KeyId key = invalidKey;
            check("KMU_SLOT_EMPTY_AFTER_RECONNECT",
                  openKmuAes128GcmKey(key) == Status::invalidKey && key == invalidKey);
        }
        check("SAME_BONDED_LINK_AFTER_KMU", encryptedBond(handle));
    }

    void onSecurity(const SecurityEventRecord &event, void *)
    {
        if (event.event == SecurityEvent::bond_verified)
        {
            verified_link = event.connection;
            Serial.print("M34 LINK VERIFIED level=");
            Serial.print(static_cast<unsigned int>(event.level));
            Serial.print(" bonds=");
            Serial.println(BLESecurity.bondCount());
            // 공개 원장에는 호스트가 원시 주소 대신 이 시험 peer의 해시를 기록합니다.
            Serial.print("M34 PEER ");
            Serial.print(static_cast<unsigned int>(event.peer.type));
            for (const uint8_t byte : event.peer.value)
            {
                Serial.write(hex_digits[byte >> 4U]);
                Serial.write(hex_digits[byte & 0x0fU]);
            }
            Serial.println();
        }
        else if (event.event == SecurityEvent::pairing_requested)
        {
            static_cast<void>(BLESecurity.acceptPairing(event.connection, false));
            check("UNEXPECTED_PAIRING", false);
        }
        else if (event.event == SecurityEvent::paired || event.event == SecurityEvent::pairing_failed ||
                 event.event == SecurityEvent::bond_metadata_rejected || event.event == SecurityEvent::error)
        {
            Serial.print("M34 FAIL SECURITY_EVENT ");
            Serial.print(static_cast<unsigned int>(event.event));
            Serial.print(" reason=");
            Serial.println(static_cast<unsigned int>(event.reason));
        }
    }

    void onGap(const BLEEventInfo &event, void *)
    {
        if (event.event == BLEEvent::connected)
        {
            check("LINK_CONNECTED", true);
            check("SECURITY_REQUESTED", BLESecurity.requestSecurity(event.connection));
        }
        else if (event.event == BLEEvent::disconnected)
        {
            verified_link = {};
            check("LINK_DISCONNECTED", true);
        }
    }

    void processCommand()
    {
        if (strcmp(command, "R") == 0)
        {
            check("READY", ready);
            Serial.print("M34 BONDS ");
            Serial.println(BLESecurity.bondCount());
        }
        else if (strcmp(command, "A") == 0)
        {
            check("ADVERTISE_EXISTING_BOND", ready && BLEAdvertising.start());
        }
        else if (strcmp(command, "T") == 0)
        {
            runCrypto();
        }
        else if (strcmp(command, "S") == 0 || strcmp(command, "E") == 0 ||
                 strncmp(command, "V ", 2U) == 0)
        {
            runKmu(command, command_length);
        }
        else if (strcmp(command, "X") == 0)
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
    BLESecurity.onEvent(onSecurity);
    BLEDevice.onEventInfo(onGap);
    ready = BLESecurity.begin(security) && BLEDevice.begin(device_name) && BLEAdvertising.clear() &&
            BLEAdvertising.addServiceUuid(BLEUuid(service_uuid));
}

void loop()
{
    BLEDevice.poll();
    BLESecurity.poll();
    for (int value; (value = Serial.read()) >= 0;)
    {
        if (value == '\n')
        {
            if (!command_overflow && command_length > 0U)
            {
                command[command_length] = '\0';
                processCommand();
            }
            command_length = 0U;
            command_overflow = false;
        }
        else if (value != '\r' && !command_overflow)
        {
            if (command_length < sizeof(command) - 1U)
            {
                command[command_length++] = static_cast<char>(value);
            }
            else
            {
                command_overflow = true;
            }
        }
    }
    delay(5);
}

#endif
