/**
 * @file MatterBoot.c
 * @brief 읽기 실패와 미확정 부팅을 구분하기 위해 MCUboot의 두 트레일러를 직접 확인합니다.
 */
#include "MatterBoot.h"

#if !defined(ARDUINO_LIBRARY_DISCOVERY_PHASE)
#include <errno.h>
#include <zephyr/storage/flash_map.h>
#include <bootutil/bootutil_public.h>
#include <zephyr/dfu/mcuboot.h>

/** @brief SDK가 잘못된 교환 정보도 NONE으로 반환하므로 보조 슬롯의 원래 바이트를 확인합니다. */
static int secondaryInfoErased(void)
{
    const struct flash_area *area;
    uint8_t info;
    if (flash_area_open(PARTITION_ID(slot1_partition), &area) != 0)
    {
        return -EIO;
    }
    const uint8_t erased = flash_area_erased_val(area);
    const int result = flash_area_read(area, boot_swap_info_off(area), &info, sizeof(info));
    flash_area_close(area);
    return result == 0 && info == erased ? 1 : -EIO;
}

int nu54MatterTrialState(void)
{
    const int swap = mcuboot_swap_type();
    struct boot_swap_state primary = {0};
    struct boot_swap_state secondary = {0};
    if (boot_read_swap_state_by_id(PARTITION_ID(slot0_partition), &primary) != 0 ||
        boot_read_swap_state_by_id(PARTITION_ID(slot1_partition), &secondary) != 0)
    {
        return -EIO;
    }

    if (swap < 0 || swap == BOOT_SWAP_TYPE_PANIC || swap == BOOT_SWAP_TYPE_FAIL ||
        primary.magic == BOOT_MAGIC_BAD || secondary.magic == BOOT_MAGIC_BAD ||
        primary.image_ok == BOOT_FLAG_BAD || secondary.image_ok == BOOT_FLAG_BAD ||
        primary.copy_done == BOOT_FLAG_BAD || secondary.copy_done == BOOT_FLAG_BAD)
    {
        return -EIO;
    }

    /** @brief 교환 중단이나 새 갱신 예약을 정상 시험 부팅으로 오인하지 않습니다. */
    if (swap == BOOT_SWAP_TYPE_REVERT && primary.image_num == 0 && secondary.image_num == 0 &&
        primary.swap_type == BOOT_SWAP_TYPE_TEST && secondary.swap_type == BOOT_SWAP_TYPE_NONE &&
        primary.magic == BOOT_MAGIC_GOOD && primary.copy_done == BOOT_FLAG_SET &&
        primary.image_ok == BOOT_FLAG_UNSET && secondary.magic == BOOT_MAGIC_UNSET &&
        secondary.copy_done == BOOT_FLAG_UNSET && secondary.image_ok == BOOT_FLAG_UNSET)
    {
        return secondaryInfoErased();
    }
    return 0;
}
#endif
