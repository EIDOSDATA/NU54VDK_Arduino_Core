/**
 * @file NUCODE_Crypto.cpp
 * @brief 키 원본을 노출하지 않는 PSA Crypto 어댑터입니다.
 * SPDX-License-Identifier: MIT
 */
#include "NUCODE_Crypto.h"

#if !defined(ARDUINO_LIBRARY_DISCOVERY_PHASE)

#include <cracen_psa_kmu.h>
#include <psa/crypto.h>
#include <string.h>

namespace nucode::crypto
{
    namespace
    {
        constexpr psa_algorithm_t hmacAlgorithm = PSA_ALG_HMAC(PSA_ALG_SHA_256);
        constexpr psa_algorithm_t ecdsaAlgorithm = PSA_ALG_ECDSA(PSA_ALG_SHA_256);
        constexpr auto p256Family = PSA_ECC_FAMILY_SECP_R1;

        // NCS 3.4.2의 앱 슬롯 0–179에서 이 라이브러리용 슬롯 하나를 지정합니다.
        constexpr unsigned int kmuAppSlot = 128;
        constexpr KeyId kmuGcmId =
            PSA_KEY_ID_FROM_CRACEN_KMU_SLOT(CRACEN_KMU_KEY_USAGE_SCHEME_PROTECTED, kmuAppSlot);

        struct KeyPolicy
        {
            psa_key_type_t type;
            size_t bits;
            psa_algorithm_t algorithm;
            psa_key_usage_t usage;
            psa_key_lifetime_t lifetime = PSA_KEY_LIFETIME_VOLATILE;
            KeyId id = invalidKey;
            psa_algorithm_t readbackAlgorithm = 0;
        };

