/**
 * @file m34_psa_volatile.ino
 * @brief 두 부팅에 걸쳐 PSA 난수와 임시 키 수명을 확인하는 실기 시험입니다.
 * SPDX-License-Identifier: MIT
 */
#include <NUCODE_Crypto.h>
#include <string.h>

namespace
{
    using namespace nucode::crypto;
    constexpr uint8_t message[] = {1, 3, 5, 7};
    constexpr uint8_t changedMessage[] = {1, 3, 5, 8};
    bool ready = false;
    bool started = false;
    char command[24]{};
    size_t commandLength = 0;
    bool overflow = false;

    /** @brief 시험 결과만 전송합니다. 난수, 키와 태그의 원본은 출력하지 않습니다. */
    bool check(const char *name, bool passed)
    {
        Serial.print("M34 ");
        Serial.print(passed ? "PASS " : "FAIL ");
        Serial.println(name);
        return passed;
    }

    /** @brief 태그가 달라져야 할 입력과 같아야 할 입력을 함께 검증합니다. */
    bool checkKeyUse(KeyId key)
    {
        HmacSha256Tag first{}, repeat{}, changed{};
        return hmacSha256(key, message, sizeof(message), first) == Status::ok &&
               hmacSha256(key, message, sizeof(message), repeat) == Status::ok &&
               hmacSha256(key, changedMessage, sizeof(changedMessage), changed) == Status::ok &&
               memcmp(first, repeat, sizeof(first)) == 0 && memcmp(first, changed, sizeof(first)) != 0;
    }

    /** @brief 한 키는 삭제하고 다른 키는 전원 차단 시험을 위해 살아 있는 상태로 둡니다. */
    void runLiveChecks()
    {
        started = true;
        uint8_t first[32]{}, second[32]{};
        if (!check("RANDOM", randomBytes(first, sizeof(first)) == Status::ok &&
                                randomBytes(second, sizeof(second)) == Status::ok &&
                                memcmp(first, second, sizeof(first)) != 0))
        {
            return;
        }

        KeyId deletedKey = invalidKey;
        if (!check("GENERATE", generateHmacSha256Key(deletedKey) == Status::ok && deletedKey != invalidKey))
        {
            return;
        }
        const bool used = check("USE", checkKeyUse(deletedKey));
        const KeyId stale = deletedKey;
        const bool destroyed = check("DESTROY", destroyKey(deletedKey) == Status::ok && deletedKey == invalidKey);
        HmacSha256Tag tag{};
        HmacSha256Tag sentinel{};
        memset(tag, 0xa5, sizeof(tag));
        memset(sentinel, 0xa5, sizeof(sentinel));
        if (!used || !destroyed ||
            !check("DELETED_REJECTED", hmacSha256(stale, message, sizeof(message), tag) == Status::invalidKey &&
                                         memcmp(tag, sentinel, sizeof(tag)) == 0))
        {
            return;
        }

        KeyId retained = invalidKey;
        if (check("LIVE_BEFORE_POWER_CYCLE", generateHmacSha256Key(retained) == Status::ok &&
                                             checkKeyUse(retained)))
        {
            Serial.print("M34 LIVE_ID ");
            Serial.println(retained, HEX);
        }
    }

    /** @brief 새 부팅에서 키를 생성하기 전, 이전 부팅의 식별자를 사용해 봅니다. */
    void checkPreviousBoot(const char *digits)
    {
        KeyId key = invalidKey;
        const size_t length = strlen(digits);
        if (started || length == 0 || length > 8)
        {
            check("CHECK_BEFORE_CREATE", false);
            return;
        }
        for (size_t i = 0; i < length; ++i)
        {
            const char digit = digits[i];
            if (digit >= '0' && digit <= '9')
            {
                key = (key << 4) | static_cast<KeyId>(digit - '0');
            }
            else if (digit >= 'A' && digit <= 'F')
            {
                key = (key << 4) | static_cast<KeyId>(digit - 'A' + 10);
            }
            else
            {
                check("CHECK_BEFORE_CREATE", false);
                return;
            }
        }

        HmacSha256Tag tag{};
        HmacSha256Tag sentinel{};
        memset(tag, 0xa5, sizeof(tag));
        memset(sentinel, 0xa5, sizeof(sentinel));
        check("POWER_CYCLE_REJECTED", key != invalidKey &&
                                      hmacSha256(key, message, sizeof(message), tag) == Status::invalidKey &&
                                      memcmp(tag, sentinel, sizeof(tag)) == 0);
    }

    void processCommand()
    {
        if (strcmp(command, "READY") == 0)
        {
            check(started ? "PSA_ACTIVE" : "PSA_FRESH", ready);
        }
        else if (ready && !started && strcmp(command, "RUN") == 0)
        {
            runLiveChecks();
        }
        else if (ready && strncmp(command, "CHECK ", 6) == 0)
        {
            checkPreviousBoot(command + 6);
        }
        else
        {
            check("COMMAND", false);
        }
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
            if (!overflow && commandLength != 0)
            {
                command[commandLength] = '\0';
                processCommand();
            }
            commandLength = 0;
            overflow = false;
        }
        else if (value != '\r' && !overflow)
        {
            if (commandLength >= sizeof(command) - 1)
            {
                overflow = true;
            }
            else
            {
                command[commandLength++] = static_cast<char>(value);
            }
        }
    }
    delay(1);
}
