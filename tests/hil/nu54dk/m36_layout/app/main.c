/** @file @brief M36 시험 부팅에서 기존 앱 저장소를 읽어 확인합니다.
 * SPDX-License-Identifier: MIT
 */

#include <errno.h>
#include <psa/crypto.h>
#include <zephyr/devicetree.h>
#include <zephyr/kernel.h>
#include <zephyr/settings/settings.h>
#include <zephyr/sys/byteorder.h>
#include <zephyr/sys/crc.h>
#include <zephyr/sys/printk.h>

#ifdef CONFIG_M36_CONFIRM_HIL
#include <tfm_platform_api.h>
#include "../confirm_request.h"
#endif

#define EEPROM_PAYLOAD_BYTES 1024U
#define EEPROM_HEADER_BYTES 12U
#define EEPROM_TEST_OFFSET 992U
#define EEPROM_TEST_BYTES 32U

static uint8_t eeprom[EEPROM_HEADER_BYTES + EEPROM_PAYLOAD_BYTES];

#ifdef CONFIG_BT
int m36_start_bond_check(void);
#endif
#ifdef CONFIG_M36_KMU_HIL
void m36_kmu_console(void);
#endif

static int read_eeprom(const char *name, size_t size, settings_read_cb read,
                       void *arg, void *context)
{
    if ((name != NULL && name[0] != '\0') || size != sizeof(eeprom) ||
        read(arg, eeprom, size) != (ssize_t)size)
    {
        return -EINVAL;
    }
    *(bool *)context = true;
    return 0;
}

static int count_records(const char *name, size_t size, settings_read_cb read,
                         void *arg, void *context)
{
    ARG_UNUSED(read);
    ARG_UNUSED(arg);
    if (name != NULL && size != 0U)
    {
        ++*(unsigned int *)context;
    }
    return 0;
}

#ifdef CONFIG_M36_CONFIRM_HIL
static volatile uint32_t m36_confirmation_requested;

/** @brief Non-secure RAM의 실기 제어값으로 현재 부팅의 확정 요청을 시작합니다. */
static void m36_wait_for_confirmation(void)
{
    printk("M36 NS CONFIRM_WAIT\n");
    while (m36_confirmation_requested != 1U)
    {
        k_sleep(K_MSEC(10));
    }
    m36_confirmation_requested = 0U;
    printk("M36 NS CONFIRM_REQUEST\n");
    const enum tfm_platform_err_t status =
        tfm_platform_ioctl(M36_HIL_CONFIRM_REQUEST, NULL, NULL);
    printk("M36 NS CONFIRM_RESULT status=%d\n", (int)status);
}
#endif

int main(void)
{
    bool found = false;
    unsigned int bonds = 0;
    uint8_t rng[16];
#ifdef CONFIG_M36_CONFIRM_HIL
    /* 전원 재인가 후 USB UART가 다시 나타날 시간을 둡니다. */
    k_sleep(K_SECONDS(5));
#endif
    int status = settings_subsys_init();

#if DT_NODE_HAS_STATUS(DT_NODELABEL(m36_trial), okay)
    printk("M36 NS image=trial\n");
#else
    printk("M36 NS image=baseline\n");
#endif
    if (status != 0)
    {
        printk("M36 NS FAIL settings_init=%d\n", status);
        return 0;
    }
    status = settings_load_subtree_direct("arduino/eeprom", read_eeprom, &found);
    const uint8_t *payload = eeprom + EEPROM_HEADER_BYTES;
    const uint32_t mirror = crc32_ieee(payload, EEPROM_PAYLOAD_BYTES);
    if (status != 0 || !found || sys_get_le32(eeprom) != 0x45503534U ||
        sys_get_le16(eeprom + 4) != 1U || sys_get_le16(eeprom + 6) != EEPROM_PAYLOAD_BYTES ||
        sys_get_le32(eeprom + 8) != mirror)
    {
        printk("M36 NS FAIL eeprom status=%d found=%d\n", status, found);
        return 0;
    }
    printk("M36 NS EEPROM mirror=%08x sample=%08x\n", mirror,
           crc32_ieee(payload + EEPROM_TEST_OFFSET, EEPROM_TEST_BYTES));
    status = settings_load_subtree_direct("bt/keys", count_records, &bonds);
    if (status != 0 || psa_crypto_init() != PSA_SUCCESS ||
        psa_generate_random(rng, sizeof(rng)) != PSA_SUCCESS)
    {
        printk("M36 NS FAIL services settings=%d\n", status);
        return 0;
    }
    printk("M36 NS READY bond_records=%u psa_rng=%u\n", bonds, (unsigned int)sizeof(rng));
#ifdef CONFIG_M36_KMU_HIL
    m36_kmu_console();
#endif
#ifdef CONFIG_BT
    status = m36_start_bond_check();
    if (status != 0)
    {
        printk("M36 NS FAIL fs_ble=%d\n", status);
        return 0;
    }
#endif
#ifdef CONFIG_M36_CONFIRM_HIL
    m36_wait_for_confirmation();
#endif
    return 0;
}
