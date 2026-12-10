// SPDX-License-Identifier: MIT
void transitionCommand(int command);

void setup()
{
    Serial.begin(115200);
}

void loop()
{
    if (Serial.available() > 0)
    {
        transitionCommand(Serial.read());
    }
    delay(1);
}
