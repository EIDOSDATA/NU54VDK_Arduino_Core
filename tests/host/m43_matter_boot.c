/**
 * @file m43_matter_boot.c
 * @brief 시험 부팅 후보를 판정하는 실제 코드에 트레일러 읽기 실패와 잘못된 플래그를 주입합니다.
 */
#include <assert.h>
#include <stdint.h>
#include <stddef.h>

#define PARTITION_ID(label) label

enum
{
    slot0_partition = 5,
    slot1_partition = 6,
    BOOT_SWAP_TYPE_NONE = 1,
    BOOT_SWAP_TYPE_TEST = 2,
    BOOT_SWAP_TYPE_PERM = 3,
    BOOT_SWAP_TYPE_REVERT = 4,
    BOOT_SWAP_TYPE_FAIL = 5,
    BOOT_SWAP_TYPE_PANIC = 255,
    BOOT_MAGIC_GOOD = 1,
    BOOT_MAGIC_BAD = 2,
    BOOT_MAGIC_UNSET = 3,
    BOOT_FLAG_SET = 1,
    BOOT_FLAG_BAD = 2,
    BOOT_FLAG_UNSET = 3
};

struct boot_swap_state
{
    uint8_t magic;
    uint8_t swap_type;
    uint8_t copy_done;
    uint8_t image_ok;
    uint8_t image_num;
};

static int failed;
static int action = BOOT_SWAP_TYPE_REVERT;
static struct boot_swap_state primary = {BOOT_MAGIC_GOOD, BOOT_SWAP_TYPE_TEST, BOOT_FLAG_SET,
                                         BOOT_FLAG_UNSET, 0};
static struct boot_swap_state secondary = {BOOT_MAGIC_UNSET, BOOT_SWAP_TYPE_NONE, BOOT_FLAG_UNSET,
                                           BOOT_FLAG_UNSET, 0};

static int mcuboot_swap_type(void)
{
    return action;
}

static int boot_read_swap_state_by_id(int slot, struct boot_swap_state *state)
{
    assert(slot == slot0_partition || slot == slot1_partition);
    if (failed == slot)
    {
        return -1;
    }
    *state = slot == slot0_partition ? primary : secondary;
    return 0;
}

struct flash_area
{
    uint8_t info;
};

static struct flash_area area = {UINT8_MAX};
static int opened;

static int flash_area_open(int slot, const struct flash_area **out)
{
    assert(slot == slot1_partition && !opened);
    if (failed == 1)
    {
        return -1;
    }
    opened = 1;
    *out = &area;
    return 0;
}

static void flash_area_close(const struct flash_area *input)
{
    assert(input == &area && opened);
    opened = 0;
}

static uint8_t flash_area_erased_val(const struct flash_area *input)
{
    assert(input == &area && opened);
    return UINT8_MAX;
}

static uint32_t boot_swap_info_off(const struct flash_area *input)
{
    assert(input == &area && opened);
    return 1234;
}

static int flash_area_read(const struct flash_area *input, uint32_t offset, void *out, size_t size)
{
    assert(input == &area && opened && offset == 1234 && size == 1);
    if (failed == 2)
    {
        return -1;
    }
    *(uint8_t *)out = input->info;
    return 0;
}

#include "internal/MatterBoot.c"

/** @brief 판독 실패, 새 예약과 손상은 어느 경우에도 후보가 될 수 없습니다. */
int main(void)
{
    assert(nu54MatterTrialState() == 1);
    failed = slot0_partition;
    assert(nu54MatterTrialState() < 0);
    failed = slot1_partition;
    assert(nu54MatterTrialState() < 0);
    failed = 1;
    assert(nu54MatterTrialState() < 0 && !opened);
    failed = 2;
    assert(nu54MatterTrialState() < 0 && !opened);
    failed = 0;

    for (action = -1; action <= BOOT_SWAP_TYPE_PANIC; ++action)
    {
        assert((nu54MatterTrialState() == 1) == (action == BOOT_SWAP_TYPE_REVERT));
    }
    action = BOOT_SWAP_TYPE_REVERT;
    uint8_t *fields[] = {&primary.magic,       &primary.copy_done,  &primary.image_ok,
                         &primary.swap_type,   &primary.image_num,  &secondary.magic,
                         &secondary.copy_done, &secondary.image_ok, &secondary.swap_type,
                         &secondary.image_num, &area.info};
    for (size_t i = 0; i < sizeof(fields) / sizeof(fields[0]); ++i)
    {
        const uint8_t original = *fields[i];
        for (int value = 0; value <= UINT8_MAX; ++value)
        {
            *fields[i] = (uint8_t)value;
            assert((nu54MatterTrialState() == 1) == (value == original));
        }
        *fields[i] = original;
        assert(!opened);
    }
    return 0;
}
