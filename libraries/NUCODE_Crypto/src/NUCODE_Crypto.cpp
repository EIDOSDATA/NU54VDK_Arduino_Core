/**
 * @file NUCODE_Crypto.cpp
 * @brief 키 원본을 노출하지 않는 PSA Crypto 어댑터입니다.
 * SPDX-License-Identifier: MIT
 */
#include "NUCODE_Crypto.h"

#if !defined(ARDUINO_LIBRARY_DISCOVERY_PHASE)

#include <psa/crypto.h>
#include <string.h>

namespace nucode::crypto
{
    namespace
    {
        constexpr psa_algorithm_t hmacAlgorithm = PSA_ALG_HMAC(PSA_ALG_SHA_256);

        /** @brief 지원하는 PSA 오류를 Arduino API의 결과로 변환합니다. */
        Status translateStatus(psa_status_t status)
        {
            switch (status)
            {
                case PSA_SUCCESS: return Status::ok;
                case PSA_ERROR_INVALID_ARGUMENT: return Status::invalidArgument;
                case PSA_ERROR_INVALID_HANDLE: return Status::invalidKey;
                case PSA_ERROR_BAD_STATE: return Status::notInitialized;
                case PSA_ERROR_NOT_PERMITTED: return Status::notPermitted;
                case PSA_ERROR_NOT_SUPPORTED: return Status::notSupported;
                case PSA_ERROR_INSUFFICIENT_MEMORY: return Status::insufficientMemory;
                case PSA_ERROR_INSUFFICIENT_ENTROPY: return Status::insufficientEntropy;
                default: return Status::backendError;
            }
        }

        /** @brief 다른 수명이나 정책의 PSA 키를 이 API에서 사용하거나 지우지 못하게 합니다. */
        Status checkHmacKey(KeyId key)
        {
            if (key == invalidKey)
            {
                return Status::invalidKey;
            }
            psa_key_attributes_t attributes = PSA_KEY_ATTRIBUTES_INIT;
            const auto status = psa_get_key_attributes(key, &attributes);
            const bool matches = status == PSA_SUCCESS &&
                                 psa_get_key_lifetime(&attributes) == PSA_KEY_LIFETIME_VOLATILE &&
                                 psa_get_key_type(&attributes) == PSA_KEY_TYPE_HMAC &&
                                 psa_get_key_bits(&attributes) == 256 &&
                                 psa_get_key_algorithm(&attributes) == hmacAlgorithm &&
                                 (psa_get_key_usage_flags(&attributes) &
                                  (PSA_KEY_USAGE_SIGN_MESSAGE | PSA_KEY_USAGE_EXPORT)) == PSA_KEY_USAGE_SIGN_MESSAGE;
            psa_reset_key_attributes(&attributes);
            if (status != PSA_SUCCESS)
            {
                return translateStatus(status);
            }
            return matches ? Status::ok : Status::invalidKey;
        }
    }

    Status begin()
    {
        return translateStatus(psa_crypto_init());
    }

    Status randomBytes(uint8_t *output, size_t size)
    {
        if (output == nullptr || size == 0)
        {
            return Status::invalidArgument;
        }
        return translateStatus(psa_generate_random(output, size));
    }

    Status generateHmacSha256Key(KeyId &key)
    {
        if (key != invalidKey)
        {
            return Status::invalidArgument;
        }

        psa_key_attributes_t attributes = PSA_KEY_ATTRIBUTES_INIT;
        psa_set_key_type(&attributes, PSA_KEY_TYPE_HMAC);
        psa_set_key_bits(&attributes, 256);
        psa_set_key_algorithm(&attributes, hmacAlgorithm);
        psa_set_key_lifetime(&attributes, PSA_KEY_LIFETIME_VOLATILE);
        psa_set_key_usage_flags(&attributes, PSA_KEY_USAGE_SIGN_MESSAGE);

        KeyId generated = invalidKey;
        const auto status = psa_generate_key(&attributes, &generated);
        psa_reset_key_attributes(&attributes);
        if (status == PSA_SUCCESS)
        {
            key = generated;
        }
        return translateStatus(status);
    }

    Status hmacSha256(KeyId key, const uint8_t *message, size_t size, HmacSha256Tag &tag)
    {
        if (message == nullptr && size != 0)
        {
            return Status::invalidArgument;
        }
        const auto keyStatus = checkHmacKey(key);
        if (keyStatus != Status::ok)
        {
            return keyStatus;
        }

        HmacSha256Tag candidate{};
        size_t length = 0;
        const auto status = psa_mac_compute(key, hmacAlgorithm, message, size, candidate,
                                            sizeof(candidate), &length);
        if (status != PSA_SUCCESS)
        {
            return translateStatus(status);
        }
        if (length != sizeof(candidate))
        {
            return Status::backendError;
        }
        memcpy(tag, candidate, sizeof(tag));
        return Status::ok;
    }

    Status destroyKey(KeyId &key)
    {
        const auto keyStatus = checkHmacKey(key);
        if (keyStatus != Status::ok)
        {
            return keyStatus;
        }

        const auto status = psa_destroy_key(key);
        if (status == PSA_SUCCESS)
        {
            key = invalidKey;
        }
        return translateStatus(status);
    }
}

#endif
