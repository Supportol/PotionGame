#include "view.hpp"

#include <algorithm>
#include <cmath>
#include <numbers>
#include <string>

namespace diner {
namespace {
constexpr Color dusk{32, 25, 46, 255};
constexpr Color border{94, 74, 112, 255};
constexpr Rectangle pauseButton{1750, 13, 110, 44};
constexpr Rectangle brewButton{705, 995, 170, 50};
constexpr Rectangle clearButton{900, 995, 200, 50};
constexpr Rectangle skillButton{1125, 995, 130, 50};

Vector2 mid(Rectangle rect) { return {rect.x + rect.width / 2, rect.y + rect.height / 2}; }

std::string shiftClock(float seconds) {
    const auto remaining = static_cast<int>(std::ceil(std::max(0.f, seconds)));
    return std::to_string(remaining / 60) + (remaining % 60 < 10 ? ":0" : ":") +
           std::to_string(remaining % 60);
}
} // namespace

void View::mainMenu() {
    const float appear = easeOut(g_.age / .42f);
    const float y = 145 + 68 * (1 - appear) * g_.motion();
    glow({960, y + 25}, 1120, 515, {142, 92, 208, 255}, .39f * appear);
    label("SPELLCRAFT", 960, y, 102, gold, Align::Center, true, true);
    label("DINER DELUXE", 960, y + 86, 49, textColor, Align::Center, true, true);
    label("версия 2.1", 960, y + 135, 17, muted, Align::Center, true);
    ingredient(3, {614, y + std::sin(g_.clock * 1.6f) * 8}, .9f, {42, 34, 67, 255}, .8f);
    ingredient(7, {1311, y + 90 + std::sin(g_.clock * 1.6f + 2) * 8}, .9f, panelColor, .8f);
    ingredient(5, {1279, y - 49 + std::sin(g_.clock * 1.6f + 4) * 8}, .9f, panelColor, .8f);

    const std::array titles{"Играть", "Магазин", "Книга рецептов", "Настройки", "Как играть", "Выход"};
    const std::array details{"Начать смену в кафе", "Улучшения и рецепты", "Рецепты и статистика",
        "Звук, экран, графика", "Правила и управление", "Покинуть таверну"};
    const std::array actions{Action::Setup, Action::Shop, Action::Book, Action::Settings, Action::Help, Action::Quit};
    constexpr std::array colors{
        Color{101, 76, 157, 255}, Color{65, 108, 75, 255}, Color{116, 85, 48, 255},
        Color{61, 74, 108, 255}, Color{59, 106, 120, 255}, Color{117, 56, 63, 255}
    };
    for (int i = 0; i < static_cast<int>(titles.size()); ++i) {
        const float t = easeOut((g_.age - i * .038f) / .28f);
        button({500.f + i % 2 * 480.f, 300.f + i / 2 * 135.f + (1 - t) * 38 * g_.motion(), 440, 110},
               titles[i], actions[i], 0, true, false, details[i], colors[i], 30);
    }
    if (!art_.menu.id) {
        Cauldron decoration;
        decoration.tint = {150, 127, 210};
        decoration.contents = {3};
        cauldron({1620, 796}, 1.42f, decoration, g_.clock);
        for (int i = 0; i < 3; ++i)
            bottle(i, {120.f + i * 100, 700 + std::sin(g_.clock * 1.5f + i) * 3}, .86f, 1, true);
    }
    panel({26, 1009, 170, 49}, dusk, border, .96f);
    coin({52, 1034}, 12);
    label(std::to_string(static_cast<Amount>(g_.shownCoins)), 78, 1034, 23, gold, Align::Left, true);
    panel({1450, 1009, 444, 49}, dusk, border, .96f);
    label("Рекорд: " + std::to_string(g_.record()) + "  ·  " + std::string(modes[g_.mode].label) + "/" +
              std::string(difficulties[g_.difficulty].label), 1672, 1034, 19, textColor, Align::Center, true, false, 416);
#ifndef __ANDROID__
    panel({688, 1021, 544, 42}, dusk, border, .94f);
    label("Enter — играть   ·   F11 — режим экрана", 960, 1042, 19, textColor, Align::Center, true, false, 512);
#endif
}

void View::setup() {
    back("Подготовка к смене");
    label("Режим", 960, 250, 31, gold, Align::Center, true, true);
    for (int i = 0; i < 3; ++i) {
        const float dy = 38 * (1 - easeOut((g_.age - i * .06f) / .38f)) * g_.motion();
        button({360.f + i * 420, 305 + dy, 360, 110}, modes[i].label, Action::Mode, i, true, g_.mode == i, modes[i].detail);
    }
    label("Сложность", 960, 467, 30, gold, Align::Center, true, true);
    for (int i = 0; i < 3; ++i) {
        const float dy = 40 * (1 - easeOut((g_.age - (i + 2) * .05f) / .38f)) * g_.motion();
        button({450.f + i * 360, 522 + dy, 300, 96}, difficulties[i].label, Action::Difficulty, i, true,
               g_.difficulty == i, difficulties[i].detail);
    }
    label("День " + std::to_string(g_.save.day) + " · 3 минуты · " +
          std::to_string(shiftQuota(g_.save.day, g_.difficulty)) + " зелий по квоте", 960, 785, 24, gold);
    button({750, 863, 420, 100}, "В бой!", Action::Start, 0, true, true,
           std::string(modes[g_.mode].label) + " · " + std::string(difficulties[g_.difficulty].label),
           {100, 71, 147, 255}, 34);
#ifndef __ANDROID__
    label("Enter — начать   ·   Esc — назад", 960, 1046, 18, muted);
#endif
}

void View::clientCard(const Client& client, float exit) {
    Rectangle rect = g_.guestRect(client);
    const float extraHeight = rect.height - clientSlot(client.slot).height;
    // Keep the order queue and the patience bar anchored to the card's bottom.
    rect.y += extraHeight;
    rect.height -= extraHeight;
    const float motion = g_.motion();
    const float arrive = std::lerp(1.f, easeBack(client.age / .5f), motion);
    const float enter = easeOut(client.age / .20f);
    const float fade = (client.served ? smooth(client.leave / .35f) : enter) * (1 - smooth(exit));
    const float t = g_.elapsed;
    const bool frozen = g_.freeze > 0 || g_.freezePatience;
    rect.y += exit * 37 * motion;
    if (client.served)
        rect.y -= (26 * (1 - fade) * (1 - fade) + std::sin(unit((1.4f - client.leave) / .44f) * 3.14159f) * 8) * motion;
    const bool danger = client.ratio() < .25f && !client.served && !frozen;
    if (danger && g_.save.settings.shake)
        rect.x += std::sin(t * 36 + client.phase) * 2 * motion;
    const Vector2 at = mid(rect);
    Color base = client.golden ? Color{86, 69, 55, 255} : client.boss ? Color{81, 49, 89, 255} : Color{48, 41, 65, 255};
    Color edge = client.golden ? gold : client.boss ? Color{187, 106, 189, 255} : border;
    base = mix(base, {115, 80, 126, 255}, .37f * client.highlight);
    edge = frozen && !client.served ? ice : mix(edge, gold, client.highlight);
    if (danger)
        edge = mix(edge, bad, .5f + std::sin(t * 9) * .5f);
    if (exit > 0)
        edge = mix(edge, bad, .76f);
    edge = mix(edge, good, .8f * client.reaction);
    if (client.highlight > .03f)
        glow(at, rect.width * 1.75f, rect.height * 1.7f, gold, client.highlight * .45f * fade);
    glow(at, rect.width * 1.64f, rect.height * 1.48f, good, client.reaction * .51f * fade);
    panel({rect.x, rect.y - extraHeight, rect.width, rect.height + extraHeight}, base, edge, fade);
    const auto& order = potions[client.desired()];
    glow({at.x, rect.y + 88}, 247, 153, order.color, fade * (.18f + .16f * client.highlight));
    const auto title = client.boss ? std::string_view(art_.bosses[client.bossArt].name) :
                       client.golden ? "ЗОЛОТОЙ КЛИЕНТ" : species[client.species].label;
    label(title, at.x, rect.y + 20 - extraHeight, 18, Fade((client.golden || client.boss) ? gold : textColor, fade),
          Align::Center, true, false, rect.width - 24);
    const float lift = std::sin(client.reaction * 3.1416f) * (client.boss ? 8.f : 16.f) * motion;
    portrait(client.species, {at.x, rect.y + (client.boss ? 52.f : 83.f) - lift},
             (client.boss ? 132.f : 112.f) * std::clamp(arrive, .01f, 1.12f),
             t * 2.2f + client.phase, fade, client.bossArt);
    if (client.served) {
        constexpr std::array thanks{"Спасибо! Было вкусно!", "Великолепно!", "То, что нужно!", "Ммм, магия!", "Вы волшебник!"};
        label(thanks[client.thanks], at.x, rect.y + 162, 17, Fade(good, fade), Align::Center, true, false, rect.width - 22);
        for (int i = 0; i < 3 && g_.save.settings.particles > 0 && motion > 0; ++i) {
            const float phase = t * 3 + i * 2.1f;
            heart({at.x + std::cos(phase) * 57, rect.y + 84 + std::sin(phase) * 36}, 8, Fade(order.color, fade * .7f));
        }
        return;
    }
    const auto recipeHint = [&](float x, float y, float scale) {
        constexpr float spacing = 32;
        const float left = x - (static_cast<float>(order.recipe.size()) - 1) * spacing / 2;
        for (int i = 0; i < static_cast<int>(order.recipe.size()); ++i)
            ingredient(order.recipe[i], {left + i * spacing, y}, scale, base, fade);
    };
    if (client.boss) {
        const bool hints = g_.save.settings.hints;
        const float queueY = rect.y + (hints ? 132.f : 145.f);
        const float left = at.x - (static_cast<float>(client.orders.size()) - 1) * 22;
        for (int i = 0; i < static_cast<int>(client.orders.size()); ++i) {
            const bool selected = i == static_cast<int>(client.order);
            const Vector2 icon{left + i * 44, queueY};
            if (selected)
                DrawCircleLinesV(icon, 17 + 2 * client.reaction * motion, Fade(gold, fade));
            bottle(client.orders[i], icon, .37f, fade * (i < static_cast<int>(client.order) ? .34f : 1.f), selected);
        }
        label(client.highlight > .64f ? "Отдать зелье" : order.shortName, at.x, rect.y + (hints ? 162.f : 181.f), 16,
              Fade(client.highlight > .64f ? gold : textColor, fade), Align::Center, true, false, rect.width - 24);
        if (hints)
            recipeHint(at.x, rect.y + 185, .55f);
    } else {
        bottle(client.desired(), {rect.x + 52, rect.y + 158}, .65f, fade);
        label(order.shortName, at.x + 21, rect.y + 143, 20, Fade(textColor, fade),
              Align::Center, true, false, 184);
        if (client.highlight > .58f) {
            label("Отдать!", at.x + 21, rect.y + 172, 16, Fade(gold, fade), Align::Center, true);
        } else if (g_.save.settings.hints) {
            recipeHint(at.x + 21, rect.y + 174, .47f);
        }
    }
    const float r = unit(client.visiblePatience * (1 - exit));
    const Color fill = frozen ? ice : r >= .5f ? mix(gold, good, (r - .5f) * 2) : mix(bad, gold, r * 2);
    DrawRectangleRounded({rect.x + 21, rect.y + 198, rect.width - 42, 8}, .9f, 6, Fade(BLACK, .43f * fade));
    if (r > .003f)
        DrawRectangleRounded({rect.x + 21, rect.y + 198, (rect.width - 42) * r, 8}, .85f, 6, Fade(fill, fade));
}

void View::play() {
    const float t = g_.elapsed;
    for (int i = 0; i < 4; ++i) {
        const auto r = clientSlot(i);
        const Vector2 base{r.x + r.width / 2, r.y + r.height + 13};
        glow(base, r.width * .9f, 43, BLACK, .49f);
        DrawEllipseLines(static_cast<int>(base.x), static_cast<int>(base.y), r.width * .36f, 8, Fade(magic, .16f));
    }
    const float motion = g_.motion();
    const float amplitude = g_.save.settings.shake ? g_.shake * g_.shake * 26 * motion : 0;
    const Vector2 delta{std::sin(t * 47) * amplitude, std::sin(t * 35 + 1.6f) * amplitude * .65f};
    for (const auto& exit : g_.exits)
        clientCard(exit.guest, unit(exit.age / GuestExit::duration));
    for (const auto& client : g_.clients)
        clientCard(client);
    cauldron({cauldronCenter.x + delta.x, cauldronCenter.y + delta.y}, 1, g_.cauldron, t);
    const bool brewing = g_.cauldron.brew > 0;
    label(brewing ? "Варится…" : "Котёл", cauldronCenter.x, 738, 18, brewing ? gold : muted, Align::Center, true, true);
    const int n = g_.capacity();
    const float first = cauldronCenter.x - (n - 1) * 22;
    for (int i = 0; i < n; ++i) {
        const Vector2 plain{first + i * 44, cauldronCenter.y - 100};
        const bool used = i < static_cast<int>(g_.cauldron.contents.size());
        if (!used) {
            DrawCircleLinesV(plain, 14, {94, 83, 124, 255});
            continue;
        }
        const int item = g_.cauldron.contents[i];
        const float pulse = g_.cauldron.slotPulses[i];
        const Vector2 p{plain.x, plain.y - std::sin(pulse * 3.14159f) * 6 * motion};
        glow(p, 66, 66, ingredients[item].color, pulse * .55f);
        DrawCircleV(p, 16, dusk);
        DrawCircleLinesV(p, 16, Fade(ingredients[item].color, .46f + .42f * pulse));
        ingredient(item, p, .55f + .12f * pulse * motion, dusk);
    }

    for (int i = 0; i < static_cast<int>(ingredients.size()); ++i) {
        auto r = ingredientSlot(i);
        if (g_.screen == Screen::Playing)
            registerHit(r, Action::Ingredient, i);
        const auto& item = ingredients[i];
        const bool owned = g_.save.knownIngredients[i];
        const float k = easeOut(g_.hovers[i]), press = g_.presses[i] * g_.presses[i];
        const auto at = mid(r);
        r.width *= 1 + (.035f * k + .036f * press) * motion;
        r.height *= 1 + (.035f * k - .10f * press) * motion;
        r.x = at.x - r.width / 2;
        r.y = at.y - r.height / 2 + (-3 * k + 3 * press) * motion;
        const Color fill = owned ? mix(panelColor, item.color, .10f + .17f * k) : Color{34, 31, 46, 255};
        glow(at, r.width * 1.65f, r.height * 1.55f, item.color, k * .41f);
        panel(r, fill, owned ? mix(border, item.color, .41f + .44f * k) : Color{52, 44, 65, 255});
        if (owned) {
            glow({at.x, at.y - 12}, 78, 57, item.color, .32f + k * .3f);
            ingredient(i, {at.x, at.y - 12 + std::sin(t * 4 + i) * 2 * k * motion},
                       .97f + (.10f * k - .10f * press) * motion, fill);
            if (brewing)
                DrawRectangleRounded(r, .33f, 8, Fade(dusk, .42f));
#ifndef __ANDROID__
            label(hotkeyLabels.substr(i, 1), r.x + 9, r.y + 14, 13, textColor, Align::Left, true, true);
#endif
        } else {
            label(item.rare ? "Редкость" : "Закрыто", at.x, at.y - 14, 14, item.rare ? gold : muted,
                  Align::Center, true, false, r.width - 12);
            if (!item.rare) {
                label(std::to_string(item.cost), at.x - 9, at.y + 9, 14, gold, Align::Center, true);
                coin({at.x + 21, at.y + 9}, 6);
            }
        }
        label(item.shortName, at.x, r.y + r.height - 15, 15, owned ? textColor : muted,
              Align::Center, true, false, r.width - 10);
    }

    if (g_.frostMix > .01f) {
        DrawRectangleGradientV(0, 62, width, 130, Fade(ice, .14f * g_.frostMix), BLANK);
        DrawRectangleGradientV(0, 934, width, 146, BLANK, Fade(ice, .13f * g_.frostMix));
    }
    panel({16, 8, 1888, 54}, {29, 24, 43, 255}, border, .95f, false);
    if (g_.mode == 2)
        label("∞  Дзен", 60, 35, 22, good, Align::Left, true);
    else
        for (int i = 0; i < std::min(8, g_.maxLives()); ++i) {
            const float pulse = g_.lives == 1 && i == 0 ? 1 + std::sin(t * 5) * .11f * motion : 1;
            const Vector2 pos{46.f + i * 38, 34};
            const bool lost = i >= g_.lostLifeTo && i < g_.lostLifeFrom;
            const float loss = lost ? g_.lifePulse : 0;
            glow(pos, 73, 58, bad, loss * .67f);
            heart(pos, 13.5f * pulse * (1 + loss * .24f * motion),
                  i < g_.lives ? bad : mix({66, 53, 80, 255}, bad, loss));
        }
    if (g_.shields > 0) {
        shield({362, 33}, .83f, ice);
        label("×" + std::to_string(g_.shields), 383, 34, 20, ice, Align::Left, true);
    }
    glow({362, 33}, 126, 67, ice, g_.shieldPulse * .75f);
    label("Очки: " + std::to_string(static_cast<Amount>(g_.shownScore)), 651, 35, 25 * (1 + .25f * g_.scoreFlash * motion),
          textColor, Align::Right, true);
    glow({688, 35}, 98, 66, gold, .57f * g_.coinFlash);
    coin({686, 35}, 12 * (1 + .18f * g_.coinFlash * motion));
    label(std::to_string(static_cast<Amount>(g_.shownCoins)), 704, 35, 25 * (1 + .2f * g_.coinFlash * motion), gold, Align::Left, true);
    const bool night = t >= daySeconds;
    const auto phase = night ? "Ночь" : "День";
    const auto clock = shiftClock((night ? shiftSeconds : daySeconds) - t);
    label(std::string(phase) + " " + clock, 908, 34, 22, night ? ice : gold, Align::Center, true);
    label("Квота " + std::to_string(g_.run.delivered) + "/" + std::to_string(g_.quota), 1108, 34, 22,
          g_.quotaMet() ? good : textColor, Align::Center, true);
    if (g_.combo > 1) {
        const float remaining = unit(g_.comboTime / 7);
        glow({1323, 34}, 210, 69, good, g_.comboPulse * .36f);
        label("Комбо ×" + std::to_string(g_.combo), 1270, 31, 24 * (1 + .16f * g_.comboPulse * motion),
              mix(muted, good, remaining), Align::Left, true);
        DrawRectangleRounded({1270, 49, 120 * remaining, 3}, .8f, 6, Fade(good, .71f));
    }
    label(std::string(modes[g_.mode].label) + " · " + std::string(difficulties[g_.difficulty].label),
          pauseButton.x - 26, 35, 19, muted, Align::Right);
    button(pauseButton, "Пауза", Action::Pause, 0, g_.screen == Screen::Playing, false, {}, panelColor, 17);
    if (const auto boss = std::ranges::find(g_.clients, true, &Client::boss); boss != g_.clients.end() && !boss->served) {
        label("БОСС", 960, 86, 20, {232, 139, 202, 255}, Align::Center, true);
        DrawRectangleRounded({780, 101, 360, 8}, .9f, 8, dusk);
        DrawRectangleRounded({780, 101, 360 * unit(boss->visiblePatience), 8}, .9f, 8, {217, 92, 162, 255});
    }

    button(brewButton, brewing ? "Варится…" : "Сварить", Action::Brew, 0, !brewing, false, {}, {101, 73, 149, 255}, 22,
           g_.feedback(KitchenControl::Brew));
    button(clearButton, "Сбросить котёл", Action::Clear, 0, !brewing, false, {}, {129, 65, 77, 255}, 21,
           g_.feedback(KitchenControl::Clear));
    registerHit(skillButton, Action::Skill);
    const auto skill = animate(Action::Skill, 0, skillButton, true, g_.level("hourglass") && g_.cooldown <= 0,
                               g_.feedback(KitchenControl::Skill));
    glow(mid(skillButton), 234, 112, ice, .55f * skill.press + .21f * skill.hover);
    panel(skillButton, mix(dusk, {54, 91, 124, 255}, skill.active), mix(border, ice, .62f * std::max(skill.press, skill.hover)));
    hourglass({1154, 1020}, 1, g_.level("hourglass") ? ice : muted, g_.level("hourglass") ? 1 - g_.cooldown / g_.maxCooldown : 0);
#ifdef __ANDROID__
    constexpr auto skillLabel = "Готово";
#else
    constexpr auto skillLabel = "Пробел";
#endif
    label(g_.cooldown > 0 ? std::to_string(static_cast<int>(std::ceil(g_.cooldown))) :
          g_.level("hourglass") ? skillLabel : "Закрыто", 1210, 1020, 16, textColor, Align::Center, true);
    const auto c = mid(tray);
    const bool ready = g_.cauldron.ready >= 0;
    const auto color = ready ? potions[g_.cauldron.ready].color : muted;
    const float age = g_.cauldron.readyAge;
    const float rise = easeOut(age / .34f);
    const auto trayAnim = animate(Action::Tray, 0, tray, ready || g_.carried >= 0, ready, g_.feedback(KitchenControl::Tray));
    if (ready)
        glow(c, 361, 330, color, .32f + .31f * (1 - rise) + .27f * trayAnim.hover);
    panel(tray, mix(dusk, color, .21f * trayAnim.active + .12f * trayAnim.press),
          mix(border, mix(color, gold, .17f + .5f * trayAnim.hover), trayAnim.active));
    registerHit(tray, Action::Tray);
    label("Готово", c.x, tray.y + 24, 20, ready ? gold : muted, Align::Center, true);
    const float floatY = c.y + 8 + (ready ? (1 - rise) * 25 + std::sin(t * 3.2f) * 3.5f * rise : 0) * motion;
    const bool returning = g_.potionMotion && g_.potionMotion->returnsToTray && motion > 0;
    bottle(g_.cauldron.ready, {c.x, floatY}, ready ? 1.1f - .51f * (1 - easeBack(age / .44f)) * motion : .86f,
           returning ? .15f * rise : ready ? .62f + .38f * rise : 1, ready);
    label(ready ? potions[g_.cauldron.ready].shortName : "пусто", c.x, tray.y + tray.height - 20, 17,
          ready ? textColor : muted, Align::Center, ready, false, tray.width - 22);
    for (const auto& flight : g_.flights) {
        const auto trailColor = ingredients[flight.ingredient].color;
        for (int i = motion > 0 ? g_.save.settings.particles * 3 : 0; i > 0; --i) {
            if (flight.age > i * .022f)
                DrawCircleV(flight.position(i * .022f), 8 - i * .85f, Fade(trailColor, .47f - .055f * i));
        }
        const auto at = flight.position();
        const float p = unit(flight.age / Flight::duration);
        glow(at, 63, 63, trailColor, .63f);
        ingredient(flight.ingredient, at, .72f + std::sin(p * 3.1416f) * .1f - p * .26f);
    }
    effects();
    if (const auto& travel = g_.potionMotion; travel && motion > 0) {
        const auto tint = travel->accepted ? potions[travel->potion].color : bad;
        const float progress = unit(travel->age / PotionMotion::duration);
        for (int i = g_.save.settings.particles * 3; i > 0; --i) {
            if (travel->age > i * .018f) {
                const auto position = travel->position(i * .018f);
                DrawCircleV(position, 7.f - i * .68f, Fade(tint, (.5f - i * .055f) * (1 - progress)));
            }
        }
        movingBottle(travel->potion, travel->position(), std::lerp(.94f, .48f, progress),
                     1 - smooth((progress - .42f) / .58f), std::sin(progress * 3.14159f) * 13);
    }
    if (g_.carried >= 0) {
        const float lift = easeOut(g_.carryAge / .19f);
        const auto at = Vector2{g_.carriedAt.x, g_.carriedAt.y - 11 * lift + std::sin(t * 6) * 3};
        movingBottle(g_.carried, at, .83f + .17f * lift, 1, g_.carryTilt * motion);
    }
}

void View::pause() {
    if (keepHits_)
        hits_.clear();
    const float alpha = smooth(g_.pauseMix);
    const float dy = (1 - alpha) * 27 * g_.motion();
    DrawRectangle(0, 0, width, height, Fade(BLACK, .73f * alpha));
    glow({960, 500 + dy}, 930, 632, magic, .39f * alpha);
    panel({650, 315 + dy, 620, 390}, {50, 41, 73, 255}, gold, alpha);
    label("Пауза", 960, 391 + dy, 53, Fade(gold, alpha), Align::Center, true, true);
    label("Очки: " + std::to_string(g_.score) + "  ·  Монеты: " + std::to_string(g_.save.coins),
          960, 454 + dy, 25, Fade(muted, alpha));
    button({780, 499 + dy, 360, 74}, "Продолжить", Action::Resume, 0, true, false, {}, {105, 77, 153, 255}, 27, 0, alpha);
    button({780, 596 + dy, 360, 74}, "В меню", Action::Menu, 0, true, false, {}, panelColor, 25, 0, alpha);
}

void View::gameOver() {
    hits_.clear();
    const float alpha = smooth(g_.endMix);
    const float dy = (1 - alpha) * 32 * g_.motion();
    DrawRectangle(0, 0, width, height, Fade(BLACK, .79f * alpha));
    label("Смена окончена", 960, 281 + dy, 61, Fade(gold, alpha), Align::Center, true, true);
    const bool advanced = g_.elapsed >= shiftSeconds && g_.quotaMet();
    const auto result = advanced ? " · Квота выполнена" : g_.lives == 0 ? " · Закончились жизни" : " · Квота не выполнена";
    label("День " + std::to_string(g_.shiftDay) + " · Зелья " + std::to_string(g_.run.delivered) + "/" +
          std::to_string(g_.quota) + result, 960, 340 + dy, 24, Fade(advanced ? good : muted, alpha));
    panel({580, 363 + dy, 760, 315}, dusk, border, alpha);
    const std::array titles{"Очки", "Монеты за смену", "Клиентов обслужено", "Лучшее комбо"};
    const std::array values{g_.score, g_.run.coins, g_.run.served, g_.run.bestCombo};
    for (int i = 0; i < 4; ++i) {
        const float row = easeOut((g_.age - .051f * i) / .36f);
        const float y = 417.f + i * 58 + dy;
        label(titles[i], 640, y, 25, Fade(muted, alpha * row), Align::Left);
        label(std::to_string(static_cast<Amount>(static_cast<double>(values[i]) * (g_.motion() > 0 ? row : 1.f))),
              1280, y, 31, Fade(gold, alpha * row), Align::Right, true);
    }
    if (g_.newRecord)
        label("НОВЫЙ РЕКОРД!", 960, 729 + dy, 32, Fade(good, alpha), Align::Center, true, true);
    button({560, 775 + dy, 380, 79}, advanced ? "Следующий день" : "Повторить день",
           Action::Start, 0, true, true, {}, panelColor, 24, 0, alpha);
    button({980, 775 + dy, 380, 79}, "В меню", Action::Menu, 0, true, false, {}, panelColor, 24, 0, alpha);
}

} // namespace diner
