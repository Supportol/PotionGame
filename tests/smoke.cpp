#include "view.hpp"
#include "embedded_assets.hpp"

#include <algorithm>
#include <cmath>
#include <fstream>
#include <iostream>
#include <stdexcept>
#include <string>

using namespace diner;
namespace fs = std::filesystem;

void require(bool value, const char* context) {
    if (!value)
        throw std::runtime_error(context);
}

void ticks(Game& game, int steps) {
    for (int i = 0; i < steps; ++i)
        game.tick(1.f / 60);
}

void simulation(const fs::path& saveFile) {
    const auto initial = readSave(saveFile);
    require(initial.coins == 500 && initial.mode == 1 && initial.difficulty == 2 && initial.display == 4,
            "Legacy currency or game preferences did not migrate");
    require(initial.knownIngredients[dustIndex] && initial.knownPotions[0] && initial.collection[dragonIndex] == 4,
            "Legacy unlocked items or collection did not migrate");
    require(initial.settings.hints && initial.settings.particles == 1 && initial.stats.served == 9, "Legacy settings or statistics changed");
    require(initial.settings.vsync && !initial.settings.reducedMotion, "Legacy save did not get animation defaults");
    require(ingredients.size() == 13 && potions.size() == 58 && species.size() == 10 && upgrades.size() == 7, "Catalog lost entries");
    for (const auto& potion : potions)
        require(findRecipe(potion.recipe) >= 0, "Recipe table lost a recipe");

    Game game(saveFile, 2034);
    game.mode = 0;
    game.difficulty = 1;
    const auto coinsBefore = game.save.coins;
    require(game.buy(Shop::Upgrades, 0) && game.capacity() == 4, "Upgrade purchase");
    require(game.purchasePulse == 1 && game.purchasedIndex == 0, "Purchase feedback did not start");
    require(game.buy(Shop::Ingredients, 3), "Ingredient purchase");
    require(!game.buy(Shop::Ingredients, 3), "Duplicate ingredient purchase");
    const std::array recipe{0, 3};
    const int newRecipe = findRecipe(recipe);
    require(newRecipe >= 0 && game.buy(Shop::Potions, newRecipe), "Recipe purchase");
    require(game.save.coins == coinsBefore - 110 - 100 - 55, "Purchase charges");
    game.start();
    game.spawn(false);
    auto& guest = game.clients[0];
    guest.orders = {0};
    const int slot = guest.slot;
    const auto baseCard = clientSlot(slot);
    require(game.guestRect(guest).y > baseCard.y + 60, "Guest entrance is not reflected in its hit area");
    game.addIngredient(0);
    require(game.flights.size() == 1 && game.cauldron.splash == 0, "Ingredient did not start flying");
    ticks(game, 24);
    require(game.cauldron.splash > 0 && game.flights.empty(), "Ingredient did not land");
    game.addIngredient(0);
    game.startBrew();
    ticks(game, 10);
    const float remaining = game.cauldron.brew;
    game.go(Screen::Pause);
    ticks(game, 45);
    require(game.cauldron.brew == remaining, "Brew timer runs while paused");
    game.go(Screen::Playing);
    ticks(game, 35);
    require(game.cauldron.ready == 0, "Fire recipe failed");
    game.pickUp({1150, 870});
    require(game.carried == 0 && game.cauldron.ready == -1, "Ready bottle cannot be taken");
    game.putBack();
    require(game.potionMotion && game.potionMotion->returnsToTray && game.cauldron.ready == 0,
            "Returning the bottle lost it or failed to animate");
    game.pickUp({1150, 870});
    const Rectangle card = clientSlot(slot);
    require(game.serveAt({card.x + 135, card.y + 90}), "Click/drag target missed");
    require(game.run.served == 1 && game.score > 0 && game.combo == 1, "A completed order did not reward the player");
    require(game.potionMotion && game.potionMotion->accepted && game.comboPulse > 0, "Order feedback did not play");
    game.carried = 1;
    require(!game.serveAt({card.x + 135, card.y + 90}), "A served guest still receives orders");
    game.carried = -1;
    game.addIngredient(3);
    game.addIngredient(3);
    game.startBrew();
    ticks(game, 38);
    require(game.cauldron.ready == -1 && game.cauldron.boom > 0 && game.save.stats.exploded == 1, "Invalid recipe did not explode");
    game.clearClients();
    game.spawn(true);
    require(game.clients.empty(), "A boss spawned without a custom portrait");
    game.bossArtCount = 2;
    const auto dragonCount = game.save.collection[dragonIndex];
    game.spawn(true);
    auto& boss = game.clients[0];
    const int bossSlot = boss.slot;
    require(boss.boss && boss.bossArt >= 0 && boss.bossArt < game.bossArtCount && boss.orders.size() == 2,
            "Boss is missing its custom portrait or two-potion order");
    for (const auto potion : boss.orders) {
        game.carried = potion;
        game.serve(bossSlot);
    }
    require(boss.served && game.save.stats.bosses == 1 && game.run.served == 2, "Boss completion or payout failed");
    require(game.save.collection[dragonIndex] == dragonCount, "A custom boss counted as a dragon in the album");
    game.save.knownIngredients[dustIndex] = false;
    game.clearClients();
    game.spawn(true);
    const auto orders = game.clients[0].orders;
    const int newBoss = game.clients[0].slot;
    for (int order : orders) {
        game.carried = order;
        game.serve(newBoss);
    }
    require(game.save.knownIngredients[dustIndex], "Boss did not grant stardust");
    bool dragonVisited = false;
    for (int attempt = 0; attempt < 200 && !dragonVisited; ++attempt) {
        game.clearClients();
        game.spawn(false);
        const auto& visitor = game.clients.front();
        if (visitor.species == dragonIndex) {
            require(!visitor.boss && visitor.bossArt == -1 && visitor.orders.size() == 1,
                    "Dragon did not behave as a regular visitor");
            dragonVisited = true;
        }
    }
    require(dragonVisited, "Dragon is missing from the regular visitor rotation");
    game.save.levels[6] = 1;
    game.useSkill();
    require(game.freeze > 0 && game.cooldown > 0, "Hourglass did not freeze the room");
    game.save.settings.vsync = false;
    game.save.settings.reducedMotion = true;
    game.saveRecord();
    game.persist();
    const Save roundtrip = readSave(saveFile);
    require(roundtrip.coins == game.save.coins && roundtrip.knownIngredients == game.save.knownIngredients &&
            roundtrip.stats.served == game.save.stats.served && roundtrip.best == game.save.best &&
            !roundtrip.settings.vsync && roundtrip.settings.reducedMotion,
            "Save round trip differs");
}

