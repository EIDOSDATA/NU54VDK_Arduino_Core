# SPDX-License-Identifier: MIT

# The Non-secure app is unsigned at link time. The adapter signs its combined
# TF-M Secure + Non-secure image after both sysbuild domains have completed.
set(nucode_mcuboot_source "${ZEPHYR_MCUBOOT_MODULE_DIR}/boot/zephyr")
if(DEFINED NUCODE_UART_MCUBOOT_SOURCE)
  set(nucode_mcuboot_source "${NUCODE_UART_MCUBOOT_SOURCE}")
endif()
ExternalZephyrProject_Add(
  APPLICATION mcuboot
  SOURCE_DIR "${nucode_mcuboot_source}"
  BOARD nrf54l15dk/nrf54l15/cpuapp
  APP_TYPE BOOTLOADER
)
sysbuild_add_dependencies(CONFIGURE ${DEFAULT_IMAGE} mcuboot)
sysbuild_add_dependencies(FLASH ${DEFAULT_IMAGE} mcuboot)
