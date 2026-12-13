## @brief SDK의 공통 구현과 선택한 단일 데이터 모델을 Arduino 앱에 연결합니다.
include(${ZEPHYR_CONNECTEDHOMEIP_MODULE_DIR}/config/nrfconnect/app/enable-gnu-std.cmake)
set(matter_common "${ZEPHYR_NRF_MODULE_DIR}/samples/matter/common")
include("${matter_common}/cmake/source_common.cmake")
include("${matter_common}/cmake/zap_helpers.cmake")
ncs_get_zap_parent_dir(model)
if(nu54_model STREQUAL "manufacturer_specific")
    get_filename_component(CHIP_APP_ZAP_DIR "${model}/zap-generated" REALPATH CACHE)
endif()
include("${matter_common}/cmake/data_model.cmake")
string(TOUPPER "${nu54_model}" model_label)
target_compile_definitions(app PRIVATE NUCODE_MATTER_${model_label}=1 NUCODE_MATTER_MODEL=${nu54_model_id})
target_include_directories(app BEFORE PRIVATE "${CMAKE_CURRENT_SOURCE_DIR}" "${model}" "${matter_common}/../template")
target_sources(app PRIVATE matter_guard.cpp)
target_link_libraries(app PRIVATE MCUBOOT_BOOTUTIL)
if(nu54_model STREQUAL "light_bulb")
    target_sources(app PRIVATE "${CHIP_ROOT}/src/app/persistence/DeferredAttributePersistenceProvider.cpp")
endif()
if(nu54_model STREQUAL "manufacturer_specific")
    target_sources(app PRIVATE "${ZEPHYR_NRF_MODULE_DIR}/samples/matter/manufacturer_specific/src/basic_information_extension.cpp")
    ncs_configure_data_model(EXTERNAL_CLUSTERS "NORDIC_DEV_KIT_CLUSTER")
else()
    ncs_configure_data_model()
endif()

## @brief 부팅 도중 이미지 확정과 서버 준비 이벤트의 자동 OTA 시작을 분리합니다.
set_source_files_properties("${matter_common}/src/app/matter_init.cpp" PROPERTIES
    COMPILE_DEFINITIONS "OtaConfirmNewImage=Nu54DeferConfirmation")
set_source_files_properties("${matter_common}/src/app/matter_event_handler.cpp" PROPERTIES
    COMPILE_DEFINITIONS "InitBasicOTARequestor=Nu54DeferRequestor")

## @brief 한 MCUboot 대상의 스트림에만 보조 슬롯의 첫 페이지와 트레일러 제한을 적용합니다.
set(dfu_target "..__nrf__subsys__dfu__dfu_target")
if(NOT TARGET "${dfu_target}")
    message(FATAL_ERROR "고정 SDK의 MCUboot DFU 대상을 찾을 수 없습니다.")
endif()
set_property(SOURCE "${ZEPHYR_NRF_MODULE_DIR}/subsys/dfu/dfu_target/src/dfu_target_mcuboot.c"
    TARGET_DIRECTORY "${dfu_target}" APPEND PROPERTY COMPILE_OPTIONS
    "-include" "${CMAKE_CURRENT_SOURCE_DIR}/matter_stream.h")
