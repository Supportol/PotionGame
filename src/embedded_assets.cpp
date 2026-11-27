#include "embedded_assets.hpp"

#include <algorithm>

#define WIN32_LEAN_AND_MEAN
#define NOMINMAX
#include <windows.h>

namespace diner {
namespace {

constexpr EmbeddedAsset assets[]{
#include "potion_asset_index.inc"
};

} // namespace

std::span<const unsigned char> EmbeddedAsset::bytes() const {
    const auto module = GetModuleHandleW(nullptr);
    const auto resource = FindResourceW(module, MAKEINTRESOURCEW(id), MAKEINTRESOURCEW(10)); // RCDATA
    if (!resource)
        return {};
    const auto loaded = LoadResource(module, resource);
    const auto data = static_cast<const unsigned char*>(loaded ? LockResource(loaded) : nullptr);
    return data ? std::span(data, SizeofResource(module, resource)) : std::span<const unsigned char>{};
}

std::span<const EmbeddedAsset> embeddedAssets() { return assets; }

std::span<const unsigned char> embeddedBytes(std::string_view path) {
    const auto match = std::ranges::find(assets, path, &EmbeddedAsset::path);
    return match != std::end(assets) ? match->bytes() : std::span<const unsigned char>{};
}

std::filesystem::path gameDirectory() {
    std::wstring path(MAX_PATH, L'\0');
    for (;;) {
        const auto size = GetModuleFileNameW(nullptr, path.data(), static_cast<DWORD>(path.size()));
        if (size == 0)
            return std::filesystem::current_path();
        if (size < path.size())
            return std::filesystem::path(std::wstring_view(path.data(), size)).parent_path();
        path.resize(path.size() * 2);
    }
}

} // namespace diner
