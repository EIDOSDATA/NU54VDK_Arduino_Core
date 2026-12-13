/**
 * @file NUCODE_Matter.h
 * @brief 개발용 Matter 서버 초기화 경계입니다.
 */
#pragma once

namespace nucode
{
    /** @brief Arduino 빌드에서 Matter 초기화 결과만 노출합니다. */
    class Matter
    {
    public:
        /** @brief 서버와 클러스터를 초기화합니다. 성공하면 true를 반환합니다. */
        static bool begin();
    };
}
