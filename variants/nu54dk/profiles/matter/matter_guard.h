/**
 * @file matter_guard.h
 * @brief 내장 비압축 교환의 수신 범위와 시험 부팅 확정 조건을 검사합니다.
 */
#pragma once

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

#define NU54_MATTER_SLOT_START 0xB6000U
#define NU54_MATTER_SLOT_SIZE  0xAA000U
#define NU54_MATTER_PAGE       0x1000U
#define NU54_MATTER_TRAILER    0x3000U
#define NU54_MATTER_UPDATE_START (NU54_MATTER_SLOT_START + NU54_MATTER_PAGE)
#define NU54_MATTER_UPDATE_LIMIT (NU54_MATTER_SLOT_SIZE - NU54_MATTER_PAGE - NU54_MATTER_TRAILER)

/** @brief 단일 서명 이미지에 대해 실제로 허용한 크기만 기록합니다. */
struct Nu54MatterTransfer
{
    size_t declared;
    size_t received;
};

/** @brief 크기 올림 이전에 상한을 확인해 덧셈 오버플로를 방지합니다. */
static inline bool nu54MatterOpen(struct Nu54MatterTransfer *transfer, int id, size_t size)
{
    if (transfer->declared != 0 || id != 0 || size < 0x800U || size > NU54_MATTER_UPDATE_LIMIT)
    {
        return false;
    }
    transfer->declared = size;
    transfer->received = 0;
    return true;
}

/** @brief 누적 길이와 수신 여유를 비교합니다. */
static inline bool nu54MatterFits(const struct Nu54MatterTransfer *transfer, size_t size)
{
    return size != 0 && transfer->received < transfer->declared &&
           size <= transfer->declared - transfer->received;
}

/** @brief 중단되거나 잘린 이미지는 설치 대상으로 삼지 않습니다. */
static inline bool nu54MatterComplete(const struct Nu54MatterTransfer *transfer)
{
    return transfer->declared != 0 && transfer->received == transfer->declared;
}

/** @brief 초기화, 증명, 저장소와 운영 세션 모두 검증된 시험본만 확정 후보입니다. */
static inline bool nu54MatterCanConfirm(bool trial, bool serverReady, bool identityVerified,
                                       bool storageVerified, bool controlVerified)
{
    return trial && serverReady && identityVerified && storageVerified && controlVerified;
}
