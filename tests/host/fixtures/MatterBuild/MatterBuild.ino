/**
 * @file MatterBuild.ino
 * @brief Arduino 진입점과 Matter 서버가 한 이미지에 링크되는지 확인하는 빌드 전용 스케치입니다.
 */
#include <NUCODE_Matter.h>

static volatile bool ready;

/** @brief 서버 초기화 경로를 링크합니다. */
void setup()
{
    ready = nucode::Matter::begin();
}

/** @brief 스케치의 반복 실행 경로를 유지합니다. */
void loop()
{
    delay(ready ? 100 : 1000);
}
