/** @file @brief SWD 실기 명령으로 MCUboot 외장 보조 슬롯을 준비합니다.
 * SPDX-License-Identifier: MIT
 */

#include <errno.h>
#include <zephyr/drivers/flash.h>
#include <zephyr/kernel.h>
#include <zephyr/storage/flash_map.h>
#include <zephyr/sys/printk.h>

#include <bootutil/boot_hooks.h>
#include <bootutil/bootutil_public.h>

#define M36_SECTOR_BYTES 4096U
#define M36_TRAILER_BYTES (2U * M36_SECTOR_BYTES)
#define M36_CHUNK_BYTES M36_SECTOR_BYTES
#define M36_READY 0x4d333658U

enum m36_external_action
{
    M36_EXTERNAL_BLANK = 1,
    M36_EXTERNAL_BEGIN = 2,
    M36_EXTERNAL_WRITE = 3,
    M36_EXTERNAL_READ = 4,
    M36_EXTERNAL_TRIAL = 5,
    M36_EXTERNAL_CLEAR = 6,
    M36_EXTERNAL_BOOT = 7,
};

struct m36_external_mailbox
{
    uint32_t ready;
    uint32_t command;
    uint32_t offset;
    uint32_t length;
    int32_t status;
    uint32_t jedec;
    uint32_t area_offset;
    uint32_t area_size;
    uint32_t sector_size;
    uint32_t write_alignment;
    uint32_t received;
    uint32_t declared;
    uint8_t data[M36_CHUNK_BYTES];
};

static volatile struct m36_external_mailbox m36_external_mailbox;
static uint8_t m36_flash_buffer[M36_CHUNK_BYTES];

BUILD_ASSERT(offsetof(struct m36_external_mailbox, data) == 48U);
BUILD_ASSERT(PARTITION_SIZE(slot1_partition) == 0x09f000U);

static int check_blank(const struct flash_area *area)
{
    for (size_t offset = 0; offset < flash_area_get_size(area); offset += sizeof(m36_flash_buffer))
    {
        const int status = flash_area_read(area, offset, m36_flash_buffer, sizeof(m36_flash_buffer));
        if (status != 0)
        {
            return status;
        }
        for (size_t i = 0; i < sizeof(m36_flash_buffer); ++i)
        {
            if (m36_flash_buffer[i] != 0xffU)
            {
                return -ENODATA;
            }
        }
    }
    return 0;
}

static int clear_slot(const struct flash_area *area)
{
    m36_external_mailbox.declared = 0;
    m36_external_mailbox.received = 0;
    return flash_area_erase(area, 0, flash_area_get_size(area));
}

static int handle_transfer(const struct flash_area *area, uint32_t command)
{
    const uint32_t offset = m36_external_mailbox.offset;
    const uint32_t length = m36_external_mailbox.length;
    const uint32_t declared = m36_external_mailbox.declared;
    const uint32_t received = m36_external_mailbox.received;
    const size_t size = flash_area_get_size(area);
    int status;

    switch (command)
    {
        case M36_EXTERNAL_BLANK:
            return check_blank(area);

        case M36_EXTERNAL_BEGIN:
            if (length < M36_SECTOR_BYTES || length > size - M36_SECTOR_BYTES - M36_TRAILER_BYTES)
            {
                return -EINVAL;
            }
            status = clear_slot(area);
            if (status == 0)
            {
                m36_external_mailbox.declared = length;
            }
            return status;

        case M36_EXTERNAL_WRITE:
            if (offset != received || length == 0 || length > M36_CHUNK_BYTES ||
                length > declared - received)
            {
                return -EINVAL;
            }
            for (size_t i = 0; i < length; ++i)
            {
                m36_flash_buffer[i] = m36_external_mailbox.data[i];
            }
            status = flash_area_write(area, M36_SECTOR_BYTES + offset, m36_flash_buffer, length);
            if (status == 0)
            {
                m36_external_mailbox.received = received + length;
            }
            return status;

        case M36_EXTERNAL_READ:
            if (offset >= size || length > size - offset || length == 0 || length > M36_CHUNK_BYTES)
            {
                return -EINVAL;
            }
            status = flash_area_read(area, offset, m36_flash_buffer, length);
            if (status == 0)
            {
                for (size_t i = 0; i < length; ++i)
                {
                    m36_external_mailbox.data[i] = m36_flash_buffer[i];
                }
            }
            return status;

        case M36_EXTERNAL_TRIAL:
            if (declared == 0 || received != declared)
            {
                return -EINVAL;
            }
            return boot_set_pending(0);

        case M36_EXTERNAL_CLEAR:
            return clear_slot(area);

        default:
            return -EINVAL;
    }
}

/** @brief 실기 준비 뒤 항상 MCUboot의 기본 서명 검사와 부팅 경로로 돌아갑니다. */
fih_ret boot_go_hook(struct boot_rsp *rsp)
{
    ARG_UNUSED(rsp);
    const struct flash_area *area;
    struct flash_pages_info first;
    struct flash_pages_info last;
    uint8_t jedec[3];

    if (flash_area_open(PARTITION_ID(slot1_partition), &area) != 0)
    {
        FIH_RET(FIH_BOOT_HOOK_REGULAR);
    }
    const struct device *dev = flash_area_get_device(area);
    const off_t offset = flash_area_get_off(area);
    const size_t size = flash_area_get_size(area);
    if (dev != DEVICE_DT_GET(DT_NODELABEL(mx25r64)) || !device_is_ready(dev) ||
        flash_read_jedec_id(dev, jedec) != 0 ||
        flash_get_page_info_by_offs(dev, offset, &first) != 0 ||
        flash_get_page_info_by_offs(dev, offset + size - 1U, &last) != 0 ||
        first.size != M36_SECTOR_BYTES || last.size != M36_SECTOR_BYTES ||
        flash_area_align(area) != 1U)
    {
        printk("M36 EXT SPI_NOR_NOT_READY\n");
        flash_area_close(area);
        FIH_RET(FIH_BOOT_HOOK_REGULAR);
    }

    m36_external_mailbox.jedec = ((uint32_t)jedec[0] << 16) | ((uint32_t)jedec[1] << 8) | jedec[2];
    m36_external_mailbox.area_offset = offset;
    m36_external_mailbox.area_size = size;
    m36_external_mailbox.sector_size = first.size;
    m36_external_mailbox.write_alignment = flash_area_align(area);
    m36_external_mailbox.ready = M36_READY;

    int64_t deadline = k_uptime_get() + 4500;
    while (k_uptime_get() < deadline)
    {
        const uint32_t command = m36_external_mailbox.command;
        if (command == M36_EXTERNAL_BOOT)
        {
            m36_external_mailbox.status = 0;
            m36_external_mailbox.command = 0;
            break;
        }
        if (command != 0)
        {
            m36_external_mailbox.status = handle_transfer(area, command);
            m36_external_mailbox.command = 0;
            deadline = k_uptime_get() + 20000;
        }
        k_sleep(K_MSEC(5));
    }
    m36_external_mailbox.ready = 0;
    flash_area_close(area);
    FIH_RET(FIH_BOOT_HOOK_REGULAR);
}
