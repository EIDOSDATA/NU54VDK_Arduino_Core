/**
 * @file matter_guard.cpp
 * @brief 초기화와 장치 검증 전의 자동 확정 및 수신 시작을 보류합니다.
 */
#include "matter_guard.h"
#include <zephyr/logging/log.h>

LOG_MODULE_REGISTER(app, CONFIG_CHIP_APP_LOG_LEVEL);

namespace Nrf::Matter
{
    /** @brief 시험 부팅의 이미지 확정을 보류합니다. */
    void Nu54DeferConfirmation()
    {
    }

    /** @brief 수신 대상과 장치 상태가 확인되기 전에는 OTA 제공자에 연결하지 않습니다. */
    void Nu54DeferRequestor()
    {
    }
}
