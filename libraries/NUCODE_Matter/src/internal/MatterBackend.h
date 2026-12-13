/**
 * @file MatterBackend.h
 * @brief Arduino와 CHIP 양쪽에서 사용하는 내부 전송 경계입니다.
 */
#pragma once

#include "../NUCODE_Matter.h"

namespace nucode::matter::internal
{
    /** @brief 실행 문맥을 구분합니다. 인터럽트에서는 0입니다. */
    uintptr_t caller();
    int64_t now();
    void lock();
    void unlock();

    /** @brief 플랫폼이 초기화와 CHIP 작업 예약을 담당합니다. */
    Error start();
    bool schedule(uint32_t request);
    Error execute(Command command, int64_t deadline, Network &network, ImageCheck &image);

    /** @brief CHIP 쪽에서는 복사한 값과 재사용하지 않는 요청 번호만 전달합니다. */
    void dispatch(intptr_t request);
    void notify(EventType type, Network network);
    void invalidate();
}
