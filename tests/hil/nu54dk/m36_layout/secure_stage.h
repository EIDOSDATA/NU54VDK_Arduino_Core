/** @file @brief Secure 시험 이미지 안에서 기존 Settings 사본을 계측합니다.
 * SPDX-License-Identifier: MIT
 */

#include <arm_cmse.h>
#include <nrfx_rramc.h>
#include <stdint.h>
#include <string.h>
#include "m36_addresses.h"
#include "uart_stdout.h"

#if M36_CONFIRM_CUT || M36_BLE_UPDATE
#include "tfm_platform_api.h"
#include "tfm_platform_hal_ioctl.h"
#endif
#if M36_CONFIRM_CUT
#include "confirm_request.h"
#endif

struct m36_receipt
{
    uint32_t bytes;
    uint32_t crc;
    uint32_t magic;
};

#define M36_RECEIPT_MAGIC 0x4d333653U
#define M36_LOG(line) stdio_output_string(line "\r\n", sizeof(line "\r\n") - 1U)

#if !M36_TRIAL
/* 현재 부팅에서 완전한 사본을 검증했음을 Secure RAM의 시험용 값으로 남깁니다. */
static volatile uint32_t m36_retained_receipt;
#endif

static uint32_t m36_crc(const uint8_t *data, uint32_t count)
{
    uint32_t crc = UINT32_MAX;
    for (uint32_t i = 0; i < count; ++i)
    {
        crc ^= data[i];
        for (unsigned int bit = 0; bit < 8; ++bit)
        {
            crc = (crc >> 1) ^ (0xedb88320U & (0U - (crc & 1U)));
        }
    }
    return ~crc;
}

static bool m36_stage_matches(uint32_t journal)
{
    const struct m36_receipt *entry = (const void *)journal;
    const uint8_t *old = (const void *)M36_SETTINGS_START;
    const uint8_t *copy = (const void *)M36_SETTINGS_COPY;

    return entry->magic == M36_RECEIPT_MAGIC && entry->bytes == M36_SETTINGS_SIZE &&
           entry->crc == m36_crc(copy, M36_SETTINGS_SIZE) &&
           memcmp(old, copy, M36_SETTINGS_SIZE) == 0;
}

#if M36_STAGE_CUT || !M36_TRIAL
static bool m36_erased(const uint8_t *data, uint32_t bytes)
{
    for (uint32_t i = 0; i < bytes; ++i)
    {
        if (data[i] != UINT8_MAX)
        {
            return false;
        }
    }
    return true;
}

/** @brief 유효 표식이 없는 스테이징에서 기록된 앞 구간과 빈 나머지를 확인합니다. */
static bool m36_stage_partial(uint32_t journal)
{
    const struct m36_receipt *entry = (const void *)journal;
    const uint8_t *old = (const void *)M36_SETTINGS_START;
    const uint8_t *copy = (const void *)M36_SETTINGS_COPY;

    return entry->magic == UINT32_MAX && entry->bytes == M36_SETTINGS_SIZE &&
           entry->crc == m36_crc(old, M36_SETTINGS_SIZE) &&
           !m36_erased(copy, M36_STAGE_PREFIX_BYTES) &&
           memcmp(old, copy, M36_STAGE_PREFIX_BYTES) == 0 &&
           m36_erased(copy + M36_STAGE_PREFIX_BYTES, M36_SETTINGS_SIZE - M36_STAGE_PREFIX_BYTES) &&
           memcmp(old, copy, M36_SETTINGS_SIZE) != 0;
}
#endif

#if M36_TRIAL || M36_BLE_UPDATE
static void m36_write_words(uint32_t address, const void *data, uint32_t words)
{
    nrf_rramc_config_t saved;
    nrf_rramc_config_get(NRF_RRAMC_S, &saved);
    nrf_rramc_config_t direct = saved;
    direct.write_buff_size = 0;
    nrf_rramc_config_set(NRF_RRAMC_S, &direct);
    nrfx_rramc_words_write(address, data, words);
    nrf_rramc_config_set(NRF_RRAMC_S, &saved);
}
#endif

#if M36_BLE_UPDATE
#include "secure_ble_update.h"
#endif

#if M36_TRIAL
static bool m36_stage_copy(void)
{
    if (m36_stage_matches(M36_JOURNAL_A) || m36_stage_matches(M36_JOURNAL_B))
    {
        return true;
    }
    const struct m36_receipt *first = (const void *)M36_JOURNAL_A;
    const uint32_t journal = first->magic == UINT32_MAX ? M36_JOURNAL_A : M36_JOURNAL_B;
    const struct m36_receipt *entry = (const void *)journal;
    const uint8_t *old = (const void *)M36_SETTINGS_START;
    const uint8_t *copy = (const void *)M36_SETTINGS_COPY;
    uint32_t metadata[] = {M36_SETTINGS_SIZE, m36_crc(old, M36_SETTINGS_SIZE)};

    if (entry->magic != UINT32_MAX)
    {
        return false;
    }
#if M36_STAGE_CUT
    /* 사본 기록 사이에 전원을 차단할 수 있도록 유효 표식 전의 상태를 유지합니다. */
    if (!m36_erased(copy, M36_SETTINGS_SIZE))
    {
        return false;
    }
    m36_write_words(journal, metadata, 2U);
    m36_write_words(M36_SETTINGS_COPY, old, M36_STAGE_PREFIX_BYTES / 4U);
    if (!m36_stage_partial(journal))
    {
        return false;
    }
    M36_LOG("M36 S STAGE_CUT_READY prefix_match=1 tail_erased=1 magic_erased=1");
    for (;;)
    {
        __asm__ volatile("wfe");
    }
#else
    uint32_t magic = M36_RECEIPT_MAGIC;
    m36_write_words(M36_SETTINGS_COPY, old, M36_SETTINGS_SIZE / 4U);
    if (memcmp(old, copy, M36_SETTINGS_SIZE) != 0)
    {
        return false;
    }
    m36_write_words(journal, metadata, 2U);
    m36_write_words(journal + 8U, &magic, 1U);
#if M36_STAGE_VALID_CUT
    if (!m36_stage_matches(journal))
    {
        return false;
    }
    M36_LOG("M36 S STAGE_VALID_CUT_READY full_match=1 magic_written=1");
    for (;;)
    {
        __asm__ volatile("wfe");
    }
#else
    return m36_stage_matches(journal);
#endif
#endif
}
#endif

