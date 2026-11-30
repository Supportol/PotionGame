#pragma once

#include <array>
#include <span>
#include <string_view>
#include <vector>
#include <raylib.h>

namespace diner {

struct Ingredient {
    std::string_view id, name, shortName;
    Color color;
    int cost;
    bool base, rare;
};

struct Potion {
    std::string_view id, name, shortName;
    Color color;
    int price, tier;
    std::vector<int> recipe;
    bool bossOnly;
};

struct Upgrade {
    std::string_view id, name, description;
    int cost, maxLevel;
};

struct Species {
    std::string_view id, label, portrait;
    Color skin, accent;
};

struct Rules {
    std::string_view id, label, detail;
    double spawn, patience, reward;
    int lives;
};

inline constexpr std::array modes{
    Rules{"classic", "Классика", "Смена, боссы и рекорды", 1, 1, 1, 0},
    Rules{"rush", "Раш", "Быстрые гости · ×1.25 очков", .80, .94, 1.25, 0},
    Rules{"zen", "Дзен", "Квота без потери жизней", 1.08, 1.24, 1, 99}
};
inline constexpr std::array difficulties{
    Rules{"easy", "Легко", "4 жизни · больше терпения", 1.12, 1.22, .8, 4},
    Rules{"normal", "Нормально", "3 жизни · стандартные правила", 1, 1, 1, 3},
    Rules{"hard", "Тяжело", "2 жизни · ×1.35 очков", .90, .88, 1.35, 2}
};

struct DisplayMode {
    std::string_view id, label;
    int width, height;
    bool fullscreen;
};
inline constexpr std::array displays{
    DisplayMode{"native", "Полный экран", 0, 0, true},
    DisplayMode{"fullhd", "Full HD 1920×1080", 1920, 1080, true},
    DisplayMode{"wide900", "1440×900", 1440, 900, true},
    DisplayMode{"window_fullhd", "Окно 1920×1080", 1920, 1080, false},
    DisplayMode{"window_900", "Окно 1440×900", 1440, 900, false},
    DisplayMode{"hd720", "1280×720", 1280, 720, true},
    DisplayMode{"window_720", "Окно 1280×720", 1280, 720, false}
};

inline constexpr std::array hotkeys{KEY_ONE, KEY_TWO, KEY_THREE, KEY_FOUR, KEY_FIVE, KEY_SIX,
    KEY_SEVEN, KEY_EIGHT, KEY_NINE, KEY_ZERO, KEY_Q, KEY_W, KEY_E};
inline constexpr std::string_view hotkeyLabels = "1234567890QWE";
inline constexpr std::array recipeCost{0, 55, 120, 230};
inline constexpr int dustIndex = 12;
inline constexpr int dragonIndex = 5;
inline constexpr int width = 1920;
inline constexpr int height = 1080;
inline constexpr float brewTime = .55f;
inline constexpr float daySeconds = 120.f;
inline constexpr float nightSeconds = 60.f;
inline constexpr float shiftSeconds = daySeconds + nightSeconds;
inline constexpr int maxCampaignDay = 9999;

constexpr int shiftQuota(int day, int difficulty) {
    constexpr int base[]{10, 12, 14};
    return base[difficulty] + 2 * (day < 6 ? day - 1 : 5);
}

extern const std::vector<Ingredient> ingredients;
extern const std::vector<Potion> potions;
extern const std::vector<Upgrade> upgrades;
extern const std::vector<Species> species;

int findRecipe(std::span<const int> contents);

} // namespace diner
