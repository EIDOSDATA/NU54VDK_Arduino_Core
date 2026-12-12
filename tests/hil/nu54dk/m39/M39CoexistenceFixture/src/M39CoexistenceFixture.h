/**
 * @file M39CoexistenceFixture.h
 * @brief M39 공존 시험의 NUS 에코와 DUT UART 제어를 제공합니다.
 *
 * SPDX-License-Identifier: MIT
 */
#pragma once

#include <Arduino.h>
#include <NUCODE_BLE.h>
#include <NUCODE_Radio_Coexistence.h>

namespace m39
{
    /** @brief LF로 끝나는 시험 프레임을 최소 ATT MTU 안에서 한 알림으로 돌려줍니다. */
    inline void serviceBle()
    {
        static std::uint8_t frame[20]{};
        static std::size_t used = 0;
        static bool overflow = false;
        BLESerial.poll();
        if (!BLESerial.connected())
        {
            used = 0;
            overflow = false;
            return;
        }
        while (BLESerial.available() > 0)
        {
            const int value = BLESerial.read();
            if (value < 0)
            {
                break;
            }
            if (used < sizeof(frame))
            {
                frame[used++] = static_cast<std::uint8_t>(value);
            }
            else
            {
                overflow = true;
            }
            if (value != '\n')
            {
                continue;
            }
            if (overflow || BLESerial.write(frame, used) != used)
            {
                Serial.print("M39 COEX ECHO_ERROR ");
                Serial.println(BLESerial.lastDriverError());
            }
            used = 0;
            overflow = false;
        }
    }

    /** @brief UART에서 한 글자 명령을 읽어 BLE·무선 역할의 수명과 통계를 확인합니다. */
    template <typename Radio>
    void control(Radio &radio, bool (*startRadio)(), bool (*startBle)(), bool &radioStarted,
                 bool &bleStarted, unsigned long timeslotFailures)
    {
        while (Serial.available() > 0)
        {
            const int command = Serial.read();
            if (command == 'B')
            {
                const bool monitor = bleStarted ? NUCODECoexistence.healthy() : NUCODECoexistence.begin();
                bleStarted = monitor && (bleStarted || startBle());
                NUCODECoexistence.setActive(nucode::coexistence::Protocol::ble, bleStarted);
                if (!bleStarted)
                {
                    BLESerial.end();
                    NUCODECoexistence.stop();
                }
                Serial.print("M39 COEX BLE ");
                Serial.print(bleStarted ? 1 : 0);
                Serial.print(" monitor=");
                Serial.println(monitor ? 1 : 0);
            }
            else if (command == 'S')
            {
                const bool stopped = radio.stop();
                if (stopped)
                {
                    radioStarted = false;
                }
                Serial.print("M39 COEX STOP ");
                Serial.println(stopped ? 1 : 0);
            }
            else if (command == 'R')
            {
                radioStarted = radioStarted || startRadio();
                Serial.print("M39 COEX START ");
                Serial.println(radioStarted ? 1 : 0);
            }
            else if (command == 'E')
            {
                const auto ble = nucode::coexistence::Protocol::ble;
                const bool wasActive = NUCODECoexistence.healthy() && NUCODECoexistence.statistics(ble).active;
                BLESerial.end();
                bleStarted = false;
                NUCODECoexistence.stop();
                const bool stopped = !NUCODECoexistence.healthy() && !NUCODECoexistence.statistics(ble).active;
                Serial.print("M39 COEX END monitor=");
                Serial.println(wasActive && stopped && !radioStarted ? 1 : 0);
            }
            else if (command == '?')
            {
                const auto stats = radio.statistics();
                Serial.print("M39 COEX STATS rx=");
                Serial.print(stats.rx_received);
                Serial.print(" duplicate=");
                Serial.print(stats.rx_duplicates);
                Serial.print(" corrupt=");
                Serial.print(stats.rx_hash_failures);
                Serial.print(" dropped=");
                Serial.print(stats.rx_dropped);
                Serial.print(" timeslot_failures=");
                Serial.print(timeslotFailures);
                Serial.print(" ble_dropped_bytes=");
                Serial.print(BLESerial.droppedRxBytes());
                Serial.print(" driver=");
                Serial.println(radio.lastDriverError());
            }
        }
    }

    /** @brief 수신 시점의 BLE 연결 상태와 실제 RF 페이로드를 UART에 기록합니다. */
    template <typename Packet>
    void reportRadio(const Packet &packet)
    {
        static const char hex[] = "0123456789abcdef";
        Serial.print("M39 COEX RX ");
        Serial.print(packet.sequence);
        Serial.print(" ");
        Serial.print(packet.hash_valid ? 1 : 0);
        Serial.print(" ");
        Serial.print(packet.duplicate ? 1 : 0);
        Serial.print(" ");
        Serial.print(BLESerial.connected() ? 1 : 0);
        Serial.print(" ");
        for (std::size_t i = 0; i < packet.length; ++i)
        {
            const auto value = packet.payload[i];
            Serial.write(hex[value >> 4]);
            Serial.write(hex[value & 15]);
        }
        Serial.println();
    }
}
