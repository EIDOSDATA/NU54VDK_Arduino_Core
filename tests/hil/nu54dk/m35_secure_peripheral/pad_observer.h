/**
 * @file pad_observer.h
 * @brief DK의 Secure SPI 패드에서 SCK와 MOSI를 읽는 실기 도구입니다.
 * SPDX-License-Identifier: MIT
 */

#pragma once

enum
{
    observer_prescaler = 126,
    observer_poll_limit = 200000,
};

static void pad_observer_init(uint32_t sck, uint32_t mosi)
{
    /* SPIM이 출력을 구동하는 동안 같은 패드의 입력 버퍼를 연결합니다. */
    nrf_gpio_cfg_watcher(sck);
    nrf_gpio_cfg_watcher(mosi);
}

static uint32_t pad_observer_ticks(void)
{
    nrf_timer_task_trigger(NRF_TIMER_N, NRF_TIMER_TASK_CAPTURE1);
    return nrf_timer_cc_get(NRF_TIMER_N, NRF_TIMER_CC_CHANNEL1);
}

static void pad_observer_send(const uint8_t *data, size_t length)
{
    const uint32_t clock_mask = 1U << (SCK_PIN % 32U);
    const uint32_t data_mask = 1U << (MOSI_PIN % 32U);
    const uint32_t original_prescaler = nrf_spim_prescaler_get(NRF_SPIM_N);
    uint32_t previous_clock = nrf_gpio_port_in_read(NRF_P1_S) & clock_mask;
    uint32_t first_tick = 0;
    uint32_t last_tick = 0;
    unsigned int rises = 0;
    unsigned int mismatches = 0;

    /* 실기 이미지에서만 클록을 낮추어 입력 폴링에 여유를 둡니다. */
    nrf_spim_disable(NRF_SPIM_N);
    nrf_spim_prescaler_set(NRF_SPIM_N, observer_prescaler);
    nrf_spim_enable(NRF_SPIM_N);
    spim_send(data, length);

    for (unsigned int poll = 0; poll < observer_poll_limit; ++poll)
    {
        const uint32_t pins = nrf_gpio_port_in_read(NRF_P1_S);
        const uint32_t clock = pins & clock_mask;
        if (clock && !previous_clock)
        {
            if (rises == 0U)
            {
                first_tick = pad_observer_ticks();
            }
            if (rises < length * 8U)
            {
                const bool level = (pins & data_mask) != 0U;
                const bool expected = (data[rises / 8U] & (0x80U >> (rises % 8U))) != 0U;
                mismatches += level != expected;
            }
            ++rises;
            if (rises == length * 8U)
            {
                last_tick = pad_observer_ticks();
            }
        }
        previous_clock = clock;
        if (nrf_spim_event_check(NRF_SPIM_N, NRF_SPIM_EVENT_ENDTX))
        {
            break;
        }
    }

    const uint32_t ticks = (last_tick + TIMER_RELOAD_VALUE - first_tick) % TIMER_RELOAD_VALUE;
    const uint32_t timer_hz = NRF_TIMER_BASE_FREQUENCY_GET(NRF_TIMER_N) >>
                              nrf_timer_prescaler_get(NRF_TIMER_N);
    INFO_UNPRIV("M35 PAD bytes=%u sck_rise=%u mosi_mismatch=%u sck_ticks=%u timer_hz=%u divisor=%u\r\n",
                (unsigned int)length, rises, mismatches, rises == length * 8U ? ticks : 0U,
                (unsigned int)timer_hz,
                observer_prescaler);

    /* 원래 ENDTX 서비스 경로가 같은 이벤트를 처리하도록 남겨 둡니다. */
    if (nrf_spim_event_check(NRF_SPIM_N, NRF_SPIM_EVENT_ENDTX))
    {
        nrf_spim_disable(NRF_SPIM_N);
        nrf_spim_prescaler_set(NRF_SPIM_N, original_prescaler);
        nrf_spim_enable(NRF_SPIM_N);
    }
}
