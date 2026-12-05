# SPDX-License-Identifier: MIT
cmake_minimum_required(VERSION 3.20.0)
find_package(Zephyr REQUIRED HINTS $ENV{ZEPHYR_BASE})
project(m36_signed_trial)
target_sources(app PRIVATE main.c)
if(CONFIG_BT AND CONFIG_FILE_SYSTEM_LITTLEFS)
  target_sources(app PRIVATE fs_ble.c)
endif()
