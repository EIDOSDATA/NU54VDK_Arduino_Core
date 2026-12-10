// SPDX-License-Identifier: MIT
#if !defined(ARDUINO_LIBRARY_DISCOVERY_PHASE)
#include <errno.h>
#include <string.h>
#include <zephyr/settings/settings.h>
#include <zephyr/sys/printk.h>
#include "role.h"

extern "C"
{
extern const char transferRole[] = M37_ROLE;
#if M37_LEGACY
int startTransitionBond(void);
#endif
}
void reportStorage();

namespace
{
constexpr char recordKey[] = "nucode/m37-transition";
constexpr uint8_t recordValue[] = {0x4d, 0x33, 0x37, 0x54, 0x01, 0x00, 0xa7, 0x8c,
                                   0xef, 0x20, 0x04, 0x00, 0x9a, 0x5c, 0x6e, 0x18};
}

void transitionCommand(int command)
{
    const int initialized = settings_subsys_init();
    if (initialized != 0)
    {
        printk("M37 INIT_ERROR %d\n", initialized);
        return;
    }

#if M37_LEGACY
    if (command == 'b')
    {
        printk("M37 BLE_START %d\n", startTransitionBond());
        return;
    }
#endif
    if (command != 'v' && command != 'd' && !(M37_LEGACY && command == 's'))
    {
        return;
    }

    uint8_t value[sizeof(recordValue)] = {};
    ssize_t length = settings_load_one(recordKey, value, sizeof(value));
    if (command == 's' && (length == 0 || length == -ENOENT))
    {
        printk("M37 SEED %d\n", settings_save_one(recordKey, recordValue, sizeof(recordValue)));
        length = settings_load_one(recordKey, value, sizeof(value));
    }
    if (command == 'd' && length == sizeof(value) && memcmp(value, recordValue, sizeof(value)) == 0)
    {
        printk("M37 DELETE %d\n", settings_delete(recordKey));
        length = settings_load_one(recordKey, value, sizeof(value));
    }
    reportStorage();
    const bool equal = length == sizeof(value) && memcmp(value, recordValue, sizeof(value)) == 0;
    printk("M37 RECORD role=%s length=%d match=%u\n", transferRole, static_cast<int>(length), equal);
}
#endif
