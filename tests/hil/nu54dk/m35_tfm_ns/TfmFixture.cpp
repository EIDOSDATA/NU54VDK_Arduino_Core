/**
 * @file TfmFixture.cpp
 * @brief Nordic DK의 TF-M 키 정책과 Non-secure 장애 복구를 실기로 검증합니다.
 * SPDX-License-Identifier: MIT
 */

#include <Arduino.h>
#include "TfmFixture.h"

#if !defined(ARDUINO_LIBRARY_DISCOVERY_PHASE)
#include <psa/crypto.h>
#include <zephyr/kernel.h>

#include <stdlib.h>
#include <string.h>

namespace
{
constexpr psa_algorithm_t Hmac = PSA_ALG_HMAC(PSA_ALG_SHA_256);
constexpr uint8_t Message[] = {'N', 'U', '5', '4', 'D', 'K'};
psa_key_id_t activeKey = PSA_KEY_ID_NULL;
char command[32] = {};
size_t commandLength = 0;

void report(const char *name, psa_status_t status)
{
    Serial.print("M35 ");
    Serial.print(name);
    Serial.print(" ");
    Serial.println(static_cast<long>(status));
}

psa_status_t createHmac(psa_key_usage_t usage, psa_key_id_t &key)
{
    psa_key_attributes_t attributes = PSA_KEY_ATTRIBUTES_INIT;
    psa_set_key_type(&attributes, PSA_KEY_TYPE_HMAC);
    psa_set_key_bits(&attributes, 256);
    psa_set_key_algorithm(&attributes, Hmac);
    psa_set_key_usage_flags(&attributes, usage);
    const psa_status_t status = psa_generate_key(&attributes, &key);
    psa_reset_key_attributes(&attributes);
    return status;
}

void checkPolicy()
{
    if (activeKey != PSA_KEY_ID_NULL)
    {
        report("ACTIVE_KEY_ALREADY_EXISTS", PSA_ERROR_BAD_STATE);
        return;
    }

    const psa_status_t generated =
        createHmac(PSA_KEY_USAGE_SIGN_MESSAGE | PSA_KEY_USAGE_VERIFY_MESSAGE, activeKey);
    report("KEY_CREATE", generated);
    if (generated != PSA_SUCCESS)
    {
        return;
    }

    uint8_t tag[PSA_MAC_LENGTH(PSA_KEY_TYPE_HMAC, 256, Hmac)] = {};
    size_t used = 0;
    const psa_status_t status = psa_mac_compute(activeKey, Hmac, Message, sizeof(Message),
                                               tag, sizeof(tag), &used);
    report("HMAC_COMPUTE", status);
    report("HMAC_VERIFY", status == PSA_SUCCESS && used == sizeof(tag)
                              ? psa_mac_verify(activeKey, Hmac, Message, sizeof(Message), tag, used)
                              : PSA_ERROR_BAD_STATE);

    uint8_t rawKey[32] = {};
    size_t exported = 0;
    report("KEY_EXPORT", psa_export_key(activeKey, rawKey, sizeof(rawKey), &exported));

    psa_key_id_t verifyOnly = PSA_KEY_ID_NULL;
    const psa_status_t restricted = createHmac(PSA_KEY_USAGE_VERIFY_MESSAGE, verifyOnly);
    report("VERIFY_ONLY_CREATE", restricted);
    if (restricted != PSA_SUCCESS)
    {
        return;
    }
    report("VERIFY_ONLY_SIGN", psa_mac_compute(verifyOnly, Hmac, Message, sizeof(Message),
                                             tag, sizeof(tag), &used));
    report("VERIFY_ONLY_DESTROY", psa_destroy_key(verifyOnly));

    Serial.print("M35 ACTIVE_HANDLE ");
    Serial.println(static_cast<unsigned long>(activeKey));
}

void handleCommand()
{
    if (strcmp(command, "CHECK") == 0)
    {
        checkPolicy();
    }
    else if (strncmp(command, "STALE ", 6) == 0 && activeKey == PSA_KEY_ID_NULL)
    {
        char *end = nullptr;
        const unsigned long previous = strtoul(command + 6, &end, 10);
        if (previous != 0 && end != command + 6 && *end == '\0')
        {
            psa_key_attributes_t attributes = PSA_KEY_ATTRIBUTES_INIT;
            report("STALE_HANDLE",
                   psa_get_key_attributes(static_cast<psa_key_id_t>(previous), &attributes));
            psa_reset_key_attributes(&attributes);
        }
    }
    else if (strcmp(command, "FAULT") == 0 && activeKey != PSA_KEY_ID_NULL)
    {
        Serial.println("M35 NS_PANIC");
        delay(40);
        k_panic();
    }
    else if (strcmp(command, "CLEANUP") == 0 && activeKey != PSA_KEY_ID_NULL)
    {
        report("ACTIVE_DESTROY", psa_destroy_key(activeKey));
        activeKey = PSA_KEY_ID_NULL;
    }
}
} // namespace

void beginTfmFixture()
{
    Serial.begin(115200);
    report("PSA_INIT", psa_crypto_init());
    uint8_t nonce[16] = {};
    const psa_status_t status = psa_generate_random(nonce, sizeof(nonce));
    report("PSA_RANDOM", status);
    if (status == PSA_SUCCESS)
    {
        constexpr char Hex[] = "0123456789abcdef";
        Serial.print("M35 BOOT_CHALLENGE ");
        for (const uint8_t byte : nonce)
        {
            Serial.print(Hex[byte >> 4]);
            Serial.print(Hex[byte & 15]);
        }
        Serial.println();
    }
    Serial.println("M35 READY");
}

void pollTfmFixture()
{
    while (Serial.available())
    {
        const int byte = Serial.read();
        if (byte == '\n')
        {
            if (commandLength < sizeof(command))
            {
                command[commandLength] = '\0';
                handleCommand();
            }
            commandLength = 0;
        }
        else if (byte != '\r' && commandLength < sizeof(command))
        {
            command[commandLength++] = static_cast<char>(byte);
        }
    }
    delay(1);
}

#endif
