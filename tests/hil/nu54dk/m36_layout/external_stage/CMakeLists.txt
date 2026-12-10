# SPDX-License-Identifier: MIT

zephyr_library()
zephyr_library_sources(../../../../../variants/nu54dk/signed_update/external_stage.c)
zephyr_library_link_libraries(MCUBOOT_BOOTUTIL)
