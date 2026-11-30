#include "view.hpp"
#include "display.hpp"
#include "embedded_assets.hpp"

#include <algorithm>
#include <cmath>
#include <cstdio>
#include <string_view>

#ifdef __ANDROID__
#include <android_native_app_glue.h>
extern "C" android_app* GetAndroidApp();
#endif

namespace diner {
namespace {

#ifdef __ANDROID__
// Save before raylib blocks its event loop when the activity goes to the background.
Game* activeGame = nullptr;
void (*raylibActivityCommand)(android_app*, int32_t) = nullptr;

void activityCommand(android_app* app, int32_t command) {
    if (activeGame && (command == APP_CMD_PAUSE || command == APP_CMD_STOP)) {
        if (activeGame->screen == Screen::Playing || activeGame->screen == Screen::Pause) {
            activeGame->saveRecord();
            activeGame->go(Screen::Pause);
        }
        activeGame->persist();
    }
    raylibActivityCommand(app, command);
}
#endif

int wrapped(int index, int step, int count) { return (index + step + count) % count; }

void drawView(View& view, const Canvas& canvas, float dt) {
    constexpr Color background{15, 11, 24, 255};
    ClearBackground(background);
    BeginScissorMode(static_cast<int>(std::round(canvas.offset.x)), static_cast<int>(std::round(canvas.offset.y)),
                     static_cast<int>(std::round(width * canvas.scale)), static_cast<int>(std::round(height * canvas.scale)));
    BeginMode2D({canvas.offset, {}, 0, canvas.scale});
    view.draw(dt);
    EndMode2D();
    EndScissorMode();
}

class FrameRenderer {
public:
    ~FrameRenderer() {
        if (target_.id)
            UnloadRenderTexture(target_);
    }

