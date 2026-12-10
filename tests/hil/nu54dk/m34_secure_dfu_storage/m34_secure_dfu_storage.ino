/** @file @brief 서명 업데이트 전 EEPROM과 인증 BLE 본딩을 준비합니다.
 * SPDX-License-Identifier: MIT
 */
#include <EEPROM.h>
#include <NUCODE_BLE_DFU.h>

#if !defined(ARDUINO_LIBRARY_DISCOVERY_PHASE)
#include "DfuStorageFixture.h"

void setup()
{
    m34::dfu::setup(true);
}

void loop()
{
    m34::dfu::poll();
}
#endif
