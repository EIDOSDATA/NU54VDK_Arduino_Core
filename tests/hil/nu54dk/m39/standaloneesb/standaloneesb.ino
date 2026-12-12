/**
 * @file standaloneesb.ino
 * @brief ESB 송수신 및 주소 필터 실기에 사용할 UART 제어 스케치입니다.
 *
 * SPDX-License-Identifier: MIT
 */
#include <NUCODE_Radio_ESB.h>
#define M39_STANDALONE_ESB
#include <M39Standalone.h>

/** @brief 시험 명령을 받을 USB UART를 시작합니다. */
void setup()
{
    Serial.begin(115200);
}

/** @brief 호스트가 선택한 송수신 역할과 설정을 처리합니다. */
void loop()
{
    m39::pollSerial();
}
