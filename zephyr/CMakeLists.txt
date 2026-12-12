set(NUCODE_BUILD_RECORD
  "${CMAKE_BINARY_DIR}/nucode_arduino_core_build.yml"
)

if(CONFIG_NUCODE_M30_POWER_HIL_MCUBOOT)
  zephyr_library_named(nucode_m30_power_hil_mcuboot)
  zephyr_library_sources(m30_power_mcuboot_hook.c)
endif()

if(CONFIG_NUCODE_ARDUINO_CORE)
  get_filename_component(NUCODE_ARDUINO_CORE_ROOT
    "${CMAKE_CURRENT_LIST_DIR}/.." ABSOLUTE
  )
  include("${CMAKE_CURRENT_LIST_DIR}/cmake/product_identity.cmake")
  nucode_product_identity("${NUCODE_ARDUINO_CORE_ROOT}"
    NUCODE_CORE_SOURCE_VERSION NUCODE_PACKAGE_VERSION
  )
  set_property(DIRECTORY APPEND PROPERTY CMAKE_CONFIGURE_DEPENDS
    "${NUCODE_ARDUINO_CORE_ROOT}/cores/arduino/internal/CoreIdentity.h"
    "${NUCODE_ARDUINO_CORE_ROOT}/platform.txt"
  )

  if(CONFIG_NUCODE_ARDUINO_TFM_NS)
    # SDK /ns 보드에 기존 exact J-Link 보호 경로의 pyOCD runner를 연결한다.
    board_runner_args(pyocd "--target=nrf54l")
    include("${ZEPHYR_BASE}/boards/common/pyocd.board.cmake")
  elseif(NOT CONFIG_BOARD_NRF54L15DK_NRF54L15_CPUAPP_NU54DK)
    message(FATAL_ERROR
      "NUCODE Arduino Core requires the NU54DK variant or the Nordic DK TF-M /ns profile"
    )
  endif()

  set(NUCODE_ARDUINO_VARIANT_ROOT
    "${NUCODE_ARDUINO_CORE_ROOT}/variants/nu54dk"
  )
  set(NUCODE_ARDUINO_API_ROOT
    "${NUCODE_ARDUINO_CORE_ROOT}/third_party/ArduinoCore-API"
  )

  if(DEFINED ENV{NUCODE_ZEPHYR_PATCHSET_SHA256})
    set(NUCODE_ZEPHYR_PATCHSET_SHA256
      "$ENV{NUCODE_ZEPHYR_PATCHSET_SHA256}"
    )
    string(LENGTH "${NUCODE_ZEPHYR_PATCHSET_SHA256}"
      NUCODE_ZEPHYR_PATCHSET_LENGTH
    )
    if(NOT NUCODE_ZEPHYR_PATCHSET_LENGTH EQUAL 64 OR
       NOT NUCODE_ZEPHYR_PATCHSET_SHA256 MATCHES "^[0-9a-f]+$")
      message(FATAL_ERROR
        "NUCODE_ZEPHYR_PATCHSET_SHA256 must be a lowercase SHA-256"
      )
    endif()
  else()
    set(NUCODE_ZEPHYR_PATCHSET_SHA256 "unbound")
  endif()

  if(NOT EXISTS "${NUCODE_ARDUINO_API_ROOT}/api/ArduinoAPI.h")
    message(FATAL_ERROR
      "Vendored ArduinoCore-API 1.5.2 is missing; this Core checkout or package is incomplete"
    )
  endif()

  include("${CMAKE_CURRENT_LIST_DIR}/cmake/ble_flow_control.cmake")

  include("${CMAKE_CURRENT_LIST_DIR}/cmake/source_selection.cmake")

  zephyr_library_named(nucode_arduino_core)
  if(CONFIG_NUCODE_ARDUINO_TFM_KEY_CLIENTS)
    set_property(TARGET zephyr_property_target APPEND PROPERTY TFM_CMAKE_OPTIONS
      -DTFM_NS_MANAGE_NSID=ON
    )
    zephyr_syscall_header("${NUCODE_ARDUINO_CORE_ROOT}/cores/arduino/NUCODE_TfmKeyClients.h")
    zephyr_library_sources(tfm_key_clients.c)
  endif()
  zephyr_library_sources(${NUCODE_ARDUINO_CORE_SOURCES})
  if(CONFIG_NUCODE_ARDUINO_OPENTHREAD)
    zephyr_library_sources(openthread_resume.c)
    zephyr_linker_sources(SECTIONS openthread_storage.ld)
  endif()
  zephyr_library_sources_ifdef(CONFIG_NUCODE_ARDUINO_TFM_DFU_BLE tfm_dfu_ble.c)
  zephyr_include_directories(
    "${NUCODE_ARDUINO_CORE_ROOT}/cores/arduino"
    "${NUCODE_ARDUINO_CORE_ROOT}/dts"
    "${NUCODE_ARDUINO_VARIANT_ROOT}"
  )
  if(CONFIG_BT_SIGNING)
    # 고정 NCS v3.4.0의 deprecated signing key 저장 adapter만 private Host API를 사용한다.
    zephyr_include_directories(
      "${ZEPHYR_BASE}/subsys/bluetooth/host"
    )
  endif()
  zephyr_system_include_directories(
    "${NUCODE_ARDUINO_API_ROOT}"
  )

  include("${CMAKE_CURRENT_LIST_DIR}/cmake/source_provenance.cmake")

  include("${CMAKE_CURRENT_LIST_DIR}/cmake/build_record_target.cmake")
else()
  file(REMOVE "${NUCODE_BUILD_RECORD}")
endif()
