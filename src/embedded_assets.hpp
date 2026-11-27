#pragma once

#include <filesystem>
#include <span>
#include <string_view>

namespace diner {

struct EmbeddedAsset {
    std::string_view path;
    unsigned short id;
    std::span<const unsigned char> bytes() const;
};

std::span<const EmbeddedAsset> embeddedAssets();
std::span<const unsigned char> embeddedBytes(std::string_view path);
std::filesystem::path gameDirectory();

} // namespace diner
