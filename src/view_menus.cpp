#include "view.hpp"

#include <algorithm>
#include <cmath>
#include <string>

namespace diner {
namespace {

constexpr Color dark{37, 31, 52, 255};
constexpr Color accent{101, 78, 132, 255};
constexpr Color closed{38, 33, 51, 255};
constexpr std::array shopLabels{"Улучшения", "Ингредиенты", "Рецепты"};
constexpr std::array bookLabels{"Рецепты", "Ингредиенты", "Альбом гостей", "Статистика"};

Rectangle card(int i, float y, float rowPitch = 125, float h = 110) {
    return {380.f + 600.f * (i % 2), y + (i / 2) * rowPitch, 560, h};
}

std::string recipeNames(const Potion& p) {
    std::string result;
    for (int i : p.recipe) {
        if (!result.empty())
            result += ", ";
        result += ingredients[i].shortName;
    }
    return result;
}

std::string humanTime(double time) {
    const auto total = static_cast<long long>(time);
    const auto hours = total / 3600, minutes = total / 60 % 60, seconds = total % 60;
    if (hours)
        return std::to_string(hours) + "ч " + std::to_string(minutes) + "м";
    return std::to_string(minutes) + "м " + std::to_string(seconds) + "с";
}

} // namespace

void View::back(std::string_view heading) {
    button({29, 35, 181, 50}, "← Назад", Action::Menu, 0, true, false, {}, dark, 21);
    label(heading, 960, 68, 54, gold, Align::Center, true, true);
}

void View::page(int active, int total, Action action) {
    button({744, 985, 125, 46}, "← Назад", action, -1, active > 0, false, {}, dark, 18);
    button({1051, 985, 125, 46}, "Дальше →", action, 1, active + 1 < total, false, {}, dark, 18);
    label(std::to_string(active + 1) + " / " + std::to_string(total), 960, 1008, 22, muted);
}

void View::shop() {
    back("Магазин");
    panel({1537, 36, 353, 61}, dark, accent);
    coin({1574, 66}, 13);
    label(std::to_string(static_cast<Amount>(g_.shownCoins)), 1604, 65, 28, gold, Align::Left, true);
    for (int i = 0; i < 3; ++i)
        button({520.f + i * 300, 122, 280, 56}, shopLabels[i], Action::ShopTab, i, true, i == static_cast<int>(g_.shop));
    const auto price = [this](Rectangle r, int cost, bool enabled) {
        coin({r.x + r.width - 106, r.y + r.height - 26}, 9);
        label(std::to_string(cost), r.x + r.width - 30, r.y + r.height - 26, 20,
              enabled ? gold : bad, Align::Right, true);
    };
    const auto itemMotion = [this](Rectangle r, int index, int order, bool enabled) {
        const float justBought = g_.shop == g_.purchasedCategory && index == g_.purchasedIndex ? g_.purchasePulse : 0;
        r = enter(r, order);
        if (enabled)
            registerHit(r, Action::Buy, index);
        const auto control = animate(Action::Buy, static_cast<int>(g_.shop) * 100 + index, r, enabled, false, justBought * .6f);
        r.y += (4 * control.press - 4 * control.hover) * g_.motion();
        glow({r.x + r.width / 2, r.y + r.height / 2}, r.width * 1.46f, r.height * 1.95f,
             justBought > 0 ? good : gold, .64f * justBought + .24f * control.hover);
        return std::tuple{r, control.hover, justBought};
    };
    if (g_.shop == Shop::Upgrades) {
        for (int i = 0; i < static_cast<int>(upgrades.size()); ++i) {
            const auto& u = upgrades[i];
            const int level = g_.save.levels[i];
            const int cost = u.cost * (level + 1);
            const bool max = level >= u.maxLevel;
            const bool enabled = !max && g_.save.coins >= cost;
            const auto [r, hover, bought] = itemMotion(card(i, 220, 128), i, i, enabled);
            panel(r, mix(panelColor, magic, .16f * hover), mix(mix(accent, gold, hover), good, bought));
            label(u.name, r.x + 25, r.y + 30, 27, textColor, Align::Left, true);
            label(u.description, r.x + 25, r.y + 64, 18, muted, Align::Left, false, false, r.width - 52);
            for (int j = 0; j < u.maxLevel; ++j)
                DrawCircleV({r.x + r.width - 27 - (u.maxLevel - j - 1) * 22.f, r.y + 25},
                            7 + (j == level - 1 ? 3 * bought * g_.motion() : 0), j < level ? gold : dark);
            if (max)
                label("МАКС", r.x + r.width - 30, r.y + 81, 18, good, Align::Right, true);
            else
                price(r, cost, enabled);
        }
    } else if (g_.shop == Shop::Ingredients) {
        int visible = 0;
        for (int i = 0; i < static_cast<int>(ingredients.size()); ++i) {
            const auto& item = ingredients[i];
            if (item.rare)
                continue;
            const int order = visible++;
            const bool owned = g_.save.knownIngredients[i];
            const bool enabled = !owned && g_.save.coins >= item.cost;
            const auto [r, hover, bought] = itemMotion(card(order, 213, 119, 101), i, order, enabled);
            const Color fill = mix(dark, item.color, .13f + .11f * hover);
            panel(r, fill, mix(mix(accent, gold, hover), good, bought));
            ingredient(i, {r.x + 53, r.y + 53}, 1.15f, fill);
            label(item.name, r.x + 101, r.y + 36, 27, textColor, Align::Left, true);
            if (!owned)
                label("Для варки зелий", r.x + 101, r.y + 69, 17, muted, Align::Left);
            if (owned)
                label("ОТКРЫТО", r.x + r.width - 32, r.y + 75, 17, good, Align::Right, true);
            else
                price(r, item.cost, enabled);
        }
    } else {
        const int total = (static_cast<int>(potions.size()) + 5) / 6;
        const int index = std::clamp(g_.shopPage, 0, total - 1);
        for (int i = index * 6; i < std::min(index * 6 + 6, static_cast<int>(potions.size())); ++i) {
            const auto& p = potions[i];
            const bool owned = g_.save.knownPotions[i], known = g_.knowsRecipeIngredients(i);
            const int cost = recipeCost[p.tier];
            const bool enabled = !owned && known && g_.save.coins >= cost;
            const auto [r, hover, bought] = itemMotion(card(i % 6, 224, 136, 118), i, i % 6, enabled);
            panel(r, mix(panelColor, p.color, .22f * hover), mix(mix(accent, gold, hover), good, bought));
            bottle(i, {r.x + 50, r.y + 59}, .72f + .08f * hover * g_.motion(), owned ? .82f : 1, hover > .1f || bought > .1f);
            label(p.name, r.x + 105, r.y + 28, 23, textColor, Align::Left, true);
            label(recipeNames(p), r.x + 105, r.y + 59, 18, muted, Align::Left, false, false, r.width - 128);
            if (owned)
                label("ОТКРЫТО", r.x + r.width - 32, r.y + 92, 17, good, Align::Right, true);
            else {
                if (!known)
                    label("Сначала откройте ингредиенты", r.x + 105, r.y + 91, 16, bad, Align::Left);
                price(r, cost, enabled);
            }
        }
        page(index, total, Action::ShopPage);
    }
}

void View::book() {
    back("Книга рецептов");
    for (int i = 0; i < 4; ++i)
        button({370.f + i * 300, 122, 280, 56}, bookLabels[i], Action::BookTab, i, true, g_.bookTab == i);
    if (g_.bookTab == 0) {
        const std::array filters{"Все", "Открытые", "Закрытые"};
        for (int i = 0; i < 3; ++i)
            button({550.f + 300 * i, 205, 220, 44}, filters[i], Action::Filter, i, true, g_.bookFilter == i, {}, dark, 20);
        std::vector<int> visible;
        for (int i = 0; i < static_cast<int>(potions.size()); ++i) {
            if (!g_.bookFilter || (g_.bookFilter == 1) == g_.save.knownPotions[i])
                visible.push_back(i);
        }
        const int total = std::max(1, (static_cast<int>(visible.size()) + 5) / 6);
        const int index = std::clamp(g_.bookPage, 0, total - 1);
        for (int i = index * 6; i < std::min(index * 6 + 6, static_cast<int>(visible.size())); ++i) {
            const int item = visible[i];
            const auto& p = potions[item];
            const auto r = enter(card(i % 6, 331, 132, 115), i % 6);
            const bool owned = g_.save.knownPotions[item];
            panel(r, owned ? panelColor : closed, accent);
            bottle(owned ? item : -1, {r.x + 52, r.y + 60}, .60f);
            label(owned ? p.name : "???", r.x + 103, r.y + 34, 24, owned ? textColor : muted,
                  Align::Left, true, false, r.width - (p.bossOnly ? 216 : 128));
            if (owned) {
                for (int j = 0; j < static_cast<int>(p.recipe.size()); ++j)
                    ingredient(p.recipe[j], {r.x + 109 + 45.f * j, r.y + 83}, .62f, panelColor);
            } else {
                label("Купите в магазине", r.x + 103, r.y + 78, 18, muted, Align::Left);
            }
            if (p.bossOnly)
                label("БОСС", r.x + r.width - 24, r.y + 32, 15, gold, Align::Right, true);
        }
        if (visible.empty())
            label("Ничего не найдено", 960, 540, 28, muted);
        page(index, total, Action::BookPage);
    } else if (g_.bookTab == 1) {
        label("Открыто: " + std::to_string(std::ranges::count(g_.save.knownIngredients, true)) + " из " +
              std::to_string(ingredients.size()), 960, 224, 22, muted);
        for (int i = 0; i < static_cast<int>(ingredients.size()); ++i) {
            const auto& item = ingredients[i];
            const auto r = enter({250.f + 360.f * (i % 4), 267.f + 157.f * (i / 4), 340, 129}, i);
            const bool owned = g_.save.knownIngredients[i];
            const Color fill = owned ? panelColor : closed;
            panel(r, fill, item.rare && owned ? gold : accent);
            ingredient(i, {r.x + 54, r.y + 65}, 1.36f, fill, owned ? 1.f : .42f);
            label(owned ? item.name : "???", r.x + 104, r.y + 45, 22, textColor, Align::Left, true);
            const std::string status = owned ? "Открыто" : item.rare ? "Редкая находка после заказа" : "Открыть: " + std::to_string(item.cost);
            label(status, r.x + 104, r.y + 85, 16, owned ? good : muted, Align::Left);
        }
    } else if (g_.bookTab == 2) {
        const auto found = std::ranges::count_if(g_.save.collection, [](Amount n) { return n > 0; });
        label("Встречено: " + std::to_string(found) + " из " + std::to_string(species.size()) +
              (g_.albumComplete() ? " · Альбом собран, +5% к монетам" : " · Соберите альбом для бонуса +5% к монетам"),
              960, 231, 22, g_.albumComplete() ? good : muted);
        for (int i = 0; i < static_cast<int>(species.size()); ++i) {
            const auto r = enter({220.f + 300.f * (i % 5), 268.f + 253.f * (i / 5), 280, 215}, i);
            const auto count = g_.save.collection[i];
            const float x = r.x + r.width / 2;
            panel(r, count ? panelColor : closed, count ? gold : accent);
            label(count ? species[i].label : "Неизвестный гость", x, r.y + 23, 20, count ? gold : muted, Align::Center, true);
            if (count) {
                portrait(i, {x, r.y + 111}, 124, g_.clock * 2 + i, 1);
                label("Обслужено: " + std::to_string(count), x, r.y + 193, 17);
            } else {
                DrawCircleV({x, r.y + 112}, 35, dark);
                DrawCircleLinesV({x, r.y + 112}, 35, accent);
                label("?", x, r.y + 109, 47, muted, Align::Center, true);
                label("Обслужите, чтобы открыть", x, r.y + 193, 16, muted, Align::Center, false, false, r.width - 22);
            }
        }
    } else {
        const auto& s = g_.save.stats;
        const std::array<std::pair<std::string_view, std::string>, 9> rows{{
            {"Смен начато", std::to_string(s.games)}, {"Зелий сварено", std::to_string(s.brewed)},
            {"Клиентов обслужено", std::to_string(s.served)}, {"Взрывов котла", std::to_string(s.exploded)},
            {"Лучшее комбо", std::to_string(s.bestCombo)}, {"Заработано монет", std::to_string(s.coinsEarned)},
            {"Боссов побеждено", std::to_string(s.bosses)}, {"Золотых клиентов", std::to_string(s.golden)},
            {"Время в игре", humanTime(s.playTime)}
        }};
        for (int i = 0; i < static_cast<int>(rows.size()); ++i) {
            const auto r = enter(card(i, 220, 117, 96), i);
            panel(r, panelColor, accent);
            label(rows[i].first, r.x + 26, r.y + 49, 24, textColor, Align::Left);
            label(rows[i].second, r.x + r.width - 26, r.y + 49, 29, gold, Align::Right, true);
        }
    }
}

void View::settings() {
    back("Настройки");
    label("Настройки сохраняются автоматически", 960, 116, 21, muted);
    const auto cardPanel = [this](Rectangle r, std::string_view name) {
        panel(r, dark, accent);
        label(name, r.x + 28, r.y + 36, 23, gold, Align::Left, true);
        DrawLineEx({r.x + 24, r.y + 68}, {r.x + r.width - 24, r.y + 68}, 1.5f, Fade(muted, .36f));
    };
    const auto row = [this](float x, float y, std::string_view title) {
        const Rectangle r{x, y, 624, 54};
        const bool over = contains(r, g_.pointer);
        panel(r, over ? mix(panelColor, magic, .14f) : panelColor, over ? accent : dark, 1, false);
        label(title, x + 20, y + 27, 21, textColor, Align::Left, true);
        return r;
    };
    const auto toggle = [this, &row](float x, float y, std::string_view title, Action action, bool value) {
        const auto r = row(x, y, title);
        registerHit(r, action);
        const Rectangle track{x + 485, y + 10, 116, 33};
        const float v = animateValue(action, value ? 1.f : 0.f);
        DrawRectangleRounded(track, .92f, 12, mix({79, 71, 101, 255}, {71, 156, 113, 255}, v));
        DrawCircleV({track.x + std::lerp(18.f, 98.f, g_.motion() > 0 ? v : static_cast<float>(value)), y + 26}, 13, textColor);
        label("ВКЛ", track.x + 41, y + 27, 14, Fade(textColor, smooth((v - .4f) / .6f)), Align::Center, true);
        label("ВЫКЛ", track.x + 74, y + 27, 14, Fade(textColor, smooth((.6f - v) / .6f)), Align::Center, true);
    };
    const auto choice = [this, &row](float x, float y, std::string_view name, std::string_view val, Action action) {
        row(x, y, name);
        button({x + 280, y + 7, 48, 40}, "←", action, -1, true, false, {}, dark, 20);
        label(val, x + 440, y + 28, 18, gold, Align::Center, true, false, 208);
        button({x + 551, y + 7, 48, 40}, "→", action, 1, true, false, {}, dark, 20);
    };
    const auto sliderRow = [this, &row](float y, std::string_view title, Action action, float value) {
        const auto r = row(236, y, title);
        const Rectangle track{r.x + 287, y + 12, 240, 31};
        registerHit({track.x - 14, y, track.width + 28, 54}, action);
        const float artValue = animateValue(action, value);
        const float displayed = slider >= 0 ? value : artValue;
        const auto anim = animate(action, 0, {track.x - 14, y, track.width + 28, 54}, true);
        DrawRectangleRounded({track.x, y + 21, 240, 13}, .9f, 6, dark);
        if (displayed > .005f)
            DrawRectangleRounded({track.x, y + 21, 240 * displayed, 13}, .9f, 6, gold);
        glow({track.x + 240 * displayed, y + 27}, 58, 53, gold, .56f * anim.hover);
        DrawCircleV({track.x + 240 * displayed, y + 27}, 13 + 2 * anim.hover * g_.motion(), textColor);
        label(std::to_string(static_cast<int>(std::round(value * 100))) + "%", r.x + 598, y + 28, 20, gold, Align::Right, true);
    };

    const auto& s = g_.save.settings;
    const std::array particles{"Выкл", "Мало", "Много"};
    cardPanel({210, 187, 677, 280}, "ЗВУК");
    sliderRow(269, "Музыка", Action::Music, s.music);
    sliderRow(331, "Звуки", Action::Sfx, s.sfx);
    row(236, 393, "Проверить звук");
    button({716, 402, 121, 36}, "Пуск", Action::TestSound, 0, true, false, {}, dark, 17);
    cardPanel({210, 490, 677, 403}, "ГРАФИКА");
    toggle(236, 572, "Тряска экрана", Action::Shake, s.shake);
    choice(236, 634, "Частицы", particles[s.particles], Action::Particles);
    toggle(236, 696, "Счётчик FPS", Action::Fps, s.showFPS);
#ifdef __ANDROID__
    toggle(236, 758, "Меньше движения", Action::Motion, s.reducedMotion);
#else
    toggle(236, 758, "Вертикальная синхронизация", Action::VSync, s.vsync);
    toggle(236, 820, "Меньше движения", Action::Motion, s.reducedMotion);
#endif
    cardPanel({1033, 187, 677, 219}, "ИНТЕРФЕЙС");
    toggle(1059, 269, "Подсказки рецептов", Action::Hints, s.hints);
#ifndef __ANDROID__
    choice(1059, 331, "Режим экрана", displays[g_.display].label, Action::Display);
#endif
    cardPanel({1033, 431, 677, 219}, "ПРОГРЕСС И СБРОС");
    row(1059, 513, "Настройки по умолчанию");
    button({1531, 521, 129, 38}, "Вернуть", Action::ResetSettings, 0, true, false, {}, dark, 17);
    row(1059, 576, "Прогресс игры");
    button({1506, 584, 150, 38}, confirm > 0 ? "Подтвердить" : "Стереть", Action::ResetProgress,
           0, true, confirm > 0, {}, {115, 51, 67, 255}, 17);
#ifndef __ANDROID__
    label("Esc — вернуться назад", 960, 1052, 19, muted);
#endif
}

void View::help() {
    back("Как играть");
    const std::array<std::pair<std::string_view, std::string_view>, 6> rows{{
        {"Цель", "Гости приходят за зельями. Сварите нужный рецепт и отдайте заказ."},
#ifdef __ANDROID__
        {"Варка", "Коснитесь нужных ингредиентов, затем нажмите «Сварить». Ошибка ведёт к взрыву."},
        {"Выдача", "Коснитесь флакона на подставке, затем гостя. Можно также перетащить флакон."},
#else
        {"Варка", "Кликайте по ингредиентам или используйте 1–9, 0, Q, W, E. Затем нажмите B. Ошибка ведёт к взрыву."},
        {"Выдача", "Заберите флакон справа и перетащите его к гостю. Или кликните по флакону, затем по гостю."},
#endif
        {"Терпение", "Полоска показывает, сколько гость ещё подождёт. За быструю выдачу дают чаевые."},
        {"Комбо", "Серия правильных заказов увеличивает награду. Каждые пять заказов сопровождаются вспышкой."},
#ifdef __ANDROID__
        {"Управление", "Кнопка паузы вверху справа. Для умения нажмите кнопку с песочными часами."}
#else
        {"Управление", "R — очистить котёл · Пробел — умение · P / Esc — пауза · F11 — экран · F8 — админ-панель."}
#endif
    }};
    for (int i = 0; i < static_cast<int>(rows.size()); ++i) {
        const float y = 143 + i * 141.f + 28 * (1 - easeOut((g_.age - i * .04f) / .34f)) * g_.motion();
        panel({361, y, 1198, 110}, panelColor, accent);
        DrawCircleV({411, y + 55}, 25, mix(dark, gold, .23f));
        label(std::to_string(i + 1), 411, y + 55, 24, gold, Align::Center, true);
        label(rows[i].first, 459, y + 36, 28, gold, Align::Left, true);
        label(rows[i].second, 459, y + 77, 21, textColor, Align::Left, false, false, 1073);
    }
}

void View::admin() {
    if (g_.admin)
        hits_.clear();
    keepHits_ = g_.admin;
    const float alpha = smooth(g_.adminMix);
    const float dy = (1 - alpha) * 31 * g_.motion();
    DrawRectangle(0, 0, width, height, Fade(BLACK, .78f * alpha));
    panel({475, 100 + dy, 970, 856}, {39, 31, 56, 255}, magic, alpha);
    label("Админ-панель", 960, 151 + dy, 44, Fade(magic, alpha), Align::Center, true, true);
    label("Очки: " + std::to_string(g_.score) + "   ·   Монеты: " + std::to_string(g_.save.coins) +
          "   ·   Жизни: " + std::to_string(g_.lives), 960, 205 + dy, 22, Fade(muted, alpha));
    const std::array<std::string, 20> buttons{
        "+100 монет", "+1000 монет", "+10000 монет", "+500 очков", "+5000 очков", "+1 жизнь",
        "Макс. жизни", "Очистить котёл", "Случ. зелье в котёл", "Открыть ингредиенты", "Открыть рецепты",
        "Макс. улучшения", g_.god ? "God Mode: ВКЛ" : "God Mode: ВЫКЛ",
        g_.freezePatience ? "Заморозка: ВКЛ" : "Заморозка: ВЫКЛ",
        g_.safeBrew ? "Без взрывов: ВКЛ" : "Без взрывов: ВЫКЛ",
        "Добавить клиента", "Добавить босса", "Удалить клиентов",
        confirm > 0 ? "Подтвердить сброс" : "Сбросить сохранение", "Закрыть (F8)"
    };
    for (int i = 0; i < static_cast<int>(buttons.size()); ++i) {
        const bool active = (i == 12 && g_.god) || (i == 13 && g_.freezePatience) ||
                            (i == 14 && g_.safeBrew) || (i == 18 && confirm > 0);
        button({528.f + (i % 3) * 291, 248.f + (i / 3) * 87 + dy, 274, 59}, buttons[i], Action::Admin, i, true,
               active, {}, i == 18 ? Color{117, 55, 66, 255} : panelColor, 20, 0, alpha);
    }
    if (g_.messageTime > 0)
        label(g_.message, 960, 909 + dy, 20, Fade(muted, alpha));
    keepHits_ = true;
}

} // namespace diner
