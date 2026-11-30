#pragma once

#include "catalog.hpp"

#include <cstdint>
#include <filesystem>
#include <map>
#include <string>

namespace diner {

using Amount = std::int64_t;

struct Settings {
    float music = .7f, sfx = .8f;
    bool shake = true, hints = false, showFPS = false, vsync = true, reducedMotion = false;
    int particles = 2;
};

struct Stats {
    Amount games{}, served{}, brewed{}, exploded{}, bestCombo{}, coinsEarned{}, bosses{}, golden{};
    double playTime{};
};

struct Save {
    Amount coins{};
    std::vector<int> levels = std::vector<int>(upgrades.size());
    std::vector<bool> knownIngredients = std::vector<bool>(ingredients.size());
    std::vector<bool> knownPotions = std::vector<bool>(potions.size());
    std::vector<Amount> collection = std::vector<Amount>(species.size());
    std::map<std::string, Amount, std::less<>> best;
    int mode = 0, difficulty = 1, display = 0;
    int day = 1;
    Settings settings;
    Stats stats;

    Save();
};

std::filesystem::path savePath(const std::filesystem::path& gameRoot);
Save readSave(const std::filesystem::path& path);
bool writeSave(const std::filesystem::path& path, const Save& save);

} // namespace diner
