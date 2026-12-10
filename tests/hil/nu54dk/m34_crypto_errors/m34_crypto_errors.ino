/**
 * @file m34_crypto_errors.ino
 * @brief PSA 오류가 Arduino API에서 숨겨지거나 다른 키 위치로 바뀌지 않는지 확인합니다.
 * SPDX-License-Identifier: MIT
 */
#include <NUCODE_Crypto.h>

#if !defined(ARDUINO_LIBRARY_DISCOVERY_PHASE)
#include <cracen_psa_kmu.h>
#include <psa/crypto.h>
#include <zephyr/kernel.h>

namespace
{
    using namespace nucode::crypto;
    k_tid_t testThread;
    bool failRandom = false;
    psa_status_t keyFailure = PSA_SUCCESS;
    unsigned int rngCalls = 0;
    unsigned int keyCalls = 0;
    unsigned int kmuCalls = 0;

    void check(const char *name, bool passed)
    {
        Serial.print(passed ? "M34E PASS " : "M34E FAIL ");
        Serial.println(name);
    }

    void checkInjectedKeyFailure(psa_status_t failure, Status expected, const char *label)
    {
        KeyId key = invalidKey;
        keyCalls = 0;
        kmuCalls = 0;
        keyFailure = failure;
        const auto status = generateKmuAes128GcmKey(key);
        keyFailure = PSA_SUCCESS;
        check(label, status == expected && key == invalidKey && keyCalls == 1 && kmuCalls == 1);
    }
}

extern "C" psa_status_t __real_psa_generate_random(uint8_t *output, size_t size);
extern "C" psa_status_t __real_psa_generate_key(const psa_key_attributes_t *attributes, mbedtls_svc_key_id_t *key);

extern "C" psa_status_t __wrap_psa_generate_random(uint8_t *output, size_t size)
{
    if (failRandom && k_current_get() == testThread)
    {
        if (size == 32)
        {
            ++rngCalls;
        }
        return PSA_ERROR_INSUFFICIENT_ENTROPY;
    }
    return __real_psa_generate_random(output, size);
}

extern "C" psa_status_t __wrap_psa_generate_key(const psa_key_attributes_t *attributes, mbedtls_svc_key_id_t *key)
{
    if (keyFailure != PSA_SUCCESS && k_current_get() == testThread)
    {
        ++keyCalls;
        if (PSA_KEY_LIFETIME_GET_LOCATION(psa_get_key_lifetime(attributes)) == PSA_KEY_LOCATION_CRACEN_KMU)
        {
            ++kmuCalls;
        }
        return keyFailure;
    }
    return __real_psa_generate_key(attributes, key);
}

void setup()
{
    Serial.begin(115200);
}

void loop()
{
    if (Serial.read() == 'T')
    {
        const bool initialized = begin() == Status::ok;
        check("PSA_INIT", initialized);
        if (initialized)
        {
            testThread = k_current_get();
            uint8_t bytes[32]{};
            rngCalls = 0;
            failRandom = true;
            const auto randomStatus = randomBytes(bytes, sizeof(bytes));
            failRandom = false;
            check("RNG_ENTROPY_FAILURE_PROPAGATED", randomStatus == Status::insufficientEntropy && rngCalls == 1);
            check("RNG_RECOVERY", randomBytes(bytes, sizeof(bytes)) == Status::ok);
            checkInjectedKeyFailure(PSA_ERROR_INSUFFICIENT_MEMORY, Status::insufficientMemory,
                                    "PSA_KEY_CAPACITY_NO_FALLBACK");
            checkInjectedKeyFailure(PSA_ERROR_INSUFFICIENT_STORAGE, Status::backendError,
                                    "PSA_STORAGE_CAPACITY_NO_FALLBACK");
            testThread = nullptr;
        }
        Serial.println("M34E END");
    }
    delay(1);
}
#endif
