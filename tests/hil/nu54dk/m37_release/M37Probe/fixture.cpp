// SPDX-License-Identifier: MIT
#if !defined(ARDUINO_LIBRARY_DISCOVERY_PHASE)
#include <errno.h>
#include <string.h>
#include <zephyr/device.h>
#include <zephyr/drivers/flash.h>
#include <zephyr/settings/settings.h>
#include <zephyr/sys/printk.h>
#include "role.h"

namespace
{
constexpr char recordKey[] = "nucode/m37-fixture";
constexpr uint8_t recordValue[] = {0x4d, 0x33, 0x37, 0x01, 0x00, 0x49, 0xff, 0x13,
                                   0x78, 0x00, 0x36, 0x9d, 0x20, 0x5b, 0xcb, 0x7f};
constexpr off_t secureCanary = 0x16bf00;
alignas(16) const uint8_t updateValue[] = {0x25, 0x28, 0xa9, 0xff, 0x60, 0x4f, 0x6c, 0x15,
                                         0xd7, 0xb8, 0x13, 0x19, 0x88, 0x02, 0x73, 0xbe};
}

extern "C"
{
alignas(16) extern const uint8_t m37CodeCanary[] = {0x4d, 0x33, 0x37, 0x43, 0x4f, 0x44, 0x45, 0x21,
                                                 0xb0, 0xa1, 0x92, 0x83, 0x74, 0x65, 0x56, 0x47};
}

void m37Command(int command)
{
    const int initialized = settings_subsys_init();
    if (initialized != 0)
    {
        printk("M37 INIT_ERROR %d\n", initialized);
        return;
    }
    if (command == 'v' || (M37_LEGACY && (command == 's' || command == 'd')))
    {
        uint8_t value[sizeof(recordValue)] = {};
        ssize_t status = settings_load_one(recordKey, value, sizeof(value));
        if (command == 's' && (status == 0 || status == -ENOENT))
        {
            const int result = settings_save_one(recordKey, recordValue, sizeof(recordValue));
            printk("M37 SEED %d\n", result);
            status = settings_load_one(recordKey, value, sizeof(value));
        }
        if (command == 'd' && status == sizeof(value) && memcmp(value, recordValue, sizeof(value)) == 0)
        {
            const int result = settings_delete(recordKey);
            printk("M37 DELETE %d\n", result);
            status = settings_load_one(recordKey, value, sizeof(value));
        }
        const bool equal = status == sizeof(value) && memcmp(value, recordValue, sizeof(value)) == 0;
        printk("M37 RECORD role=%s length=%d match=%u\n", M37_ROLE, static_cast<int>(status), equal);
    }
    if (!M37_LEGACY && (command == 'p' || command == 'q'))
    {
        const off_t address = command == 'p' ? reinterpret_cast<uintptr_t>(m37CodeCanary) : secureCanary;
        printk("M37 WRITE_BEGIN %s 0x%08x\n", M37_ROLE, static_cast<unsigned int>(address));
        const int result = flash_write(DEVICE_DT_GET(DT_CHOSEN(zephyr_flash_controller)),
                                       address, updateValue, sizeof(updateValue));
        printk("M37 WRITE_RETURN %d\n", result);
    }
}
#endif
