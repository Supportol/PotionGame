set(asset_root "${CMAKE_CURRENT_SOURCE_DIR}/assets")
file(GLOB asset_files RELATIVE "${asset_root}" CONFIGURE_DEPENDS
    "${asset_root}/menu/*.png" "${asset_root}/menu/*.jpg"
    "${asset_root}/menu/*.jpeg" "${asset_root}/menu/*.webp"
    "${asset_root}/boss/*.png" "${asset_root}/boss/*.jpg"
    "${asset_root}/boss/*.jpeg" "${asset_root}/boss/*.webp"
    "${asset_root}/preview_v2/menus/main_tavern.png"
    "${asset_root}/preview_v2/clients/*.png"
    "${asset_root}/items/ingredients/*.png"
    "${asset_root}/items/potions/*.png"
    "${asset_root}/music/menu.mp3" "${asset_root}/music/game.mp3" "${asset_root}/music/shop.mp3")
if(ANDROID)
    list(APPEND asset_files "fonts/NotoSans-Regular.ttf" "fonts/NotoSans-Bold.ttf" "fonts/OFL.txt")
endif()

set(resource_id 1000)
set(resource_script "#pragma code_page(65001)\n")
string(APPEND resource_script
    "RAYLIB_LICENSE RCDATA \"${CMAKE_CURRENT_SOURCE_DIR}/vendor/raylib/LICENSE\"\n"
    "NLOHMANN_JSON_LICENSE RCDATA \"${CMAKE_CURRENT_SOURCE_DIR}/vendor/nlohmann/LICENSE.MIT\"\n")
set(asset_index "")
foreach(asset IN LISTS asset_files)
    set(path "${asset_root}/${asset}")
    # Regenerate the resource script if an existing asset's content changes.
    set_property(DIRECTORY APPEND PROPERTY CMAKE_CONFIGURE_DEPENDS "${path}")
    file(SHA256 "${path}" hash)
    string(APPEND resource_script "${resource_id} RCDATA \"${path}\" // ${hash}\n")
    string(APPEND asset_index "    {\"${asset}\", ${resource_id}},\n")
    math(EXPR resource_id "${resource_id} + 1")
endforeach()

set(potion_assets_rc "${CMAKE_CURRENT_BINARY_DIR}/potion_assets.rc")
file(CONFIGURE OUTPUT "${potion_assets_rc}" CONTENT "${resource_script}" @ONLY)
file(CONFIGURE OUTPUT "${CMAKE_CURRENT_BINARY_DIR}/potion_asset_index.inc" CONTENT "${asset_index}" @ONLY)
