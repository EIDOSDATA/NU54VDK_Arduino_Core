/** @file @brief 서명 업데이트 뒤 EEPROM과 저장된 인증 BLE 본딩을 확인합니다.
 * SPDX-License-Identifier: MIT
 */
#include <EEPROM.h>
#include <NUCODE_BLE_DFU.h>

#if !defined(ARDUINO_LIBRARY_DISCOVERY_PHASE)
#include "../m34_secure_dfu_storage/DfuStorageFixture.h"

void setup()
{
    m34::dfu::setup(false);
}

void loop()
{
    m34::dfu::poll();
}
#endif
