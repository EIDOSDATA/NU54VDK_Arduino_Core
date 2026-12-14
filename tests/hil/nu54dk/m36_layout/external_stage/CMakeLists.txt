# SPDX-License-Identifier: MIT

## @brief 설치 경로가 라이브러리 이름과 오브젝트 경로에 중복되는 것을 막습니다.
zephyr_library_named(nucode_m36_stage)
zephyr_library_sources(../../../../../variants/nu54dk/signed_update/external_stage.c)
zephyr_library_link_libraries(MCUBOOT_BOOTUTIL)
