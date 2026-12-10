/**
 * @file m35_tfm_ns.ino
 * @brief Nordic DK의 Arduino setup과 loop에서 TF-M 실기 fixture를 실행합니다.
 * SPDX-License-Identifier: MIT
 */

#include <Arduino.h>
#include "TfmFixture.h"

void setup()
{
    beginTfmFixture();
}

void loop()
{
    pollTfmFixture();
}
