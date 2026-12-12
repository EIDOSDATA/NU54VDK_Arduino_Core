/**
 * @file ThreadCliHil.ino
 * @brief OpenThread shell이 UART20을 소유하는 두 보드 시험 스케치입니다.
 *
 * SPDX-License-Identifier: MIT
 */
#include <Arduino.h>

/** @brief SDK가 초기화한 shell을 위해 Serial을 열지 않습니다. */
void setup()
{
}

/** @brief shell과 무선 스레드가 각자의 큐를 처리하는 동안 대기합니다. */
void loop()
{
    delay(1000);
}
