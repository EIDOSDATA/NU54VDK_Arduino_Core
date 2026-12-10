// SPDX-License-Identifier: MIT
#include "role.h"

void m37Command(int command);

void setup()
{
    Serial.begin(115200);
}

void loop()
{
    if (Serial.available() > 0)
    {
        m37Command(Serial.read());
    }
    delay(1);
}
