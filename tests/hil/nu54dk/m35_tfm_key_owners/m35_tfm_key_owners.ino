/**
 * @file m35_tfm_key_owners.ino
 * @brief Arduino 런타임에서 두 TF-M PSA 호출자의 키 소유권을 검증합니다.
 * SPDX-License-Identifier: MIT
 */

#include <Arduino.h>
#include "KeyOwnerFixture.h"

void setup()
{
    beginKeyOwnerFixture();
}

void loop()
{
    pollKeyOwnerFixture();
}
