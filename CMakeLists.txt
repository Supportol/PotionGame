cmake_minimum_required(VERSION 3.24)
project(SpellcraftDiner VERSION 2.1 LANGUAGES CXX)

if(ANDROID)
    include(cmake/Android.cmake)
    return()
endif()

if(NOT MSVC OR NOT WIN32 OR NOT CMAKE_SIZEOF_VOID_P EQUAL 8)
    message(FATAL_ERROR "Use the MSVC x64 toolchain on Windows.")
endif()

# The bundled raylib is also built with /MT.
set(CMAKE_MSVC_RUNTIME_LIBRARY MultiThreaded)
add_library(potion_raylib STATIC IMPORTED)
set_target_properties(potion_raylib PROPERTIES
    IMPORTED_LOCATION "${CMAKE_CURRENT_SOURCE_DIR}/vendor/raylib/lib/raylib.lib"
    INTERFACE_INCLUDE_DIRECTORIES "${CMAKE_CURRENT_SOURCE_DIR}/vendor/raylib/include")
target_link_libraries(potion_raylib INTERFACE winmm opengl32 gdi32 user32 shell32)

add_library(potion_game STATIC src/catalog.cpp src/save.cpp src/game.cpp)
target_compile_features(potion_game PUBLIC cxx_std_20)
target_compile_options(potion_game PUBLIC /utf-8 /W4 /permissive- /EHsc)
target_include_directories(potion_game PUBLIC src)
target_include_directories(potion_game SYSTEM PRIVATE vendor/nlohmann)
target_link_libraries(potion_game PUBLIC potion_raylib)

include(cmake/EmbeddedAssets.cmake)

add_library(potion_views STATIC src/embedded_assets.cpp src/media.cpp src/sky.cpp src/view.cpp src/view_scene.cpp src/view_menus.cpp)
target_include_directories(potion_views PRIVATE "${CMAKE_CURRENT_BINARY_DIR}")
target_link_libraries(potion_views PUBLIC potion_game)

add_executable(SpellcraftDiner WIN32 src/main.cpp src/display.cpp src/diner.rc "${potion_assets_rc}")
target_link_options(SpellcraftDiner PRIVATE /ENTRY:mainCRTStartup)
target_link_libraries(SpellcraftDiner PRIVATE potion_views)

include(CTest)
if(BUILD_TESTING)
    add_executable(potion_checks tests/smoke.cpp "${potion_assets_rc}")
    target_link_libraries(potion_checks PRIVATE potion_views)
    add_test(NAME gameplay_save_and_layout COMMAND potion_checks "${CMAKE_CURRENT_SOURCE_DIR}" "${CMAKE_CURRENT_BINARY_DIR}")
endif()
