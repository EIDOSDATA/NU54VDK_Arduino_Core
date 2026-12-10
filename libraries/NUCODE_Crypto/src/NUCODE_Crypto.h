/**
 * @file NUCODE_Crypto.h
 * @brief PSA 난수와 HMAC, AES-GCM, ECDSA 키를 사용하는 Arduino API입니다.
 * SPDX-License-Identifier: MIT
 */
#pragma once

#include <stddef.h>
#include <stdint.h>

namespace nucode::crypto
{
    /** @brief PSA 동작의 결과입니다. */
    enum class Status : uint8_t
    {
        ok,
        invalidArgument,
        invalidKey,
        notInitialized,
        notPermitted,
        notSupported,
        insufficientMemory,
        insufficientEntropy,
        backendError,
        authenticationFailed,
        bufferTooSmall,
        keyAlreadyExists,
    };

    /** @brief 키 식별자입니다. 호출자가 같은 키의 사용과 삭제를 직렬화합니다. */
    using KeyId = uint32_t;
    inline constexpr KeyId invalidKey = 0;
    using HmacSha256Tag = uint8_t[32];
    using Aes128Key = uint8_t[16];
    using AesGcmNonce = uint8_t[12];
    inline constexpr size_t aesGcmTagSize = 16;
    using EcdsaP256PublicKey = uint8_t[65];
    using EcdsaP256Signature = uint8_t[64];

    /** @brief 읽기 전용 바이트 범위입니다. 빈 범위에는 nullptr를 사용할 수 있습니다. */
    struct Bytes
    {
        const uint8_t *data;
        size_t size;
    };

    /** @brief 앱 스레드에서 PSA Crypto를 초기화합니다. 반복 호출할 수 있습니다. */
    Status begin();

    /** @brief 한 바이트 이상을 채웁니다. 출력은 성공했을 때만 사용합니다. */
    Status randomBytes(uint8_t *output, size_t size);

    /** @brief 내보내기 권한 없는 256비트 임시 HMAC 키를 생성합니다. key는 invalidKey로 시작합니다. */
    Status generateHmacSha256Key(KeyId &key);

    /** @brief 메시지 인증 태그를 생성합니다. 출력은 성공했을 때만 변경합니다. */
    Status hmacSha256(KeyId key, const uint8_t *message, size_t size, HmacSha256Tag &tag);

    /** @brief 내보내기 권한 없는 임시 AES-128-GCM 키를 생성합니다. */
    Status generateAes128GcmKey(KeyId &key);

    /** @brief 앱이 소유하는 16바이트 AES 키를 임시 키로 가져옵니다. */
    Status importAes128GcmKey(const Aes128Key &material, KeyId &key);

    /** @brief 앱 전용 KMU 슬롯에 내보내기 불가 AES-128 키를 생성합니다. 기존 키는 보존합니다. */
    Status generateKmuAes128GcmKey(KeyId &key);

    /** @brief 재부팅 뒤 앱 전용 KMU 슬롯의 영속 키 식별자를 다시 얻습니다. */
    Status openKmuAes128GcmKey(KeyId &key);

    /**
     * @brief 암호문과 16바이트 태그를 순서대로 기록합니다.
     * @details 같은 키로 암호화할 때 재부팅 전후를 포함하여 12바이트 nonce를 재사용하면 안 됩니다.
     *          출력 버퍼는 입력과 겹치지 않아야 하며, 실패하면 written은 0입니다.
     */
    Status aes128GcmEncrypt(KeyId key, const AesGcmNonce &nonce, Bytes aad, Bytes plaintext,
                            uint8_t *ciphertext, size_t capacity, size_t &written);

    /**
     * @brief 암호문 끝의 태그와 AAD를 검증한 뒤 평문을 반환합니다.
     * @details 출력 버퍼는 입력과 겹치지 않아야 합니다. 실패하면 written은 0입니다.
     *          PSA 복호화 단계에서 실패하면 해당 평문 출력 영역을 0으로 지웁니다.
     */
    Status aes128GcmDecrypt(KeyId key, const AesGcmNonce &nonce, Bytes aad, Bytes ciphertext,
                            uint8_t *plaintext, size_t capacity, size_t &written);

    /** @brief 내보내기 권한 없는 임시 ECDSA P-256 키 쌍을 생성합니다. */
    Status generateEcdsaP256Key(KeyId &key);

    /** @brief 서명 키의 공개 부분을 0x04 || X || Y 형식으로 내보냅니다. */
    Status exportEcdsaP256PublicKey(KeyId key, EcdsaP256PublicKey &publicKey);

    /** @brief 0x04 || X || Y 형식의 공개 키를 임시 검증 키로 가져옵니다. */
    Status importEcdsaP256PublicKey(const EcdsaP256PublicKey &publicKey, KeyId &key);

    /** @brief SHA-256으로 메시지를 해시하고 고정 64바이트 r || s 서명을 생성합니다. */
    Status ecdsaP256Sign(KeyId key, Bytes message, EcdsaP256Signature &signature);

    /** @brief 키 쌍 또는 가져온 공개 키로 메시지와 r || s 서명을 검증합니다. */
    Status ecdsaP256Verify(KeyId key, Bytes message, const EcdsaP256Signature &signature);

    /** @brief 관리 대상 키를 삭제하고 성공하면 전달받은 식별자를 invalidKey로 지웁니다. */
    Status destroyKey(KeyId &key);
}
