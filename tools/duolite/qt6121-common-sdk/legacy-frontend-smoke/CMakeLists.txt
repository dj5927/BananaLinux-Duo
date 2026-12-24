# SPDX-License-Identifier: MIT
cmake_minimum_required(VERSION 3.25)
project(DuoQt6121LegacyFrontendSmoke LANGUAGES CXX)
# Match the legacy frontend's CMake contract; do not substitute GuiPrivate
# target linking for its Qt6Gui_PRIVATE_INCLUDE_DIRS usage.
find_package(Qt6 6.12.1 EXACT CONFIG REQUIRED COMPONENTS Core Gui Widgets Network LinguistTools)
if(NOT Qt6Gui_PRIVATE_INCLUDE_DIRS OR NOT TARGET Qt6::lrelease OR NOT COMMAND qt6_add_translation)
  message(FATAL_ERROR "Exact legacy Qt private include/host Linguist contract unavailable")
endif()
set(TS_FILES "${CMAKE_CURRENT_SOURCE_DIR}/legacy-front_ko.ts")
file(MAKE_DIRECTORY "${CMAKE_CURRENT_BINARY_DIR}/translations")
set_source_files_properties(${TS_FILES} PROPERTIES OUTPUT_LOCATION "${CMAKE_CURRENT_BINARY_DIR}/translations")
qt6_add_translation(QM_FILES ${TS_FILES})
add_executable(duo-qt6-legacy-smoke main.cpp ${QM_FILES})
target_compile_features(duo-qt6-legacy-smoke PRIVATE cxx_std_17)
target_include_directories(duo-qt6-legacy-smoke PRIVATE "${Qt6Gui_PRIVATE_INCLUDE_DIRS}")
target_link_libraries(duo-qt6-legacy-smoke PRIVATE Qt6::Core Qt6::Gui Qt6::Widgets Qt6::Network)
# Capture the actual imported executable resolved by legacy translation macro.
file(GENERATE OUTPUT "${CMAKE_CURRENT_BINARY_DIR}/host-lrelease.txt" CONTENT "$<TARGET_FILE:Qt6::lrelease>\n")
