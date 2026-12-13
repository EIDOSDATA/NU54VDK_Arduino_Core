/**
 * @file matter_stream.h
 * @brief 고정 NCS의 MCUboot 대상 한 파일에서만 원래 스트림의 수신 범위를 제한합니다.
 * @details 정의부에 앞서 공개 함수를 검사 경로로 연결합니다. 일반 프로필에는 포함하지 않습니다.
 */
#pragma once

#include <errno.h>
#include <dfu/dfu_target_mcuboot.h>
#include <dfu/dfu_target_stream.h>
#include <zephyr/dfu/mcuboot.h>
#include <zephyr/drivers/flash.h>
#include <zephyr/storage/flash_map.h>
#include "matter_guard.h"

BUILD_ASSERT(CONFIG_UPDATEABLE_IMAGE_NUMBER == 1);
BUILD_ASSERT(PARTITION_OFFSET(slot1_partition) == NU54_MATTER_SLOT_START);
BUILD_ASSERT(PARTITION_SIZE(slot1_partition) == NU54_MATTER_SLOT_SIZE);
BUILD_ASSERT(CONFIG_MCUBOOT_UPDATE_FOOTER_SIZE <= NU54_MATTER_TRAILER);

static struct Nu54MatterTransfer nu54Transfer;
static bool nu54Finished;
static bool nu54WriteFailed;

int nu54SdkInit(size_t size, int image, dfu_target_callback_t callback);
int nu54SdkWrite(const void *buf, size_t len);
int nu54SdkDone(bool successful);
int nu54SdkReset(void);
int nu54SdkSchedule(int image);

/** @brief 첫 교환 페이지가 비어 있지 않거나 확인할 수 없으면 쓰기를 시작하지 않습니다. */
static int nu54BoundedStream(const struct dfu_target_stream_init *input)
{
    uint8_t bytes[64];
    if (input == NULL || input->offset != NU54_MATTER_SLOT_START ||
        input->size != NU54_MATTER_SLOT_SIZE || input->fdev != PARTITION_DEVICE(slot1_partition))
    {
        return -EINVAL;
    }
    for (size_t offset = input->offset; offset < NU54_MATTER_UPDATE_START; offset += sizeof(bytes))
    {
        if (flash_read(input->fdev, offset, bytes, sizeof(bytes)) != 0)
        {
            return -EIO;
        }
        for (size_t index = 0; index < sizeof(bytes); ++index)
        {
            if (bytes[index] != 0xffU)
            {
                return -EBUSY;
            }
        }
    }
    struct dfu_target_stream_init bounded = *input;
    bounded.offset = NU54_MATTER_UPDATE_START;
    bounded.size = NU54_MATTER_UPDATE_LIMIT;
    return dfu_target_stream_init(&bounded);
}

/** @brief 미확정 부팅과 중복 수신을 거부한 후에만 단일 앱을 엽니다. */
int dfu_target_mcuboot_init(size_t file_size, int img_num, dfu_target_callback_t cb)
{
    if (nu54Finished || !boot_is_img_confirmed() || mcuboot_swap_type() != BOOT_SWAP_TYPE_NONE)
    {
        return -EBUSY;
    }
    if (!nu54MatterOpen(&nu54Transfer, img_num, file_size))
    {
        return -EINVAL;
    }
    nu54WriteFailed = false;
    int result = nu54SdkInit(file_size, img_num, cb);
    if (result != 0)
    {
        nu54Transfer = (struct Nu54MatterTransfer){0};
    }
    return result;
}

/** @brief 성공한 쓰기만 누계에 포함합니다. */
int dfu_target_mcuboot_write(const void *buf, size_t len)
{
    if (nu54WriteFailed || buf == NULL || !nu54MatterFits(&nu54Transfer, len))
    {
        nu54WriteFailed = true;
        return -EFBIG;
    }
    int result = nu54SdkWrite(buf, len);
    if (result == 0)
    {
        nu54Transfer.received += len;
    }
    else
    {
        nu54WriteFailed = true;
    }
    return result;
}

/** @brief 종료된 스트림의 길이가 다른 경우 설치를 허용하지 않습니다. */
int dfu_target_mcuboot_done(bool successful)
{
    if (nu54Transfer.declared == 0)
    {
        return -EINVAL;
    }
    bool complete = !nu54WriteFailed && nu54MatterComplete(&nu54Transfer);
    int result = nu54SdkDone(successful && complete);
    nu54Finished = result == 0 && successful && complete;
    nu54Transfer = (struct Nu54MatterTransfer){0};
    if (result == 0 && successful && !complete)
    {
        return -EINVAL;
    }
    return result;
}

/** @brief 초기화 실패 후에도 상위 대상 선택을 해제합니다. 열지 않은 영역은 지우지 않습니다. */
int dfu_target_mcuboot_reset(void)
{
    if (nu54Transfer.declared != 0)
    {
        int result = nu54SdkReset();
        if (result != 0)
        {
            nu54WriteFailed = true;
            return result;
        }
    }
    nu54Transfer = (struct Nu54MatterTransfer){0};
    nu54Finished = false;
    nu54WriteFailed = false;
    return 0;
}

/** @brief 길이를 대조한 앱 한 개만 시험 부팅 후보로 허용합니다. */
int dfu_target_mcuboot_schedule_update(int img_num)
{
    if (!nu54Finished || (img_num != 0 && img_num != -1))
    {
        return -EINVAL;
    }
    nu54Finished = false;
    return nu54SdkSchedule(0);
}

/** @brief 다음 SDK 함수 정의와 스트림 호출에만 적용합니다. */
#define dfu_target_mcuboot_init nu54SdkInit
#define dfu_target_mcuboot_write nu54SdkWrite
#define dfu_target_mcuboot_done nu54SdkDone
#define dfu_target_mcuboot_reset nu54SdkReset
#define dfu_target_mcuboot_schedule_update nu54SdkSchedule
#define dfu_target_stream_init(...) nu54BoundedStream(__VA_ARGS__)
