/* SPDX-License-Identifier: MIT */

#include "ble_update_request.h"

/* MCUboot의 offset swap 보조 슬롯은 둘째 섹터부터 수신 이미지를 배치합니다. */
#define M36_UPDATE_START (M36_SLOT1_START + M36_SECTOR_BYTES)
#define M36_UPDATE_TRAILER (M36_SLOT1_END - M36_TRAILER_BYTES)

static uint32_t m36_update_size;
static uint32_t m36_update_written;

static void m36_update_clear_trailer(void)
{
    uint32_t erased[32];
    memset(erased, 0xff, sizeof(erased));
    for (uint32_t address = M36_UPDATE_TRAILER; address < M36_SLOT1_END; address += sizeof(erased))
    {
        m36_write_words(address, erased, sizeof(erased) / sizeof(erased[0]));
    }
}

enum tfm_platform_err_t __real_tfm_platform_hal_ioctl(tfm_platform_ioctl_req_t request,
                                                      psa_invec *in_vec, psa_outvec *out_vec);

/** @brief HIL 이미지 수신 범위를 Secure 보조 슬롯으로 제한합니다. */
enum tfm_platform_err_t __wrap_tfm_platform_hal_ioctl(tfm_platform_ioctl_req_t request,
                                                      psa_invec *in_vec, psa_outvec *out_vec)
{
    if (request != M36_HIL_BLE_UPDATE_REQUEST)
    {
        return __real_tfm_platform_hal_ioctl(request, in_vec, out_vec);
    }
    if (in_vec == NULL || in_vec->len < M36_BLE_UPDATE_HEADER_BYTES ||
        in_vec->len > M36_BLE_UPDATE_HEADER_BYTES + M36_BLE_UPDATE_CHUNK_BYTES ||
        (out_vec != NULL && out_vec->len != 0U))
    {
        return TFM_PLATFORM_ERR_INVALID_PARAM;
    }

    uint32_t packet[2 + M36_BLE_UPDATE_CHUNK_BYTES / sizeof(uint32_t)];
    memcpy(packet, in_vec->base, in_vec->len);
    const uint32_t arg = packet[1];
    const uint32_t count = in_vec->len - M36_BLE_UPDATE_HEADER_BYTES;
    switch (packet[0])
    {
        case M36_BLE_UPDATE_BEGIN:
            if (count != 0U || arg < M36_SECTOR_BYTES || arg > M36_UPDATE_TRAILER - M36_UPDATE_START ||
                arg % sizeof(uint32_t) != 0U)
            {
                break;
            }
            m36_update_clear_trailer();
            m36_update_size = arg;
            m36_update_written = 0U;
            M36_LOG("M36 S BLE_UPDATE_BEGIN");
            return TFM_PLATFORM_ERR_SUCCESS;

        case M36_BLE_UPDATE_WRITE:
            if (m36_update_size == 0U || arg != m36_update_written || count == 0U ||
                count % sizeof(uint32_t) != 0U || count > m36_update_size - m36_update_written)
            {
                break;
            }
            m36_write_words(M36_UPDATE_START + arg, packet + 2, count / sizeof(uint32_t));
            m36_update_written += count;
            return TFM_PLATFORM_ERR_SUCCESS;

        case M36_BLE_UPDATE_ARM:
            if (count != 0U || arg != 0U || m36_update_size == 0U || m36_update_written != m36_update_size)
            {
                break;
            }
            /* NCS 3.4.2 MCUboot의 16바이트 정렬 magic으로 시험 부팅을 요청합니다. */
            const uint32_t magic[] = {0xe12d0010U, 0x0b41295dU, 0x9c67778dU, 0x8a1f0f11U};
            m36_write_words(M36_SLOT1_END - sizeof(magic), magic, sizeof(magic) / sizeof(magic[0]));
            m36_update_size = 0U;
            M36_LOG("M36 S BLE_UPDATE_ARMED");
            return TFM_PLATFORM_ERR_SUCCESS;
    }
    return TFM_PLATFORM_ERR_INVALID_PARAM;
}