#if M36_CONFIRM_CUT
enum tfm_platform_err_t __real_tfm_platform_hal_ioctl(tfm_platform_ioctl_req_t request,
                                                    psa_invec *in_vec, psa_outvec *out_vec);

/** @brief HIL 시험판의 기본 슬롯에 한해 MCUboot 확정 표식을 기록합니다. */
enum tfm_platform_err_t __wrap_tfm_platform_hal_ioctl(tfm_platform_ioctl_req_t request,
                                                    psa_invec *in_vec, psa_outvec *out_vec)
{
    if (request != M36_HIL_CONFIRM_REQUEST)
    {
        return __real_tfm_platform_hal_ioctl(request, in_vec, out_vec);
    }
    M36_LOG("M36 S CONFIRM_ENTER");
    if ((in_vec != NULL && in_vec->len != 0U) || (out_vec != NULL && out_vec->len != 0U))
    {
        return TFM_PLATFORM_ERR_INVALID_PARAM;
    }

    /* NCS 3.4.2의 고정 16바이트 정렬과 기본 슬롯 trailer를 사용합니다. */
    const uint32_t swap_info = M36_PRIMARY_END - 64U;
    const uint32_t copy_done = M36_PRIMARY_END - 48U;
    const uint32_t image_ok = M36_PRIMARY_END - 32U;
    if ((*(const volatile uint8_t *)swap_info & 0xfU) != 2U ||
        *(const volatile uint8_t *)copy_done != 1U)
    {
        return TFM_PLATFORM_ERR_INVALID_PARAM;
    }
    const uint32_t words[] = {0xffffff01U, UINT32_MAX, UINT32_MAX, UINT32_MAX};
    const volatile uint32_t *current = (const void *)image_ok;
    for (unsigned int i = 0; i < sizeof(words) / sizeof(words[0]); ++i)
    {
        if (current[i] != UINT32_MAX)
        {
            return TFM_PLATFORM_ERR_INVALID_PARAM;
        }
    }
    m36_write_words(image_ok, words, sizeof(words) / sizeof(words[0]));
    for (unsigned int i = 0; i < sizeof(words) / sizeof(words[0]); ++i)
    {
        if (current[i] != words[i])
        {
            return TFM_PLATFORM_ERR_SYSTEM_ERROR;
        }
    }
    M36_LOG("M36 S CONFIRM_WRITTEN image_ok=01");
    return TFM_PLATFORM_ERR_SUCCESS;
}
#endif

static enum tfm_hal_status_t m36_observe_stage(void)
{
    if (cmse_TT((void *)M36_NS_START).flags.secure ||
        cmse_TT((void *)M36_SETTINGS_START).flags.secure ||
        !cmse_TT((void *)M36_PRIMARY_TRAILER).flags.secure ||
        !cmse_TT((void *)M36_SLOT1_START).flags.secure ||
        !cmse_TT((void *)M36_SETTINGS_COPY).flags.secure)
    {
        M36_LOG("M36 S FAIL sau_boundaries");
        return TFM_HAL_ERROR_GENERIC;
    }
    M36_LOG("M36 S SAU_BOUNDARIES_OK");
#if M36_TRIAL
    M36_LOG("M36 S image=trial");
    if (!m36_stage_copy())
    {
        M36_LOG("M36 S FAIL stage_copy");
        return TFM_HAL_ERROR_GENERIC;
    }
    M36_LOG("M36 S STAGE_COPY_OK");
#else
    M36_LOG("M36 S image=baseline");
    m36_retained_receipt = 0U;
    if (m36_stage_matches(M36_JOURNAL_A) || m36_stage_matches(M36_JOURNAL_B))
    {
        m36_retained_receipt = M36_RECEIPT_MAGIC;
        M36_LOG("M36 S STAGE_RETAINED");
    }
    else if (m36_stage_partial(M36_JOURNAL_A) || m36_stage_partial(M36_JOURNAL_B))
    {
        M36_LOG("M36 S STAGE_REJECTED_PARTIAL prefix_match=1 tail_erased=1 magic_erased=1");
    }
    else
    {
        M36_LOG("M36 S STAGE_EMPTY");
    }
#endif
    return TFM_HAL_SUCCESS;
}
