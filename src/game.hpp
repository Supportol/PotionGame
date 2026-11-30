#pragma once

#include "save.hpp"

#include <array>
#include <filesystem>
#include <optional>
#include <random>
#include <string>
#include <vector>

namespace diner {

inline constexpr Color textColor{242, 233, 213, 255};
inline constexpr Color muted{212, 201, 225, 255};
inline constexpr Color gold{240, 199, 92, 255};
inline constexpr Color good{115, 214, 133, 255};
inline constexpr Color bad{235, 96, 112, 255};
inline constexpr Color magic{178, 151, 255, 255};
inline constexpr Color ice{143, 215, 255, 255};
inline constexpr Color panelColor{50, 42, 70, 255};
inline constexpr Vector2 cauldronCenter{800, 870};
inline constexpr Rectangle tray{1060, 775, 180, 190};

enum class Screen { Menu, Setup, Playing, Pause, Shop, Book, Settings, Help, GameOver };
enum class Shop { Upgrades, Ingredients, Potions };
enum class EffectKind { Spark, Star, Smoke, Ring, Coin, Heart, Confetti, Snow };
enum class KitchenControl { Brew, Clear, Skill, Tray, Count };
enum class SoundCue { Click, Tick, Pop, Splash, Whoosh, Brew, Ready, Boom, Coin, Serve, Lose, Combo,
                      Boss, Gold, GameOver, Buy, Error, Hourglass, Shield, Count };

struct Cue {
    SoundCue sound;
    float volume = 1, pitch = 1;
};

struct Effect {
    EffectKind kind;
    Vector2 pos, velocity;
    float life, total, size, gravity;
    Color color;
    float spin{}, age{}, aspect = 1;
};

struct Flight {
    int ingredient;
    Vector2 from, to;
    float age{};
    static constexpr float duration = .38f;
    Vector2 position(float delay = 0) const;
};

struct FloatingText {
    std::string text;
    Vector2 position;
    Color color;
    float life, total, size;
};

struct Client {
    int slot, species;
    std::vector<int> orders;
    float patience, maxPatience, phase;
    int bossArt = -1;
    bool boss = false, golden = false, served = false;
    std::size_t order = 0;
    float age = 0, leave = 0, highlight = 0, visiblePatience = 1, reaction = 0;
    int thanks = 0;

    int desired() const { return orders[order]; }
    float ratio() const { return patience / maxPatience; }
};

struct GuestExit {
    Client guest;
    float age = 0;
    static constexpr float duration = .35f;
};

struct PotionMotion {
    int potion;
    Vector2 from, to;
    float age = 0;
    bool accepted = true;
    bool returnsToTray = false;
    static constexpr float duration = .28f;
    Vector2 position(float delay = 0) const;
};

struct Cauldron {
    std::vector<int> contents;
    std::vector<float> slotPulses;
    int pending = -1, ready = -1;
    float brew = 0, boom = 0, splash = 0, readyAge = 0;
    Color splashColor = magic;
    std::array<float, 3> tint{58, 56, 80};

    Color liquid() const;
};

struct RunStats {
    Amount served{}, coins{}, bestCombo{}, brewed{}, delivered{};
};

Rectangle clientSlot(int index);
Rectangle ingredientSlot(int index);
bool contains(Rectangle rectangle, Vector2 point);
float unit(float value);
float smooth(float value);
float easeOut(float value);
float easeBack(float value);
float toward(float now, float target, float rate, float dt);
Color mix(Color from, Color to, float weight);

class Game {
public:
    explicit Game(std::filesystem::path path, unsigned seed = std::random_device{}());

