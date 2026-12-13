/**
 * @file NUCODE_Matter.cpp
 * @brief 스케치의 setup과 loop를 대체하지 않고 Matter 서버를 시작합니다.
 */
#include "NUCODE_Matter.h"

#if !defined(ARDUINO_LIBRARY_DISCOVERY_PHASE)
#include "app/matter_init.h"

bool nucode::Matter::begin()
{
    if (Nrf::Matter::PrepareServer() != CHIP_NO_ERROR)
    {
        return false;
    }
    return Nrf::Matter::StartServer() == CHIP_NO_ERROR;
}
#endif
