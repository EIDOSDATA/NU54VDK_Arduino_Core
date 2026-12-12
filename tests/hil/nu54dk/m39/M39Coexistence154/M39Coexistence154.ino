/**
 * @file M39Coexistence154.ino
 * @brief Mac의 NUS 에코와 Nordic DK의 IEEE 802.15.4 수신을 한 보드에서 확인합니다.
 *
 * SPDX-License-Identifier: MIT
 */

#include <M39CoexistenceFixture.h>
#include <NUCODE_Radio_IEEE802154.h>

bool radioStarted = false;
bool bleStarted = false;

/** @brief 지정 무선 주소로 상대 DK의 패킷 수신을 시작합니다. */
bool startReceiver()
{
    nucode::radio154::Configuration configuration{};
    configuration.local_address = 2;
    configuration.peer_address = 1;
    return NUCODERadio154.begin(nucode::radio154::Role::receiver, configuration);
}

/** @brief Mac이 시험 보드를 식별할 이름으로 NUS 광고를 시작합니다. */
bool startPeripheral()
{
    return BLESerial.beginPeripheral("NU54-M39-154") && BLESerial.startAdvertising();
}

/** @brief UART를 초기화하고 Mac의 시작 명령을 기다립니다. */
void setup()
{
    Serial.begin(115200);
}

/** @brief 제어 명령, NUS 데이터와 무선 수신 큐를 처리합니다. */
void loop()
{
    m39::control(NUCODERadio154, startReceiver, startPeripheral, radioStarted, bleStarted, 0U);
    m39::serviceBle();
    nucode::radio154::Packet packet{};
    while (NUCODERadio154.read(packet))
    {
        m39::reportRadio(packet);
    }
    delay(1);
}
