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


class AdminMixin:
    def _admin_panel_rect(self) -> Rect:
        view = self.frame
        return Rect(
            view.center_x,
            view.center_y,
            min(1200.0, view.width - 60.0),
            min(860.0, view.height - 60.0),
        )

    def _admin_buttons(self):
        """Список кортежей (rect, label, action, kind).
        kind = 'action' | 'toggle_on' | 'toggle_off'."""
        buttons = []
        panel = self._admin_panel_rect()
        left = panel.left + 60.0
        top = panel.top - 130.0
        bw, bh = 270.0, 58.0
        gap_x, gap_y = 18.0, 16.0

        def row(y, items):
            x = left
            for label, action, kind in items:
                rect = Rect(x + bw / 2.0, y - bh / 2.0, bw, bh)
                buttons.append((rect, label, action, kind))
                x += bw + gap_x

        # Ресурсы
        row(top, [
            ("+100 монет", "coins_100", "action"),
            ("+1000 монет", "coins_1000", "action"),
            ("+10000 монет", "coins_10000", "action"),
        ])
        row(top - (bh + gap_y), [
            ("+500 очков", "score_500", "action"),
            ("+5000 очков", "score_5000", "action"),
            ("+1 жизнь", "life_plus", "action"),
        ])
        row(top - 2 * (bh + gap_y), [
            ("Макс. жизни", "life_max", "action"),
            ("Очистить котёл", "clear_cauldron", "action"),
            ("Случ. зелье в котёл", "spawn_potion", "action"),
        ])

        # Разблокировка
        row(top - 3 * (bh + gap_y) - 40.0, [
            ("Открыть все ингредиенты", "unlock_ingredients", "action"),
            ("Открыть все рецепты", "unlock_potions", "action"),
            ("Макс. апгрейды", "max_upgrades", "action"),
        ])

        # Читы
        row(top - 4 * (bh + gap_y) - 80.0, [
            (
                f"God Mode: {'ВКЛ' if self.admin_god_mode else 'ВЫКЛ'}",
                "toggle_god",
                "toggle_on" if self.admin_god_mode else "toggle_off",
            ),
            (
                f"Заморозка терпения: {'ВКЛ' if self.admin_freeze_patience else 'ВЫКЛ'}",
                "toggle_freeze",
                "toggle_on" if self.admin_freeze_patience else "toggle_off",
            ),
            (
                f"Без взрывов: {'ВКЛ' if self.admin_no_explosion else 'ВЫКЛ'}",
                "toggle_no_boom",
                "toggle_on" if self.admin_no_explosion else "toggle_off",
            ),
        ])

        # Действия
        row(top - 5 * (bh + gap_y) - 120.0, [
            ("Спавн клиента", "spawn_client", "action"),
            ("Спавн босса", "spawn_boss", "action"),
            ("Убить всех клиентов", "kill_all_clients", "action"),
        ])

        # Низ
        row(panel.bottom + 80.0, [
            ("СБРОСИТЬ СОХРАНЕНИЕ", "reset_save", "action"),
            ("Закрыть (F8)", "close", "action"),
        ])

        return buttons

    def _handle_admin_click(self, x: float, y: float):
        for rect, label, action, kind in self._admin_buttons():
            if not rect.contains(x, y):
                continue

            if action == "close":
                self.admin_open = False
                return
            elif action == "coins_100":
                self.wallet += 100
                self._set_message("[ADMIN] +100 монет", 2.5)
            elif action == "coins_1000":
                self.wallet += 1000
                self._set_message("[ADMIN] +1000 монет", 2.5)
            elif action == "coins_10000":
                self.wallet += 10000
                self._set_message("[ADMIN] +10000 монет", 2.5)
            elif action == "score_500":
                self.score += 500
                self._set_message("[ADMIN] +500 очков", 2.5)
            elif action == "score_5000":
                self.score += 5000
                self._set_message("[ADMIN] +5000 очков", 2.5)
            elif action == "life_plus":
                self.lives += 1
                self._set_message("[ADMIN] +1 жизнь", 2.5)
            elif action == "life_max":
                self.lives = self.max_lives()
                self._set_message("[ADMIN] Жизни восстановлены", 2.5)
            elif action == "clear_cauldron":
                self.cauldron.clear()
                self._set_message("[ADMIN] Котёл очищен", 2.5)
            elif action == "spawn_potion":
                self.cauldron.contents.clear()
                self.cauldron.ready_potion = self._rng.choice(POTION_DEFS)
                self._set_message("[ADMIN] Случайное зелье готово", 2.0)
            elif action == "unlock_ingredients":
                for ing in INGREDIENT_DEFS:
                    if ing.id not in self.save_data["ingredients"]:
                        self.save_data["ingredients"].append(ing.id)
                self._set_message("[ADMIN] Все ингредиенты открыты", 2.5)
            elif action == "unlock_potions":
                for potion in POTION_DEFS:
                    if potion.id not in self.save_data["potions"]:
                        self.save_data["potions"].append(potion.id)
                self._set_message("[ADMIN] Все рецепты открыты", 2.5)
            elif action == "max_upgrades":
                for u in UPGRADE_DEFS:
                    self.save_data["upgrades"][u.id] = u.max_level
                self.cauldron.capacity = self.capacity_level()
                self._set_message("[ADMIN] Все апгрейды максимальны", 2.5)
            elif action == "toggle_god":
                self.admin_god_mode = not self.admin_god_mode
                self._set_message(
                    f"[ADMIN] God Mode: {'ВКЛ' if self.admin_god_mode else 'ВЫКЛ'}", 2.0
                )
            elif action == "toggle_freeze":
                self.admin_freeze_patience = not self.admin_freeze_patience
                self._set_message(
                    f"[ADMIN] Заморозка терпения: {'ВКЛ' if self.admin_freeze_patience else 'ВЫКЛ'}",
                    2.0,
                )
            elif action == "toggle_no_boom":
                self.admin_no_explosion = not self.admin_no_explosion
                self._set_message(
                    f"[ADMIN] Без взрывов: {'ВКЛ' if self.admin_no_explosion else 'ВЫКЛ'}",
                    2.0,
                )
            elif action == "spawn_client":
                if self.state is GameState.PLAYING:
                    self._spawn_client(False)
                    self._set_message("[ADMIN] Клиент добавлен", 2.0)
                else:
                    self._set_message("[ADMIN] Начните игру", 2.0)
            elif action == "spawn_boss":
                if self.state is GameState.PLAYING:
                    self._spawn_client(True)
                    self._set_message("[ADMIN] Босс добавлен", 2.0)
                else:
                    self._set_message("[ADMIN] Начните игру", 2.0)
            elif action == "kill_all_clients":
                for client in self.clients:
                    if client.boss:
                        self.boss_active = False
                self.clients.clear()
                self._set_message("[ADMIN] Все клиенты удалены", 2.0)
            elif action == "reset_save":
                self.save_data = default_save()
                self.wallet = 0
                save_game(self.save_data)
                self._set_message("[ADMIN] Сохранение сброшено", 3.0)

            self.save_data["coins"] = int(self.wallet)
            return

    def _draw_admin_panel(self):
        view = self.frame
        draw_rect(
            view.center_x, view.center_y,
            view.width, view.height,
            with_alpha(ADMIN_BG, 180),
        )

        panel = self._admin_panel_rect()
        draw_rect(panel.center_x, panel.center_y, panel.width, panel.height, with_alpha(ADMIN_PANEL, 250))
        draw_outline(panel.center_x, panel.center_y, panel.width, panel.height, ADMIN_ACCENT, 3)

        draw_text("АДМИН-ПАНЕЛЬ", panel.center_x, panel.top - 40.0, ADMIN_ACCENT, 36.0, bold=True)
        draw_text("F8 — открыть/закрыть   |   ESC — закрыть", panel.center_x, panel.top - 78.0, MUTED_TEXT_COLOR, 16.0)

        panel_left = panel.left + 60.0
        top = panel.top - 130.0
        bh = 58.0
        gap_y = 16.0

        draw_text("РЕСУРСЫ", panel_left, top + 30.0, MUTED_TEXT_COLOR, 15.0, anchor_x="left", bold=True)
        draw_text(
            "РАЗБЛОКИРОВКА", panel_left,
            top - 3 * (bh + gap_y) - 10.0,
            MUTED_TEXT_COLOR, 15.0, anchor_x="left", bold=True,
        )
        draw_text(
            "ЧИТЫ (переключатели)", panel_left,
            top - 4 * (bh + gap_y) - 50.0,
            MUTED_TEXT_COLOR, 15.0, anchor_x="left", bold=True,
        )
        draw_text(
            "ДЕЙСТВИЯ", panel_left,
            top - 5 * (bh + gap_y) - 90.0,
            MUTED_TEXT_COLOR, 15.0, anchor_x="left", bold=True,
        )

        for rect, label, action, kind in self._admin_buttons():
            hover = rect.contains(self.mouse_x, self.mouse_y)

            if kind == "toggle_on":
                color = ADMIN_ON
            elif kind == "toggle_off":
                color = ADMIN_OFF
            elif action == "reset_save":
                color = (150, 60, 70)
            elif action == "close":
                color = (90, 70, 120)
            else:
                color = ADMIN_BTN_HOVER if hover else ADMIN_BTN

            draw_rect(rect.center_x, rect.center_y, rect.width, rect.height, color)
            if hover:
                draw_rect(
                    rect.center_x, rect.center_y, rect.width, rect.height,
                    with_alpha((255, 255, 255), 30),
                )

            outline = ADMIN_ACCENT if hover else (24, 20, 36)
            draw_outline(rect.center_x, rect.center_y, rect.width, rect.height, outline, 2 if hover else 1)

            font_size = 14.5 if len(label) > 22 else 16.0
            draw_text(label, rect.center_x, rect.center_y, TEXT_COLOR, font_size)