        constexpr KeyPolicy hmacKey{PSA_KEY_TYPE_HMAC, 256, hmacAlgorithm, PSA_KEY_USAGE_SIGN_MESSAGE};
        constexpr KeyPolicy gcmKey{PSA_KEY_TYPE_AES, 128, PSA_ALG_GCM, PSA_KEY_USAGE_ENCRYPT | PSA_KEY_USAGE_DECRYPT};
        constexpr KeyPolicy kmuGcmKey{
            PSA_KEY_TYPE_AES,
            128,
            PSA_ALG_GCM,
            PSA_KEY_USAGE_ENCRYPT | PSA_KEY_USAGE_DECRYPT,
            PSA_KEY_LIFETIME_FROM_PERSISTENCE_AND_LOCATION(PSA_KEY_PERSISTENCE_DEFAULT, PSA_KEY_LOCATION_CRACEN_KMU),
            kmuGcmId,
            // SDK는 KMU에서 GCM 메타데이터를 다시 읽을 때 태그 길이 범위를 구성합니다.
            PSA_ALG_AEAD_WITH_AT_LEAST_THIS_LENGTH_TAG(PSA_ALG_GCM, 4),
        };
        constexpr KeyPolicy ecdsaKeyPair{PSA_KEY_TYPE_ECC_KEY_PAIR(p256Family), 256, ecdsaAlgorithm,
                                         PSA_KEY_USAGE_SIGN_MESSAGE | PSA_KEY_USAGE_VERIFY_MESSAGE};
        constexpr KeyPolicy ecdsaPublicKey{PSA_KEY_TYPE_ECC_PUBLIC_KEY(p256Family), 256, ecdsaAlgorithm,
                                           PSA_KEY_USAGE_VERIFY_MESSAGE};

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
                case PSA_ERROR_INVALID_SIGNATURE: return Status::authenticationFailed;
                case PSA_ERROR_BUFFER_TOO_SMALL: return Status::bufferTooSmall;
                case PSA_ERROR_ALREADY_EXISTS: return Status::keyAlreadyExists;
                default: return Status::backendError;
            }
        }

        bool validBytes(Bytes input)
        {
            return input.data != nullptr || input.size == 0;
        }

        /** @brief 보존 기간, 알고리즘과 내보내기 권한이 일치하는 키만 허용합니다. */
        bool matchesPolicy(const psa_key_attributes_t &attributes, const KeyPolicy &policy)
        {
            const auto algorithm = psa_get_key_algorithm(&attributes);
            return psa_get_key_lifetime(&attributes) == policy.lifetime &&
                   (policy.id == invalidKey || psa_get_key_id(&attributes) == policy.id) &&
                   psa_get_key_type(&attributes) == policy.type &&
                   psa_get_key_bits(&attributes) == policy.bits &&
                   (algorithm == policy.algorithm || (policy.readbackAlgorithm != 0 && algorithm == policy.readbackAlgorithm)) &&
                   (psa_get_key_usage_flags(&attributes) & (policy.usage | PSA_KEY_USAGE_EXPORT)) == policy.usage &&
                   (policy.id == invalidKey || (psa_get_key_usage_flags(&attributes) & PSA_KEY_USAGE_COPY) == 0);
        }

        bool matchesManagedPolicy(const psa_key_attributes_t &attributes)
        {
            return matchesPolicy(attributes, hmacKey) || matchesPolicy(attributes, gcmKey) ||
                   matchesPolicy(attributes, ecdsaKeyPair) || matchesPolicy(attributes, ecdsaPublicKey) ||
                   matchesPolicy(attributes, kmuGcmKey);
        }

        /** @brief 사용할 키 종류를 확인합니다. 삭제에는 관리 범위의 모든 키 종류를 허용합니다. */
        Status checkKey(KeyId key, const KeyPolicy *policy, const KeyPolicy *alternative = nullptr)
        {
            if (key == invalidKey)
            {
                return Status::invalidKey;
            }
            psa_key_attributes_t attributes = PSA_KEY_ATTRIBUTES_INIT;
            const auto result = psa_get_key_attributes(key, &attributes);
            bool matches = false;
            if (result == PSA_SUCCESS)
            {
                matches = policy == nullptr ? matchesManagedPolicy(attributes) : matchesPolicy(attributes, *policy);
                matches = matches || (alternative != nullptr && matchesPolicy(attributes, *alternative));
            }
            psa_reset_key_attributes(&attributes);
            if (result != PSA_SUCCESS)
            {
                return translateStatus(result);
            }
            return matches ? Status::ok : Status::invalidKey;
        }

        /** @brief 임시 키를 생성하거나 제공받은 키를 가져옵니다. */
        Status createKey(KeyId &key, const KeyPolicy &policy, Bytes material = {nullptr, 0})
        {
            if (key != invalidKey)
            {
                return Status::invalidArgument;
            }
            psa_key_attributes_t attributes = PSA_KEY_ATTRIBUTES_INIT;
            psa_set_key_type(&attributes, policy.type);
            psa_set_key_bits(&attributes, policy.bits);
            psa_set_key_algorithm(&attributes, policy.algorithm);
            psa_set_key_lifetime(&attributes, policy.lifetime);
            if (policy.id != invalidKey)
            {
                psa_set_key_id(&attributes, policy.id);
            }
            psa_set_key_usage_flags(&attributes, policy.usage);

            KeyId created = invalidKey;
            const auto result = material.data == nullptr
                ? psa_generate_key(&attributes, &created)
                : psa_import_key(&attributes, material.data, material.size, &created);
            psa_reset_key_attributes(&attributes);
            if (result == PSA_SUCCESS)
            {
                key = created;
            }
            return translateStatus(result);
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
        return createKey(key, hmacKey);
    }

    Status hmacSha256(KeyId key, const uint8_t *message, size_t size, HmacSha256Tag &tag)
    {
        if (message == nullptr && size != 0)
        {
            return Status::invalidArgument;
        }
        const auto keyStatus = checkKey(key, &hmacKey);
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

    Status generateAes128GcmKey(KeyId &key)
    {
        return createKey(key, gcmKey);
    }

    Status importAes128GcmKey(const Aes128Key &material, KeyId &key)
    {
        return createKey(key, gcmKey, {material, sizeof(material)});
    }

    Status generateKmuAes128GcmKey(KeyId &key)
    {
        return createKey(key, kmuGcmKey);
    }

    Status openKmuAes128GcmKey(KeyId &key)
    {
        if (key != invalidKey)
        {
            return Status::invalidArgument;
        }
        const auto status = checkKey(kmuGcmId, &kmuGcmKey);
        if (status == Status::ok)
        {
            key = kmuGcmId;
        }
        return status;
    }

    Status aes128GcmEncrypt(KeyId key, const AesGcmNonce &nonce, Bytes aad, Bytes plaintext,
                            uint8_t *ciphertext, size_t capacity, size_t &written)
    {
        written = 0;
        if (!validBytes(aad) || !validBytes(plaintext) || ciphertext == nullptr ||
            plaintext.size > SIZE_MAX - aesGcmTagSize)
        {
            return Status::invalidArgument;
        }
        const size_t expected = plaintext.size + aesGcmTagSize;
        if (capacity < expected)
        {
            return Status::bufferTooSmall;
        }
        const auto keyStatus = checkKey(key, &gcmKey, &kmuGcmKey);
        if (keyStatus != Status::ok)
        {
            return keyStatus;
        }
        size_t length = 0;
        const auto result = psa_aead_encrypt(key, PSA_ALG_GCM, nonce, sizeof(nonce), aad.data, aad.size,
                                             plaintext.data, plaintext.size, ciphertext, expected, &length);
        if (result != PSA_SUCCESS)
        {
            return translateStatus(result);
        }
        if (length != expected)
        {
            return Status::backendError;
        }
        written = length;
        return Status::ok;
    }

    Status aes128GcmDecrypt(KeyId key, const AesGcmNonce &nonce, Bytes aad, Bytes ciphertext,
                            uint8_t *plaintext, size_t capacity, size_t &written)
    {
        written = 0;
        if (!validBytes(aad) || ciphertext.data == nullptr || ciphertext.size < aesGcmTagSize ||
            (plaintext == nullptr && capacity != 0))
        {
            return Status::invalidArgument;
        }
        const size_t expected = ciphertext.size - aesGcmTagSize;
        if (capacity < expected)
        {
            return Status::bufferTooSmall;
        }
        const auto keyStatus = checkKey(key, &gcmKey, &kmuGcmKey);
        if (keyStatus != Status::ok)
        {
            return keyStatus;
        }
        uint8_t empty = 0;
        auto *output = plaintext == nullptr ? &empty : plaintext;
        size_t length = 0;
        const auto result = psa_aead_decrypt(key, PSA_ALG_GCM, nonce, sizeof(nonce), aad.data, aad.size,
                                             ciphertext.data, ciphertext.size, output, expected, &length);
        if (result != PSA_SUCCESS || length != expected)
        {
            memset(output, 0, expected);
            return result == PSA_SUCCESS ? Status::backendError : translateStatus(result);
        }
        written = length;
        return Status::ok;
    }

    Status generateEcdsaP256Key(KeyId &key)
    {
        return createKey(key, ecdsaKeyPair);
    }

    Status exportEcdsaP256PublicKey(KeyId key, EcdsaP256PublicKey &publicKey)
    {
        const auto keyStatus = checkKey(key, &ecdsaKeyPair, &ecdsaPublicKey);
        if (keyStatus != Status::ok)
        {
            return keyStatus;
        }
        EcdsaP256PublicKey candidate{};
        size_t length = 0;
        const auto result = psa_export_public_key(key, candidate, sizeof(candidate), &length);
        if (result != PSA_SUCCESS)
        {
            return translateStatus(result);
        }
        if (length != sizeof(candidate) || candidate[0] != 0x04)
        {
            return Status::backendError;
        }
        memcpy(publicKey, candidate, sizeof(publicKey));
        return Status::ok;
    }

    Status importEcdsaP256PublicKey(const EcdsaP256PublicKey &publicKey, KeyId &key)
    {
        if (publicKey[0] != 0x04)
        {
            return Status::invalidArgument;
        }
        return createKey(key, ecdsaPublicKey, {publicKey, sizeof(publicKey)});
    }

    Status ecdsaP256Sign(KeyId key, Bytes message, EcdsaP256Signature &signature)
    {
        if (!validBytes(message))
        {
            return Status::invalidArgument;
        }
        const auto keyStatus = checkKey(key, &ecdsaKeyPair);
        if (keyStatus != Status::ok)
        {
            return keyStatus;
        }
        EcdsaP256Signature candidate{};
        size_t length = 0;
        const auto result = psa_sign_message(key, ecdsaAlgorithm, message.data, message.size,
                                             candidate, sizeof(candidate), &length);
        if (result != PSA_SUCCESS)
        {
            return translateStatus(result);
        }
        if (length != sizeof(candidate))
        {
            return Status::backendError;
        }
        memcpy(signature, candidate, sizeof(signature));
        return Status::ok;
    }

    Status ecdsaP256Verify(KeyId key, Bytes message, const EcdsaP256Signature &signature)
    {
        if (!validBytes(message))
        {
            return Status::invalidArgument;
        }
        const auto keyStatus = checkKey(key, &ecdsaKeyPair, &ecdsaPublicKey);
        if (keyStatus != Status::ok)
        {
            return keyStatus;
        }
        return translateStatus(psa_verify_message(key, ecdsaAlgorithm, message.data, message.size,
                                                  signature, sizeof(signature)));
    }

    Status destroyKey(KeyId &key)
    {
        const auto keyStatus = checkKey(key, nullptr);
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
