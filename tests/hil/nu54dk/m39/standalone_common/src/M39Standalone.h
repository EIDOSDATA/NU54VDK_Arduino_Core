/**
 * @file M39Standalone.h
 * @brief 두 보드의 무선 역할·설정과 송수신 결과를 USB UART로 제어하는 실기 시험입니다.
 *
 * SPDX-License-Identifier: MIT
 */
#pragma once

#include <Arduino.h>
#include <stdlib.h>
#include <string.h>

namespace m39
{
#ifdef M39_STANDALONE_ESB
    namespace api = nucode::esb;
    static auto &radio = NUCODEEsb;
    constexpr const char *protocol = "ESB";
#else
    namespace api = nucode::radio154;
    static auto &radio = NUCODERadio154;
    constexpr const char *protocol = "154";
#endif

    /** @brief UART 명령의 십진 인자를 설정 필드 범위 안에서 해석합니다. */
    inline bool parseNumber(const char *value, unsigned long max, unsigned long &out)
    {
        if (!value || value[0] < '0' || value[0] > '9')
        {
            return false;
        }
        char *end = nullptr;
        out = strtoul(value, &end, 10);
        return *end == '\0' && out <= max;
    }

    /** @brief 지정한 프로토콜과 주소로 송신기 또는 수신기를 시작합니다. */
    inline bool begin(char **args)
    {
        const bool transmit = strcmp(args[1], "TX") == 0;
        if (!transmit && strcmp(args[1], "RX") != 0)
        {
            return false;
        }
        unsigned long ch, pan, local, peer, pipe;
        if (!parseNumber(args[2], 100, ch) || !parseNumber(args[3], 65535, pan) ||
            !parseNumber(args[4], 65535, local) || !parseNumber(args[5], 65535, peer) ||
            !parseNumber(args[6], 7, pipe))
        {
            return false;
        }
        api::Configuration config;
        config.channel = ch;
#ifdef M39_STANDALONE_ESB
        config.pipe = pipe;
        config.retransmit_count = 3;
        auto role = transmit ? api::Role::primary_transmitter : api::Role::primary_receiver;
#else
        config.pan_id = pan;
        config.local_address = local;
        config.peer_address = peer;
        config.retry_count = 3;
        auto role = transmit ? api::Role::transmitter : api::Role::receiver;
#endif
        return radio.begin(role, config);
    }

    /** @brief 재시도 횟수·ACK·오류·수신 수를 현재 세션 값으로 출력합니다. */
    inline void stats()
    {
        const auto s = radio.statistics();
        Serial.print("M39 STATS requested=");
        Serial.print(s.tx_requested);
        Serial.print(" ack=");
        Serial.print(s.tx_acknowledged);
        Serial.print(" failed=");
        Serial.print(s.tx_failed);
#ifdef M39_STANDALONE_ESB
        Serial.print(" attempts=");
        Serial.print(s.tx_attempts);
        Serial.print(" timeslot_failures=");
        Serial.print(s.timeslot_failures);
#else
        Serial.print(" retry=");
        Serial.print(s.tx_retried);
#endif
        Serial.print(" rx=");
        Serial.print(s.rx_received);
        Serial.print(" duplicate=");
        Serial.print(s.rx_duplicates);
        Serial.print(" corrupt=");
        Serial.print(s.rx_hash_failures);
        Serial.print(" dropped=");
        Serial.print(s.rx_dropped);
        Serial.print(" stops=");
        Serial.print(s.stops);
        Serial.print(" error=");
        Serial.print(static_cast<int>(radio.lastError()));
        Serial.print(" driver=");
        Serial.print(radio.lastDriverError());
        Serial.print(" busy=");
        Serial.println(radio.busy() ? 1 : 0);
    }

    /** @brief 한 줄의 명령을 실행하고 응답 또는 수신한 페이로드를 출력합니다. */
    inline void dispatch(char *input)
    {
        char *args[8];
        size_t count = 0;
        for (char *v = strtok(input, " "); v && count < 8; v = strtok(nullptr, " "))
        {
            args[count++] = v;
        }
        if (count == 0)
        {
            return;
        }
        if (count == 1 && strcmp(args[0], "HELLO") == 0)
        {
            Serial.print("M39 HELLO ");
            Serial.println(protocol);
        }
        else if (count == 7 && strcmp(args[0], "BEGIN") == 0)
        {
            const bool ok = begin(args);
            Serial.print("M39 BEGIN ");
            Serial.println(ok ? 1 : 0);
        }
        else if (count == 3 && strcmp(args[0], "SEND") == 0)
        {
            unsigned long sequence;
            bool ok =
                parseNumber(args[1], 0xffffffffUL, sequence) &&
                radio.send(sequence, reinterpret_cast<const uint8_t *>(args[2]), strlen(args[2]));
            Serial.print("M39 SEND ");
            Serial.println(ok ? 1 : 0);
        }
        else if (count == 1 && strcmp(args[0], "READ") == 0)
        {
            api::Packet packet;
            if (!radio.read(packet))
            {
                Serial.println("M39 EMPTY");
                return;
            }
            Serial.print("M39 READ ");
            Serial.print(packet.sequence);
            Serial.print(' ');
            Serial.print(packet.hash_valid ? 1 : 0);
            Serial.print(' ');
            Serial.print(packet.length);
            Serial.print(' ');
            Serial.write(packet.payload, packet.length);
            Serial.println();
        }
        else if (count == 1 && strcmp(args[0], "STATS") == 0)
        {
            stats();
        }
        else if (count == 1 && strcmp(args[0], "STOP") == 0)
        {
            const bool ok = radio.stop();
            Serial.print("M39 STOP ");
            Serial.println(ok ? 1 : 0);
        }
        else
        {
            Serial.println("M39 BAD_COMMAND");
        }
    }

    /** @brief 완성된 각 LF 구분 명령을 처리하고 길이 초과 입력을 버립니다. */
    inline void pollSerial()
    {
        static char line[96];
        static size_t length = 0;
        static bool overflow = false;
        while (Serial.available() > 0)
        {
            const int ch = Serial.read();
            if (ch == '\n')
            {
                if (!overflow)
                {
                    line[length] = '\0';
                    dispatch(line);
                }
                else
                {
                    Serial.println("M39 BAD_COMMAND");
                }
                length = 0;
                overflow = false;
            }
            else if (ch >= 0 && ch != '\r')
            {
                if (length + 1 < sizeof(line))
                {
                    line[length++] = static_cast<char>(ch);
                }
                else
                {
                    overflow = true;
                }
            }
        }
        delay(1);
    }
} // namespace m39
