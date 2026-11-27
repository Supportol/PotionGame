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
    require(game.save.coins == coinsBefore - 140 - 100 - 55, "Purchase charges");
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
    auto& boss = game.clients[0];
    const int bossSlot = boss.slot;
    require(boss.orders.size() >= 3, "Boss did not receive a multi-potion order");
    for (const auto potion : boss.orders) {
        game.carried = potion;
        game.serve(bossSlot);
    }
    require(boss.served && game.save.stats.bosses == 1 && game.run.served == 2, "Boss completion or payout failed");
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
        require(std::ranges::count_if(art.portraits, [](auto texture) { return texture.id != 0; }) == 6, "Embedded guest portraits are missing");
        require(std::ranges::count_if(art.bottles, [](auto texture) { return texture.id != 0; }) == 6, "Embedded bottle images are missing");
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
        ticks(game, 34);
        game.bannerTime = game.flash = 0;
        game.addIngredient(0);
        game.addIngredient(1);
        game.startBrew();
        ticks(game, 17);
        game.messageTime = 0;
        const auto brewEffects = game.effects;
        for (const auto [w, h] : {std::pair{1920, 1080}, std::pair{1440, 900}}) {
            const auto canvas = fitCanvas(w, h);
            const auto p = canvas.design({canvas.offset.x + 1150 * canvas.scale, canvas.offset.y + 870 * canvas.scale});
            require(contains(tray, p) && std::abs(p.x - 1150) < .01f, "Mouse hit mapping or aspect ratio is wrong");
            auto target = LoadRenderTexture(w, h);
            require(target.id != 0, "Render target allocation failed");
            for (auto screen : {Screen::Menu, Screen::Setup, Screen::Playing, Screen::Pause, Screen::GameOver,
                                Screen::Shop, Screen::Book, Screen::Settings, Screen::Help}) {
                game.screen = screen;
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
                if (screen == Screen::Playing || screen == Screen::Menu || screen == Screen::Settings) {
                    auto image = LoadImageFromTexture(target.texture);
                    ImageFlipVertical(&image);
                    require(image.width == w && image.height == h && image.data != nullptr, "Wrong render size");
                    const char* name = screen == Screen::Playing ? "game-" : screen == Screen::Menu ? "menu-" : "settings-";
                    const auto path = (build / (std::string(name) + std::to_string(w) + ".png")).string();
                    const bool ok = ExportImage(image, path.c_str());
                    UnloadImage(image);
                    require(ok, "Cannot save the frame for visual QA");
                }
            }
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
        graphics(project, build, file);
        std::cout << "Catalog, purchase, brew, pause, serve, boss, stardust, save, frame timing and both layouts passed.\n";
        return 0;
    } catch (const std::exception& e) {
        std::cerr << e.what() << '\n';
        return 1;
    }
}
