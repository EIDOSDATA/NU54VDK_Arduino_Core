/**
 * @file MatterBoot.h
 * @brief 초기화된 기기의 부트 상태를 읽기 전용으로 검사합니다.
 */
#pragma once

#ifdef __cplusplus
extern "C"
{
#endif

    /** @brief 두 슬롯을 확인한 시험 부팅은 1, 그 외는 0, 판독 오류는 음수를 반환합니다. */
    int nu54MatterTrialState(void);

#ifdef __cplusplus
}
#endif
