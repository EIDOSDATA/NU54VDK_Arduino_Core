/**
 * @file storage_probe.cpp
 * @brief 시험 부팅 및 롤백 후 기존 Settings 레코드를 읽습니다.
 * SPDX-License-Identifier: MIT
 */

#if !defined(ARDUINO_LIBRARY_DISCOVERY_PHASE)
#include <errno.h>
#include <psa/crypto.h>
#include <zephyr/settings/settings.h>
#include <zephyr/sys/byteorder.h>
#include <zephyr/sys/crc.h>
#include <zephyr/sys/printk.h>
#include <zephyr/sys/util.h>


extern "C" const char transferRole[];

namespace
{
constexpr size_t headerBytes = 12;
constexpr size_t payloadBytes = 1024;
constexpr size_t sampleOffset = 992;
constexpr size_t sampleBytes = 32;
uint8_t eeprom[headerBytes + payloadBytes];

struct BondRecord
{
    unsigned int count;
    uint8_t digest[32];
};

int readEeprom(const char *name, size_t size, settings_read_cb read, void *arg, void *context)
{
    if ((name != nullptr && *name != '\0') || size != sizeof(eeprom) ||
        read(arg, eeprom, size) != static_cast<ssize_t>(size))
    {
        return -EINVAL;
    }
    *static_cast<bool *>(context) = true;
    return 0;
}

int readBond(const char *name, size_t size, settings_read_cb read, void *arg, void *context)
{
    auto &record = *static_cast<BondRecord *>(context);
    uint8_t bytes[256];
    size_t digestBytes = 0;
    if (name == nullptr || record.count != 0 || size == 0 || size > sizeof(bytes) ||
        read(arg, bytes, size) != static_cast<ssize_t>(size) ||
        psa_hash_compute(PSA_ALG_SHA_256, bytes, size, record.digest, sizeof(record.digest),
                         &digestBytes) != PSA_SUCCESS || digestBytes != sizeof(record.digest))
    {
        return -EINVAL;
    }
    ++record.count;
    return 0;
}
}

void reportStorage()
{
    static bool complete = false;
    static uint32_t mirror;
    static uint32_t sample;
    static BondRecord bond{};
    if (!complete)
    {
        bool found = false;
        const uint8_t *const payload = eeprom + headerBytes;
        if (settings_subsys_init() != 0 ||
            settings_load_subtree_direct("arduino/eeprom", readEeprom, &found) != 0 || !found ||
            sys_get_le32(eeprom) != 0x45503534U || sys_get_le16(eeprom + 4) != 1U ||
            sys_get_le16(eeprom + 6) != payloadBytes)
        {
            printk("M36 FEATURE FAIL EEPROM\n");
            return;
        }
        mirror = crc32_ieee(payload, payloadBytes);
        sample = crc32_ieee(payload + sampleOffset, sampleBytes);
        if (sys_get_le32(eeprom + 8) != mirror || psa_crypto_init() != PSA_SUCCESS ||
            settings_load_subtree_direct("bt/keys", readBond, &bond) != 0 || bond.count != 1)
        {
            printk("M36 FEATURE FAIL STORAGE\n");
            return;
        }
        complete = true;
    }

    // The local harness compares this digest and keeps it out of shared evidence.
    char digest[2 * sizeof(bond.digest) + 1];
    bin2hex(bond.digest, sizeof(bond.digest), digest, sizeof(digest));
    printk("M36 FEATURE READY %s mirror=%08x sample=%08x bonds=%u proof=%s\n",
           transferRole, mirror, sample, bond.count, digest);
}
#endif
