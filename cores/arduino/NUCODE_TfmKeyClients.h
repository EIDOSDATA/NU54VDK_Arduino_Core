/**
 * @file NUCODE_TfmKeyClients.h
 * @brief 사용자 스레드별 TF-M 휘발성 HMAC 키 인터페이스입니다.
 * SPDX-License-Identifier: MIT
 */

#pragma once

#include <zephyr/kernel.h>
#include <zephyr/syscall.h>

#ifdef __cplusplus
extern "C" {
#endif

#define NUCODE_TFM_HMAC_SIZE 32U
#define NUCODE_TFM_HMAC_MAX_INPUT 256U

enum nucode_tfm_key_client
{
    NUCODE_TFM_KEY_CLIENT_FIRST,
    NUCODE_TFM_KEY_CLIENT_SECOND,
};

/**
 * @brief 신뢰된 Non-secure 초기화 코드에서 사용자 스레드를 한 번 시작합니다.
 * @param client 부팅 중 배정할 호출자 슬롯입니다.
 * @param entry 사용자 모드에서 실행할 진입점입니다.
 * @param argument 진입점의 첫 번째 인자입니다.
 * @return 성공 시 0을 반환합니다. 나머지는 음수 errno입니다.
 */
int nucode_tfm_start_key_client(enum nucode_tfm_key_client client, k_thread_entry_t entry,
                              void *argument);

/** @brief 현재 호출자에게 내보내기 권한이 없는 휘발성 HMAC 키를 생성합니다. */
__syscall int32_t nucode_tfm_hmac_generate(uint32_t *key_id);

/** @brief 현재 호출자의 키로 HMAC-SHA-256을 계산합니다. tag는 32바이트입니다. */
__syscall int32_t nucode_tfm_hmac_compute(uint32_t key_id, const uint8_t *message,
                                        size_t length, uint8_t *tag);

/** @brief 현재 호출자의 휘발성 키를 폐기합니다. */
__syscall int32_t nucode_tfm_hmac_destroy(uint32_t key_id);

#ifdef __cplusplus
}
#endif

#include <zephyr/syscalls/NUCODE_TfmKeyClients.h>
