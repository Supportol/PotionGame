from __future__ import annotations
import math
import random
import arcade
from ..constants import *
from ..core.enums import *
from ..core.viewport import *
from ..core.save import *
from ..core.assets import *
from ..data.ingredients import *
from ..data.potions import *
from ..data.upgrades import *
from ..audio.music import *
from ..audio.sfx import *
from ..effects.particles import *
from ..effects.floating import *
from ..entities.client import *
from ..entities.cauldron import *
from ..graphics.math_utils import *
from ..graphics.drawing import *
from ..graphics.icons import *
from ..graphics.cauldron import *
from ..ui.widgets import *


class LayoutMixin:
    def _shop_tab_buttons(self) -> list[Button]:
        names = [("Улучшения", ShopTab.UPGRADES), ("Ингредиенты", ShopTab.INGREDIENTS), ("Рецепты", ShopTab.POTIONS)]
        buttons = []
        for i, (label, tab) in enumerate(names):
            rect = Rect(self.frame.center_x - 300.0 + i * 300.0, self.frame.top - 150.0, 280.0, 56.0)
            buttons.append(Button(rect, label, PANEL_LIGHT, action=f"tab:{tab.name}", active=self.shop_tab is tab))
        return buttons

    def _shop_back_rect(self) -> Rect:
        return Rect(self.frame.left + 120.0, self.frame.top - 60.0, 200.0, 50.0)

    def _shop_page_rects(self) -> tuple[Rect, Rect]:
        y = self.frame.bottom + 70.0
        return Rect(self.frame.center_x - 150.0, y, 120.0, 50.0), Rect(self.frame.center_x + 150.0, y, 120.0, 50.0)

    def _shop_visible_items(self):
        items = []
        cx = self.frame.center_x
        if self.shop_tab is ShopTab.UPGRADES:
            for i, upgrade in enumerate(UPGRADE_DEFS):
                col, row = i % 2, i // 2
                x = cx - 300.0 if col == 0 else cx + 300.0
                y = self.frame.top - 270.0 - row * 128.0
                level = self.upgrade_level(upgrade.id)
                maxed = level >= upgrade.max_level
                cost = upgrade.base_cost * (level + 1)
                items.append((Rect(x, y, 560.0, 110.0), f"upgrade:{upgrade.id}", (not maxed) and self.wallet >= cost, not maxed))

        elif self.shop_tab is ShopTab.INGREDIENTS:
            for i, ing in enumerate(item for item in INGREDIENT_DEFS if not item.rare):
                col, row = i % 2, i // 2
                x = cx - 300.0 if col == 0 else cx + 300.0
                y = self.frame.top - 270.0 - row * 120.0
                owned = self.owned_ingredient(ing.id)
                items.append((Rect(x, y, 560.0, 104.0), f"ingredient:{ing.id}", (not owned) and self.wallet >= ing.unlock_cost, not owned))

        else:
            page_size = 6
            max_page = max(0, (len(POTION_DEFS) - 1) // page_size)
            self.shop_page = int(clamp(self.shop_page, 0, max_page))
            subset = POTION_DEFS[self.shop_page * page_size:self.shop_page * page_size + page_size]
            for i, potion in enumerate(subset):
                col, row = i % 2, i // 2
                x = cx - 300.0 if col == 0 else cx + 300.0
                y = self.frame.top - 270.0 - row * 132.0
                owned = self.owned_potion(potion.id)
                known = all(self.owned_ingredient(ing) for ing in potion.ingredients)
                cost = potion_unlock_cost(potion)
                items.append((Rect(x, y, 560.0, 116.0), f"potion:{potion.id}", (not owned) and known and self.wallet >= cost, not owned))
        return items

    def _book_tab_rects(self) -> list[Rect]:
        return [Rect(self.frame.center_x - 450.0 + i * 300.0, self.frame.top - 150.0, 280.0, 56.0) for i in range(4)]

    def _book_page_rects(self) -> tuple[Rect, Rect]:
        y = self.frame.bottom + 70.0
        return Rect(self.frame.center_x - 150.0, y, 120.0, 50.0), Rect(self.frame.center_x + 150.0, y, 120.0, 50.0)

    def _book_back_rect(self) -> Rect:
        return Rect(self.frame.left + 120.0, self.frame.top - 60.0, 200.0, 50.0)

    def _book_filter_rects(self) -> list[Rect]:
        return [Rect(self.frame.center_x - 300.0 + i * 300.0, self.frame.top - 225.0, 220.0, 40.0) for i in range(3)]

    def _book_recipe_list(self):
        """Все зелья, отфильтрованные по статусу: 0 — все, 1 — открытые, 2 — закрытые."""
        out = []
        for potion in POTION_DEFS:
            owned = self.owned_potion(potion.id)
            if self.book_filter == 1 and not owned:
                continue
            if self.book_filter == 2 and owned:
                continue
            out.append(potion)
        return out

    def _setup_geometry(self):
        cx, top = self.frame.center_x, self.frame.top

        def appear(idx: float) -> tuple[float, float]:
            a = ease_out_back(clamp((self.state_time - idx * 0.05) / 0.35, 0.0, 1.0))
            return clamp(a, 0.01, 1.0), (1.0 - a) * 50.0

        mode_btns = []
        for i, m in enumerate(GameMode):
            s, dy = appear(i)
            mode_btns.append(Button(Rect(cx - 420.0 + i * 420.0, top - 360.0 + dy, 360.0 * s, 110.0 * s), m.label,
                                     PANEL_LIGHT, action=f"mode:{m.name}", active=self.mode is m,
                                     font_size=26.0, sub=self.MODE_SUBS[m]))
        diff_btns = []
        for i, d in enumerate(Difficulty):
            s, dy = appear(i + 2)
            diff_btns.append(Button(Rect(cx - 360.0 + i * 360.0, top - 570.0 + dy, 300.0 * s, 96.0 * s), d.label,
                                     PANEL_LIGHT, action=f"diff:{d.name}", active=self.difficulty is d,
                                     font_size=22.0, sub=self.DIFF_SUBS[d]))
        s, dy = appear(4)
        start = Button(Rect(cx, self.frame.bottom + 160.0 + dy, 420.0 * s, 100.0 * s), "В бой!", (116, 88, 166),
                       action="start", font_size=32.0, icon="play",
                       sub=f"{self.mode.label}  ·  {self.difficulty.label}")
        back = Button(Rect(self.frame.left + 120.0, top - 60.0, 200.0, 50.0), "Назад", PANEL_LIGHT,
                      action="back_menu", font_size=18.0)
        return mode_btns, diff_btns, start, back

    def _settings_sections(self):
        """Заголовок секции, колонка и строки настроек (ключ, подпись, тип)."""
        return [
            ("ЗВУК", 0, [
                ("music", "Музыка", "slider"),
                ("sfx", "Звуки", "slider"),
                ("test_sound", "Проверить звук", "action"),
            ]),
            ("ГРАФИКА", 0, [
                ("shake", "Тряска экрана", "toggle"),
                ("particles", "Частицы", "cycle"),
                ("show_fps", "Счётчик FPS", "toggle"),
            ]),
            ("ИНТЕРФЕЙС", 1, [
                ("hints", "Подсказки рецептов", "toggle"),
                ("screen", "Режим экрана", "cycle"),
            ]),
            ("ПРОГРЕСС И СБРОС", 1, [
                ("reset_settings", "Настройки по умолчанию", "action"),
                ("reset", "Прогресс игры", "action"),
            ]),
        ]

    def _settings_layout(self) -> list[dict]:
        """Геометрия карточек настроек: заголовок + строки с зонами клика."""
        cx = self.frame.center_x
        top = self.frame.top - 168.0
        card_w = 780.0
        row_h = self.SETTINGS_ROW_H
        cards: list[dict] = []
        col_bottom = {0: top, 1: top}
        for title, col, rows in self._settings_sections():
            card_cx = cx - 410.0 if col == 0 else cx + 410.0
            n = len(rows)
            h = 64.0 + n * row_h + (n - 1) * 10.0 + 20.0
            card_top = col_bottom[col]
            rect = Rect(card_cx, card_top - h / 2.0, card_w, h)
            built = []
            for i, (key, label, kind) in enumerate(rows):
                ry = card_top - 64.0 - row_h / 2.0 - i * (row_h + 10.0)
                built.append((key, label, kind, Rect(card_cx, ry, card_w - 56.0, row_h)))
            cards.append({"title": title, "col": col, "rect": rect, "rows": built})
            col_bottom[col] = card_top - h - 22.0
        return cards

    def _slider_track_left(self, rect: Rect) -> float:
        return rect.right - self.SETTINGS_SLIDER_W - 104.0

    def _cycle_arrows(self, rect: Rect) -> tuple[Rect, Rect]:
        return (
            Rect(rect.right - 330.0, rect.center_y, 54.0, 46.0),
            Rect(rect.right - 60.0, rect.center_y, 54.0, 46.0),
        )

    def _menu_buttons(self) -> list[Button]:
        cx, top = self.frame.center_x, self.frame.top
        specs = [
            ("play", "Играть", "Начать смену в кафе", (116, 88, 166)),
            ("shop", "Магазин", "Улучшения и рецепты", (76, 104, 72)),
            ("book", "Книга рецептов", "Рецепты и статистика", (112, 84, 56)),
            ("settings", "Настройки", "Звук, экран, графика", (70, 76, 108)),
            ("help", "Как играть", "Правила и управление", (58, 98, 112)),
            ("exit", "Выход", "Покинуть таверну", (126, 60, 70)),
        ]
        icon_by_action = {"play": "play", "shop": "shop", "book": "book", "settings": "gear", "help": "help", "exit": "exit"}
        out = []
        for i, (action, label, sub, color) in enumerate(specs):
            col = i % 2
            row = i // 2
            # поочерёдное появление кнопок при переходе в меню
            appear = ease_out_back(clamp((self.state_time - i * 0.06) / 0.4, 0.0, 1.0))
            scale = clamp(appear, 0.01, 1.0)
            out.append(Button(
                Rect(cx - 240.0 + col * 480.0, top - 355.0 - row * 135.0 - (1.0 - appear) * 60.0,
                     440.0 * scale, 110.0 * scale),
                label, color, action=action, font_size=26.0, icon=icon_by_action[action], sub=sub,
            ))
        return out

    def _pause_buttons(self) -> list[Button]:
        cx, cy = self.frame.center_x, self.frame.center_y
        return [
            Button(Rect(cx, cy + 40.0, 360.0, 84.0), "Продолжить", (116, 88, 166), action="resume", font_size=26.0, icon="play"),
            Button(Rect(cx, cy - 70.0, 360.0, 84.0), "В меню", PANEL_LIGHT, action="menu", font_size=24.0, icon="home"),
        ]

    def _game_over_buttons(self) -> list[Button]:
        cx, cy = self.frame.center_x, self.frame.center_y - 140.0
        return [
            Button(Rect(cx - 210.0, cy, 380.0, 84.0), "Ещё раз", (116, 88, 166), action="again", font_size=26.0, icon="play"),
            Button(Rect(cx + 210.0, cy, 380.0, 84.0), "В меню", PANEL_LIGHT, action="menu", font_size=24.0, icon="home"),
        ]

    def _playing_buttons(self):
        return [
            (self.brew_button, self.brew_button.action),
            (self.reset_button, "reset"),
        ]
