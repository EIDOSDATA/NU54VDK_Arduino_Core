/**
 * @file NUCODE_Crypto.h
 * @brief PSA 난수와 임시 HMAC 키를 사용하는 Arduino API입니다.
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
    };

    /** @brief 현재 실행에서만 유효한 임시 키 식별자입니다. 호출자가 사용과 삭제를 직렬화합니다. */
    using KeyId = uint32_t;
    inline constexpr KeyId invalidKey = 0;
    using HmacSha256Tag = uint8_t[32];

    /** @brief 앱 스레드에서 PSA Crypto를 초기화합니다. 반복 호출할 수 있습니다. */
    Status begin();

    /** @brief 한 바이트 이상을 채웁니다. 출력은 성공했을 때만 사용합니다. */
    Status randomBytes(uint8_t *output, size_t size);

    /** @brief 내보내기 권한 없는 256비트 임시 HMAC 키를 생성합니다. key는 invalidKey로 시작합니다. */
    Status generateHmacSha256Key(KeyId &key);

    /** @brief 메시지 인증 태그를 생성합니다. 출력은 성공했을 때만 변경합니다. */
    Status hmacSha256(KeyId key, const uint8_t *message, size_t size, HmacSha256Tag &tag);

    /** @brief 임시 키를 삭제하고 성공하면 전달받은 식별자를 invalidKey로 지웁니다. */
    Status destroyKey(KeyId &key);
}
