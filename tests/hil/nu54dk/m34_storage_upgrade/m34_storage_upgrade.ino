/**
 * @file m34_storage_upgrade.ino
 * @brief 같은 loaderless layout의 두 빌드에서 EEPROM과 LittleFS 시험값을 대조합니다.
 * SPDX-License-Identifier: MIT
 */
#include <EEPROM.h>
#include <LittleFS.h>

#if !defined(ARDUINO_LIBRARY_DISCOVERY_PHASE)
#include <string.h>
#include <zephyr/fs/fs.h>
#include <zephyr/storage/flash_map.h>
#include <zephyr/sys/crc.h>

namespace
{
    constexpr char fileName[] = "/nucode-m34-upgrade-check.bin";
    constexpr int offset = 64;
    constexpr uint8_t marker[32] = {
        0x4d, 0x33, 0x34, 0x2d, 0x73, 0x74, 0x6f, 0x72, 0x61, 0x67, 0x65, 0x2d, 0x75, 0x70, 0x67, 0x72,
        0x61, 0x64, 0x65, 0x2d, 0x66, 0x69, 0x78, 0x74, 0x75, 0x72, 0x65, 0x2d, 0x30, 0x30, 0x30, 0x31,
    };
    bool eepromReady = false;
    bool fileSystemReady = false;

    void report(const char *name, bool pass)
    {
        Serial.print(pass ? "M34U PASS " : "M34U FAIL ");
        Serial.println(name);
    }

    void reportCrc()
    {
        uint32_t crc = 0;
        for (int i = 0; i < EEPROM.length(); ++i)
        {
            const uint8_t byte = EEPROM.read(i);
            crc = crc32_ieee_update(crc, &byte, 1);
        }
        Serial.print("M34U EEPROM_CRC32 ");
        Serial.println(crc, HEX);
    }

    bool eepromMatches(const uint8_t (&expected)[sizeof(marker)])
    {
        uint8_t actual[sizeof(marker)]{};
        EEPROM.get(offset, actual);
        return EEPROM.lastError() == EEPROMError::none && memcmp(actual, expected, sizeof(actual)) == 0;
    }

    bool fileMatches()
    {
        File file = LittleFS.open(fileName, FILE_READ);
        uint8_t actual[sizeof(marker)]{};
        return file && file.size() == sizeof(actual) &&
               file.read(actual, sizeof(actual)) == static_cast<int>(sizeof(actual)) &&
               memcmp(actual, marker, sizeof(actual)) == 0;
    }

    bool onlyTestFile()
    {
        if (!fileMatches())
        {
            return false;
        }
        struct fs_dir_t root;
        fs_dir_t_init(&root);
        if (fs_opendir(&root, "/littlefs") != 0)
        {
            return false;
        }
        struct fs_dirent entry{};
        const bool matching = fs_readdir(&root, &entry) == 0 &&
                              entry.type == FS_DIR_ENTRY_FILE && strcmp(entry.name, fileName + 1) == 0 &&
                              fs_readdir(&root, &entry) == 0 && entry.name[0] == '\0';
        return fs_closedir(&root) == 0 && matching;
    }

    /** @brief 파티션 전체가 지워진 상태인지 확인합니다. */
    bool partitionErased(const struct flash_area *area)
    {
        uint8_t block[128];
        for (size_t start = 0; start < area->fa_size; start += sizeof(block))
        {
            if (flash_area_read(area, start, block, sizeof(block)) != 0)
            {
                return false;
            }
            for (const uint8_t byte : block)
            {
                if (byte != 0xff)
                {
                    return false;
                }
            }
        }
        return true;
    }

    /** @brief 초기화는 데이터가 없는 시험 파티션에만 허용합니다. */
    void initializeEmptyPartition()
    {
        const struct flash_area *area = nullptr;
        bool empty = false;
        if (flash_area_open(FIXED_PARTITION_ID(arduino_fs_partition), &area) == 0)
        {
            empty = area->fa_size == 32768 && partitionErased(area);
            flash_area_close(area);
        }
        if (!fileSystemReady && empty)
        {
            fileSystemReady = LittleFS.format();
            report("LITTLEFS_INITIALIZED_FROM_BLANK", fileSystemReady);
        }
        else
        {
            report("LITTLEFS_INITIALIZED_FROM_BLANK", false);
        }
    }

    /** @brief 유일한 파일이 시험값인 경우에만 원래 빈 파티션을 복원합니다. */
    void restoreEmptyPartition()
    {
        if (!fileSystemReady || !onlyTestFile() || !LittleFS.end())
        {
            report("LITTLEFS_BLANK_RESTORED", false);
            return;
        }
        fileSystemReady = false;
        const struct flash_area *area = nullptr;
        bool restored = false;
        if (flash_area_open(FIXED_PARTITION_ID(arduino_fs_partition), &area) == 0)
        {
            restored = area->fa_size == 32768 &&
                       flash_area_erase(area, 0, area->fa_size) == 0 && partitionErased(area);
            flash_area_close(area);
        }
        report("LITTLEFS_BLANK_RESTORED", restored);
    }

    void command(int input)
    {
        uint8_t erased[sizeof(marker)];
        memset(erased, 0xff, sizeof(erased));
        switch (input)
        {
            case 'R':
                report("EEPROM_READY", eepromReady);
                report("LITTLEFS_MOUNT_WITHOUT_FORMAT", fileSystemReady);
                if (eepromReady)
                {
                    reportCrc();
                }
                break;
            case 'E':
                if (!eepromReady || !eepromMatches(erased))
                {
                    report("EEPROM_ERASED_TEST_WINDOW", false);
                    break;
                }
                EEPROM.put(offset, marker);
                report("EEPROM_TEST_WRITTEN", EEPROM.commit() && eepromMatches(marker));
                reportCrc();
                break;
            case 'F':
            {
                if (!fileSystemReady || LittleFS.exists(fileName) || LittleFS.lastError() != FSError::not_found)
                {
                    report("LITTLEFS_TEST_PATH_AVAILABLE", false);
                    break;
                }
                File file = LittleFS.open(fileName, FILE_WRITE);
                const bool written = file && file.write(marker, sizeof(marker)) == sizeof(marker);
                file.close();
                report("LITTLEFS_TEST_WRITTEN", written && onlyTestFile());
                break;
            }
            case 'V':
                report("EEPROM_TEST_PRESERVED", eepromReady && eepromMatches(marker));
                if (eepromReady)
                {
                    reportCrc();
                }
                report("LITTLEFS_TEST_PRESERVED", fileSystemReady && fileMatches());
                break;
            case 'I':
                initializeEmptyPartition();
                break;
            case 'L':
                report("LITTLEFS_TEST_PRESERVED", fileSystemReady && onlyTestFile());
                break;
            case 'Z':
                restoreEmptyPartition();
                break;
            case 'D':
                if (eepromReady && eepromMatches(marker))
                {
                    EEPROM.put(offset, erased);
                    report("EEPROM_TEST_REMOVED", EEPROM.commit() && eepromMatches(erased));
                    reportCrc();
                }
                if (fileSystemReady && fileMatches())
                {
                    report("LITTLEFS_TEST_REMOVED", LittleFS.remove(fileName) && !LittleFS.exists(fileName));
                }
                break;
            default:
                return;
        }
        Serial.println("M34U END");
    }
}

void setup()
{
    Serial.begin(115200);
    eepromReady = EEPROM.begin(EEPROMClass::maximum_size);
    fileSystemReady = LittleFS.begin(false);
}

void loop()
{
    if (Serial.available())
    {
        command(Serial.read());
    }
    delay(1);
}
#endif
