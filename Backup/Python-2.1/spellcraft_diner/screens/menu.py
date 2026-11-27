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


class MenuDrawingMixin:
    def _draw_menu(self):
        view = self.frame
        t = self.game_time
        entr = ease_out_cubic(clamp(self.state_time / 0.45, 0.0, 1.0))

        # мягкое волшебное свечение за заголовком
        draw_glow(view.center_x, view.top - 175.0, 1080.0, 480.0,
                  (137, 91, 211), (92 + 12.0 * math.sin(t * 1.3)) * entr)

        # заголовок «выплывает» сверху
        title_y = view.top - 150.0 - (1.0 - entr) * 110.0
        draw_wavy_text("SPELLCRAFT", view.center_x, title_y, GOLD_COLOR, 88.0, t, 4.0)
        draw_wavy_text("DINER DELUXE", view.center_x, title_y - 88.0, TEXT_COLOR, 44.0, t + 1.0, 2.0)

        # маленькая плашка с версией
        pill_text = f"версия {GAME_VERSION}"
        draw_panel(view.center_x, title_y - 140.0, text_width(pill_text, 15.0) + 44.0, 32.0,
                   (40, 34, 62), (32, 28, 48), lw=1, radius=16.0, shadow=False)
        draw_text(pill_text, view.center_x, title_y - 140.0, with_alpha(MUTED_TEXT_COLOR, 210), 15.0)

        # парящие ингредиенты-руны рядом с заголовком
        float_glyphs = (
            (MOON, view.center_x - 350.0, title_y - 4.0),
            (STAR, view.center_x + 352.0, title_y - 96.0),
            (HONEY, view.center_x + 306.0, title_y + 40.0),
        )
        for i, (ing_id, gx, gy) in enumerate(float_glyphs):
            pulse = 130 + int(50.0 * (0.5 + 0.5 * math.sin(t * 1.8 + i * 2.1)))
            draw_ingredient_icon(ing_id, gx, gy + math.sin(t * 1.6 + i * 1.9) * 7.0, 0.9, PANEL_COLOR, alpha=pulse)

        for btn in self._menu_buttons():
            self._draw_button(btn, self.mouse_x, self.mouse_y, t)

        if self.menu_texture is None:
            self._draw_menu_decor(t)
        self._draw_ambient_particles()

        # плашки внизу: монеты и рекорд
        self._draw_chip(view.left + 26.0, view.bottom + 46.0, "coin", f"{int(self.disp_wallet)}", GOLD_COLOR, 22.0)
        best = int(self.save_data["best"].get(self.best_key, 0))
        best_text = f"{best}  ·  {self.mode.label}/{self.difficulty.label}"
        self._draw_chip(view.right - 26.0, view.bottom + 46.0, "star", f"Рекорд: {best_text}", TEXT_COLOR, 17.0,
                        anchor="right")
        draw_text("Enter — играть   ·   F11 — во весь экран", view.center_x, view.bottom + 30.0,
                  with_alpha(MUTED_TEXT_COLOR, 200), 15.0)

    def _draw_menu_decor(self, t: float):
        view = self.frame
        shelf_y = view.top - 545.0
        draw_glow(218.0, shelf_y + 40.0, 340.0, 280.0, (90, 70, 150), 80)
        draw_rect(218.0, shelf_y - 9.0, 330.0, 18.0, (96, 68, 50))
        draw_rect(218.0, shelf_y - 20.0, 346.0, 10.0, (62, 42, 32))
        draw_rect(93.0, shelf_y - 36.0, 12.0, 34.0, (62, 42, 32))
        draw_rect(343.0, shelf_y - 36.0, 12.0, 34.0, (62, 42, 32))
        shelf_potions = (POTION_BY_ID["fire"], POTION_BY_ID["moon_glow"], POTION_BY_ID["aurora_sky"])
        for i, potion in enumerate(shelf_potions):
            bx = 118.0 + i * 100.0
            bob = math.sin(t * 1.5 + i * 1.7) * 2.0
            draw_potion_bottle(bx, shelf_y + 26.0 + bob, potion, scale=0.6, time=t, glow=(i == 1))

        # котёл-декор справа
        mx0, my0 = MENU_CAULDRON
        draw_cauldron_shape(mx0, my0, MENU_CAULDRON_SCALE, lerp_color((120, 200, 255), (190, 140, 255), 0.5 + 0.5 * math.sin(t)),
                            t, active=True)

    def _draw_chip(self, cx: float, cy: float, icon: str, text: str, color=TEXT_COLOR,
                   size: float = 20.0, anchor: str = "left", bold: bool = True):
        """Маленькая «таблетка»-плашка с иконкой и текстом (для меню и HUD)."""
        tw = text_width(text, size, bold)
        w = tw + 66.0
        h = 48.0
        left = cx - w if anchor == "right" else cx
        x = left + w / 2.0
        draw_panel(x, cy, w, h, PANEL_COLOR, (30, 26, 46), lw=2, radius=22.0)
        icx = left + 27.0
        if icon == "coin":
            draw_coin(icx, cy, 11.0)
        else:
            draw_icon(icon, icx, cy, 20.0, color)
        draw_text(text, left + 46.0, cy, color, size, anchor_x="left", bold=bold)

    def _draw_button(self, btn: Button, mx: float, my: float, t: float):
        rect = btn.rect
        hover = btn.contains(mx, my)
        press = hover and self.mouse_down

        # Независимая от FPS интерполяция: кнопка мягко отвечает на курсор,
        # а после ухода мыши так же мягко возвращается в исходное состояние.
        key = f"{self.state.name}:{btn.action or btn.label}"
        anim = self._button_anim.setdefault(key, [0.0, 0.0])
        blend = 1.0 - math.exp(-min(0.05, max(1.0 / 240.0, self.dt)) * 16.0)
        anim[0] += ((1.0 if hover else 0.0) - anim[0]) * blend
        anim[1] += ((1.0 if press else 0.0) - anim[1]) * min(1.0, blend * 1.8)
        hover_amount = ease_out_cubic(anim[0])
        press_amount = ease_out_cubic(anim[1])

        k = 1.0 + 0.025 * hover_amount - 0.035 * press_amount
        w, h = rect.width * k, rect.height * k
        cx = rect.center_x
        cy = rect.center_y + 4.0 * hover_amount + 2.0 * press_amount
        r = min(16.0, h * 0.32)
        base = btn.color
        if not btn.enabled:
            base = DISABLED_PANEL_COLOR
        else:
            base = lerp_color(base, (255, 235, 190), 0.09 * hover_amount)
            if btn.active:
                base = lerp_color(base, (206, 162, 64), 0.45)
        lw = 3 if (hover_amount > 0.25 or btn.active) and btn.enabled else 2
        border = (30, 26, 44)
        if btn.enabled:
            border = lerp_color(base, (0, 0, 0), 0.45)
            border = lerp_color(border, GOLD_COLOR, max(0.9 * hover_amount, 0.75 if btn.active else 0.0))

        # Спокойное цветное свечение вместо бегающей белой полосы.
        if btn.enabled:
            pulse = 0.94 + 0.06 * math.sin(t * 2.4)
            active_glow = 12.0 if btn.active else 0.0
            glow_alpha = active_glow + 30.0 * hover_amount * pulse
            if glow_alpha > 0.5:
                glow_color = lerp_color(btn.color, GOLD_COLOR, 0.65)
                draw_round_rect(cx, cy, w + 18.0, h + 18.0,
                                with_alpha(glow_color, glow_alpha * 0.45), r + 9.0)
                draw_round_rect(cx, cy, w + 8.0, h + 8.0,
                                with_alpha(glow_color, glow_alpha), r + 4.0)

        draw_round_rect(cx, cy - (7.0 - 4.0 * press_amount), w, h,
                        with_alpha((0, 0, 0), 90 - 30 * press_amount), r + 2.0)
        draw_round_rect(cx, cy, w, h, border, r)
        fill_w, fill_h = w - 2.0 * lw, h - 2.0 * lw
        inner_r = max(1.0, r - lw)
        draw_round_rect(cx, cy, fill_w, fill_h, lerp_color(base, (0, 0, 0), 0.20), inner_r)
        dome_h = fill_h * 0.64
        draw_round_rect(cx, cy + (fill_h - dome_h) / 2.0, fill_w, dome_h, base, inner_r)

        # Неподвижный тёплый блик сохраняет объём и не отвлекает от текста.
        sheen_h = max(7.0, fill_h * 0.24)
        sheen_color = lerp_color(base, (255, 239, 199), 0.75)
        sheen_alpha = 10.0 + 8.0 * hover_amount if btn.enabled else 6.0
        draw_round_rect(cx, cy + (fill_h - sheen_h) / 2.0 - 2.0, fill_w - 12.0, sheen_h,
                        with_alpha(sheen_color, sheen_alpha), max(1.0, min(6.0, sheen_h / 2.0)))

        wide = rect.width >= 320.0
        use_badge = wide and btn.icon
        tx = cx
        anchor_x = "center"
        if use_badge:
            badge_scale = 1.0 + 0.08 * hover_amount - 0.04 * press_amount
            br = min(26.0, h * 0.34) * badge_scale
            bx = cx - w / 2.0 + br + 22.0 + 3.0 * hover_amount
            badge_color = lerp_color(base, GOLD_COLOR, 0.18 * hover_amount)
            draw_round_rect(bx, cy, br * 2.0, br * 2.0, lerp_color(badge_color, (0, 0, 0), 0.40), br)
            draw_round_rect(bx, cy, br * 2.0 - 4.0, br * 2.0 - 4.0,
                            lerp_color(badge_color, (0, 0, 0), 0.18), max(1.0, br - 2.0))
            icon_color = lerp_color(TEXT_COLOR, GOLD_COLOR, 0.35 * hover_amount)
            draw_icon(btn.icon, bx, cy, br * 1.15, icon_color if btn.enabled else MUTED_TEXT_COLOR)
            tx = bx + br + 16.0
            anchor_x = "left"
        text_color = lerp_color(TEXT_COLOR, (255, 244, 205), 0.35 * hover_amount) if btn.enabled else MUTED_TEXT_COLOR
        if btn.label:
            draw_text(btn.label, tx, cy + (9.0 if wide and btn.sub else 0.0), text_color, btn.font_size,
                      anchor_x=anchor_x, bold=True, shadow=True)
        if wide and btn.sub:
            draw_text(btn.sub, tx if use_badge else cx, cy - 18.0,
                      with_alpha(MUTED_TEXT_COLOR, 225) if btn.enabled else MUTED_TEXT_COLOR,
                      15.0, anchor_x=anchor_x if use_badge else "center")
        if hover_amount > 0.01 and btn.enabled and btn.action:
            arrow_x = cx + w / 2.0 - 35.0 + 5.0 * hover_amount
            arcade.draw_triangle_filled(arrow_x - 7.0, cy - 10.0, arrow_x - 7.0, cy + 10.0,
                                        arrow_x + 8.0, cy, with_alpha(GOLD_COLOR, 220 * hover_amount))

    def _draw_setup(self):
        view = self.frame
        t = self.game_time
        draw_text("Подготовка к смене", view.center_x, view.top - 110.0, GOLD_COLOR, 46.0, bold=True, shadow=True)
        mode_btns, diff_btns, start, back = self._setup_geometry()

        self._draw_section_label("Режим", view.center_x, view.top - 255.0)
        for btn in mode_btns:
            self._draw_button(btn, self.mouse_x, self.mouse_y, t)

        self._draw_section_label("Сложность", view.center_x, view.top - 465.0)
        for btn in diff_btns:
            self._draw_button(btn, self.mouse_x, self.mouse_y, t)

        self._draw_button(start, self.mouse_x, self.mouse_y, t)
        self._draw_button(back, self.mouse_x, self.mouse_y, t)
        draw_text("Enter — начать   ·   Esc — назад", view.center_x, view.bottom + 26.0,
                  with_alpha(MUTED_TEXT_COLOR, 200), 15.0)
        self._draw_ambient_particles()

    def _draw_section_label(self, text: str, cx: float, cy: float):
        w = text_width(text, 18.0, True) + 52.0
        draw_panel(cx, cy, w, 40.0, (46, 40, 70), (32, 28, 50), lw=1, radius=20.0, shadow=False)
        draw_text(text, cx, cy, with_alpha(TEXT_COLOR, 235), 18.0, bold=True)
