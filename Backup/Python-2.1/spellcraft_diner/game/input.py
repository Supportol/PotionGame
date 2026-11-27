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


class InputMixin:
    def on_mouse_motion(self, x: float, y: float, dx: float, dy: float):
        self.mouse_x, self.mouse_y = self._to_design(x, y)
        self._ui_hover_feedback()

    def _ui_hover_feedback(self):
        """Тихий «тик» при наведении курсора на элемент интерфейса."""
        if self.admin_open:
            key = "admin"
        elif self.state is GameState.MENU:
            key = ""
            for i, b in enumerate(self._menu_buttons()):
                if b.contains(self.mouse_x, self.mouse_y):
                    key = f"menu{i}"
        elif self.state is GameState.SETUP:
            key = ""
            mode_btns, diff_btns, start, back = self._setup_geometry()
            for i, b in enumerate(mode_btns + diff_btns + [start, back]):
                if b.contains(self.mouse_x, self.mouse_y):
                    key = f"setup{i}"
        elif self.state is GameState.SHOP:
            key = "shop:back" if self._shop_back_rect().contains(self.mouse_x, self.mouse_y) else ""
            for i, b in enumerate(self._shop_tab_buttons()):
                if b.contains(self.mouse_x, self.mouse_y):
                    key = f"shop:tab{i}"
            prev_rect, next_rect = self._shop_page_rects()
            if prev_rect.contains(self.mouse_x, self.mouse_y):
                key = "shop:prev"
            elif next_rect.contains(self.mouse_x, self.mouse_y):
                key = "shop:next"
            for rect, action, _can_buy, _active in self._shop_visible_items():
                if rect.contains(self.mouse_x, self.mouse_y):
                    key = f"shop:{action}"
        elif self.state is GameState.BOOK:
            key = "book:back" if self._book_back_rect().contains(self.mouse_x, self.mouse_y) else ""
            for i, rect in enumerate(self._book_tab_rects()):
                if rect.contains(self.mouse_x, self.mouse_y):
                    key = f"book:tab{i}"
            if self.book_tab == 0:
                for i, rect in enumerate(self._book_filter_rects()):
                    if rect.contains(self.mouse_x, self.mouse_y):
                        key = f"book:filter{i}"
            prev_rect, next_rect = self._book_page_rects()
            if prev_rect.contains(self.mouse_x, self.mouse_y):
                key = "book:prev"
            elif next_rect.contains(self.mouse_x, self.mouse_y):
                key = "book:next"
        elif self.state is GameState.SETTINGS:
            key = "set:back" if self._book_back_rect().contains(self.mouse_x, self.mouse_y) else ""
            for card in self._settings_layout():
                for k, _label, _kind, rect in card["rows"]:
                    if rect.contains(self.mouse_x, self.mouse_y):
                        key = f"set:{k}"
        elif self.state in (GameState.PAUSE, GameState.GAME_OVER):
            key = ""
            for i, b in enumerate(self._pause_buttons() if self.state is GameState.PAUSE else self._game_over_buttons()):
                if b.contains(self.mouse_x, self.mouse_y):
                    key = f"dlg{i}"
        else:
            key = ""
        if key != self._hover_key:
            self._hover_key = key
            if key:
                self.sfx.play("tick", 0.45, gap=0.12)

    def on_mouse_drag(self, x: float, y: float, dx: float, dy: float, buttons: int, modifiers: int):
        self.mouse_x, self.mouse_y = self._to_design(x, y)
        if self.slider_drag is not None:
            self._drag_slider(self.slider_drag, self.mouse_x)

    def on_mouse_release(self, x: float, y: float, button: int, modifiers: int):
        mx, my = self._to_design(x, y)
        self.mouse_x, self.mouse_y = mx, my
        self.mouse_down = False
        self.slider_drag = None
        if self.state is GameState.PLAYING and self.drag_active and self.carried_potion is not None:
            moved = math.hypot(mx - self.drag_start[0], my - self.drag_start[1])
            if moved > 18.0:
                self.drag_active = False
                target = next((c for c in self.clients if c.rect.contains(mx, my)), None)
                if target is not None:
                    self._serve_client(target)
                else:
                    self._set_message("Зелье вернулось в котёл.", 2.0)
                    self._return_potion()

    def on_mouse_press(self, x: float, y: float, button: int, modifiers: int):
        mx, my = self._to_design(x, y)
        self.mouse_x, self.mouse_y = mx, my
        self.mouse_down = True

        if self.admin_open:
            self._handle_admin_click(mx, my)
            return

        if self.state is GameState.MENU:
            self._handle_menu_click(mx, my)
        elif self.state is GameState.SETUP:
            self._handle_setup_click(mx, my)
        elif self.state is GameState.SHOP:
            self._handle_shop_click(mx, my)
        elif self.state is GameState.BOOK:
            self._handle_book_click(mx, my)
        elif self.state is GameState.SETTINGS:
            self._handle_settings_click(mx, my)
        elif self.state is GameState.HELP:
            if self._help_back_rect().contains(mx, my):
                self._go(GameState.MENU)
                self.sfx.play("click")
        elif self.state is GameState.PLAYING:
            self._handle_playing_click(mx, my)
        elif self.state is GameState.PAUSE:
            self._handle_pause_click(mx, my)
        elif self.state is GameState.GAME_OVER:
            self._handle_game_over_click(mx, my)

    def _handle_menu_click(self, x: float, y: float):
        for btn in self._menu_buttons():
            if not btn.contains(x, y):
                continue
            self.sfx.play("click")
            if btn.action == "play":
                self._go(GameState.SETUP)
            elif btn.action == "shop":
                self._go(GameState.SHOP)
            elif btn.action == "book":
                self._go(GameState.BOOK)
            elif btn.action == "settings":
                self.settings_return = GameState.MENU
                self._go(GameState.SETTINGS)
            elif btn.action == "help":
                self._go(GameState.HELP)
            elif btn.action == "exit":
                self.on_close()
                arcade.exit()
            return

    def _handle_setup_click(self, x: float, y: float):
        mode_btns, diff_btns, start, back = self._setup_geometry()
        for btn in mode_btns + diff_btns:
            if btn.contains(x, y):
                kind, value = btn.action.split(":", 1)
                if kind == "mode":
                    self.mode = GameMode[value]
                else:
                    self.difficulty = Difficulty[value]
                self.sfx.play("click", 0.8)
                return
        if start.contains(x, y):
            self.sfx.play("buy", 0.7)
            self.start_game()
        elif back.contains(x, y):
            self.sfx.play("click")
            self._go(GameState.MENU)

    def _handle_shop_click(self, x: float, y: float):
        if self._shop_back_rect().contains(x, y):
            self.sfx.play("click")
            self.save_current()
            self._go(GameState.MENU)
            return
        for btn in self._shop_tab_buttons():
            if btn.contains(x, y):
                self.shop_tab = ShopTab[btn.action.split(":", 1)[1]]
                self.shop_page = 0
                self.sfx.play("click", 0.8)
                return
        if self.shop_tab is ShopTab.POTIONS:
            prev_rect, next_rect = self._shop_page_rects()
            max_page = max(0, (len(POTION_DEFS) - 1) // 6)
            if prev_rect.contains(x, y) and self.shop_page > 0:
                self.shop_page -= 1
                self.sfx.play("click", 0.6)
                return
            if next_rect.contains(x, y) and self.shop_page < max_page:
                self.shop_page += 1
                self.sfx.play("click", 0.6)
                return
        for rect, action, can_buy, active in self._shop_visible_items():
            if rect.contains(x, y):
                if can_buy:
                    self._buy_action(action)
                    self.buy_flash[action] = 0.6
                    self.sfx.play("buy")
                    self.do_flash(GOLD_COLOR, 0.12)
                    self.particles.burst(rect.center_x, rect.center_y, GOLD_COLOR, n=18, speed=(80, 260),
                                         size=(3, 6), life=(0.5, 0.9), gravity=300.0, kind="star")
                    self.particles.coin(rect.center_x + 240.0, rect.center_y, self._coin_target())
                else:
                    self.sfx.play("error", 0.6)
                    self.buy_flash[action] = -0.2  # тряска «не хватает»
                return

    def _buy_action(self, action: str):
        kind, obj_id = action.split(":", 1)

        if kind == "upgrade":
            upgrade = UPGRADES_BY_ID[obj_id]
            level = self.upgrade_level(obj_id)
            if level >= upgrade.max_level:
                return
            cost = upgrade.base_cost * (level + 1)
            if self.wallet < cost:
                return
            self.wallet -= cost
            self.save_data["upgrades"][obj_id] = level + 1
            self._set_message(f"Куплено: {upgrade.name}", 3.0)
            self.show_banner(upgrade.name, GOOD_COLOR, 1.4)

        elif kind == "ingredient":
            ing = INGREDIENTS[obj_id]
            if self.owned_ingredient(obj_id) or self.wallet < ing.unlock_cost:
                return
            self.wallet -= ing.unlock_cost
            self.save_data["ingredients"].append(obj_id)
            self._set_message(f"Ингредиент открыт: {ing.name}", 3.0)

        elif kind == "potion":
            potion = POTION_BY_ID[obj_id]
            cost = potion_unlock_cost(potion)
            if self.owned_potion(obj_id) or self.wallet < cost:
                return
            if not all(self.owned_ingredient(ing) for ing in potion.ingredients):
                return
            self.wallet -= cost
            self.save_data["potions"].append(obj_id)
            self._set_message(f"Рецепт открыт: {potion.name}", 3.0)

        self.save_current()

    def _handle_book_click(self, x: float, y: float):
        if self._book_back_rect().contains(x, y):
            self.sfx.play("click")
            self._go(GameState.MENU)
            return
        for i, rect in enumerate(self._book_tab_rects()):
            if rect.contains(x, y):
                self.book_tab = i
                self.book_page = 0
                self.sfx.play("click", 0.8)
                return
        if self.book_tab == 0:
            for i, rect in enumerate(self._book_filter_rects()):
                if rect.contains(x, y):
                    self.book_filter = i
                    self.book_page = 0
                    self.sfx.play("click", 0.6)
                    return
            prev_rect, next_rect = self._book_page_rects()
            total = max(1, (len(self._book_recipe_list()) + 5) // 6)
            if prev_rect.contains(x, y) and self.book_page > 0:
                self.book_page -= 1
                self.sfx.play("click", 0.6)
            elif next_rect.contains(x, y) and self.book_page < total - 1:
                self.book_page += 1
                self.sfx.play("click", 0.6)

    def _handle_settings_click(self, x: float, y: float):
        if self._book_back_rect().contains(x, y):
            self.sfx.play("click")
            self.save_current()
            self._go(self.settings_return)
            return
        s = self.save_data["settings"]
        for card in self._settings_layout():
            for key, label, kind, rect in card["rows"]:
                if not rect.contains(x, y):
                    continue
                if kind == "slider":
                    tl = self._slider_track_left(rect)
                    if x < tl - 40.0:
                        return
                    self.slider_drag = key
                    self._drag_slider(key, x)
                    return
                if kind == "toggle":
                    s[key] = not s[key]
                    self.sfx.play("click" if s[key] else "tick", 0.8)
                    self.save_current()
                    return
                if kind == "cycle":
                    left_a, right_a = self._cycle_arrows(rect)
                    self._cycle_setting(key, forward=not left_a.contains(x, y))
                    self.sfx.play("click", 0.7)
                    self.save_current()
                    return
                # действия
                if key == "test_sound":
                    self.sfx.play("buy")
                    self.show_banner("Звук работает!", GOOD_COLOR, 1.2)
                    return
                if key == "reset_settings":
                    self._reset_settings_to_defaults()
                    self.sfx.play("click", 0.8)
                    return
                if key == "reset":
                    if not self.confirm_reset:
                        self.confirm_reset = True
                        self.reset_confirm_left = 6.0
                        self._set_message("Нажмите ещё раз, чтобы стереть весь прогресс.", 3.5)
                        self.sfx.play("error", 0.6)
                        return
                    self.save_data = default_save()
                    self.save_data["screen_mode"] = self.screen_mode_key
                    self.wallet = 0
                    self.disp_wallet = 0.0
                    self.confirm_reset = False
                    save_game(self.save_data)
                    self._set_message("Прогресс сброшен", 2.5)
                    self.sfx.play("boom", 0.8)
                    return
                self.sfx.play("click", 0.7)
                self.save_current()
                return

    def _cycle_setting(self, key: str, forward: bool = True):
        s = self.save_data["settings"]
        step = 1 if forward else -1
        if key == "particles":
            s["particles"] = (s["particles"] + step) % 3
        elif key == "screen":
            keys = [mode.key for mode in SCREEN_MODES]
            try:
                index = keys.index(self.requested_screen_mode_key)
            except ValueError:
                index = 0
            self.apply_screen_mode(keys[(index + step) % len(keys)])

    def _reset_settings_to_defaults(self) -> None:
        keep_screen = self.save_data.get("screen_mode", self.screen_mode_key)
        self.save_data["settings"] = dict(DEFAULT_SETTINGS)
        self.save_data["screen_mode"] = keep_screen
        save_game(self.save_data)
        self.confirm_reset = False
        self._set_message("Настройки сброшены по умолчанию.", 3.0)
        self.show_banner("Настройки сброшены", GOLD_COLOR, 1.4)

    def _drag_slider(self, key: str, x: float):
        for card in self._settings_layout():
            for k, _label, _kind, rect in card["rows"]:
                if k != key:
                    continue
                tl = self._slider_track_left(rect)
                val = clamp((x - tl) / self.SETTINGS_SLIDER_W, 0.0, 1.0)
                step = int(val * 20.0 + 0.5)
                prev = int(round(float(self.save_data["settings"][key]) * 20.0))
                self.save_data["settings"][key] = round(val, 2)
                if step != prev:
                    self.sfx.play("tick", 0.5, gap=0.04)
                return

    def _handle_playing_click(self, x: float, y: float):
        if self.pause_button.contains(x, y):
            self._go(GameState.PAUSE)
            self.sfx.play("click")
            return

        if self.skill_rect.contains(x, y):
            self._use_skill()
            return

        if self.carried_potion is not None:
            target = next((c for c in self.clients if c.rect.contains(x, y)), None)
            if target is not None:
                self._serve_client(target)
                return
            if self.potion_rect.contains(x, y):
                self._return_potion()
                return

        if self.brew_button.contains(x, y):
            self.sfx.play("click", 0.7)
            self._brew()
            return
        if self.reset_button.contains(x, y):
            self.sfx.play("click", 0.7)
            self._clear_cauldron()
            return

        for index, ib in enumerate(self.ingredient_buttons):
            if ib.rect.contains(x, y):
                self._add_ingredient(index)
                ib.press = 1.0
                return

        if self.cauldron.ready_potion is not None and self.potion_rect.contains(x, y):
            self._take_potion(x, y)
            return

        if self.cauldron.ready_potion is None and self.carried_potion is None:
            if self.potion_rect.contains(x, y):
                self._set_message("Тут появится готовое зелье.", 2.0)

        if self.carried_potion is not None:
            self._set_message("Зелье нужно отдать клиенту (или вернуть в котёл).", 2.5)

    def _handle_pause_click(self, x: float, y: float):
        for btn in self._pause_buttons():
            if btn.contains(x, y):
                self.sfx.play("click")
                if btn.action == "resume":
                    self._go(GameState.PLAYING)
                else:
                    self.return_to_menu()
                return

    def _handle_game_over_click(self, x: float, y: float):
        for btn in self._game_over_buttons():
            if btn.contains(x, y):
                self.sfx.play("click")
                if btn.action == "again":
                    self.start_game()
                else:
                    self.return_to_menu()
                return

    def on_key_press(self, symbol: int, modifiers: int):
        if symbol == arcade.key.F8:
            self.admin_open = not self.admin_open
            return

        if self.admin_open:
            if symbol == arcade.key.ESCAPE:
                self.admin_open = False
            return

        if symbol == arcade.key.F11:
            self.cycle_screen_mode()
            return

        if self.state is GameState.PLAYING:
            if symbol in (arcade.key.ESCAPE, arcade.key.P):
                self._go(GameState.PAUSE)
                return
            if symbol == arcade.key.B:
                self._brew()
                return
            if symbol == arcade.key.R:
                self._clear_cauldron()
                return
            if symbol == arcade.key.SPACE:
                self._use_skill()
                return
            if symbol in INGREDIENT_KEYS:
                self._add_ingredient(INGREDIENT_KEYS.index(symbol))
                return
            return

        if self.state is GameState.PAUSE:
            if symbol in (arcade.key.ESCAPE, arcade.key.P):
                self._go(GameState.PLAYING)
            return

        if self.state is GameState.GAME_OVER:
            if symbol in (arcade.key.ENTER, arcade.key.SPACE):
                self.start_game()
            elif symbol == arcade.key.ESCAPE:
                self.return_to_menu()
            return

        if symbol == arcade.key.ESCAPE:
            if self.state in (GameState.SETUP, GameState.SHOP, GameState.BOOK, GameState.HELP, GameState.SETTINGS):
                if self.state is GameState.SETTINGS:
                    self.save_current()
                    self._go(self.settings_return)
                else:
                    self._go(GameState.MENU)
                self.sfx.play("click", 0.6)
            return

        if symbol in (arcade.key.ENTER, arcade.key.SPACE) and self.state is GameState.MENU:
            self._go(GameState.SETUP)
            self.sfx.play("click", 0.75)
            return

        if symbol == arcade.key.ENTER and self.state is GameState.SETUP:
            self.start_game()

    def on_key_release(self, symbol: int, modifiers: int):
        pass

    def on_close(self):
        if self.state in (GameState.PLAYING, GameState.PAUSE):
            self._update_best()
        self.save_current()
        self.sfx.close()
        super().on_close()
