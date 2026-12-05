/**
 * @file m34_psa_kmu.ino
 * @brief 전원 재인가 전후 KMU AES 키의 수명과 내보내기 정책을 확인합니다.
 * SPDX-License-Identifier: MIT
 */
#include <NUCODE_Crypto.h>
#include <string.h>

#if !defined(ARDUINO_LIBRARY_DISCOVERY_PHASE)
#include <cracen_psa_kmu.h>
#include <psa/crypto.h>
#endif

namespace
{
    using namespace nucode::crypto;
    constexpr uint8_t message[] = {0x53, 0x74, 0x61, 0x6e, 0x64, 0x61, 0x72, 0x64,
                                   0x4b, 0x4d, 0x55, 0x20, 0x48, 0x49, 0x4c, 0x21};
    constexpr uint8_t associated[] = {'K', 'M', 'U', 1};
    constexpr Bytes aad{associated, sizeof(associated)};
    constexpr size_t ciphertextSize = sizeof(message) + aesGcmTagSize;
    constexpr size_t frameSize = sizeof(AesGcmNonce) + ciphertextSize;
    constexpr char hexDigits[] = "0123456789ABCDEF";
    bool ready = false;
    bool createdThisBoot = false;
    char line[2 + frameSize * 2 + 1]{};
    size_t lineLength = 0;
    bool overflow = false;

    bool check(const char *name, bool passed)
    {
        Serial.print("M34 ");
        Serial.print(passed ? "PASS " : "FAIL ");
        Serial.println(name);
        return passed;
    }

    bool checkStatus(const char *name, Status actual, Status expected)
    {
        const bool passed = check(name, actual == expected);
        if (!passed)
        {
            Serial.print("M34 STATUS ");
            Serial.print(name);
            Serial.print(' ');
            Serial.println(static_cast<unsigned int>(actual));
        }
        return passed;
    }

    template <size_t size>
    void printHex(const uint8_t (&data)[size])
    {
        for (const uint8_t item : data)
        {
            Serial.write(hexDigits[item >> 4]);
            Serial.write(hexDigits[item & 15]);
        }
    }

    template <size_t size>
    bool parseHex(const char *source, uint8_t (&data)[size])
    {
        for (size_t i = 0; i < size; ++i)
        {
            const char *high = strchr(hexDigits, source[i * 2]);
            const char *low = strchr(hexDigits, source[i * 2 + 1]);
            if (high == nullptr || low == nullptr)
            {
                return false;
            }
            data[i] = static_cast<uint8_t>((high - hexDigits) * 16 + (low - hexDigits));
        }
        return true;
    }

    bool checkPolicy(KeyId key)
    {
        psa_key_attributes_t attributes = PSA_KEY_ATTRIBUTES_INIT;
        const auto status = psa_get_key_attributes(key, &attributes);
        const auto lifetime = psa_get_key_lifetime(&attributes);
        const auto usage = psa_get_key_usage_flags(&attributes);
        const bool matches = status == PSA_SUCCESS &&
                             PSA_KEY_LIFETIME_GET_LOCATION(lifetime) == PSA_KEY_LOCATION_CRACEN_KMU &&
                             PSA_KEY_LIFETIME_GET_PERSISTENCE(lifetime) == PSA_KEY_PERSISTENCE_DEFAULT &&
                             CRACEN_PSA_GET_KEY_USAGE_SCHEME(key) == CRACEN_KMU_KEY_USAGE_SCHEME_PROTECTED &&
                             (usage & (PSA_KEY_USAGE_EXPORT | PSA_KEY_USAGE_COPY)) == 0;
        psa_reset_key_attributes(&attributes);
        return matches;
    }

    bool checkExportRejected(KeyId key)
    {
        Aes128Key buffer{};
        size_t written = 0;
        const auto result = psa_export_key(key, buffer, sizeof(buffer), &written);
        // 오류가 나더라도 키 바이트를 출력하지 않으며 시험 버퍼를 지웁니다.
        for (volatile uint8_t &value : buffer)
        {
            value = 0;
        }
        return result == PSA_ERROR_NOT_PERMITTED && written == 0;
    }

    bool recoversMessage(KeyId key, const AesGcmNonce &nonce, const uint8_t (&ciphertext)[ciphertextSize])
    {
        uint8_t clear[sizeof(message)]{};
        size_t written = 0;
        return aes128GcmDecrypt(key, nonce, aad, {ciphertext, sizeof(ciphertext)}, clear,
                                sizeof(clear), written) == Status::ok &&
               written == sizeof(message) && memcmp(clear, message, sizeof(message)) == 0;
    }