void frameTiming(const fs::path& saveFile) {
    Game slow(saveFile, 444);
    Game fast(saveFile, 444);
    slow.save.settings.particles = 2;
    slow.save.settings.reducedMotion = false;
    fast.save.settings.particles = 0;
    fast.save.settings.reducedMotion = true;
    for (Game* game : {&slow, &fast}) {
        game->go(Screen::Playing);
        game->lives = game->maxLives();
        game->addIngredient(0);
        game->addIngredient(0);
        game->startBrew();
    }
    for (int frame = 0; frame < 30 * 5; ++frame)
        slow.advance(1.f / 30);
    for (int frame = 0; frame < 144 * 5; ++frame)
        fast.advance(1.f / 144);
    require(std::abs(slow.elapsed - fast.elapsed) < .001f && slow.cauldron.ready == 0 && fast.cauldron.ready == 0,
            "Frame rate changes game time or the result of brewing");
    require(!slow.clients.empty() && slow.clients.size() == fast.clients.size() &&
            slow.clients[0].species == fast.clients[0].species && slow.clients[0].orders == fast.clients[0].orders &&
            std::abs(slow.clients[0].patience - fast.clients[0].patience) < .02f,
            "Frame rate or graphics settings change guest orders or timing");
    const float before = slow.elapsed;
    slow.advance(.14f);
    require(std::abs(slow.elapsed - before - .14f) < .001f, "Long frame discarded valid elapsed time");
    const int slot = slow.clients[0].slot;
    slow.clients[0].orders = {1};
    slow.pickUp({1150, 870});
    slow.serve(slot);
    require(slow.potionMotion && !slow.potionMotion->accepted && !slow.exits.empty() && slow.lifePulse > 0,
            "Wrong order has no departure or life feedback");
    slow.go(Screen::Pause);
    const float exitAge = slow.exits.front().age;
    slow.advance(.14f);
    require(slow.pauseMix > .9f && slow.exits.front().age == exitAge, "Pause did not freeze the departure");
    slow.go(Screen::Playing);
    slow.advance(.20f);
    slow.advance(.20f);
    require(slow.pauseMix < .01f && slow.exits.empty() && !slow.potionMotion, "Transient art did not expire after resume");
}

