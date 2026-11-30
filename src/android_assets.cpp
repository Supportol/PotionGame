#include "embedded_assets.hpp"

#include <android_native_app_glue.h>
#include <algorithm>
#include <unordered_map>
#include <vector>

extern "C" android_app* GetAndroidApp();

namespace diner {
namespace {
constexpr EmbeddedAsset assets[]{
#include "potion_asset_index.inc"
};
}

std::span<const unsigned char> EmbeddedAsset::bytes() const {
    // Audio streaming retains this data, so keep the buffers for the activity's lifetime.
    static std::unordered_map<std::string_view, std::vector<unsigned char>> loaded;
    if (const auto found = loaded.find(path); found != loaded.end())
        return found->second;
    const std::string name(path);
    auto* asset = AAssetManager_open(GetAndroidApp()->activity->assetManager, name.c_str(), AASSET_MODE_BUFFER);
    if (!asset)
        return {};
    const auto* buffer = static_cast<const unsigned char*>(AAsset_getBuffer(asset));
    const auto size = AAsset_getLength(asset);
    auto& bytes = loaded[path];
    if (buffer && size > 0)
        bytes.assign(buffer, buffer + size);
    AAsset_close(asset);
    return bytes;
}

std::span<const EmbeddedAsset> embeddedAssets() { return assets; }

std::span<const unsigned char> embeddedBytes(std::string_view path) {
    const auto match = std::ranges::find(assets, path, &EmbeddedAsset::path);
    return match != std::end(assets) ? match->bytes() : std::span<const unsigned char>{};
}

std::filesystem::path gameDirectory() {
    return GetAndroidApp()->activity->internalDataPath;
}
}
