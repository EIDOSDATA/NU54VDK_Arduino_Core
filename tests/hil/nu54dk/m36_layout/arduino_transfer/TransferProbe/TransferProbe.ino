/* SPDX-License-Identifier: MIT */

#include "role.h"

extern "C" const char transferRole[] = M36_TRANSFER_ROLE;
void reportStorage();

void setup()
{
    Serial.begin(115200);
}

void loop()
{
    reportStorage();
    delay(1000);
}
