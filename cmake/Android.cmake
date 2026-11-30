enable_language(C)
include(FetchContent)
set(POTION_RAYLIB_ARCHIVE
    "https://codeload.github.com/raysan5/raylib/tar.gz/refs/tags/5.5"
    CACHE STRING "Official raylib 5.5 tarball URL or local archive")
FetchContent_Declare(potion_raylib_source
    URL "${POTION_RAYLIB_ARCHIVE}"
    URL_HASH SHA256=aea98ecf5bc5c5e0b789a76de0083a21a70457050ea4cc2aec7566935f5e258e
    DOWNLOAD_EXTRACT_TIMESTAMP TRUE
    SOURCE_SUBDIR unused)
FetchContent_MakeAvailable(potion_raylib_source)
set(raylib_src "${potion_raylib_source_SOURCE_DIR}/src")
set(native_glue "${CMAKE_ANDROID_NDK}/sources/android/native_app_glue")

add_library(potion_android_raylib STATIC
    "${raylib_src}/rcore.c" "${raylib_src}/rshapes.c" "${raylib_src}/rtextures.c"
    "${raylib_src}/rtext.c" "${raylib_src}/rmodels.c" "${raylib_src}/raudio.c"
    "${raylib_src}/utils.c" "${native_glue}/android_native_app_glue.c")
set_target_properties(potion_android_raylib PROPERTIES POSITION_INDEPENDENT_CODE ON)
target_include_directories(potion_android_raylib PUBLIC "${raylib_src}" "${native_glue}")
target_compile_definitions(potion_android_raylib PRIVATE PLATFORM_ANDROID GRAPHICS_API_OPENGL_ES2)
target_link_libraries(potion_android_raylib PUBLIC android log EGL GLESv2 OpenSLES m dl)

include(cmake/EmbeddedAssets.cmake)
add_library(SpellcraftDiner SHARED src/main.cpp src/catalog.cpp src/save.cpp src/game.cpp
    src/android_assets.cpp src/media.cpp src/sky.cpp src/view.cpp src/view_scene.cpp src/view_menus.cpp)
target_compile_features(SpellcraftDiner PRIVATE cxx_std_20)
target_include_directories(SpellcraftDiner PRIVATE "${CMAKE_CURRENT_BINARY_DIR}")
target_include_directories(SpellcraftDiner SYSTEM PRIVATE vendor/nlohmann)
target_link_options(SpellcraftDiner PRIVATE -Wl,-u,ANativeActivity_onCreate)
target_link_libraries(SpellcraftDiner PRIVATE potion_android_raylib)
file(WRITE "${CMAKE_CURRENT_BINARY_DIR}/android-assets.txt" "${asset_files}")