void upgradeAndExpiry(const fs::path& saveFile) {
    Game game(saveFile, 724);
    game.mode = 0;
    game.difficulty = 2;
    game.save.levels = {2, 5, 5, 4, 3, 2, 3};
    game.bossArtCount = 1;
    game.start();
    require(game.capacity() == 5 && game.lives == 5 && game.shields == 2,
            "Combined upgrades were not applied at shift start");
    for (int i = 0; i < 3; ++i) {
        game.clearClients();
        game.spawn(false);
        const auto wanted = game.clients.front().desired();
        game.carried = wanted;
        game.serve(game.clients.front().slot);
    }
    require(game.combo == 3, "Three successful orders did not build a combo");
    game.clearClients();
    game.spawn(true);
    auto& boss = game.clients.front();
    const auto bossSlot = boss.slot;
    game.carried = boss.desired();
    game.serve(bossSlot);
    require(boss.order == 1 && game.combo == 3, "First boss item completed or reset the combo");
    boss.patience = .025f;
    game.useSkill();
    ticks(game, 6);
    require(boss.patience == .025f && game.shields == 2 && game.freeze > 0,
            "Hourglass did not protect an expiring boss");
    game.freeze = 0;
    ticks(game, 6);
    require(game.shields == 1 && game.lives == 5 && game.combo == 0 &&
            std::ranges::none_of(game.clients, &Client::boss),
            "Boss expiry did not consume one ward and reset the combo");
    game.clearClients();
    game.spawn(false);
    game.clients.front().patience = .01f;
    ticks(game, 2);
    require(game.shields == 0 && game.lives == 5, "Second ward charge did not absorb expiry");
    game.clearClients();
    game.spawn(true);
    game.clients.front().patience = .01f;
    ticks(game, 2);
    require(game.lives == 4, "Unshielded boss expiry did not cost one life");
}

void longShift(const fs::path& saveFile) {
    Game normal(saveFile, 955), reduced(saveFile, 955);
    normal.save.settings.reducedMotion = false;
    normal.save.settings.particles = 2;
    reduced.save.settings.reducedMotion = true;
    reduced.save.settings.particles = 0;
    for (auto* game : {&normal, &reduced}) {
        game->mode = 2;
        game->save.day = 2;
        game->bossArtCount = 2;
        game->save.levels[6] = 3;
        game->start();
    }
    constexpr int duration = 20 * 60;
    for (int second = 0; second < duration; ++second) {
        for (auto* game : {&normal, &reduced}) {
            if (game->screen == Screen::GameOver)
                game->start();
            if (second % 45 == 0)
                game->useSkill();
            if (second % 60 >= 16) {
                const auto next = std::ranges::find_if(game->clients, [](const Client& c) { return !c.served; });
                if (next != game->clients.end()) {
                    game->carried = next->desired();
                    game->serve(next->slot);
                }
            }
            for (int frame = 0; frame < 20; ++frame)
                game->tick(.05f);
        }
        require(normal.score == reduced.score && normal.combo == reduced.combo &&
                normal.lives == reduced.lives && normal.clients.size() == reduced.clients.size() &&
                normal.save.day == reduced.save.day && normal.screen == reduced.screen,
                "Reduced motion changed long-shift simulation");
    }
    require(std::abs(reduced.save.stats.playTime - normal.save.stats.playTime) < .01 &&
            reduced.save.stats.bosses > 0 && reduced.save.coins == normal.save.coins,
            "Long shift did not cover guest and boss orders");
}

