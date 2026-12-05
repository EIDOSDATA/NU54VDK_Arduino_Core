/** @file @brief 시험할 PSA 연산이 호출한 CRACEN 드라이버의 반환값을 기록합니다.
 * SPDX-License-Identifier: MIT
 */
#include "CracenTrace.h"

#if !defined(ARDUINO_LIBRARY_DISCOVERY_PHASE)

#include <psa/crypto.h>
#include <cracen_psa_aead.h>
#include <cracen_psa_sign_verify.h>
#include <string.h>
#include <zephyr/kernel.h>
#include <zephyr/sys/atomic.h>

static atomic_ptr_t trace_thread;
static struct CracenResult trace[cracen_operation_count];

void m34CracenBegin(void)
{
    memset(trace, 0, sizeof(trace));
    atomic_ptr_set(&trace_thread, k_current_get());
}

void m34CracenEnd(struct CracenResult results[cracen_operation_count])
{
    atomic_ptr_set(&trace_thread, NULL);
    memcpy(results, trace, sizeof(trace));
}

/** @brief 호출 스레드와 알고리즘·키 크기가 시험 범위에 속할 때만 결과를 셉니다. */
static void record(enum CracenOperation op, const psa_key_attributes_t *attrs,
                   psa_algorithm_t alg, psa_algorithm_t expected, size_t bits, psa_status_t status)
{
    if (atomic_ptr_get(&trace_thread) != k_current_get() ||
        alg != expected || psa_get_key_bits(attrs) != bits)
    {
        return;
    }
    if (status == PSA_SUCCESS)
    {
        ++trace[op].success;
    }
    else if (status == PSA_ERROR_INVALID_SIGNATURE)
    {
        ++trace[op].rejected;
    }
    else
    {
        ++trace[op].other;
    }
}

extern __typeof__(cracen_aead_encrypt) __real_cracen_aead_encrypt;
extern __typeof__(cracen_aead_decrypt) __real_cracen_aead_decrypt;
extern __typeof__(cracen_sign_message) __real_cracen_sign_message;
extern __typeof__(cracen_verify_message) __real_cracen_verify_message;

/** @brief 원래 드라이버에 같은 인수를 전달하고 원래 상태를 반환합니다. */
psa_status_t __wrap_cracen_aead_encrypt(const psa_key_attributes_t *attrs, const uint8_t *key,
                                       size_t key_size, psa_algorithm_t alg, const uint8_t *nonce,
                                       size_t nonce_size, const uint8_t *aad, size_t aad_size,
                                       const uint8_t *plain, size_t plain_size, uint8_t *cipher,
                                       size_t cipher_size, size_t *written)
{
    const psa_status_t status = __real_cracen_aead_encrypt(attrs, key, key_size, alg, nonce,
                                                           nonce_size, aad, aad_size, plain,
                                                           plain_size, cipher, cipher_size, written);
    record(cracen_gcm_encrypt, attrs, alg, PSA_ALG_GCM, 128U, status);
    return status;
}

psa_status_t __wrap_cracen_aead_decrypt(const psa_key_attributes_t *attrs, const uint8_t *key,
                                       size_t key_size, psa_algorithm_t alg, const uint8_t *nonce,
                                       size_t nonce_size, const uint8_t *aad, size_t aad_size,
                                       const uint8_t *cipher, size_t cipher_size, uint8_t *plain,
                                       size_t plain_size, size_t *written)
{
    const psa_status_t status = __real_cracen_aead_decrypt(attrs, key, key_size, alg, nonce,
                                                           nonce_size, aad, aad_size, cipher,
                                                           cipher_size, plain, plain_size, written);
    record(cracen_gcm_decrypt, attrs, alg, PSA_ALG_GCM, 128U, status);
    return status;
}

psa_status_t __wrap_cracen_sign_message(const psa_key_attributes_t *attrs, const uint8_t *key,
                                       size_t key_size, psa_algorithm_t alg, const uint8_t *message,
                                       size_t message_size, uint8_t *signature, size_t signature_size,
                                       size_t *written)
{
    const psa_status_t status = __real_cracen_sign_message(attrs, key, key_size, alg, message,
                                                           message_size, signature, signature_size,
                                                           written);
    record(cracen_ecdsa_sign, attrs, alg, PSA_ALG_ECDSA(PSA_ALG_SHA_256), 256U, status);
    return status;
}

psa_status_t __wrap_cracen_verify_message(const psa_key_attributes_t *attrs, const uint8_t *key,
                                         size_t key_size, psa_algorithm_t alg, const uint8_t *message,
                                         size_t message_size, const uint8_t *signature,
                                         size_t signature_size)
{
    const psa_status_t status = __real_cracen_verify_message(attrs, key, key_size, alg, message,
                                                             message_size, signature, signature_size);
    record(cracen_ecdsa_verify, attrs, alg, PSA_ALG_ECDSA(PSA_ALG_SHA_256), 256U, status);
    return status;
}

#endif