    Save save;
    Screen screen = Screen::Menu;
    Shop shop = Shop::Upgrades;
    int shopPage = 0, bookPage = 0, bookTab = 0, bookFilter = 0;
    int mode, difficulty, display, storedDisplay;
    float clock = 0, age = 0, fade = .8f, elapsed = 0;
    float freeze = 0, cooldown = 0, maxCooldown = 1;
    float scoreFlash = 0, coinFlash = 0, shake = 0, flash = 0, comboTime = 0;
    float messageTime = 0, messageAge = 0, bannerTime = 0, bannerTotal = 0;
    float pauseMix = 0, endMix = 0, adminMix = 0, frostMix = 0;
    float comboPulse = 0, lifePulse = 0, shieldPulse = 0, purchasePulse = 0;
    int lostLifeFrom = 0, lostLifeTo = 0, purchasedIndex = -1;
    Shop purchasedCategory = Shop::Upgrades;
    Color flashColor = WHITE, bannerColor = gold;
    std::string message, banner;
    Amount score = 0;
    int shiftDay = 1, quota = 12;
    bool quotaMet() const { return run.delivered >= quota; }
    double shownScore = 0, shownCoins = 0;
    int lives = 0, shields = 0, combo = 0, carried = -1, bossArtCount = 0;
    bool drag = false, newRecord = false, admin = false, god = false, safeBrew = false, freezePatience = false;
    Vector2 pointer{}, carriedAt{}, dragStart{};
    float carryAge = 0, carryTilt = 0;
    std::array<float, 13> presses{}, hovers{};
    std::array<float, static_cast<std::size_t>(KitchenControl::Count)> kitchenFeedback{};
    Cauldron cauldron;
    RunStats run;
    std::vector<Client> clients;
    std::vector<GuestExit> exits;
    std::optional<PotionMotion> potionMotion;
    std::vector<Effect> effects;
    std::vector<Flight> flights;
    std::vector<FloatingText> floaters;
    std::vector<Cue> sounds;

    void go(Screen target);
    void start();
    void menu();
    void tick(float dt);
    void advance(float dt);
    void spawn(bool boss);
    void addIngredient(int index);
    void startBrew();
    void clearCauldron();
    void pickUp(Vector2 from);
    void putBack();
    bool serveAt(Vector2 at);
    void serve(int slot);
    void useSkill();
    bool buy(Shop category, int index);
    void persist();
    void resetSave();
    void saveRecord();
    bool albumComplete() const;
    int level(std::string_view id) const;
    int capacity() const { return 3 + level("capacity"); }
    int maxLives() const;
    Amount record() const;
    bool knowsRecipeIngredients(int index) const;
    void note(std::string text, float seconds = 3.5f);
    void announce(std::string text, Color color = gold, float seconds = 1.8f);
    void cue(SoundCue event, float volume = 1, float pitch = 1);
    void burst(EffectKind kind, Vector2 pos, Color color, int count, float speed, float gravity, float duration = 1);
    void ring(Vector2 pos, Color color, float duration = .48f, float aspect = 1);
    float feedback(KitchenControl control) const { return kitchenFeedback[static_cast<std::size_t>(control)]; }
    float motion() const { return save.settings.reducedMotion ? 0.f : 1.f; }
    Rectangle guestRect(const Client& client) const;
    int random(int first, int last);
    float rand(float first, float last);
    void clearClients();

private:
    std::filesystem::path path_;
    std::mt19937 rng_;
    std::mt19937 visualRng_;
    float nextSpawn_ = 1.2f;
    bool unknownRecipe_ = false;
    bool saveFailed_ = false;
    bool bossSpawned_ = false;

    void updatePlaying(float dt);
    void finishShift(bool timeUp);
    void updateEffects(float dt);
    float visualRand(float first, float last);
    void press(KitchenControl control) { kitchenFeedback[static_cast<std::size_t>(control)] = 1; }
    void completeBrew();
    void loseLife(std::string reason, int count);
    void floatText(std::string value, Vector2 point, Color color, float seconds = 1.4f, float size = 25);
    int choosePotion(bool boss);
    float patience(int potion, bool boss) const;
    double rewardMultiplier() const;
    std::string recordKey() const;
};

} // namespace diner