void timedShift(const fs::path& saveFile) {
    Game game(saveFile, 21);
    game.save.day = 1;
    game.mode = 0;
    game.difficulty = 1;
    game.bossArtCount = 1;
    game.start();
    require(game.quota == 12 && game.shiftDay == 1 && game.run.delivered == 0, "First shift quota is wrong");
    game.elapsed = daySeconds - .02f;
    game.go(Screen::Pause);
    ticks(game, 4);
    require(game.elapsed < daySeconds, "Pause advanced the daylight clock");
    game.go(Screen::Playing);
    ticks(game, 4);
    require(game.elapsed >= daySeconds && game.screen == Screen::Playing, "Night ended the shift prematurely");
    game.elapsed = shiftSeconds - .02f;
    ticks(game, 4);
    require(game.elapsed == shiftSeconds && game.screen == Screen::GameOver && game.save.day == 1,
            "Missing the quota advanced a campaign day");

    game.start();
    game.spawn(true);
    const auto orders = game.clients.front().orders;
    const auto slot = game.clients.front().slot;
    for (const int potion : orders) {
        game.carried = potion;
        game.serve(slot);
    }
    require(game.run.delivered == 2 && game.run.served == 1, "Quota did not count each boss potion once");
    game.run.delivered = game.quota;
    game.elapsed = shiftSeconds - .02f;
    ticks(game, 4);
    require(game.screen == Screen::GameOver && game.save.day == 2 && readSave(saveFile).day == 2,
            "Completing the quota did not persist the next day");
    game.start();
    require(game.shiftDay == 2 && game.quota == 14 && game.elapsed == 0.f, "Next day did not reset the sky and raise the quota");
}

void firstDayPace(const fs::path& saveFile) {
    for (int difficulty = 0; difficulty < 3; ++difficulty) {
        Game game(saveFile, 397);
        game.save = Save{};
        game.mode = 0;
        game.difficulty = difficulty;
        game.bossArtCount = 2;
        game.start();
        int servingSlot = -1;
        float nextOrder = 6;
        while (game.screen == Screen::Playing) {
            game.tick(.05f);
            if (game.screen != Screen::Playing)
                break;
            if (servingSlot >= 0 && game.cauldron.ready >= 0) {
                game.pickUp({1150, 870});
                game.serve(servingSlot);
                servingSlot = -1;
            }
            if (servingSlot >= 0 || game.elapsed < nextOrder)
                continue;
            const auto next = std::ranges::find_if(game.clients, [](const Client& guest) {
                return !guest.served && guest.patience > brewTime + .1f;
            });
            if (next == game.clients.end())
                continue;
            require(!next->boss, "A boss appeared on day one");
            for (int index : potions[next->desired()].recipe)
                game.addIngredient(index);
            game.startBrew();
            require(game.cauldron.brew > 0, "Pace test could not start a valid recipe");
            servingSlot = next->slot;
            nextOrder = game.elapsed + 9;
        }
        require(game.quotaMet() && game.save.day == 2, "One order per nine seconds missed the first-day quota");
    }
}

