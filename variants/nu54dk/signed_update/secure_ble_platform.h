/* SPDX-License-Identifier: MIT */

#include <nrfx_rramc.h>
#include <stdint.h>
#include <string.h>
#include "m36_addresses.h"
#include "tfm_platform_api.h"
#include "tfm_platform_hal_ioctl.h"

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

#define M36_LOG(message) ((void)0)
#include "secure_ble_update.h"
#undef M36_LOG
