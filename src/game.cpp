#include "game.hpp"

#include <algorithm>
#include <cmath>
#include <numbers>
#include <utility>

namespace diner {
namespace {

constexpr float pi = std::numbers::pi_v<float>;
constexpr Vector2 mouth{cauldronCenter.x, cauldronCenter.y - 51};
constexpr Vector2 trayCenter{tray.x + tray.width / 2, tray.y + tray.height / 2};

Vector2 center(Rectangle r) { return {r.x + r.width / 2, r.y + r.height / 2}; }
} // namespace

float toward(float now, float target, float rate, float dt) {
    return std::lerp(now, target, 1 - std::exp(-rate * dt));
}

float unit(float v) { return std::clamp(v, 0.f, 1.f); }
float smooth(float v) { const float t = unit(v); return t * t * (3 - 2 * t); }
float easeOut(float v) { const float t = 1 - unit(v); return 1 - t * t * t; }
float easeBack(float v) {
    const float t = unit(v) - 1;
    return 1 + t * t * (2.70158f * t + 1.70158f);
}
bool contains(Rectangle r, Vector2 p) {
    return p.x >= r.x && p.y >= r.y && p.x < r.x + r.width && p.y < r.y + r.height;
}
Color mix(Color a, Color b, float t) {
    const auto f = [t](unsigned char x, unsigned char y) {
        return static_cast<unsigned char>(std::lround(std::lerp(static_cast<float>(x), static_cast<float>(y), unit(t))));
    };
    return {f(a.r, b.r), f(a.g, b.g), f(a.b, b.b), f(a.a, b.a)};
}
Rectangle clientSlot(int index) { return {390.f + 290.f * index, 410, 270, 220}; }
Rectangle ingredientSlot(int index) { return {25.f + 110.f * (index % 5), 767.5f + 105.f * (index / 5), 100, 95}; }

Rectangle Game::guestRect(const Client& client) const {
    auto rect = clientSlot(client.slot);
    if (client.boss) {
        constexpr float portraitSpace = 64;
        rect.y -= portraitSpace;
        rect.height += portraitSpace;
    }
    rect.y += (1 - easeBack(client.age / .5f)) * 64 * motion();
    return rect;
}

Vector2 Flight::position(float delay) const {
    const float phase = unit((age - delay) / duration);
    const float t = smooth(phase);
    const float arc = 76.f + std::min(std::abs(to.x - from.x) * .1f, 65.f);
    return {std::lerp(from.x, to.x, t), std::lerp(from.y, to.y, t) - std::sin(phase * pi) * arc};
}

Vector2 PotionMotion::position(float delay) const {
    const float phase = unit((age - delay) / duration);
    const float t = easeOut(phase);
    const float arc = std::min(46.f, std::hypot(to.x - from.x, to.y - from.y) * .15f);
    return {std::lerp(from.x, to.x, t), std::lerp(from.y, to.y, t) - std::sin(phase * pi) * arc};
}

Color Cauldron::liquid() const {
    if (boom > 0)
        return {255, 160, 70, 255};
    if (ready >= 0)
        return potions[ready].color;
    if (contents.empty())
        return {58, 56, 80, 255};
    int r = 0, g = 0, b = 0;
    for (int index : contents) {
        const auto color = ingredients[index].color;
        r += color.r;
        g += color.g;
        b += color.b;
    }
    const auto n = static_cast<int>(contents.size());
    return {static_cast<unsigned char>(r / n), static_cast<unsigned char>(g / n),
            static_cast<unsigned char>(b / n), 255};
}

Game::Game(std::filesystem::path path, unsigned seed)
    : save(readSave(path)), mode(save.mode), difficulty(save.difficulty), display(save.display), storedDisplay(save.display),
      shownCoins(static_cast<double>(save.coins)), path_(std::move(path)), rng_(seed), visualRng_(seed ^ 0xa17c78c3u) {}

int Game::random(int first, int last) { return std::uniform_int_distribution<int>(first, last)(rng_); }
float Game::rand(float first, float last) { return std::uniform_real_distribution<float>(first, last)(rng_); }
float Game::visualRand(float first, float last) { return std::uniform_real_distribution<float>(first, last)(visualRng_); }

void Game::go(Screen target) {
    if (screen == target)
        return;
    const bool same = (screen == Screen::Playing && (target == Screen::Pause || target == Screen::GameOver)) ||
                      (screen == Screen::Pause && target == Screen::Playing);
    screen = target;
    age = 0;
    if (!same)
        fade = .52f;
}

void Game::start() {
    score = 0;
    shiftDay = save.day;
    quota = shiftQuota(shiftDay, difficulty);
    bossSpawned_ = false;
    shownScore = 0;
    elapsed = 0;
    nextSpawn_ = 1.2f;
    combo = 0;
    comboTime = freeze = cooldown = frostMix = 0;
    comboPulse = shieldPulse = lifePulse = pauseMix = endMix = 0;
    maxCooldown = 1;
    lives = maxLives();
    shields = level("ward");
    carried = -1;
    drag = newRecord = false;
    presses.fill(0);
    hovers.fill(0);
    kitchenFeedback.fill(0);
    potionMotion.reset();
    exits.clear();
    cauldron = {};
    run = {};
    clearClients();
    effects.clear();
    flights.clear();
    floaters.clear();
    bannerTime = 0;
    ++save.stats.games;
    go(Screen::Playing);
    note("Смешайте ингредиенты, сварите зелье и отдайте клиенту!", 6);
    cue(SoundCue::Click);
    persist();
}

void Game::menu() {
    if (screen == Screen::Playing || screen == Screen::Pause) {
        saveRecord();
    }
    if (screen == Screen::Playing || screen == Screen::Pause || screen == Screen::GameOver) {
        effects.clear();
        flights.clear();
        floaters.clear();
        exits.clear();
        potionMotion.reset();
        messageTime = bannerTime = flash = 0;
    }
    persist();
    go(Screen::Menu);
}

void Game::persist() {
    save.mode = mode;
    save.difficulty = difficulty;
    save.display = storedDisplay;
    const bool saved = writeSave(path_, save);
    if (!saved && !saveFailed_)
        note("Не удалось записать сохранение.", 5);
    saveFailed_ = !saved;
}

void Game::resetSave() {
    save = Save{};
    shownCoins = 0;
    mode = save.mode;
    difficulty = save.difficulty;
    persist();
    note("Прогресс сброшен.", 3);
}

std::string Game::recordKey() const {
    return std::string(modes[mode].id) + "_" + std::string(difficulties[difficulty].id);
}

Amount Game::record() const {
    const auto result = save.best.find(recordKey());
    return result == save.best.end() ? 0 : result->second;
}

void Game::saveRecord() {
    newRecord = score > record();
    if (newRecord)
        save.best[recordKey()] = score;
}

int Game::level(std::string_view id) const {
    const auto found = std::ranges::find(upgrades, id, &Upgrade::id);
    return found == upgrades.end() ? 0 : save.levels[found - upgrades.begin()];
}

int Game::maxLives() const { return mode == 2 ? 99 : difficulties[difficulty].lives + level("life"); }
bool Game::albumComplete() const { return std::ranges::all_of(save.collection, [](Amount n) { return n > 0; }); }
double Game::rewardMultiplier() const {
    return (1 + .08 * level("wealth")) * (albumComplete() ? 1.05 : 1) * modes[mode].reward * difficulties[difficulty].reward;
}

bool Game::knowsRecipeIngredients(int index) const {
    return std::ranges::all_of(potions[index].recipe, [this](int item) { return save.knownIngredients[item]; });
}

void Game::note(std::string value, float seconds) {
    message = std::move(value);
    messageTime = seconds;
    messageAge = 0;
}

void Game::announce(std::string value, Color color, float seconds) {
    banner = std::move(value);
    bannerColor = color;
    bannerTime = bannerTotal = seconds;
}

void Game::cue(SoundCue sound, float volume, float pitch) { sounds.push_back({sound, volume, pitch}); }
void Game::floatText(std::string value, Vector2 point, Color color, float seconds, float size) {
    floaters.push_back({std::move(value), point, color, seconds, seconds, size});
}

void Game::burst(EffectKind kind, Vector2 pos, Color color, int count, float speed, float gravity, float duration) {
    if (kind == EffectKind::Coin && (save.settings.particles == 0 || save.settings.reducedMotion)) {
        coinFlash = 1;
        cue(SoundCue::Coin, .35f);
        return;
    }
    if (save.settings.particles == 0 && kind != EffectKind::Coin)
        return;
    if (save.settings.particles == 1 || save.settings.reducedMotion)
        count = std::max(1, count / 2);
    for (int i = 0; i < count && effects.size() < 700; ++i) {
        const float angle = visualRand(0, 2 * pi);
        const float velocity = visualRand(.35f, 1.f) * speed * (save.settings.reducedMotion ? .58f : 1.f);
        const float life = duration * visualRand(.7f, 1.2f);
        const float size = kind == EffectKind::Smoke ? visualRand(16, 34) : visualRand(3, 8);
        effects.push_back({kind, pos, {std::cos(angle) * velocity, std::sin(angle) * velocity},
                           life, life, size, gravity, color, visualRand(-6, 6)});
    }
}

void Game::ring(Vector2 pos, Color color, float duration, float aspect) {
    if (save.settings.particles > 0 && !save.settings.reducedMotion && effects.size() < 700)
        effects.push_back({EffectKind::Ring, pos, {}, duration, duration, 14, 0, color, 0, 0, aspect});
}

void Game::updateEffects(float dt) {
    for (auto& effect : effects) {
        effect.life -= dt;
        effect.age += dt;
        if (effect.kind == EffectKind::Ring)
            continue;
        if (effect.kind == EffectKind::Coin && effect.age > .32f) {
            const Vector2 target{684, 35};
            const float dx = target.x - effect.pos.x, dy = target.y - effect.pos.y;
            const float distance = std::hypot(dx, dy);
            if (distance < 23 || effect.life <= 0) {
                coinFlash = 1;
                effect.life = 0;
                cue(SoundCue::Coin, .48f);
                continue;
            }
            effect.gravity = 0;
            effect.velocity.x = toward(effect.velocity.x, dx / distance * 1120, 9, dt);
            effect.velocity.y = toward(effect.velocity.y, dy / distance * 1120, 9, dt);
        }
        effect.velocity.y += effect.gravity * dt;
        effect.pos.x += effect.velocity.x * dt;
        effect.pos.y += effect.velocity.y * dt;
    }
    std::erase_if(effects, [](const Effect& effect) { return effect.life <= 0; });
    for (auto& flight : flights) {
        flight.age += dt;
        if (flight.age < Flight::duration)
            continue;
        cauldron.splash = .35f;
        cauldron.splashColor = ingredients[flight.ingredient].color;
        cue(SoundCue::Splash, .62f, 1.f + .06f * static_cast<float>(cauldron.contents.size()));
    }
    std::erase_if(flights, [](const Flight& flight) { return flight.age >= Flight::duration; });
    for (auto& floater : floaters) {
        floater.life -= dt;
        floater.position.y -= 42 * dt * motion();
    }
    std::erase_if(floaters, [](const FloatingText& floater) { return floater.life <= 0; });
    for (auto& exit : exits)
        exit.age += dt;
    std::erase_if(exits, [](const GuestExit& exit) { return exit.age >= GuestExit::duration; });
    if (potionMotion && (potionMotion->age += dt) >= PotionMotion::duration)
        potionMotion.reset();
}

void Game::advance(float seconds) {
    if (!std::isfinite(seconds) || seconds <= 0)
        return;
    const float dt = std::min(seconds, .20f);
    const int steps = static_cast<int>(std::ceil(dt * 120));
    for (int step = 0; step < steps; ++step)
        tick(dt / steps);
}

void Game::tick(float dt) {
    dt = std::clamp(dt, 0.f, .05f);
    clock += dt;
    age += dt;
    const auto decay = [dt](float& value, float rate = 1.f) { value = std::max(0.f, value - dt * rate); };
    decay(fade, 2.5f);
    decay(shake, 1.5f);
    decay(flash, 2.2f);
    decay(scoreFlash, 3);
    decay(coinFlash, 4);
    decay(bannerTime);
    decay(messageTime);
    decay(comboPulse, 2.6f);
    decay(lifePulse, 1.8f);
    decay(shieldPulse, 1.8f);
    decay(purchasePulse, 2.0f);
    messageAge += dt;
    pauseMix = toward(pauseMix, screen == Screen::Pause ? 1.f : 0.f, 19, dt);
    endMix = toward(endMix, screen == Screen::GameOver ? 1.f : 0.f, 13, dt);
    adminMix = toward(adminMix, admin ? 1.f : 0.f, 18, dt);
    if (screen == Screen::Playing)
        frostMix = toward(frostMix, freeze > 0 ? 1.f : 0.f, 9, dt);
    for (float& pulse : kitchenFeedback)
        decay(pulse, 3.5f);
    shownScore = std::lerp(shownScore, static_cast<double>(score), 1 - std::exp(-8. * dt));
    shownCoins = std::lerp(shownCoins, static_cast<double>(save.coins), 1 - std::exp(-6. * dt));
    if (std::abs(shownScore - score) < .6)
        shownScore = static_cast<double>(score);
    if (std::abs(shownCoins - save.coins) < .6)
        shownCoins = static_cast<double>(save.coins);
    for (int i = 0; i < static_cast<int>(presses.size()); ++i) {
        decay(presses[i], 4.1f);
        const bool hit = screen == Screen::Playing && !admin && cauldron.brew <= 0 &&
                         save.knownIngredients[i] && contains(ingredientSlot(i), pointer);
        hovers[i] = toward(hovers[i], hit ? 1.f : 0.f, 17, dt);
    }
    if (screen != Screen::Pause)
        updateEffects(dt);
    if (screen == Screen::Playing)
        updatePlaying(dt);
    if (screen == Screen::Menu && visualRand(0, 1) < dt * 8)
        burst(EffectKind::Star, {visualRand(1460, 1740), visualRand(710, 940)}, magic, 1, 12, -5, 1.3f);
}

void Game::updatePlaying(float dt) {
    dt = std::min(dt, shiftSeconds - elapsed);
    const bool wasDay = elapsed < daySeconds;
    elapsed += dt;
    save.stats.playTime += dt;
    if (elapsed >= shiftSeconds) {
        finishShift(true);
        return;
    }
    if (wasDay && elapsed >= daySeconds)
        note("Наступила ночь. До закрытия лавки одна минута.", 4);
    if (carried >= 0) {
        const float horizontalLag = pointer.x - carriedAt.x;
        carryTilt = toward(carryTilt, std::clamp(horizontalLag * .095f, -16.f, 16.f), 18, dt);
        carriedAt.x = toward(carriedAt.x, pointer.x, 33, dt);
        carriedAt.y = toward(carriedAt.y, pointer.y, 33, dt);
        carryAge += dt;
        if (visualRand(0, 1) < dt * 20)
            burst(EffectKind::Star, carriedAt, potions[carried].color, 1, 40, -18, .45f);
    }
    if (cauldron.brew > 0) {
        cauldron.brew -= dt;
        if (cauldron.brew <= 0)
            completeBrew();
    }
    cauldron.boom = std::max(0.f, cauldron.boom - dt);
    cauldron.splash = std::max(0.f, cauldron.splash - dt);
    for (auto& pulse : cauldron.slotPulses)
        pulse = std::max(0.f, pulse - dt * 4.5f);
    const Color target = cauldron.liquid();
    for (int i = 0; i < 3; ++i)
        cauldron.tint[i] = toward(cauldron.tint[i], std::array<float, 3>{float(target.r), float(target.g), float(target.b)}[i], 14, dt);
    if (cauldron.ready >= 0) {
        cauldron.readyAge += dt;
        if (visualRand(0, 1) < dt * 7)
            burst(EffectKind::Star, {trayCenter.x + visualRand(-45, 45), trayCenter.y + visualRand(-42, 37)}, target, 1, 24, -18, .6f);
    }

    if (cooldown > 0 && cooldown <= dt) {
        press(KitchenControl::Skill);
        cue(SoundCue::Tick, .7f, 1.24f);
        ring({1153, 1020}, ice, .34f);
    }
    cooldown = std::max(0.f, cooldown - dt);
    freeze = std::max(0.f, freeze - dt);
    if (freeze > 0 && visualRand(0, 1) < dt * 16)
        burst(EffectKind::Snow, {visualRand(0, width), 1}, ice, 1, 35, 55, 1.8f);
    comboTime = std::max(0.f, comboTime - dt);
    if (comboTime == 0)
        combo = 0;

    if ((nextSpawn_ -= dt) <= 0) {
        const auto waiting = std::ranges::count_if(clients, [](const Client& c) { return !c.served; });
        const int queueLimit = shiftDay == 1 || difficulty == 0 ? 2 : 3;
        if (elapsed < shiftSeconds - 15 && clients.size() < 4 && waiting < queueLimit) {
            spawn(false);
            const float interval = std::max(4.9f, 7.3f - .32f * (shiftDay - 1));
            nextSpawn_ = static_cast<float>(interval * modes[mode].spawn * difficulties[difficulty].spawn +
                                            .28 * level("charm") + rand(-.35f, .35f));
        } else {
            nextSpawn_ = .4f;
        }
    }
    if (!bossSpawned_ && bossArtCount > 0 && shiftDay >= 2 && elapsed >= 55 && elapsed < daySeconds &&
        run.served >= 4 && clients.size() < 4 && std::ranges::none_of(clients, &Client::boss)) {
        spawn(true);
        bossSpawned_ = true;
    }
    for (std::size_t i = 0; i < clients.size();) {
        auto& client = clients[i];
        const auto rect = clientSlot(client.slot);
        client.age += dt;
        client.reaction = std::max(0.f, client.reaction - 2.2f * dt);
        const bool highlighted = !admin && !client.served && carried >= 0 && contains(guestRect(client), pointer);
        client.highlight = toward(client.highlight, highlighted ? 1.f : 0.f, 18, dt);
        if (client.served)
            client.leave -= dt;
        else if (!freezePatience && freeze <= 0)
            client.patience -= dt;
        client.visiblePatience = toward(client.visiblePatience, unit(client.ratio()), 14, dt);
        if (client.golden && !client.served && visualRand(0, 1) < dt * 6)
            burst(EffectKind::Star, {rect.x + visualRand(20, rect.width - 20), rect.y + visualRand(30, rect.height - 30)}, gold, 1, 30, -10, .65f);
        const bool expired = !client.served && client.patience <= 0;
        if (!expired && !(client.served && client.leave <= 0)) {
            ++i;
            continue;
        }
        const bool boss = client.boss;
        const Color color = expired ? bad : potions[client.desired()].color;
        burst(EffectKind::Smoke, center(rect), color, 12, 88, -20, .68f);
        if (expired) {
            exits.push_back({client});
            ring(center(rect), bad, .36f);
        }
        clients.erase(clients.begin() + i);
        if (expired) {
            combo = 0;
            comboTime = 0;
            loseLife(boss ? "Босс ушёл, не дождавшись зелья!" : "Клиент ушёл, не дождавшись зелья!", 1);
            if (screen != Screen::Playing)
                break;
        }
    }
}

int Game::choosePotion(bool boss) {
    std::vector<int> choices;
    const int tierLimit = std::min(3, shiftDay);
    for (int i = 0; i < static_cast<int>(potions.size()); ++i) {
        const auto& p = potions[i];
        if (save.knownPotions[i] && p.tier <= tierLimit && static_cast<int>(p.recipe.size()) <= capacity() &&
            knowsRecipeIngredients(i) && (boss ? p.tier > 0 : !p.bossOnly))
            choices.push_back(i);
    }
    if (choices.empty())
        return 0;
    std::vector<double> weights;
    for (int i : choices) {
        const auto& p = potions[i];
        weights.push_back(boss ? std::array{1., 1.6, 1.4, 1.}[p.tier] :
                                  std::array{1.8, 1.35, 1.0, .7}[p.tier]);
    }
    return choices[std::discrete_distribution<int>(weights.begin(), weights.end())(rng_)];
}

float Game::patience(int potion, bool boss) const {
    const auto& p = potions[potion];
    const double initial = (boss ? 25. : 23.) + 1.5 * p.tier + 5. * (p.recipe.size() - 2);
    return static_cast<float>(initial * difficulties[difficulty].patience * modes[mode].patience +
                              2. * level("patience"));
}

void Game::spawn(bool boss) {
    if (boss && bossArtCount <= 0) {
        note("Добавьте портрет босса в assets/boss.", 4);
        return;
    }
    std::vector<int> free;
    for (int i = 0; i < 4; ++i) {
        if (std::ranges::none_of(clients, [i](const Client& c) { return c.slot == i; }))
            free.push_back(i);
    }
    if (free.empty())
        return;
    const int guest = boss ? -1 : random(0, static_cast<int>(species.size()) - 1);
    const bool golden = !boss && score >= 120 && std::ranges::none_of(clients, &Client::golden) && rand(0, 1) < .07f;
    std::vector<int> orders;
    const int total = boss ? 2 : 1;
    int tries = 0;
    while (static_cast<int>(orders.size()) < total) {
        const int p = choosePotion(boss);
        if (++tries >= 30 || std::ranges::find(orders, p) == orders.end())
            orders.push_back(p);
    }
    float patienceTime = 0;
    for (int p : orders)
        patienceTime += patience(p, boss);
    if (golden)
        patienceTime *= .85f;
    const int slot = free[random(0, static_cast<int>(free.size()) - 1)];
    const int art = boss ? random(0, bossArtCount - 1) : -1;
    clients.push_back({slot, guest, std::move(orders), patienceTime, patienceTime, visualRand(0, 2 * pi), art, boss, golden});
    clients.back().thanks = std::uniform_int_distribution<int>(0, 4)(visualRng_);
    burst(EffectKind::Smoke, center(clientSlot(slot)), magic, 7, 93, -12, .7f);
    ring(center(clientSlot(slot)), boss ? magic : golden ? gold : species[guest].accent, .39f);
    if (boss) {
        note("Босс прибыл! Ему нужно несколько зелий.", 5);
        announce("БОСС!", {233, 135, 205, 255}, 2.2f);
        shake = .55f;
        flash = .3f;
        flashColor = {207, 90, 153, 255};
        cue(SoundCue::Boss);
    } else if (golden) {
        ++save.stats.golden;
        note("Золотой клиент! Награда ×3, но он торопится!", 4.5f);
        announce("ЗОЛОТОЙ КЛИЕНТ!");
        cue(SoundCue::Gold);
    }
}

void Game::addIngredient(int index) {
    if (index < 0 || index >= static_cast<int>(ingredients.size()))
        return;
    const auto& ingredient = ingredients[index];
    presses[index] = 1;
    if (!save.knownIngredients[index]) {
        note(ingredient.rare ? "Звёздную пыль можно найти после заказа. Босс оставляет её всегда!" :
            "«" + std::string(ingredient.name) + "» можно открыть в магазине.", 3.7f);
        cue(SoundCue::Error);
        return;
    }
    if (cauldron.brew > 0)
        return;
    if (cauldron.ready >= 0 || static_cast<int>(cauldron.contents.size()) >= capacity()) {
        note(cauldron.ready >= 0 ? "Сначала заберите готовое зелье." : "Котёл полон! Варите или сбросьте.");
        cue(SoundCue::Error);
        return;
    }
    cauldron.contents.push_back(index);
    cauldron.slotPulses.push_back(1);
    auto from = center(ingredientSlot(index));
    from.y -= 12;
    flights.push_back({index, from, mouth});
    cue(SoundCue::Pop, .52f, 1.1f + .1f * static_cast<float>(cauldron.contents.size()));
}

void Game::startBrew() {
    press(KitchenControl::Brew);
    if (cauldron.brew > 0)
        return;
    if (cauldron.ready >= 0 || cauldron.contents.size() < 2) {
        note(cauldron.ready >= 0 ? "Сначала заберите готовое зелье." : "Нужно минимум 2 ингредиента.");
        cue(SoundCue::Error);
        return;
    }
    int result = findRecipe(cauldron.contents);
    unknownRecipe_ = result >= 0 && !save.knownPotions[result];
    if (unknownRecipe_)
        result = -1;
    if (result < 0 && safeBrew)
        result = random(0, static_cast<int>(potions.size()) - 1);
    cauldron.pending = result;
    cauldron.brew = brewTime;
    ++save.stats.brewed;
    ++run.brewed;
    ring(mouth, gold, .36f, .38f);
    cue(SoundCue::Brew);
}

void Game::completeBrew() {
    cauldron.ready = std::exchange(cauldron.pending, -1);
    cauldron.contents.clear();
    cauldron.slotPulses.clear();
    cauldron.brew = cauldron.readyAge = 0;
    if (cauldron.ready >= 0) {
        const auto& p = potions[cauldron.ready];
        cauldron.splash = .35f;
        cauldron.splashColor = p.color;
        potionMotion = PotionMotion{.potion = cauldron.ready, .from = mouth, .to = trayCenter, .returnsToTray = true};
        press(KitchenControl::Tray);
        burst(EffectKind::Star, mouth, mix(p.color, WHITE, .45f), 21, 255, 80, .68f);
        ring(mouth, p.color, .63f, .54f);
        ring(trayCenter, p.color, .43f);
        cue(SoundCue::Ready);
        note("Готово: " + std::string(p.name) + ". Заберите зелье справа!", 4);
        return;
    }
    cauldron.boom = .7f;
    const Color fire{255, 155, 63, 255};
    ++save.stats.exploded;
    shake = .5f;
    flash = .25f;
    flashColor = fire;
    cue(SoundCue::Boom);
    burst(EffectKind::Spark, mouth, fire, 33, 510, 500, .76f);
    burst(EffectKind::Smoke, mouth, {132, 113, 137, 255}, 18, 180, -66, 1.24f);
    ring(mouth, fire, .65f);
    ring({mouth.x, mouth.y + 98}, fire, .54f, .29f);
    note(unknownRecipe_ ? "Рецепт не изучен! Купите его в магазине. Ингредиенты потеряны." :
                         "Бабах! Такого рецепта нет. Ингредиенты потеряны.", 4.5f);
}

void Game::clearCauldron() {
    press(KitchenControl::Clear);
    if (cauldron.brew > 0)
        return;
    if (!cauldron.contents.empty() || cauldron.ready >= 0) {
        burst(EffectKind::Spark, mouth, cauldron.liquid(), 13, 155, 275, .54f);
        ring(mouth, cauldron.liquid(), .37f, .35f);
    }
    cauldron = {};
    flights.clear();
    cue(SoundCue::Whoosh, .62f);
}

void Game::pickUp(Vector2 from) {
    press(KitchenControl::Tray);
    if (cauldron.ready < 0 || carried >= 0)
        return;
    carried = std::exchange(cauldron.ready, -1);
    carriedAt = trayCenter;
    carryAge = carryTilt = 0;
    potionMotion.reset();
    ring(trayCenter, potions[carried].color, .29f, .58f);
    drag = true;
    dragStart = from;
    note("Перетащите зелье к клиенту или кликните по нему.", 4);
    cue(SoundCue::Whoosh, .75f);
}

void Game::putBack() {
    if (carried < 0)
        return;
    if (cauldron.ready < 0 && cauldron.brew <= 0) {
        cauldron.ready = carried;
        cauldron.readyAge = 0;
        potionMotion = PotionMotion{.potion = carried, .from = carriedAt, .to = trayCenter, .returnsToTray = true};
        ring(trayCenter, potions[carried].color, .38f, .59f);
        press(KitchenControl::Tray);
    }
    carried = -1;
    drag = false;
    cue(SoundCue::Click, .65f);
}

bool Game::serveAt(Vector2 at) {
    if (carried < 0)
        return false;
    const auto client = std::ranges::find_if(clients, [this, at](const Client& c) { return !c.served && contains(guestRect(c), at); });
    if (client == clients.end())
        return false;
    serve(client->slot);
    return true;
}

void Game::serve(int slot) {
    const auto found = std::ranges::find(clients, slot, &Client::slot);
    if (carried < 0 || found == clients.end() || found->served)
        return;
    auto& client = *found;
    const int given = std::exchange(carried, -1);
    const auto& p = potions[given];
    drag = false;
    const auto rect = guestRect(client);
    const auto point = center(rect);
    potionMotion = PotionMotion{given, carriedAt, {point.x, point.y + 30}, 0, p.id == potions[client.desired()].id};
    if (p.id != potions[client.desired()].id) {
        const auto need = std::string(potions[client.desired()].name);
        exits.push_back({client});
        clients.erase(found);
        combo = 0;
        comboTime = 0;
        burst(EffectKind::Smoke, point, bad, 14, 116, -34);
        ring(point, bad, .46f);
        loseLife("Не тот рецепт: нужно было «" + need + "».", 1);
        return;
    }

    ++run.delivered;
    if (run.delivered == quota)
        announce("КВОТА ВЫПОЛНЕНА", good, 2);
    if (client.boss && client.order + 1 < client.orders.size()) {
        ++client.order;
        client.reaction = 1;
        client.patience = std::min(client.maxPatience, client.patience + 8.f);
        const auto reward = static_cast<Amount>(p.price * rewardMultiplier());
        score += reward;
        save.coins += reward;
        scoreFlash = 1;
        floatText("+" + std::to_string(reward), {point.x, rect.y - 11}, gold);
        floatText(std::to_string(client.order) + "/" + std::to_string(client.orders.size()), {point.x, rect.y + 23}, good);
        burst(EffectKind::Coin, point, gold, 3, 265, 430, 2.6f);
        burst(EffectKind::Star, point, p.color, 12, 230, 60, .55f);
        ring(point, p.color, .42f);
        note("Босс принял заказ. Осталось: " + std::to_string(client.orders.size() - client.order));
        cue(SoundCue::Pop);
        return;
    }

    ++combo;
    comboPulse = 1;
    comboTime = 7;
    const float ratio = client.ratio();
    const int base = (p.price + (client.boss ? 85 : 0)) *
                     (client.golden ? 3 : 1);
    const auto reward = static_cast<Amount>(base * rewardMultiplier() * (1 + std::min(combo - 1, 10) * .05) *
                                           (1 + .25 * std::max(0., (ratio - .5) / .5)));
    score += reward;
    save.coins += reward;
    scoreFlash = 1;
    ++run.served;
    run.coins += reward;
    run.bestCombo = std::max<Amount>(run.bestCombo, combo);
    ++save.stats.served;
    save.stats.coinsEarned += reward;
    save.stats.bestCombo = std::max<Amount>(save.stats.bestCombo, combo);
    if (client.boss)
        ++save.stats.bosses;
    else if (++save.collection[client.species] == 1)
        floatText("Новый гость в альбоме!", {point.x, rect.y - 45}, magic, 1.8f, 19);

    client.served = true;
    client.leave = 1.4f;
    client.highlight = 0;
    client.reaction = 1;
    burst(EffectKind::Confetti, point, p.color, 27, 318, 380);
    burst(EffectKind::Heart, point, {255, 134, 174, 255}, 5, 104, -115);
    burst(EffectKind::Star, point, {255, 241, 182, 255}, 9, 200, -23);
    burst(EffectKind::Coin, point, gold, static_cast<int>(std::min<Amount>(12, 3 + reward / 25)), 265, 480, 2.6f);
    ring(point, p.color);
    floatText("+" + std::to_string(reward), {point.x, rect.y - 15}, gold, 1.5f, 30);
    if (ratio > .75f)
        floatText("Быстро!", {point.x - 75, rect.y + 10}, ice, 1.2f, 18);
    if (combo > 1)
        floatText("Комбо ×" + std::to_string(combo), {point.x + 76, rect.y + 10}, good, 1.2f, 18);
    cue(SoundCue::Serve);
    note(std::string(p.name) + " принято!", 3);
    if (combo % 5 == 0) {
        announce("КОМБО ×" + std::to_string(combo) + "!", good, 1.5f);
        cue(SoundCue::Combo);
        flash = .25f;
        flashColor = good;
    }
    if (client.boss) {
        shake = .3f;
        announce("БОСС ПОБЕЖДЁН!");
    }
    if (!save.knownIngredients[dustIndex] && (client.boss || rand(0, 1) < .08f)) {
        save.knownIngredients[dustIndex] = true;
        announce("ЗВЁЗДНАЯ ПЫЛЬ!", gold, 2.4f);
        note("Редкая находка: звёздная пыль! Новые рецепты ждут в магазине.", 6);
        cue(SoundCue::Gold);
        burst(EffectKind::Star, point, gold, 31, 300, -13, 1.25f);
    }
}

void Game::finishShift(bool timeUp) {
    carried = -1;
    drag = false;
    if (timeUp && quotaMet())
        save.day = std::min(shiftDay + 1, maxCampaignDay);
    saveRecord();
    persist();
    go(Screen::GameOver);
    cue(SoundCue::GameOver);
}

void Game::loseLife(std::string reason, int count) {
    if (god || mode == 2) {
        note(god ? "[ADMIN] " + reason : reason, 4);
        cue(SoundCue::Error);
        return;
    }
    if (shields > 0) {
        --shields;
        shieldPulse = 1;
        flash = .35f;
        flashColor = ice;
        cue(SoundCue::Shield);
        note("Оберег спас вас от ошибки! " + reason, 5);
        floatText("Оберег!", {960, 114}, ice);
        return;
    }
    lostLifeFrom = lives;
    lives = std::max(0, lives - count);
    lostLifeTo = lives;
    lifePulse = 1;
    flash = .48f;
    flashColor = bad;
    shake = .5f;
    note(std::move(reason), 5);
    cue(SoundCue::Lose);
    floatText("-" + std::to_string(count) + " жизнь", {960, 114}, bad);
    if (lives == 0) {
        finishShift(false);
    }
}

void Game::useSkill() {
    press(KitchenControl::Skill);
    const int skill = level("hourglass");
    if (skill == 0 || cooldown > 0 || freeze > 0) {
        if (skill == 0)
            note("Песочные часы можно купить в магазине.");
        cue(SoundCue::Error, .75f);
        return;
    }
    freeze = 5.f + skill;
    cooldown = maxCooldown = static_cast<float>(36 - 4 * skill);
    flash = .4f;
    flashColor = ice;
    cue(SoundCue::Hourglass);
    announce("Время остановлено!", ice);
    for (int i = 0; i < 4; ++i)
        ring(center(clientSlot(i)), ice, .7f);
}

bool Game::buy(Shop category, int index) {
    int cost = 0;
    std::string_view label;
    const auto i = static_cast<std::size_t>(index);
    if (category == Shop::Upgrades) {
        if (i >= upgrades.size() || save.levels[i] >= upgrades[i].maxLevel)
            return false;
        cost = upgrades[i].cost * (save.levels[i] + 1);
        label = upgrades[i].name;
    } else if (category == Shop::Ingredients) {
        if (i >= ingredients.size() || ingredients[i].rare || save.knownIngredients[i])
            return false;
        cost = ingredients[i].cost;
        label = ingredients[i].name;
    } else {
        if (i >= potions.size() || save.knownPotions[i] || !knowsRecipeIngredients(index))
            return false;
        cost = recipeCost[potions[i].tier];
        label = potions[i].name;
    }
    if (save.coins < cost)
        return false;
    save.coins -= cost;
    if (category == Shop::Upgrades)
        ++save.levels[i];
    else if (category == Shop::Ingredients)
        save.knownIngredients[i] = true;
    else
        save.knownPotions[i] = true;
    note("Куплено: " + std::string(label));
    purchasedCategory = category;
    purchasedIndex = index;
    purchasePulse = 1;
    cue(SoundCue::Buy);
    persist();
    return true;
}

void Game::clearClients() { clients.clear(); }

} // namespace diner
