/**
 * @file m34_psa_kmu.ino
 * @brief 전원 재인가 전후 KMU AES 키의 수명과 내보내기 정책을 확인합니다.
 * SPDX-License-Identifier: MIT
 */
#include <NUCODE_Crypto.h>

#if !defined(ARDUINO_LIBRARY_DISCOVERY_PHASE)

#include "KmuLifecycle.h"

namespace
{
    namespace kmu = m34::kmu;
    bool ready = false;
    char line[2 + kmu::frameSize * 2 + 1]{};
    size_t lineLength = 0;
    bool overflow = false;

    void process()
    {
        if (strcmp(line, "READY") == 0)
        {
            kmu::check(kmu::createdThisBoot ? "KMU_ACTIVE_BOOT" : "KMU_READY", ready);
        }
        else if (ready && strcmp(line, "SEED") == 0)
        {
            kmu::seed();
        }
        else if (ready && strncmp(line, "V ", 2) == 0)
        {
            kmu::verifyAfterPower(line + 2, lineLength - 2);
        }
        else
        {
            kmu::check("KMU_COMMAND", false);
        }
        Serial.println("M34 END");
    }
}

void setup()
{
    Serial.begin(115200);
    ready = nucode::crypto::begin() == nucode::crypto::Status::ok;
}

void loop()
{
    for (int value; (value = Serial.read()) >= 0;)
    {
        if (value == '\n')
        {
            if (!overflow && lineLength != 0)
            {
                line[lineLength] = '\0';
                process();
            }
            lineLength = 0;
            overflow = false;
        }
        else if (value != '\r' && !overflow)
        {
            if (lineLength >= sizeof(line) - 1)
            {
                overflow = true;
            }
            else
            {
                line[lineLength++] = static_cast<char>(value);
            }
        }
    }
    delay(1);
}

#endif
