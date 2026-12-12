/**
 * @file M39CoexistenceEsb.ino
 * @brief Mac의 NUS 에코와 Nordic DK의 ESB 수신을 한 보드에서 확인합니다.
 *
 * SPDX-License-Identifier: MIT
 */

#include <M39CoexistenceFixture.h>
#include <NUCODE_Radio_ESB.h>

bool radioStarted = false;
bool bleStarted = false;

/** @brief 지정 무선 주소로 상대 DK의 패킷 수신을 시작합니다. */
bool startReceiver()
{
    nucode::esb::Configuration configuration{};
    configuration.channel = 40;
    return NUCODEEsb.begin(nucode::esb::Role::primary_receiver, configuration);
}

/** @brief Mac이 시험 보드를 식별할 이름으로 NUS 광고를 시작합니다. */
bool startPeripheral()
{
    return BLESerial.beginPeripheral("NU54-M39-ESB") && BLESerial.startAdvertising();
}

/** @brief UART를 초기화하고 Mac의 시작 명령을 기다립니다. */
void setup()
{
    Serial.begin(115200);
}

/** @brief 제어 명령, NUS 데이터와 무선 수신 큐를 처리합니다. */
void loop()
{
    m39::control(NUCODEEsb, startReceiver, startPeripheral, radioStarted, bleStarted,
                 NUCODEEsb.statistics().timeslot_failures);
    m39::serviceBle();
    nucode::esb::Packet packet{};
    while (NUCODEEsb.read(packet))
    {
        m39::reportRadio(packet);
    }
    delay(1);
}