void graphics(const fs::path& project, const fs::path& build, const fs::path& saveFile) {
    SetTraceLogLevel(LOG_WARNING);
    SetConfigFlags(FLAG_WINDOW_HIDDEN);
    InitWindow(960, 540, "PotionGame test");
    require(IsWindowReady(), "OpenGL window did not open");
    {
        Game game(saveFile, 19);
        game.save.settings.reducedMotion = false;
        Art art(build / "standalone-test");
        require(art.menu.id && art.font.texture.id && GetGlyphIndex(art.font, 0x0410) != GetGlyphIndex(art.font, '?'),
                "Standalone menu image or Cyrillic font is missing");
        require(art.portraits.size() == species.size() &&
                std::ranges::all_of(art.portraits, [](auto texture) { return texture.id != 0; }),
                "Embedded guest portraits are missing");
        require(art.ingredientIcons.size() == ingredients.size() &&
                std::ranges::all_of(art.ingredientIcons, [](auto texture) { return texture.id != 0; }),
                "Embedded ingredient images are missing");
        require(art.bottles.size() == potions.size() &&
                std::ranges::all_of(art.bottles, [](auto texture) { return texture.id != 0; }),
                "Embedded bottle images are missing");
        require(art.emptyBottle.id != 0, "Embedded empty bottle image is missing");
        {
            Art localArt(project);
            require(std::ranges::equal(art.bosses, localArt.bosses, {}, &BossArt::name, &BossArt::name),
                    "Embedded boss art does not match the project");
        }
        for (const auto path : {"music/menu.mp3", "music/game.mp3", "music/shop.mp3"}) {
            const auto data = embeddedBytes(path);
            require(!data.empty(), "Embedded music is missing");
            const auto wave = LoadWaveFromMemory(".mp3", data.data(), static_cast<int>(data.size()));
            const bool decoded = wave.frameCount > 0 && wave.data;
            UnloadWave(wave);
            require(decoded, "Embedded music cannot be decoded");
        }
        View view(game, art);
        game.bossArtCount = static_cast<int>(art.bosses.size());
        game.start();
        for (int i = 0; i < 3; ++i)
            game.spawn(false);
        game.spawn(true);
        require(game.clients.size() == 4 && game.clients.back().boss, "Boss hint render needs a boss");
        game.save.settings.hints = true;
        auto& bossPreview = game.clients.back();
        bossPreview.order = 1;
        bossPreview.orders[bossPreview.order] = static_cast<int>(potions.size()) - 1; // Four ingredients.
        ticks(game, 34);
        game.bannerTime = game.flash = 0;
        game.addIngredient(0);
        game.addIngredient(1);
        game.startBrew();
        ticks(game, 17);
        game.messageTime = 0;
        const auto brewEffects = game.effects;
        for (std::size_t i = 0; i < species.size(); ++i)
            game.save.collection[i] = i % 2 ? static_cast<Amount>(i + 1) : 0;
        for (const auto [w, h] : {std::pair{1920, 1080}, std::pair{1440, 900}}) {
            const auto canvas = fitCanvas(w, h);
            const auto p = canvas.design({canvas.offset.x + 1150 * canvas.scale, canvas.offset.y + 870 * canvas.scale});
            require(contains(tray, p) && std::abs(p.x - 1150) < .01f, "Mouse hit mapping or aspect ratio is wrong");
            auto target = LoadRenderTexture(w, h);
            require(target.id != 0, "Render target allocation failed");
            struct Frame { Screen screen; const char* name; int tab = 0; bool admin = false; };
            constexpr Frame frames[]{
                {Screen::Menu, "menu"}, {Screen::Setup, "setup"}, {Screen::Playing, "game"},
                {Screen::Pause, "pause"}, {Screen::GameOver, "results"}, {Screen::Shop, "shop"},
                {Screen::Book, "book"}, {Screen::Book, "ingredients", 1}, {Screen::Book, "album", 2},
                {Screen::Book, "stats", 3}, {Screen::Settings, "settings"},
                {Screen::Help, "help"}, {Screen::Playing, "admin", 0, true},
            };
            for (const bool reduced : {false, true}) {
                game.save.settings.reducedMotion = reduced;
                game.display = w == 1920 ? 3 : 4;
                for (auto [screen, name, tab, admin] : frames) {
                    game.screen = screen;
                    game.admin = admin;
                    game.adminMix = admin ? 1.f : 0.f;
                    game.bookTab = tab;
                    game.fade = 0;
                    game.age = 1;
                    game.pauseMix = screen == Screen::Pause ? 1.f : 0.f;
                    game.endMix = screen == Screen::GameOver ? 1.f : 0.f;
                    game.effects = screen == Screen::Playing || screen == Screen::Pause || screen == Screen::GameOver ?
                                   brewEffects : std::vector<Effect>{};
                    BeginTextureMode(target);
                    ClearBackground({15, 11, 24, 255});
                    BeginMode2D({canvas.offset, {}, 0, canvas.scale});
                    view.draw(1.f / 60);
                    EndMode2D();
                    EndTextureMode();
                    auto image = LoadImageFromTexture(target.texture);
                    require(image.width == w && image.height == h && image.data != nullptr, "Wrong render size");
                    ImageFlipVertical(&image);
                    const auto path = (build / (std::string(name) + (reduced ? "-reduced-" : "-") +
                                                std::to_string(w) + ".png")).string();
                    const bool ok = ExportImage(image, path.c_str());
                    UnloadImage(image);
                    require(ok, "Cannot save the frame for visual QA");
                }
            }
            game.screen = Screen::Playing;
            game.admin = false;
            game.adminMix = 0;
            game.elapsed = daySeconds + 30;
            BeginTextureMode(target);
            ClearBackground(BLACK);
            BeginMode2D({canvas.offset, {}, 0, canvas.scale});
            view.draw(1.f / 60);
            EndMode2D();
            EndTextureMode();
            auto night = LoadImageFromTexture(target.texture);
            ImageFlipVertical(&night);
            const bool savedNight = ExportImage(night, (build / ("night-" + std::to_string(w) + ".png")).string().c_str());
            UnloadImage(night);
            require(savedNight, "Cannot save night frame");
            game.elapsed = 1;
            game.admin = false;
            game.adminMix = 0;
            game.save.settings.reducedMotion = false;
            game.screen = Screen::Playing;
            game.pauseMix = .36f;
            game.carried = 0;
            game.carriedAt = {1160, 740};
            game.carryAge = .2f;
            game.carryTilt = 15;
            BeginTextureMode(target);
            ClearBackground(BLACK);
            BeginMode2D({canvas.offset, {}, 0, canvas.scale});
            view.draw(1.f / 60);
            EndMode2D();
            EndTextureMode();
            const auto control = view.hit({75, 814});
            require(control && control->action == Action::Ingredient, "Closing pause overlay intercepted a kitchen click");
            game.carried = -1;
            UnloadRenderTexture(target);
        }
    }
    CloseWindow();
}

int main(int argc, char** argv) {
    try {
        require(argc == 3, "Expected project and build paths");
        const fs::path project = argv[1], build = argv[2];
        const auto file = build / "migration-test-save.json";
        std::ofstream old(file, std::ios::trunc);
        old << R"({"version":3,"coins":500,"mode":"rush","difficulty":"hard","screen_mode":"window_900",
                   "ingredients":["stardust"],"potions":["fire"],"collection":{"DRAGON":4},
                   "settings":{"particles":1,"hints":true},"stats":{"served":9},"best":{"classic_normal":15}})";
        old.close();
        simulation(file);
        frameTiming(file);
        upgradeAndExpiry(file);
        longShift(file);
        timedShift(file);
        firstDayPace(file);
        graphics(project, build, file);
        std::cout << "Catalog, purchase, brew, pause, serve, boss, stardust, save, frame timing and both layouts passed.\n";
        return 0;
    } catch (const std::exception& e) {
        std::cerr << e.what() << '\n';
        return 1;
    }
}
