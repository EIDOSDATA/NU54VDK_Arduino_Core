/**
 * @file openthread_resume.c
 * @brief 자식 프로파일의 수면·폴링 설정을 적용하고 등록된 OpenThread 네트워크에 재가입합니다.
 *
 * SPDX-License-Identifier: MIT
 */

#include <openthread.h>
#include <openthread/dataset.h>
#include <openthread/link.h>
#include <openthread/thread.h>
#include <zephyr/init.h>
#include <errno.h>

/** @brief 빈 장치는 설정을 기다리고, 운영 데이터셋이 있는 장치는 네트워크를 시작합니다. */
static int restore_network(void)
{
    otInstance *instance = openthread_get_default_instance();
    if (instance == NULL)
    {
        return -ENODEV;
    }

    openthread_mutex_lock();
#if defined(CONFIG_OPENTHREAD_MTD_SED)
    otLinkModeConfig mode = otThreadGetLinkMode(instance);
    mode.mRxOnWhenIdle = false;
    mode.mDeviceType = false;
    mode.mNetworkData = false;
    otError error = otThreadSetLinkMode(instance, mode);
    if (error == OT_ERROR_NONE)
    {
        error = otLinkSetPollPeriod(instance, CONFIG_OPENTHREAD_POLL_PERIOD);
    }
    if (error != OT_ERROR_NONE)
    {
        openthread_mutex_unlock();
        return -EIO;
    }
#endif
    bool commissioned = otDatasetIsCommissioned(instance);
    openthread_mutex_unlock();
    return commissioned ? openthread_run() : 0;
}

SYS_INIT(restore_network, APPLICATION, CONFIG_APPLICATION_INIT_PRIORITY);
