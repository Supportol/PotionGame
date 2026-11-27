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


class ShopBookDrawingMixin:
    def _draw_shop(self):
        view = self.frame
        t = self.game_time
        draw_text("Магазин", view.center_x, view.top - 60.0, GOLD_COLOR, 44.0, bold=True, shadow=True)
        draw_coin(view.right - 140.0, view.top - 62.0, 14.0)
        draw_text(f"{int(self.disp_wallet)}", view.right - 115.0, view.top - 62.0, GOLD_COLOR, 30.0, anchor_x="left", bold=True)

        self._draw_button(self._back_button(self._shop_back_rect()), self.mouse_x, self.mouse_y, t)
        for btn in self._shop_tab_buttons():
            self._draw_button(btn, self.mouse_x, self.mouse_y, t)

        for rect, action, can_buy, active in self._shop_visible_items():
            flash = self.buy_flash.get(action, 0.0)
            shake = 0.0
            if flash < 0.0:
                shake = math.sin(-flash * 80.0) * 6.0
            kind, obj_id = action.split(":", 1)
            hover = rect.contains(self.mouse_x, self.mouse_y)
            cx = rect.center_x + shake
            cy = rect.center_y + (2.0 if hover else 0.0)
            outline = GOLD_COLOR if hover else (22, 19, 34)
            fill = PANEL_LIGHT if active else (42, 38, 60)
            draw_panel(cx, cy, rect.width, rect.height, fill, outline, lw=2)
            if flash > 0.0:
                draw_rect(cx, cy, rect.width, rect.height, with_alpha(GOOD_COLOR, 50 * clamp(flash / 0.6, 0, 1)))

            if kind == "upgrade":
                upg = UPGRADES_BY_ID[obj_id]
                level = self.upgrade_level(obj_id)
                draw_text(upg.name, cx - rect.width / 2.0 + 26.0, cy + 22.0, TEXT_COLOR, 24.0, anchor_x="left", bold=True)
                draw_text(upg.desc, cx - rect.width / 2.0 + 26.0, cy - 14.0, MUTED_TEXT_COLOR, 16.0, anchor_x="left")
                for i in range(upg.max_level):
                    filled = i < level
                    arcade.draw_circle_filled(cx + rect.width / 2.0 - 30.0 - i * 22.0, cy + 26.0, 8.0,
                                              GOLD_COLOR if filled else (60, 54, 84))
                if active:
                    cost = upg.base_cost * (level + 1)
                    self._draw_price(cx + rect.width / 2.0 - 110.0, cy - 30.0, cost, can_buy)
                else:
                    draw_text("МАКС", cx + rect.width / 2.0 - 60.0, cy - 30.0, GOOD_COLOR, 18.0, bold=True)

            elif kind == "ingredient":
                ing = INGREDIENTS[obj_id]
                draw_ingredient_icon(ing.id, cx - rect.width / 2.0 + 50.0, cy, 1.1, fill)
                draw_text(ing.name, cx - rect.width / 2.0 + 100.0, cy + 14.0, TEXT_COLOR, 24.0, anchor_x="left", bold=True)
                draw_text("Открывает ингредиент для котла", cx - rect.width / 2.0 + 100.0, cy - 16.0, MUTED_TEXT_COLOR, 15.0, anchor_x="left")
                if active:
                    self._draw_price(cx + rect.width / 2.0 - 100.0, cy, ing.unlock_cost, can_buy)
                else:
                    draw_text("КУПЛЕНО", cx + rect.width / 2.0 - 70.0, cy, GOOD_COLOR, 18.0, bold=True)

            else:
                potion = POTION_BY_ID[obj_id]
                draw_potion_bottle(cx - rect.width / 2.0 + 48.0, cy - 2.0, potion, scale=0.62, alpha=255 if active else 140)
                draw_text(potion.name, cx - rect.width / 2.0 + 100.0, cy + 22.0, TEXT_COLOR, 22.0, anchor_x="left", bold=True)
                recipe_names = ", ".join(INGREDIENTS[i].short for i in potion.recipe)
                draw_text(recipe_names, cx - rect.width / 2.0 + 100.0, cy - 6.0, MUTED_TEXT_COLOR, 15.0, anchor_x="left")
                ok_ing = all(self.owned_ingredient(i) for i in potion.ingredients)
                if active:
                    if not ok_ing:
                        draw_text("Сначала откройте ингредиенты", cx - rect.width / 2.0 + 100.0, cy - 32.0, BAD_COLOR, 14.0, anchor_x="left")
                    else:
                        self._draw_price(cx + rect.width / 2.0 - 100.0, cy - 2.0, potion_unlock_cost(potion), can_buy)
                else:
                    draw_text("ОТКРЫТО", cx + rect.width / 2.0 - 70.0, cy, GOOD_COLOR, 18.0, bold=True)

        if self.shop_tab is ShopTab.POTIONS:
            prev_rect, next_rect = self._shop_page_rects()
            max_page = max(0, (len(POTION_DEFS) - 1) // 6)
            self._draw_button(Button(prev_rect, "← Назад", PANEL_LIGHT, enabled=self.shop_page > 0), self.mouse_x, self.mouse_y, t)
            self._draw_button(Button(next_rect, "Дальше →", PANEL_LIGHT, enabled=self.shop_page < max_page), self.mouse_x, self.mouse_y, t)
            draw_text(f"Страница {self.shop_page + 1} / {max_page + 1}", view.center_x, prev_rect.center_y, MUTED_TEXT_COLOR, 18.0)
        self._draw_ambient_particles()
        self._draw_message(view.bottom + 28.0)

    def _back_button(self, rect: Rect) -> Button:
        return Button(rect, "Назад", PANEL_LIGHT, font_size=18.0)

    def _draw_price(self, x: float, y: float, cost: int, can_buy: bool):
        color = GOLD_COLOR if can_buy else BAD_COLOR
        draw_coin(x - 26.0, y, 11.0)
        draw_text(f"{cost}", x - 8.0, y, color, 22.0, anchor_x="left", bold=True)

    def _draw_book(self):
        view = self.frame
        t = self.game_time
        draw_text("Книга рецептов", view.center_x, view.top - 60.0, GOLD_COLOR, 44.0, bold=True, shadow=True)
        self._draw_button(self._back_button(self._book_back_rect()), self.mouse_x, self.mouse_y, t)
        tabs = ["Рецепты", "Ингредиенты", "Альбом гостей", "Статистика"]
        for i, rect in enumerate(self._book_tab_rects()):
            self._draw_button(Button(rect, tabs[i], PANEL_LIGHT, active=self.book_tab == i), self.mouse_x, self.mouse_y, t)

        if self.book_tab == 0:
            filters = ["Все", "Открытые", "Закрытые"]
            for i, rect in enumerate(self._book_filter_rects()):
                self._draw_button(Button(rect, filters[i], PANEL_LIGHT, font_size=16.0, active=self.book_filter == i),
                                  self.mouse_x, self.mouse_y, t)
            recipes = self._book_recipe_list()
            total = max(1, (len(recipes) + 5) // 6)
            self.book_page = int(clamp(self.book_page, 0, total - 1))
            subset = recipes[self.book_page * 6:self.book_page * 6 + 6]
            for i, potion in enumerate(subset):
                col, row = i % 2, i // 2
                x = view.center_x - 300.0 if col == 0 else view.center_x + 300.0
                y = view.top - 390.0 - row * 130.0
                rect = Rect(x, y, 560.0, 116.0)
                owned = self.owned_potion(potion.id)
                draw_panel(x, y, 560.0, 116.0, PANEL_LIGHT if owned else (40, 36, 56), (22, 19, 34), lw=2)
                draw_potion_bottle(x - 228.0, y - 2.0, potion if owned else None, scale=0.55, alpha=255)
                if owned:
                    draw_text(potion.name, x - 180.0, y + 26.0, TEXT_COLOR, 22.0, anchor_x="left", bold=True)
                    for j, ing_id in enumerate(potion.recipe):
                        draw_ingredient_icon(ing_id, x - 176.0 + j * 42.0, y - 22.0, 0.6, PANEL_LIGHT)
                else:
                    draw_text("???", x - 180.0, y + 26.0, MUTED_TEXT_COLOR, 22.0, anchor_x="left", bold=True)
                    draw_text("Купите в магазине", x - 180.0, y - 16.0, MUTED_TEXT_COLOR, 15.0, anchor_x="left")
                if potion.boss_only:
                    draw_text("БОСС", x + 240.0, y + 34.0, GOLD_COLOR, 14.0, bold=True)
            if not subset:
                draw_text("Ничего не найдено", view.center_x, view.center_y, MUTED_TEXT_COLOR, 24.0)
            prev_rect, next_rect = self._book_page_rects()
            self._draw_button(Button(prev_rect, "← Назад", PANEL_LIGHT, enabled=self.book_page > 0), self.mouse_x, self.mouse_y, t)
            self._draw_button(Button(next_rect, "Дальше →", PANEL_LIGHT, enabled=self.book_page < total - 1), self.mouse_x, self.mouse_y, t)
            draw_text(f"Страница {self.book_page + 1} / {total}", view.center_x, prev_rect.center_y, MUTED_TEXT_COLOR, 18.0)

        elif self.book_tab == 1:
            owned_n = sum(1 for ing in INGREDIENT_DEFS if self.owned_ingredient(ing.id))
            draw_text(f"Открыто: {owned_n} из {len(INGREDIENT_DEFS)}", view.center_x, view.top - 225.0, MUTED_TEXT_COLOR, 20.0)
            for i, ing in enumerate(INGREDIENT_DEFS):
                col, row = i % 4, i // 4
                x = view.center_x - 540.0 + col * 360.0
                y = view.top - 330.0 - row * 160.0
                owned = self.owned_ingredient(ing.id)
                fill = PANEL_LIGHT if owned else (40, 36, 56)
                outline = GOLD_COLOR if ing.rare and owned else (22, 19, 34)
                draw_panel(x, y, 340.0, 132.0, fill, outline, lw=2)
                draw_ingredient_icon(ing.id, x - 116.0, y, 1.45, fill, alpha=255 if owned else 110)
                draw_text(ing.name if owned else "???", x - 66.0, y + 24.0, TEXT_COLOR, 18.0, anchor_x="left", bold=True)
                if ing.rare and not owned:
                    status = "Редкая находка после заказа"
                else:
                    status = f"Открыть: {ing.unlock_cost}" if not owned and ing.unlock_cost else ("Открыто" if owned else "Базовый")
                draw_text(status, x - 66.0, y - 18.0, GOOD_COLOR if owned else MUTED_TEXT_COLOR,
                          13.0 if ing.rare else 15.0, anchor_x="left")

        elif self.book_tab == 2:
            collection = self.save_data.get("collection", {})
            found = sum(1 for sp in Species if int(collection.get(sp.name, 0)) > 0)
            bonus = "Альбом собран: +5% к монетам!" if self.collection_complete else f"Соберите всех гостей: бонус +5% к монетам"
            draw_text(f"Встречено: {found} из {len(Species)}  ·  {bonus}", view.center_x, view.top - 230.0,
                      GOOD_COLOR if self.collection_complete else MUTED_TEXT_COLOR, 20.0)
            for i, sp in enumerate(Species):
                col, row = i % 5, i // 5
                x = view.center_x - 600.0 + col * 300.0
                y = view.top - 365.0 - row * 250.0
                count = int(collection.get(sp.name, 0))
                known = count > 0
                fill = PANEL_LIGHT if known else (38, 34, 53)
                draw_panel(x, y, 280.0, 210.0, fill, GOLD_COLOR if known else (22, 19, 34), lw=2)
                draw_text(sp.label if known else "Неизвестный гость", x, y + 82.0,
                          GOLD_COLOR if known else MUTED_TEXT_COLOR, 18.0, bold=True)
                if known:
                    guest = Client(uid=-i - 1, species=sp, desired_potion=POTION_BY_ID["fire"],
                                   rect=Rect(x, y, 280.0, 210.0), slot_index=0,
                                   max_patience=1.0, patience=1.0, bob_seed=float(i))
                    guest._draw_creature(x, y + 4.0, t, 0.0, 0.0, 1.0, 1.0)
                    draw_text(f"Обслужено: {count}", x, y - 82.0, TEXT_COLOR, 16.0)
                else:
                    arcade.draw_circle_filled(x, y + 2.0, 34.0, (27, 24, 40))
                    arcade.draw_circle_outline(x, y + 2.0, 34.0, (67, 59, 87), 2)
                    draw_text("?", x, y + 2.0, MUTED_TEXT_COLOR, 42.0, bold=True)
                    draw_text("Обслужите, чтобы открыть", x, y - 82.0, MUTED_TEXT_COLOR, 13.0)

        else:
            s = self.save_data["stats"]
            rows = [
                ("Смен начато", int(s.get("games", 0))),
                ("Зелий сварено", int(s.get("brewed", 0))),
                ("Клиентов обслужено", int(s.get("served", 0))),
                ("Взрывов котла", int(s.get("exploded", 0))),
                ("Лучшее комбо", int(s.get("best_combo", 0))),
                ("Заработано монет", int(s.get("coins_earned", 0))),
                ("Боссов побеждено", int(s.get("bosses", 0))),
                ("Золотых клиентов", int(s.get("golden", 0))),
                ("Время в игре", self._fmt_time(float(s.get("play_time", 0.0)))),
            ]
            for i, (label, value) in enumerate(rows):
                col, row = i % 2, i // 2
                x = view.center_x - 300.0 if col == 0 else view.center_x + 300.0
                y = view.top - 260.0 - row * 110.0
                draw_panel(x, y, 560.0, 82.0, PANEL_LIGHT, (22, 19, 34), lw=2)
                draw_text(label, x - 250.0, y, MUTED_TEXT_COLOR, 20.0, anchor_x="left")
                draw_text(str(value), x + 250.0, y, GOLD_COLOR, 26.0, anchor_x="right", bold=True)
        self._draw_ambient_particles()

    @staticmethod
    def _fmt_time(seconds: float) -> str:
        m, s = divmod(int(seconds), 60)
        h, m = divmod(m, 60)
        return f"{h}ч {m:02d}м" if h else f"{m}м {s:02d}с"
