#pragma once

#include "game.hpp"

#include <filesystem>
#include <span>

namespace diner {

struct BossArt {
    std::string name;
    Texture2D texture;
};

class Art {
public:
    explicit Art(const std::filesystem::path& root);
    ~Art();
    Art(const Art&) = delete;
    Art& operator=(const Art&) = delete;

    Texture2D menu{}, glow{}, emptyBottle{};
    Font font{}, bold{};
    std::vector<BossArt> bosses;
    std::vector<Texture2D> portraits, ingredientIcons, bottles;

private:
    std::vector<Texture2D> loaded_;
    Texture2D load(const std::filesystem::path& file);
    Texture2D loadAsset(const std::filesystem::path& folder, std::string_view path);
    Texture2D loadEmbedded(std::string_view path);
    Texture2D loadImage(std::string extension, std::span<const unsigned char> bytes);
    Texture2D loadItem(const std::filesystem::path& folder, std::string_view kind, std::string_view id);
};

class Audio {
public:
    explicit Audio(const std::filesystem::path& root);
    ~Audio();
    Audio(const Audio&) = delete;
    Audio& operator=(const Audio&) = delete;
    void frame(Game& game, float dt);

private:
    struct Track {
        std::vector<unsigned char> bytes;
        Music music{};
        float blend = 0;
        bool playing = false;
    };
    std::array<Track, 3> tracks_;
    std::array<Sound, static_cast<std::size_t>(SoundCue::Count)> sounds_{};
    std::array<float, static_cast<std::size_t>(SoundCue::Count)> last_{};
    float duck_ = 1;
    bool ready_ = false;
};

} // namespace diner
