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


class PlayingDrawingMixin:
    def _draw_settings(self):
        view = self.frame
        t = self.game_time
        mx, my = self.mouse_x, self.mouse_y
        draw_text("Настройки", view.center_x, view.top - 60.0, GOLD_COLOR, 44.0, bold=True, shadow=True)
        draw_text("Всё сохраняется автоматически", view.center_x, view.top - 104.0,
                  with_alpha(MUTED_TEXT_COLOR, 200), 16.0)
        self._draw_button(self._back_button(self._book_back_rect()), mx, my, t)

        s = self.save_data["settings"]
        particle_names = ["Выкл", "Мало", "Много"]
        for card in self._settings_layout():
            # появление карточек: плавно поднимаются
            entr = ease_out_cubic(clamp(self.state_time / 0.45 - card["col"] * 0.15, 0.0, 1.0))
            dy = (1.0 - entr) * 60.0
            r = card["rect"]
            cx, cy = r.center_x, r.center_y + dy
            draw_panel(cx, cy, r.width, r.height, (42, 36, 62), (24, 20, 38), lw=2, radius=20.0)
            draw_text(card["title"], r.left + 30.0, r.top + dy - 36.0, with_alpha(GOLD_COLOR, 235), 20.0,
                      anchor_x="left", bold=True)
            draw_rect(cx, r.top + dy - 60.0, r.width - 60.0, 2.0, with_alpha((150, 130, 200), 55))

            for key, label, kind, rect in card["rows"]:
                row_hover = rect.contains(mx, my)
                ry = rect.center_y + dy
                rx = rect.center_x
                if key == "reset" and self.confirm_reset:
                    rx += math.sin(t * 22.0) * 2.0
                    border = lerp_color(BAD_COLOR, (40, 20, 28), 0.3 + 0.3 * math.sin(t * 8.0))
                else:
                    border = GOLD_COLOR if row_hover else (32, 28, 50)
                draw_panel(rx, ry, rect.width, rect.height, (54, 47, 82) if row_hover else PANEL_LIGHT,
                           border, lw=2 if row_hover else 1, shadow=False)
                draw_text(label, rect.left + 26.0, ry, TEXT_COLOR, 20.0, anchor_x="left", bold=True,
                          shadow=bool(row_hover))

                if kind == "slider":
                    val = float(s.get(key, DEFAULT_SETTINGS[key]))
                    tl = self._slider_track_left(rect)
                    draw_round_rect(tl + self.SETTINGS_SLIDER_W / 2.0, ry, self.SETTINGS_SLIDER_W, 14.0,
                                    (26, 23, 40), 7.0)
                    fill_w = self.SETTINGS_SLIDER_W * val
                    if fill_w > 3.0:
                        draw_round_rect(tl + fill_w / 2.0, ry, fill_w, 14.0,
                                        lerp_color(GOLD_DARK, GOLD_COLOR, 0.4 + 0.6 * val), 7.0)
                    kx = tl + self.SETTINGS_SLIDER_W * val
                    if row_hover and self.slider_drag != key:
                        arcade.draw_circle_filled(kx, ry, 21.0 + 3.0 * math.sin(t * 5.0), with_alpha(GOLD_COLOR, 46))
                    arcade.draw_circle_filled(kx, ry + 2.0, 15.0, with_alpha((0, 0, 0), 80))
                    arcade.draw_circle_filled(kx, ry, 16.0, (28, 24, 42))
                    arcade.draw_circle_filled(kx, ry, 12.0, TEXT_COLOR)
                    draw_text(f"{int(round(val * 100))}%", rect.right - 24.0, ry, GOLD_COLOR, 20.0,
                              anchor_x="right", bold=True)

                elif kind == "toggle":
                    on = bool(s.get(key, False))
                    swx = rect.right - 66.0
                    if on:
                        draw_round_rect(swx, ry, 108.0, 52.0, with_alpha(ADMIN_ON, 40), 27.0)
                    draw_round_rect(swx, ry, 100.0, 44.0, ADMIN_ON if on else (74, 68, 96), 22.0)
                    kx = swx + (25.0 if on else -25.0)
                    arcade.draw_circle_filled(kx, ry - 2.0, 18.0, with_alpha((0, 0, 0), 70))
                    arcade.draw_circle_filled(kx, ry, 16.0, TEXT_COLOR)
                    txt_x = swx - 27.0 if on else swx + 27.0
                    draw_text("ВКЛ" if on else "ВЫКЛ", txt_x, ry, with_alpha((24, 22, 36), 220), 12.0, bold=True)

                elif kind == "cycle":
                    value = (particle_names[int(s.get("particles", 2))] if key == "particles"
                             else self.screen_mode_label)
                    left_a, right_a = self._cycle_arrows(rect)
                    for ar, arrow in ((left_a, "left"), (right_a, "right")):
                        ah = ar.contains(mx, my)
                        draw_round_rect(ar.center_x, ry, ar.width, ar.height,
                                        (78, 68, 110) if ah else (58, 52, 84), 12.0)
                        shift = 4.0 if ah else 0.0
                        if arrow == "left":
                            arcade.draw_triangle_filled(ar.center_x - 10.0 - shift, ry,
                                                        ar.center_x + 8.0, ry - 9.0,
                                                        ar.center_x + 8.0, ry + 9.0, with_alpha(TEXT_COLOR, 240))
                        else:
                            arcade.draw_triangle_filled(ar.center_x + 10.0 + shift, ry,
                                                        ar.center_x - 8.0, ry - 9.0,
                                                        ar.center_x - 8.0, ry + 9.0, with_alpha(TEXT_COLOR, 240))
                    draw_text(value, rect.right - 195.0, ry, GOLD_COLOR, 18.0, bold=True)

                else:
                    if key == "test_sound":
                        vtxt, vcol = "Пуск", GOLD_COLOR
                        draw_icon("sound", rect.right - 96.0, ry, 20.0, with_alpha(GOLD_COLOR, 220))
                    elif key == "reset_settings":
                        vtxt, vcol = "Вернуть", GOLD_COLOR
                    elif key == "reset":
                        if self.confirm_reset:
                            vtxt = f"Точно стереть! ({int(self.reset_confirm_left + 0.99)})"
                            vcol = lerp_color(BAD_COLOR, (255, 170, 170), 0.3 + 0.3 * math.sin(t * 10.0))
                        else:
                            vtxt, vcol = "Стереть", BAD_COLOR
                    else:
                        vtxt, vcol = "", TEXT_COLOR
                    draw_text(vtxt, rect.right - 26.0, ry, vcol, 19.0, anchor_x="right", bold=True)

        draw_text("Esc — вернуться назад", view.center_x, view.bottom + 26.0, with_alpha(MUTED_TEXT_COLOR, 200), 15.0)
        self._draw_ambient_particles()
        self._draw_message(view.bottom + 60.0)

    def _draw_help(self):
        view = self.frame
        t = self.game_time
        draw_text("Как играть", view.center_x, view.top - 60.0, GOLD_COLOR, 44.0, bold=True, shadow=True)
        self._draw_button(self._back_button(self._help_back_rect()), self.mouse_x, self.mouse_y, t)
        blocks = [
            ("Цель", "Клиенты приходят за зельями. Сварите нужный рецепт и отдайте его клиенту.", "star"),
            ("Варка", "Кликайте по ингредиентам (1-9, 0, Q, W, E), затем «Сварить» (B). Ошибка — взрыв.", "gear"),
            ("Выдача", "Заберите готовое зелье справа и перетащите его на клиента (или кликните дважды).", "play"),
            ("Терпение", "Полоска над клиентом. Быстрая выдача даёт чаевые. Ушедший клиент — потеря жизни.", "hourglass"),
            ("Комбо", "Серия правильных выдач увеличивает награду. Каждые 5 комбо — бонус.", "coin"),
            ("Управление", "1-9, 0, Q/W/E ингредиенты · B сварить · R котёл · Пробел умение · P/Esc пауза", "help"),
        ]
        for i, (title, body, icon) in enumerate(blocks):
            entr = ease_out_cubic(clamp(self.state_time / 0.4 - i * 0.05, 0.0, 1.0))
            dy = (1.0 - entr) * 44.0
            y = view.top - 190.0 - i * 120.0 + dy
            draw_panel(view.center_x, y, 1200.0, 100.0, PANEL_LIGHT, (24, 20, 38), lw=2, radius=18.0)
            br = 22.0
            draw_round_rect(view.center_x - 566.0, y, br * 2.0, br * 2.0, lerp_color(PANEL_COLOR, GOLD_DARK, 0.25), br * 0.45)
            if icon == "hourglass":
                draw_hourglass(view.center_x - 566.0, y, 24.0, ICE_COLOR, fill=0.7)
            elif icon == "coin":
                draw_coin(view.center_x - 566.0, y, 13.0)
            else:
                draw_icon(icon, view.center_x - 566.0, y, 20.0, GOLD_COLOR)
            draw_text(title, view.center_x - 510.0, y + 20.0, GOLD_COLOR, 24.0, anchor_x="left", bold=True)
            draw_text(body, view.center_x - 510.0, y - 18.0, TEXT_COLOR, 18.0, anchor_x="left")
        self._draw_ambient_particles()

    def _draw_game_scene(self):
        view = self.frame
        t = self.elapsed
        quality = self.particles.quality
        frozen = self.freeze_timer > 0.0
        # Передний план получает тёплый свет, пока рабочая поверхность остаётся читаемой.
        draw_rect(view.center_x, 110.0, view.width, 220.0, (43, 31, 29))
        draw_glow(870.0, 162.0, view.width * 1.14, 370.0, (147, 81, 60), 93)
        draw_rect(view.center_x, 234.0, view.width, 20.0, (63, 43, 43))
        boards = []
        joints = []
        for i in range(6):
            yy = 12.0 + i * 37.0
            boards.extend(((view.left, yy), (view.right, yy)))
            for j in range(7):
                xx = view.left + ((i * 173.0 + j * 311.0) % view.width)
                joints.extend(((xx, yy + 1.0), (xx, yy + 35.0)))
        arcade.draw_lines(boards, with_alpha((116, 77, 51), 70), 2)
        arcade.draw_lines(joints, with_alpha((19, 15, 19), 80), 3)
        draw_rect(view.center_x, 220.0, view.width, 10.0, (112, 76, 52))
        draw_rect(view.center_x, 225.0, view.width, 3.0, with_alpha((232, 170, 100), 80))
        draw_rect(view.center_x, 698.0, view.width, 7.0, with_alpha((25, 18, 32), 115))
        draw_rect(view.center_x, 702.0, view.width, 2.0, with_alpha((171, 122, 102), 80))
        for slot in self.client_slots:
            arcade.draw_ellipse_filled(slot.center_x, slot.bottom - 10.0, slot.width * 0.85, 22.0,
                                       with_alpha((0, 0, 0), 45))
            arcade.draw_ellipse_outline(slot.center_x, slot.bottom - 8.0, slot.width * 0.72, 18.0,
                                        with_alpha(MAGIC_COLOR, 25), 2)

        for client in self.clients:
            client.draw(self.mouse_x, self.mouse_y, self.carried_potion is not None, t,
                        hints=bool(self.setting("hints")), frozen=frozen)

        self.cauldron.draw(t, quality)
        self.camera.position = (0.0, 0.0)
        self.camera.use()
        for index, button in enumerate(self.ingredient_buttons, start=1):
            button.draw(self.owned_ingredient(button.ing.id), not self.cauldron.busy, index, t)
        self._draw_hud()
        self._draw_kitchen_buttons()
        self._draw_potion_panel()

        for item in self.flying:
            item.draw(quality)

        self._draw_ambient_particles()
        if self.carried_potion is not None:
            x, y = self.carry_pos
            lift = ease_out_cubic(self.carry_age / 0.19)
            bob = math.sin(t * 6.0) * 3.0
            y += 11.0 * lift + bob
            draw_glow(x, y, 155.0, 140.0, self.carried_potion.color, 168)
            draw_potion_bottle(x, y, self.carried_potion, scale=0.82 + lift * 0.16, time=t)

        for f in self.floaters:
            f.draw()
        self._draw_banner()
        self._draw_message(375.0)

    def _draw_kitchen_buttons(self):
        t = self.game_time
        mx, my = self.mouse_x, self.mouse_y
        self.brew_button.enabled = not self.cauldron.busy
        self._draw_button(self.brew_button, mx, my, t)
        self._draw_button(self.reset_button, mx, my, t)

        skill = self.skill_rect
        lvl = self.skill_level
        ready = lvl > 0 and self.skill_cd <= 0.0 and self.freeze_timer <= 0.0
        base = (60, 110, 150) if ready else (46, 44, 64)
        draw_panel(skill.center_x, skill.center_y, skill.width, skill.height, base,
                   ICE_COLOR if ready else (22, 19, 34), lw=2)
        draw_hourglass(skill.center_x - 36.0, skill.center_y, 30.0, ICE_COLOR if lvl else MUTED_TEXT_COLOR,
                       fill=(1.0 - self.skill_cd / max(0.01, self.skill_cd_max)) if lvl else 0.0)
        if lvl > 0 and self.skill_cd > 0.0:
            draw_text(f"{self.skill_cd:0.0f}", skill.center_x + 22.0, skill.center_y, TEXT_COLOR, 20.0, bold=True)
        else:
            draw_text("Пробел" if lvl else "Закрыто", skill.center_x + 22.0, skill.center_y, TEXT_COLOR, 15.0, bold=True)

        self._draw_button(self.pause_button, mx, my, t)

    def _draw_potion_panel(self):
        pr = self.potion_rect
        t = self.elapsed
        ready = self.cauldron.ready_potion
        if ready is not None:
            hover = pr.contains(self.mouse_x, self.mouse_y)
            age = self.cauldron.ready_age
            rise = ease_out_cubic(age / 0.34)
            pop = ease_out_back(age / 0.44)
            border = lerp_color(ready.color, GOLD_COLOR, 0.68 if hover else 0.20)
            draw_glow(pr.center_x, pr.center_y, pr.width * 2.0, pr.height * 1.62, ready.color,
                      89 + 77 * (1.0 - rise))
            draw_panel(pr.center_x, pr.center_y, pr.width, pr.height, lerp_color(PANEL_COLOR, ready.color, 0.14),
                       border, lw=2, radius=20.0)
            draw_text("Готово", pr.center_x, pr.top - 22.0, GOLD_COLOR, 16.0, bold=True)
            cy = pr.center_y - 8.0 - 27.0 * (1.0 - rise) + math.sin(t * 3.2) * 3.5 * rise
            draw_glow(pr.center_x, cy, 154.0, 141.0, ready.color, 140 + 50 * (1.0 - rise))
            draw_potion_bottle(pr.center_x, cy, ready, scale=0.57 + 0.52 * pop,
                               alpha=int(150 + 105 * rise), time=t)
            draw_text(ready.short, pr.center_x, pr.bottom + 18.0, TEXT_COLOR, 16.0, bold=True)
        else:
            draw_panel(pr.center_x, pr.center_y, pr.width, pr.height, (39, 33, 53), (83, 64, 90), lw=2, radius=20.0)
            draw_text("Готово", pr.center_x, pr.top - 22.0, MUTED_TEXT_COLOR, 16.0, bold=True)
            draw_potion_bottle(pr.center_x, pr.center_y - 6.0, None, scale=0.85)
            draw_text("пусто", pr.center_x, pr.bottom + 18.0, MUTED_TEXT_COLOR, 14.0)

    def _draw_hud(self):
        view = self.frame
        t = self.game_time
        top = view.top
        draw_panel(view.center_x, top - 34.0, view.width - 32.0, 55.0,
                   (30, 25, 44), (103, 76, 99), alpha=232, lw=1, radius=18.0, shadow=False)
        # жизни (сердца)
        lives_total = self.max_lives()
        if self.mode is GameMode.ZEN:
            draw_text("∞ Дзен", 110.0, top - 35.0, GOOD_COLOR, 20.0, anchor_x="left", bold=True)
        else:
            for i in range(min(lives_total, 8)):
                alive = i < self.lives
                beat = 1.0 + (0.12 * math.sin(t * 5.0) if alive and self.lives == 1 else 0.0)
                draw_heart(45.0 + i * 38.0, top - 35.0, 30.0 * beat, BAD_COLOR if alive else (70, 60, 80))
        if self.shields > 0:
            draw_shield(45.0 + 8 * 38.0 + 10.0, top - 35.0, 26.0, (140, 200, 255))
            draw_text(f"x{self.shields}", 45.0 + 8 * 38.0 + 36.0, top - 35.0, (140, 200, 255), 18.0, anchor_x="left", bold=True)

        # очки и монеты (очки прижаты справа к монете — чтобы не наезжали)
        score_scale = 1.0 + 0.25 * self.score_bump
        draw_text(f"Очки: {int(self.disp_score)}", COIN_HUD_POS_X - 44.0, top - 35.0, TEXT_COLOR,
                  26.0 * score_scale, anchor_x="right", bold=True)
        wallet_scale = 1.0 + 0.2 * self.wallet_bump
        draw_coin(COIN_HUD_POS_X - 16.0, top - 35.0, 13.0)
        draw_text(f"{int(self.disp_wallet)}", COIN_HUD_POS_X + 2.0, top - 35.0, GOLD_COLOR, 26.0 * wallet_scale, anchor_x="left", bold=True)

        # комбо
        if self.combo > 1:
            k = min(1.0, self.combo_timer / 7.0)
            draw_text(f"Комбо x{self.combo}", view.center_x + 180.0, top - 35.0,
                      lerp_color(MUTED_TEXT_COLOR, GOOD_COLOR, k), 22.0, anchor_x="left", bold=True)
        mode_text = f"{self.mode.label} · {self.difficulty.label}"
        draw_text(mode_text, self.pause_button.rect.left - 24.0, top - 35.0,
                  MUTED_TEXT_COLOR, 16.0, anchor_x="right")

        # ошибка от клиента на краю — полоска босса
        boss = next((c for c in self.clients if c.boss), None)
        if boss is not None:
            draw_text("БОСС", view.center_x, top - 84.0, (230, 130, 200), 18.0, bold=True)
            draw_rect(view.center_x, top - 104.0, 360.0, 10.0, (30, 22, 40))
            draw_rect(view.center_x - 180.0 + 360.0 * boss.patience_ratio / 2.0, top - 104.0,
                      360.0 * boss.patience_ratio, 10.0, (230, 90, 170))

        # Статус остаётся над ингредиентами и не пересекается с кнопкой.
        busy = self.cauldron.busy
        draw_text("Варится…" if busy else "Котёл", self.cauldron.x, self.cauldron.y + 134.0,
                  GOLD_COLOR if busy else MUTED_TEXT_COLOR, 16.0, bold=True, shadow=True)

    def _draw_pause_overlay(self):
        view = self.frame
        appear = ease_out_cubic(self.state_time / 0.23)
        draw_rect(view.center_x, view.center_y, view.width, view.height, with_alpha((8, 6, 14), 182 * appear))
        draw_glow(view.center_x, view.center_y + 40.0, 970.0, 690.0, MAGIC_COLOR, 92 * appear)
        draw_panel(view.center_x, view.center_y + 40.0, 620.0, 380.0, PANEL_LIGHT, GOLD_COLOR, lw=3)
        draw_text("Пауза", view.center_x, view.center_y + 150.0, GOLD_COLOR, 48.0, bold=True, shadow=True)
        draw_text(f"Очки: {int(self.score)}   Монеты: {int(self.wallet)}", view.center_x, view.center_y + 92.0, TEXT_COLOR, 20.0)
        for btn in self._pause_buttons():
            self._draw_button(btn, self.mouse_x, self.mouse_y, self.game_time)

    def _draw_game_over(self):
        view = self.frame
        t = self.game_time
        draw_rect(view.center_x, view.center_y, view.width, view.height, with_alpha((10, 6, 18), 200))
        title = "Смена окончена" if self.mode is not GameMode.ZEN else "Конец дзена"
        draw_wavy_text(title, view.center_x, view.center_y + 230.0, GOLD_COLOR, 56.0, t, 6.0)
        draw_panel(view.center_x, view.center_y + 20.0, 760.0, 320.0, PANEL_LIGHT, (22, 19, 34), lw=2)
        stats = [
            ("Очки", int(self.score)),
            ("Монеты за смену", int(self.run_stats["coins"])),
            ("Клиентов обслужено", int(self.run_stats["served"])),
            ("Лучшее комбо", int(self.run_stats["best_combo"])),
        ]
        for i, (label, value) in enumerate(stats):
            y = view.center_y + 110.0 - i * 56.0
            draw_text(label, view.center_x - 250.0, y, MUTED_TEXT_COLOR, 22.0, anchor_x="left")
            draw_text(str(value), view.center_x + 250.0, y, GOLD_COLOR, 26.0, anchor_x="right", bold=True)
        if self.new_record:
            draw_wavy_text("НОВЫЙ РЕКОРД!", view.center_x, view.center_y - 160.0, GOOD_COLOR, 30.0, t * 1.2, 5.0)
        for btn in self._game_over_buttons():
            self._draw_button(btn, self.mouse_x, self.mouse_y, t)

    def on_draw(self):
        self.clear()
        self.camera.position = (0.0, 0.0)
        self.camera.use()

        game_bg = self.state in (GameState.PLAYING, GameState.PAUSE, GameState.GAME_OVER)
        self._draw_background(game=game_bg)

        if self.state is GameState.MENU:
            self._draw_menu()
        elif self.state is GameState.SETUP:
            self._draw_setup()
        elif self.state is GameState.SHOP:
            self._draw_shop()
        elif self.state is GameState.BOOK:
            self._draw_book()
        elif self.state is GameState.SETTINGS:
            self._draw_settings()
        elif self.state is GameState.HELP:
            self._draw_help()
        else:
            if self.state is GameState.PLAYING and bool(self.setting("shake")) and self.trauma > 0.01:
                amplitude = self.trauma ** 2 * 27.0
                t = self.game_time
                self.camera.position = (math.sin(t * 47.0) * amplitude, math.sin(t * 35.0 + 1.6) * amplitude * 0.65)
                self.camera.use()
            self._draw_game_scene()
            if self.state is GameState.PAUSE:
                self._draw_pause_overlay()
            elif self.state is GameState.GAME_OVER:
                self._draw_game_over()

        self._draw_vignette()
        self._draw_flash()

        if self.admin_open:
            self._draw_admin_panel()

        if bool(self.setting("show_fps")) and not self.admin_open:
            color = GOOD_COLOR if self.fps >= 55.0 else GOLD_COLOR if self.fps >= 30.0 else BAD_COLOR
            draw_text(f"{self.fps:.0f} FPS", self.frame.right - 22.0, self.frame.bottom + 16.0,
                      with_alpha(color, 210), 15.0, anchor_x="right", bold=True)
