/**
 * @file m43_matter_stream.c
 * @brief 모의 RRAM으로 펌웨어와 같은 수신 검사 경로를 실행합니다.
 */
#include <assert.h>
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>
#include <string.h>

#define BUILD_ASSERT(expr) _Static_assert(expr, #expr)
#define CONFIG_UPDATEABLE_IMAGE_NUMBER 1
#define CONFIG_MCUBOOT_UPDATE_FOOTER_SIZE 0x2000
#define PARTITION_OFFSET(label) 0xb6000U
#define PARTITION_SIZE(label) 0xaa000U
#define PARTITION_DEVICE(label) (&controller)
#define BOOT_SWAP_TYPE_NONE 1

#ifdef CONFIG_DFU_TARGET_MCUBOOT
#include <dfu/dfu_target.h>
#else
typedef void (*dfu_target_callback_t)(int);
#endif
static int controller;
static bool confirmed;
static bool dirty;
static int swap;
static unsigned written;
static unsigned scheduled;
static unsigned opens;
static bool closed;
static bool writeError;
static unsigned resets;
static bool resetError;
static uint8_t block[256];

struct dfu_target_stream_init
{
    int *fdev;
    size_t offset;
    size_t size;
};

static bool boot_is_img_confirmed(void)
{
    return confirmed;
}

static int mcuboot_swap_type(void)
{
    return swap;
}

static int flash_read(const int *dev, size_t from, void *buf, size_t len)
{
    assert(dev == &controller && from >= 0xb6000 && from + len <= 0xb7000);
    memset(buf, dirty ? 0 : 0xff, len);
    return 0;
}

static int dfu_target_stream_init(const struct dfu_target_stream_init *stream)
{
    assert(stream->offset == 0xb7000 && stream->size == 0xa6000);
    assert(stream->offset + stream->size == 0x15d000);
    ++opens;
    written = 0;
    return 0;
}

#include "matter_stream.h"

/** @brief 실제 SDK와 같은 함수명과 원래의 슬롯 전체 범위를 넘깁니다. */
int dfu_target_mcuboot_init(size_t size, int image, dfu_target_callback_t callback)
{
    assert(size <= 0xa6000 && image == 0 && callback == NULL);
    return dfu_target_stream_init(&(struct dfu_target_stream_init){
        .fdev = &controller, .offset = 0xb6000, .size = 0xaa000
    });
}

int dfu_target_mcuboot_write(const void *buf, size_t len)
{
    assert(buf == block && len <= sizeof(block));
    if (writeError)
    {
        return -EIO;
    }
    written += len;
    return 0;
}

int dfu_target_mcuboot_done(bool successful)
{
    closed = successful;
    return 0;
}

int dfu_target_mcuboot_reset(void)
{
    ++resets;
    return resetError ? -EIO : 0;
}

int dfu_target_mcuboot_schedule_update(int image)
{
    assert(image == 0);
    ++scheduled;
    return 0;
}

#undef dfu_target_mcuboot_init
#undef dfu_target_mcuboot_write
#undef dfu_target_mcuboot_done
#undef dfu_target_mcuboot_reset
#undef dfu_target_mcuboot_schedule_update

#ifdef CONFIG_DFU_TARGET_MCUBOOT
/** @brief SDK의 실제 대상 선택 코드를 링크하기 위한 모의 이미지 식별자입니다. */
bool dfu_target_mcuboot_identify(const void *buf)
{
    return buf == block;
}

/** @brief 실제 대상 선택 코드가 조회할 수 있는 수신 길이입니다. */
int dfu_target_mcuboot_offset_get(size_t *offset)
{
    *offset = written;
    return 0;
}
#endif

/** @brief 실제 장비 없이 거부 조건과 정확한 슬롯 끝까지의 수신을 검사합니다. */
int main(void)
{
    for (unsigned flags = 0; flags < 32; ++flags)
    {
        assert(nu54MatterCanConfirm(flags & 1, flags & 2, flags & 4, flags & 8, flags & 16) == (flags == 31));
    }
    swap = BOOT_SWAP_TYPE_NONE;
    assert(dfu_target_mcuboot_init(4096, 0, NULL) < 0);
    confirmed = true;
    swap = -1;
    assert(dfu_target_mcuboot_init(4096, 0, NULL) < 0);
    swap = BOOT_SWAP_TYPE_NONE;
    dirty = true;
    assert(dfu_target_mcuboot_init(4096, 0, NULL) < 0);
    dirty = false;
    assert(dfu_target_mcuboot_init(0, 0, NULL) < 0);
    assert(dfu_target_mcuboot_init(0xa6001, 0, NULL) < 0);
    assert(dfu_target_mcuboot_init(SIZE_MAX, 0, NULL) < 0);
    assert(dfu_target_mcuboot_init(4096, -1, NULL) < 0);
    assert(dfu_target_mcuboot_init(4096, 1, NULL) < 0);
    assert(opens == 0);
#ifdef CONFIG_DFU_TARGET_MCUBOOT
    dirty = true;
    assert(dfu_target_init(DFU_TARGET_IMAGE_TYPE_MCUBOOT, 0, 4096, NULL) == -EBUSY);
    assert(dfu_target_reset() == 0 && resets == 0);
    dirty = false;
    assert(dfu_target_init(DFU_TARGET_IMAGE_TYPE_MCUBOOT, 0, 4096, NULL) == 0);
    assert(dfu_target_write(block, sizeof(block)) == 0);
    resetError = true;
    assert(dfu_target_reset() == -EIO);
    assert(dfu_target_write(block, sizeof(block)) < 0);
    resetError = false;
    assert(dfu_target_reset() == 0 && resets == 2);
#else
    assert(dfu_target_mcuboot_reset() == 0 && resets == 0);
#endif
    assert(dfu_target_mcuboot_init(4096, 0, NULL) == 0);
    assert(dfu_target_mcuboot_init(4096, 0, NULL) < 0);
    assert(dfu_target_mcuboot_write(block, 256) == 0);
    assert(dfu_target_mcuboot_done(true) < 0 && !closed);
    assert(dfu_target_mcuboot_schedule_update(-1) < 0);
    assert(dfu_target_mcuboot_init(4096, 0, NULL) == 0);
    assert(dfu_target_mcuboot_write(block, SIZE_MAX) < 0 && written == 0);
    assert(dfu_target_mcuboot_reset() == 0);
    assert(dfu_target_mcuboot_init(4096, 0, NULL) == 0);
    writeError = true;
    assert(dfu_target_mcuboot_write(block, 256) < 0);
    writeError = false;
    assert(dfu_target_mcuboot_write(block, 256) < 0);
    assert(dfu_target_mcuboot_done(false) == 0 && !closed);
    assert(dfu_target_mcuboot_schedule_update(0) < 0);
    assert(dfu_target_mcuboot_init(0xa6000, 0, NULL) == 0);
    for (size_t offset = 0; offset < 0xa6000; offset += sizeof(block))
    {
        assert(dfu_target_mcuboot_write(block, sizeof(block)) == 0);
    }
    assert(dfu_target_mcuboot_done(true) == 0 && closed);
    assert(written == 0xa6000 && scheduled == 0);
    assert(dfu_target_mcuboot_schedule_update(1) < 0);
    assert(dfu_target_mcuboot_schedule_update(-1) == 0);
    assert(dfu_target_mcuboot_schedule_update(0) < 0 && scheduled == 1);
    return 0;
}
