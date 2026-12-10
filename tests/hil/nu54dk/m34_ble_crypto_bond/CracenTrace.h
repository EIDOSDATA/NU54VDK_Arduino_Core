/** @file @brief 시험 스레드에서 돌아온 CRACEN 결과 분류입니다.
 * SPDX-License-Identifier: MIT
 */
#pragma once

#ifdef __cplusplus
extern "C"
{
#endif

    enum CracenOperation
    {
        cracen_gcm_encrypt,
        cracen_gcm_decrypt,
        cracen_ecdsa_sign,
        cracen_ecdsa_verify,
        cracen_operation_count
    };

    struct CracenResult
    {
        unsigned int success;
        unsigned int rejected;
        unsigned int other;
    };

    void m34CracenBegin(void);
    void m34CracenEnd(struct CracenResult results[cracen_operation_count]);

#ifdef __cplusplus
}
#endif