    void seed()
    {
        KeyId key = invalidKey;
        if (!checkStatus("KMU_EMPTY_BEFORE_CREATE", openKmuAes128GcmKey(key), Status::invalidKey) ||
            !checkStatus("KMU_GENERATE", generateKmuAes128GcmKey(key), Status::ok))
        {
            return;
        }
        createdThisBoot = true;
        check("KMU_POLICY_BEFORE_POWER", checkPolicy(key));
        KeyId duplicate = invalidKey;
        check("KMU_DUPLICATE_REJECTED",
              generateKmuAes128GcmKey(duplicate) == Status::keyAlreadyExists && duplicate == invalidKey);
        check("KMU_EXPORT_REJECTED_BEFORE_POWER", checkExportRejected(key));
        AesGcmNonce nonce{};
        uint8_t ciphertext[ciphertextSize]{};
        size_t written = 0;
        if (check("KMU_ENCRYPT", randomBytes(nonce, sizeof(nonce)) == Status::ok &&
                  aes128GcmEncrypt(key, nonce, aad, {message, sizeof(message)}, ciphertext,
                                   sizeof(ciphertext), written) == Status::ok && written == ciphertextSize))
        {
            check("KMU_DECRYPT_BEFORE_POWER", recoversMessage(key, nonce, ciphertext));
            Serial.print("M34 FRAME ");
            printHex(nonce);
            printHex(ciphertext);
            Serial.println();
        }
    }

    void verifyAfterPower()
    {
        AesGcmNonce nonce{};
        uint8_t ciphertext[ciphertextSize]{};
        if (!check("KMU_FRESH_BOOT", !createdThisBoot) ||
            !check("KMU_FRAME_VALID", lineLength == 2 + frameSize * 2 &&
                   parseHex(line + 2, nonce) && parseHex(line + 2 + sizeof(nonce) * 2, ciphertext)))
        {
            return;
        }
        KeyId key = invalidKey;
        if (!checkStatus("KMU_REOPEN", openKmuAes128GcmKey(key), Status::ok))
        {
            return;
        }
        check("KMU_POLICY_AFTER_POWER", checkPolicy(key));
        if (!check("KMU_DECRYPT_AFTER_POWER", recoversMessage(key, nonce, ciphertext)))
        {
            return;
        }
        check("KMU_EXPORT_REJECTED_AFTER_POWER", checkExportRejected(key));
        const KeyId stale = key;
        if (!check("KMU_DESTROY", destroyKey(key) == Status::ok && key == invalidKey))
        {
            return;
        }
        checkStatus("KMU_REOPEN_DELETED_REJECTED", openKmuAes128GcmKey(key), Status::invalidKey);
        uint8_t output[sizeof(message)]{};
        size_t written = sizeof(output);
        check("KMU_DECRYPT_DELETED_REJECTED", aes128GcmDecrypt(stale, nonce, aad, {ciphertext, sizeof(ciphertext)},
               output, sizeof(output), written) == Status::invalidKey && written == 0);
        if (checkStatus("KMU_SLOT_REUSE", generateKmuAes128GcmKey(key), Status::ok))
        {
            check("KMU_OLD_CIPHERTEXT_REJECTED_ON_REUSE", aes128GcmDecrypt(key, nonce, aad,
                   {ciphertext, sizeof(ciphertext)}, output, sizeof(output), written) ==
                   Status::authenticationFailed && written == 0);
            check("KMU_SLOT_CLEANUP", destroyKey(key) == Status::ok &&
                  openKmuAes128GcmKey(key) == Status::invalidKey);
        }
    }

    void process()
    {
        if (strcmp(line, "READY") == 0)
        {
            check(createdThisBoot ? "KMU_ACTIVE_BOOT" : "KMU_READY", ready);
        }
        else if (ready && strcmp(line, "SEED") == 0)
        {
            seed();
        }
        else if (ready && strncmp(line, "V ", 2) == 0)
        {
            verifyAfterPower();
        }
        else
        {
            check("KMU_COMMAND", false);
        }
        Serial.println("M34 END");
    }
}

void setup()
{
    Serial.begin(115200);
    ready = nucode::crypto::begin() == nucode::crypto::Status::ok;
}

void loop()
{
    for (int value; (value = Serial.read()) >= 0;)
    {
        if (value == '\n')
        {
            if (!overflow && lineLength != 0)
            {
                line[lineLength] = '\0';
                process();
            }
            lineLength = 0;
            overflow = false;
        }
        else if (value != '\r' && !overflow)
        {
            if (lineLength >= sizeof(line) - 1)
            {
                overflow = true;
            }
            else
            {
                line[lineLength++] = static_cast<char>(value);
            }
        }
    }
    delay(1);
}