    void draw(View& view, const Canvas& canvas, int display, float dt) {
        const auto& mode = displays[display];
        const Rectangle output{canvas.offset.x, canvas.offset.y, width * canvas.scale, height * canvas.scale};
        int renderWidth = 0;
        int renderHeight = 0;
        if (mode.fullscreen && mode.width > 0) {
            const float scale = fitCanvas(mode.width, mode.height).scale;
            renderWidth = static_cast<int>(std::round(width * scale));
            renderHeight = static_cast<int>(std::round(height * scale));
            if (renderWidth == std::round(output.width) && renderHeight == std::round(output.height))
                renderWidth = renderHeight = 0;
        }
        if (renderWidth != renderWidth_ || renderHeight != renderHeight_) {
            if (target_.id)
                UnloadRenderTexture(target_);
            target_ = {};
            renderWidth_ = renderWidth;
            renderHeight_ = renderHeight;
            if (renderWidth_ > 0) {
                target_ = LoadRenderTexture(renderWidth_, renderHeight_);
                if (target_.id)
                    SetTextureFilter(target_.texture, TEXTURE_FILTER_BILINEAR);
            }
        }

        BeginDrawing();
        if (target_.id) {
            BeginTextureMode(target_);
            drawView(view, fitCanvas(renderWidth_, renderHeight_), dt);
            EndTextureMode();
            ClearBackground({15, 11, 24, 255});
            DrawTexturePro(target_.texture, {0, 0, float(renderWidth_), -float(renderHeight_)}, output, {}, 0, WHITE);
        } else {
            drawView(view, canvas, dt);
        }
        EndDrawing();
    }

private:
    RenderTexture2D target_{};
    int renderWidth_ = 0, renderHeight_ = 0;
};

#ifndef __ANDROID__
void framePacing(bool vsync) {
    if (vsync)
        SetWindowState(FLAG_VSYNC_HINT);
    else
        ClearWindowState(FLAG_VSYNC_HINT);
    // Let the display pace presentation, with a high ceiling when the driver ignores the sync hint.
    SetTargetFPS(vsync ? 480 : 240);
}
void applyDisplay(Game& game, int index, bool store) {
    if (!configureDisplay(displays[index])) {
        if (!store || !configureDisplay(displays[game.display])) {
            game.display = 6;
            configureDisplay(displays[game.display]);
        }
        framePacing(game.save.settings.vsync);
        game.note("Windows не смогла переключить режим экрана.", 4);
        return;
    }
    game.display = index;
    framePacing(game.save.settings.vsync);
    if (store) {
        game.storedDisplay = index;
        game.persist();
    }
}
#endif

void admin(Game& g, View& v, int command) {
    switch (command) {
    case 0: g.save.coins += 100; g.note("[ADMIN] +100 монет"); break;
    case 1: g.save.coins += 1000; g.note("[ADMIN] +1000 монет"); break;
    case 2: g.save.coins += 10000; g.note("[ADMIN] +10000 монет"); break;
    case 3: g.score += 500; g.note("[ADMIN] +500 очков"); break;
    case 4: g.score += 5000; g.note("[ADMIN] +5000 очков"); break;
    case 5: ++g.lives; g.note("[ADMIN] +1 жизнь"); break;
    case 6: g.lives = g.maxLives(); g.note("[ADMIN] Жизни восстановлены"); break;
    case 7: g.cauldron = {}; g.flights.clear(); g.note("[ADMIN] Котёл очищен"); break;
    case 8:
        g.cauldron = {};
        g.flights.clear();
        g.cauldron.ready = g.random(0, static_cast<int>(potions.size()) - 1);
        g.note("[ADMIN] Случайное зелье готово");
        break;
    case 9:
        std::fill(g.save.knownIngredients.begin(), g.save.knownIngredients.end(), true);
        g.note("[ADMIN] Все ингредиенты открыты");
        break;
    case 10:
        std::fill(g.save.knownPotions.begin(), g.save.knownPotions.end(), true);
        g.note("[ADMIN] Все рецепты открыты");
        break;
    case 11:
        for (std::size_t i = 0; i < upgrades.size(); ++i)
            g.save.levels[i] = upgrades[i].maxLevel;
        g.note("[ADMIN] Все улучшения максимальны");
        break;
    case 12: g.god = !g.god; break;
    case 13: g.freezePatience = !g.freezePatience; break;
    case 14: g.safeBrew = !g.safeBrew; break;
    case 15:
    case 16:
        if (g.screen == Screen::Playing)
            g.spawn(command == 16);
        else
            g.note("[ADMIN] Начните игру");
        break;
    case 17: g.clearClients(); g.note("[ADMIN] Все клиенты удалены"); break;
    case 18:
        if (v.confirm > 0) {
            g.resetSave();
            v.confirm = 0;
        } else {
            v.confirm = 6;
            g.note("Повторное нажатие удалит прогресс.");
        }
        break;
    case 19: g.admin = false; v.confirm = 0; break;
    }
    g.cue(SoundCue::Click);
}

void uiAction(Game& g, View& v, Hit hit, bool& running) {
    const int i = hit.index;
    auto& s = g.save.settings;
    switch (hit.action) {
    case Action::None: break;
    case Action::Menu: v.confirm = 0; g.menu(); break;
    case Action::Setup: g.go(Screen::Setup); break;
    case Action::Start: g.start(); return;
    case Action::Resume: g.go(Screen::Playing); break;
    case Action::Shop: g.shop = Shop::Upgrades; g.shopPage = 0; g.go(Screen::Shop); break;
    case Action::Book: g.bookTab = g.bookPage = g.bookFilter = 0; g.go(Screen::Book); break;
    case Action::Settings: v.confirm = 0; g.go(Screen::Settings); break;
    case Action::Help: g.go(Screen::Help); break;
    case Action::Quit: running = false; break;
    case Action::Mode: g.mode = i; break;
    case Action::Difficulty: g.difficulty = i; break;
    case Action::ShopTab: g.shop = static_cast<Shop>(i); g.shopPage = 0; break;
    case Action::ShopPage: g.shopPage += i; break;
    case Action::Buy: g.buy(g.shop, i); return;
    case Action::BookTab: g.bookTab = i; g.bookPage = 0; break;
    case Action::BookPage: g.bookPage += i; break;
    case Action::Filter: g.bookFilter = i; g.bookPage = 0; break;
    case Action::Pause: g.go(Screen::Pause); break;
    case Action::Brew: g.startBrew(); return;
    case Action::Clear: g.clearCauldron(); return;
    case Action::Skill: g.useSkill(); return;
    case Action::Ingredient: g.addIngredient(i); return;
    case Action::Tray:
        if (g.carried >= 0)
            g.putBack();
        else if (g.cauldron.ready >= 0)
            g.pickUp(g.pointer);
        else
            g.note("Тут появится готовое зелье.", 2);
        return;
    case Action::Music: v.slider = 0; return;
    case Action::Sfx: v.slider = 1; return;
    case Action::Shake: s.shake = !s.shake; g.persist(); break;
    case Action::Particles: s.particles = wrapped(s.particles, i, 3); g.persist(); break;
    case Action::Hints: s.hints = !s.hints; g.persist(); break;
    case Action::Fps: s.showFPS = !s.showFPS; g.persist(); break;
    case Action::VSync: s.vsync = !s.vsync; g.persist(); break;
    case Action::Motion: s.reducedMotion = !s.reducedMotion; g.persist(); break;
    case Action::Display:
#ifndef __ANDROID__
        applyDisplay(g, wrapped(g.display, i, static_cast<int>(displays.size())), true);
#endif
        break;
    case Action::TestSound: g.cue(SoundCue::Buy); g.note("Проверка звука."); return;
    case Action::ResetSettings: s = {}; v.confirm = 0; g.persist(); g.note("Настройки сброшены."); break;
    case Action::ResetProgress:
        if (v.confirm > 0) {
            g.resetSave();
            v.confirm = 0;
            g.cue(SoundCue::Boom, .7f);
        } else {
            v.confirm = 6;
            g.note("Нажмите ещё раз, чтобы стереть весь прогресс.", 4);
            g.cue(SoundCue::Error, .7f);
        }
        return;
    case Action::Admin: admin(g, v, i); return;
    }
    g.cue(SoundCue::Click);
}

void handleKeys(Game& g, View& v) {
    if (IsKeyPressed(KEY_F8)) {
        g.admin = !g.admin;
        v.confirm = 0;
        g.drag = false;
        g.cue(SoundCue::Click);
        return;
    }
    if (g.admin) {
        if (IsKeyPressed(KEY_ESCAPE)) {
            g.admin = false;
            v.confirm = 0;
        }
        return;
    }
    if (IsKeyPressed(KEY_F11)) {
#ifndef __ANDROID__
        applyDisplay(g, wrapped(g.display, 1, static_cast<int>(displays.size())), true);
#endif
        return;
    }
    const bool escape = IsKeyPressed(KEY_ESCAPE) || IsKeyPressed(KEY_BACK);
    const bool enter = IsKeyPressed(KEY_ENTER);
    const bool space = IsKeyPressed(KEY_SPACE);
    if (g.screen == Screen::Playing) {
        if (escape || IsKeyPressed(KEY_P)) {
            g.go(Screen::Pause);
            return;
        }
        for (int i = 0; i < static_cast<int>(hotkeys.size()); ++i) {
            if (IsKeyPressed(hotkeys[i]))
                g.addIngredient(i);
        }
        if (IsKeyPressed(KEY_B))
            g.startBrew();
        if (IsKeyPressed(KEY_R))
            g.clearCauldron();
        if (space)
            g.useSkill();
    } else if (g.screen == Screen::Pause) {
        if (escape || IsKeyPressed(KEY_P))
            g.go(Screen::Playing);
    } else if (g.screen == Screen::Menu) {
        if (enter || space)
            g.go(Screen::Setup);
    } else if (enter && (g.screen == Screen::Setup || g.screen == Screen::GameOver)) {
        g.start();
    } else if (space && g.screen == Screen::GameOver) {
        g.start();
    } else if (escape) {
        v.confirm = 0;
        g.menu();
    }
}

void handlePointer(Game& g, View& v, bool& running) {
    // raylib's Android backend feeds primary touch into the same pointer API.
    v.pressed = IsMouseButtonDown(MOUSE_BUTTON_LEFT);
    if (IsMouseButtonPressed(MOUSE_BUTTON_LEFT)) {
        const bool served = g.screen == Screen::Playing && !g.admin && g.serveAt(g.pointer);
        if (!served) {
            if (const auto item = v.hit(g.pointer); item && (!g.admin || item->action == Action::Admin)) {
                v.click(g.pointer);
                uiAction(g, v, *item, running);
            }
        }
    }
    if (v.slider >= 0 && g.screen == Screen::Settings && !g.admin) {
        auto& value = v.slider == 0 ? g.save.settings.music : g.save.settings.sfx;
        const float next = std::round(unit((g.pointer.x - 523) / 240) * 100) / 100;
        if (std::abs(next - value) >= .049f)
            g.cue(SoundCue::Tick, .55f);
        value = next;
        if (!v.pressed)
            g.persist();
    }
    if (!v.pressed)
        v.slider = -1;
    if (IsMouseButtonReleased(MOUSE_BUTTON_LEFT) && g.drag) {
        g.drag = false;
        if (!g.admin && g.screen == Screen::Playing &&
            std::hypot(g.dragStart.x - g.pointer.x, g.dragStart.y - g.pointer.y) > 18 &&
            !g.serveAt(g.pointer)) {
            g.putBack();
            g.note("Зелье вернулось на подставку.", 2);
        }
    }
}

int app(int argc, char* argv[]) {
    const auto root = gameDirectory();
    Game game(savePath(root));
#ifdef __ANDROID__
    (void)argc;
    (void)argv;
    game.display = 0;
    SetTraceLogLevel(LOG_WARNING);
    InitWindow(0, 0, "Spellcraft Diner Deluxe");
    SetTargetFPS(60);
#else
    int requested = game.display;
    for (int i = 1; i < argc; ++i) {
        const std::string_view argument(argv[i]);
        if (argument == "--windowed")
            requested = 3;
        else if (argument == "--900")
            requested = 4;
        else if (argument == "--720")
            requested = 6;
    }
    const auto initial = displays[requested];
    SetTraceLogLevel(LOG_WARNING);
    SetConfigFlags(FLAG_WINDOW_RESIZABLE | FLAG_MSAA_4X_HINT | (game.save.settings.vsync ? FLAG_VSYNC_HINT : 0u));
    InitWindow(initial.width ? initial.width : 1280, initial.height ? initial.height : 720, "Spellcraft Diner Deluxe");
#endif
    if (!IsWindowReady())
        return 1;
#ifdef __ANDROID__
    auto* activity = GetAndroidApp();
    activeGame = &game;
    raylibActivityCommand = activity->onAppCmd;
    activity->onAppCmd = activityCommand;
#endif
    SetExitKey(KEY_NULL);
#ifndef __ANDROID__
    SetWindowMinSize(800, 450);
#endif
    {
        Art art(root);
        Audio audio(root);
        game.bossArtCount = static_cast<int>(art.bosses.size());
        View view(game, art);
        FrameRenderer renderer;
#ifndef __ANDROID__
        applyDisplay(game, requested, false);
        bool vsync = game.save.settings.vsync;
#endif
        bool running = true;
        while (running && !WindowShouldClose()) {
            auto canvas = fitCanvas(GetScreenWidth(), GetScreenHeight());
            const auto previousPointer = game.pointer;
            game.pointer = canvas.design(GetMousePosition());
            const float dt = std::clamp(GetFrameTime(), 0.f, .20f);
            view.confirm = std::max(0.f, view.confirm - dt);
            const auto previousScreen = game.screen;
            const bool previousAdmin = game.admin;
            const int previousDisplay = game.display;
            handleKeys(game, view);
            if (game.screen == previousScreen && game.admin == previousAdmin && game.display == previousDisplay) {
                view.pointerMoved(previousPointer);
                handlePointer(game, view, running);
            }
#ifndef __ANDROID__
            if (vsync != game.save.settings.vsync) {
                vsync = game.save.settings.vsync;
                framePacing(vsync);
            }
#endif
            game.advance(dt);
            audio.frame(game, dt);
            canvas = fitCanvas(GetScreenWidth(), GetScreenHeight());
            renderer.draw(view, canvas, game.display, dt);
        }
        if (game.screen == Screen::Playing || game.screen == Screen::Pause)
            game.saveRecord();
        game.persist();
    }
#ifdef __ANDROID__
    activity->onAppCmd = raylibActivityCommand;
    activeGame = nullptr;
#endif
    CloseWindow();
    return 0;
}

} // namespace
} // namespace diner

int main(int argc, char* argv[]) { return diner::app(argc, argv); }
