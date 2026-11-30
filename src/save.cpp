#include "save.hpp"

#include <algorithm>
#include <chrono>
#include <cmath>
#include <cstdlib>
#include <fstream>
#include <memory>
#include <json.hpp>
#include <system_error>

#ifdef _WIN32
#define WIN32_LEAN_AND_MEAN
#define NOMINMAX
// raylib and the Windows SDK both expose some of these names globally.
#define CloseWindow DinerWinCloseWindow
#define ShowCursor DinerWinShowCursor
#define DrawText DinerWinDrawText
#define DrawTextEx DinerWinDrawTextEx
#define LoadImage DinerWinLoadImage
#define PlaySound DinerWinPlaySound
#define Rectangle DinerWinRectangle
#include <windows.h>
#undef Rectangle
#undef PlaySound
#undef LoadImage
#undef DrawTextEx
#undef DrawText
#undef ShowCursor
#undef CloseWindow
#endif

namespace diner {
namespace {

using Json = nlohmann::json;
namespace fs = std::filesystem;
const Json absent;

const Json& member(const Json& value, std::string_view key) {
    const auto found = value.find(key);
    return found == value.end() ? absent : *found;
}

long double number(const Json& value, long double fallback, long double low, long double high) {
    if (!value.is_number())
        return fallback;
    const long double n = value.get<long double>();
    return std::isfinite(n) ? std::clamp(n, low, high) : fallback;
}

Amount amount(const Json& value) {
    return static_cast<Amount>(number(value, 0, 0, 9'000'000'000'000'000LL));
}

std::string temporarySuffix() {
#ifdef _WIN32
    const auto process = std::to_string(GetCurrentProcessId());
#else
    const std::string process;
#endif
    const auto now = std::chrono::steady_clock::now().time_since_epoch().count();
    return "." + process + "-" + std::to_string(now) + ".tmp";
}

bool flag(const Json& value, bool fallback) {
    return value.is_boolean() ? value.get<bool>() : fallback;
}

template<class List>
int enumIndex(const List& options, const Json& json, int fallback) {
    if (!json.is_string())
        return fallback;
    auto name = json.get<std::string>();
    for (auto& ch : name) {
        if (ch >= 'A' && ch <= 'Z')
            ch += 'a' - 'A';
    }
    const auto it = std::ranges::find_if(options, [&name](const auto& row) { return row.id == name; });
    return it == options.end() ? fallback : static_cast<int>(it - options.begin());
}

template<class List>
void readUnlocks(const List& data, const Json& ids, std::vector<bool>& flags) {
    if (!ids.is_array())
        return;
    for (const auto& id : ids) {
        const int index = enumIndex(data, id, -1);
        if (index >= 0)
            flags[index] = true;
    }
}

template<class List>
Json knownIds(const List& data, const std::vector<bool>& flags) {
    auto ids = Json::array();
    for (std::size_t i = 0; i < data.size(); ++i) {
        if (flags[i])
            ids.push_back(data[i].id);
    }
    return ids;
}

} // namespace

Save::Save() {
    for (std::size_t i = 0; i < ingredients.size(); ++i)
        knownIngredients[i] = ingredients[i].base;
    for (std::size_t i = 0; i < potions.size(); ++i)
        knownPotions[i] = potions[i].tier == 0;
}

fs::path savePath(const fs::path& gameRoot) {
    const auto local = gameRoot / "saves";
    std::error_code error;
    fs::create_directories(local, error);
    const auto probe = local / (".native-write-probe" + temporarySuffix());
    if (std::ofstream test{probe, std::ios::binary}; test) {
        test.close();
        fs::remove(probe, error);
        return local / "save.json";
    }
#ifdef _WIN32
    wchar_t* buffer = nullptr;
    _wdupenv_s(&buffer, nullptr, L"USERPROFILE");
    const std::unique_ptr<wchar_t, decltype(&std::free)> home(buffer, std::free);
    return home ? fs::path(home.get()) / ".spellcraft_diner_deluxe" / "save.json" : local / "save.json";
#else
    const char* home = std::getenv("HOME");
    return home ? fs::path(home) / ".spellcraft_diner_deluxe" / "save.json" : local / "save.json";
#endif
}

Save readSave(const fs::path& path) {
    Save save;
    std::ifstream file(path, std::ios::binary);
    if (!file)
        return save;
    const auto data = Json::parse(file, nullptr, false);
    if (!data.is_object())
        return save;

    save.coins = amount(member(data, "coins"));
    for (std::size_t i = 0; i < upgrades.size(); ++i)
        save.levels[i] = static_cast<int>(number(member(member(data, "upgrades"), upgrades[i].id), 0, 0, upgrades[i].maxLevel));
    readUnlocks(ingredients, member(data, "ingredients"), save.knownIngredients);
    readUnlocks(potions, member(data, "potions"), save.knownPotions);
    const auto& best = member(data, "best");
    if (best.is_object()) {
        for (const auto& [key, value] : best.items()) {
            if (value.is_number())
                save.best.emplace(key, amount(value));
        }
    }
    save.mode = enumIndex(modes, member(data, "mode"), 0);
    save.difficulty = enumIndex(difficulties, member(data, "difficulty"), 1);
    save.display = enumIndex(displays, member(data, "screen_mode"), 0);
    save.day = static_cast<int>(number(member(data, "day"), 1, 1, maxCampaignDay));
    const auto& settings = member(data, "settings");
    save.settings.music = static_cast<float>(number(member(settings, "music"), .7, 0, 1));
    save.settings.sfx = static_cast<float>(number(member(settings, "sfx"), .8, 0, 1));
    save.settings.particles = static_cast<int>(number(member(settings, "particles"), 2, 0, 2));
    save.settings.shake = flag(member(settings, "shake"), true);
    save.settings.hints = flag(member(settings, "hints"), false);
    save.settings.showFPS = flag(member(settings, "show_fps"), false);
    save.settings.vsync = flag(member(settings, "vsync"), true);
    save.settings.reducedMotion = flag(member(settings, "reduced_motion"), false);

    const auto& stats = member(data, "stats");
    save.stats = {
        amount(member(stats, "games")), amount(member(stats, "served")), amount(member(stats, "brewed")),
        amount(member(stats, "exploded")), amount(member(stats, "best_combo")), amount(member(stats, "coins_earned")),
        amount(member(stats, "bosses")), amount(member(stats, "golden")),
        static_cast<double>(number(member(stats, "play_time"), 0, 0, 1.e12))
    };
    for (std::size_t i = 0; i < species.size(); ++i)
        save.collection[i] = amount(member(member(data, "collection"), species[i].id));
    return save;
}

bool writeSave(const fs::path& path, const Save& save) {
    const auto& s = save.settings;
    const auto& stats = save.stats;
    Json data{
        {"version", 3}, {"day", save.day}, {"coins", save.coins}, {"upgrades", Json::object()},
        {"ingredients", knownIds(ingredients, save.knownIngredients)}, {"potions", knownIds(potions, save.knownPotions)},
        {"mode", modes[save.mode].id}, {"difficulty", difficulties[save.difficulty].id}, {"screen_mode", displays[save.display].id},
        {"best", save.best}, {"collection", Json::object()},
        {"settings", {{"music", s.music}, {"sfx", s.sfx}, {"shake", s.shake}, {"particles", s.particles},
                      {"hints", s.hints}, {"show_fps", s.showFPS}, {"vsync", s.vsync}, {"reduced_motion", s.reducedMotion}}},
        {"stats", {{"games", stats.games}, {"served", stats.served}, {"brewed", stats.brewed},
                   {"exploded", stats.exploded}, {"best_combo", stats.bestCombo}, {"play_time", stats.playTime},
                   {"coins_earned", stats.coinsEarned}, {"bosses", stats.bosses}, {"golden", stats.golden}}}
    };
    for (std::size_t i = 0; i < upgrades.size(); ++i)
        data["upgrades"][upgrades[i].id] = save.levels[i];
    for (std::size_t i = 0; i < species.size(); ++i) {
        if (save.collection[i] > 0)
            data["collection"][species[i].id] = save.collection[i];
    }

    std::error_code error;
    fs::create_directories(path.parent_path(), error);
    auto temporary = path;
    temporary += temporarySuffix();
    std::ofstream file(temporary, std::ios::binary | std::ios::trunc);
    if (!file)
        return false;
    file << data.dump(2) << '\n';
    file.close();
    if (!file) {
        fs::remove(temporary, error);
        return false;
    }
#ifdef _WIN32
    if (MoveFileExW(temporary.c_str(), path.c_str(), MOVEFILE_REPLACE_EXISTING | MOVEFILE_WRITE_THROUGH) != 0)
        return true;
#else
    fs::rename(temporary, path, error);
    if (!error)
        return true;
#endif
    fs::remove(temporary, error);
    return false;
}

} // namespace diner
