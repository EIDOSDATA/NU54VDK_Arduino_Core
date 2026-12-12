/* SPDX-License-Identifier: MIT */
/* 코드 파티션 내부에 Settings를 예약한 경우에만 같은 주소 공간에서 링크 경계를 검사한다. */
#if DT_HAS_CHOSEN(zephyr_settings_partition)
#if DT_SAME_NODE(DT_PARENT(DT_CHOSEN(zephyr_settings_partition)), DT_CHOSEN(zephyr_code_partition))
ASSERT(__rom_region_start + _flash_used <= DT_REG_ADDR(DT_CHOSEN(zephyr_settings_partition)),
       "OpenThread image overlaps the Settings partition")
#endif
#endif
