# SPDX-License-Identifier: MIT

zephyr_library()
zephyr_library_sources(../external_stage.c)
zephyr_library_link_libraries(MCUBOOT_BOOTUTIL)
