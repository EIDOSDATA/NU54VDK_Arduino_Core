/**
 * @file m34_standard_storage.ino
 * @brief Settings/ZMS 앱 값 쓰기·읽기·전원 재인가·삭제를 검증합니다.
 * SPDX-License-Identifier: MIT
 */

#include <NUCODE_NU54DK.h>
#include <string.h>

namespace
{
    using nucode::nu54dk::Error;

    constexpr char value_key[] = "hil.m34-storage.value";
    // 두 번째 키는 길이 상한과 다른 키의 삭제로부터 독립적인지 확인합니다.
    constexpr char neighbor_key[] = "hil.m34-storage.neighbor-01234567890123456789012";
    static_assert(sizeof(neighbor_key) - 1U == 48U);
    constexpr size_t tag_length = 32U;
    constexpr size_t payload_length = 256U;
    constexpr uint8_t sentinel = 0xA5;

    bool rejected_before_begin = false;
    bool ready = false;
    bool seeded_this_boot = false;
    char line[sizeof("VERIFY ") + tag_length]{};
    size_t line_length = 0U;
    bool overflow = false;

    bool check(const char *name, bool passed)
    {
        Serial.print(passed ? "M34 PASS " : "M34 FAIL ");
        Serial.println(name);
        return passed;
    }

    bool readAbsent(const char *key, Error expected)
    {
        uint8_t byte = sentinel;
        size_t length = 1U;
        return NU54DK.storageGet(key, &byte, sizeof(byte), length) == expected &&
               length == 0U && byte == sentinel;
    }

    bool readMatches(const char *key, const void *expected, size_t length)
    {
        uint8_t stored[payload_length]{};
        size_t actual = 0U;
        return NU54DK.storageGet(key, stored, length, actual) == Error::none &&
               actual == length && memcmp(stored, expected, length) == 0;
    }

    bool rejectsShortBuffer()
    {
        uint8_t byte = sentinel;
        size_t actual = 0U;
        return NU54DK.storageGet(value_key, &byte, sizeof(byte), actual) == Error::buffer_too_small &&
               actual == payload_length && byte == sentinel;
    }

    void makePayload(const char *tag, uint8_t (&payload)[payload_length])
    {
        for (size_t i = 0U; i < sizeof(payload); ++i)
        {
            payload[i] = static_cast<uint8_t>(static_cast<uint8_t>(tag[i % tag_length]) + i);
        }
    }

    void seed(const char *tag)
    {
        uint8_t payload[payload_length]{};
        makePayload(tag, payload);
        const uint8_t short_value[] = {0x00, 0xFF, 0x5A};

        if (!check("STORAGE_PRE_INIT_REJECTED", rejected_before_begin) ||
            !check("STORAGE_REPEAT_INIT", NU54DK.storageBegin() == Error::none) ||
            !check("STORAGE_VALUE_ABSENT", readAbsent(value_key, Error::not_found)) ||
            !check("STORAGE_NEIGHBOR_ABSENT", readAbsent(neighbor_key, Error::not_found)) ||
            !check("STORAGE_INVALID_KEY", readAbsent("hil/m34-storage", Error::invalid_argument)) ||
            !check("STORAGE_EMPTY_WRITE_REJECTED",
                   NU54DK.storagePut(value_key, payload, 0U) == Error::invalid_argument) ||
            !check("STORAGE_OVERSIZE_WRITE_REJECTED",
                   NU54DK.storagePut(value_key, payload, sizeof(payload) + 1U) == Error::invalid_argument) ||
            !check("STORAGE_WRITE", NU54DK.storagePut(value_key, short_value, sizeof(short_value)) == Error::none) ||
            !check("STORAGE_READ", readMatches(value_key, short_value, sizeof(short_value))) ||
            !check("STORAGE_OVERWRITE", NU54DK.storagePut(value_key, payload, sizeof(payload)) == Error::none) ||
            !check("STORAGE_READ_OVERWRITTEN", readMatches(value_key, payload, sizeof(payload))) ||
            !check("STORAGE_SHORT_BUFFER", rejectsShortBuffer()) ||
            !check("STORAGE_NEIGHBOR_WRITE", NU54DK.storagePut(neighbor_key, tag, tag_length) == Error::none) ||
            !check("STORAGE_NEIGHBOR_READ", readMatches(neighbor_key, tag, tag_length)))
        {
            return;
        }
        seeded_this_boot = true;
    }

    void verify(const char *tag)
    {
        uint8_t payload[payload_length]{};
        makePayload(tag, payload);
        if (!check("STORAGE_FRESH_BOOT", !seeded_this_boot) ||
            !check("STORAGE_READ_AFTER_POWER", readMatches(value_key, payload, sizeof(payload))) ||
            !check("STORAGE_NEIGHBOR_AFTER_POWER", readMatches(neighbor_key, tag, tag_length)) ||
            !check("STORAGE_DELETE", NU54DK.storageRemove(value_key) == Error::none) ||
            !check("STORAGE_DELETED_READ_REJECTED", readAbsent(value_key, Error::not_found)) ||
            !check("STORAGE_DELETE_IDEMPOTENT", NU54DK.storageRemove(value_key) == Error::none) ||
            !check("STORAGE_NEIGHBOR_UNCHANGED", readMatches(neighbor_key, tag, tag_length)) ||
            !check("STORAGE_NEIGHBOR_DELETE", NU54DK.storageRemove(neighbor_key) == Error::none))
        {
            return;
        }
        check("STORAGE_CLEANUP", readAbsent(neighbor_key, Error::not_found) &&
                                     readAbsent(value_key, Error::not_found));
    }

    bool validTag(const char *tag)
    {
        if (strlen(tag) != tag_length)
        {
            return false;
        }
        for (size_t i = 0U; i < tag_length; ++i)
        {
            const char digit = tag[i];
            if (!((digit >= '0' && digit <= '9') || (digit >= 'a' && digit <= 'f')))
            {
                return false;
            }
        }
        return true;
    }

    void handleLine()
    {
        if (strcmp(line, "READY") == 0)
        {
            check("STORAGE_READY", ready);
        }
        else if (ready && strncmp(line, "SEED ", 5U) == 0 && validTag(line + 5U))
        {
            seed(line + 5U);
        }
        else if (ready && strncmp(line, "VERIFY ", 7U) == 0 && validTag(line + 7U))
        {
            verify(line + 7U);
        }
        else
        {
            check("STORAGE_COMMAND", false);
        }
        Serial.println("M34 END");
    }
}

void setup()
{
    Serial.begin(115200);
    rejected_before_begin = readAbsent(value_key, Error::not_started);
    ready = NU54DK.storageBegin() == Error::none;
}

void loop()
{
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
