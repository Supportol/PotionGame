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


class CommonDrawingMixin:
    def on_resize(self, width: int, height: int):
        self._sync_viewport(width, height)

    def _help_back_rect(self) -> Rect:
        return Rect(self.frame.left + 120.0, self.frame.top - 60.0, 200.0, 50.0)

    def _draw_background(self, game: bool):
        view = self.frame
        if not game and self.menu_texture is not None:
            tex = self.menu_texture
            s = max(view.width / tex.width, view.height / tex.height) * 1.035
            drift = 11.0 * math.sin(self.game_time * 0.26)
            arcade.draw_texture_rect(tex, xywh(view.center_x + drift, view.center_y, tex.width * s, tex.height * s))
            shade = 42 if self.state is GameState.MENU else 122
            draw_rect(view.center_x, view.center_y, view.width, view.height, with_alpha((10, 8, 18), shade))
            return
        top = (48, 34, 68) if game else (34, 28, 58)
        draw_vertical_gradient(view.center_x, view.center_y, view.width, view.height, top, (23, 18, 32))
        # мягкое свечение сверху
        draw_glow(view.center_x, view.top - 205.0, view.width * 1.05, view.height * 0.95, (114, 72, 164), 74)
        # звёзды-мерцалки
        for i in range(40):
            sx = view.left + ((i * 397.0) % view.width)
            sy = view.bottom + ((i * 233.0) % view.height)
            a = 60 + 60 * math.sin(self.game_time * 1.6 + i)
            arcade.draw_circle_filled(sx, sy, 1.6 + (i % 3) * 0.4, with_alpha((230, 225, 255), a))
        if game:
            self._draw_tavern_background()

    def _draw_tavern_background(self):
        """Глубокая сцена таверны: окно, полки, свечи и панели стен."""
        view, t = self.frame, self.game_time
        # Вертикальные деревянные панели и тёплая подсветка по краям.
        seams = [point for i in range(13) for point in (
            (view.left + i * view.width / 12.0, view.bottom),
            (view.left + i * view.width / 12.0, view.top),
        )]
        arcade.draw_lines(seams, with_alpha((9, 7, 18), 36), 3)
        draw_glow(view.left + 170.0, view.top - 262.0, 940.0, 1240.0, (84, 153, 226), 116)
        draw_glow(view.right - 220.0, view.top - 255.0, 980.0, 1110.0, (228, 137, 77), 95)

        # Латунная розетка в центре стены под мягким лунным светом.
        rx, ry = view.center_x, view.top - 237.0
        brass = (216, 160, 108)
        draw_glow(rx, ry, 350.0, 335.0, MAGIC_COLOR, 34 + 11 * math.sin(t * 0.86))
        arcade.draw_circle_outline(rx, ry, 104.0, with_alpha(brass, 50), 2)
        arcade.draw_circle_outline(rx, ry, 82.0, with_alpha(brass, 32), 1)
        points = [(rx + math.cos(i * math.pi / 4.0) * (76.0 if i % 2 == 0 else 35.0),
                   ry + math.sin(i * math.pi / 4.0) * (76.0 if i % 2 == 0 else 35.0)) for i in range(8)]
        arcade.draw_line_strip(points + [points[0]], with_alpha(brass, 58), 1.6)
        arcade.draw_circle_filled(rx, ry, 6.0, with_alpha(GOLD_COLOR, 70 + math.sin(t) * 18))

        # Арочное окно с луной и медленно плывущими облаками.
        wx, wy = view.left + 175.0, view.top - 250.0
        draw_round_rect(wx, wy, 220.0, 290.0, (24, 22, 42), 100.0)
        draw_round_rect(wx, wy, 198.0, 268.0, (26, 42, 72), 90.0)
        arcade.draw_circle_filled(wx + 42.0, wy + 66.0, 42.0, (236, 231, 194))
        arcade.draw_circle_filled(wx + 57.0, wy + 77.0, 38.0, (35, 49, 78))
        for i in range(14):
            sx = wx - 80.0 + (i * 47) % 165
            sy = wy - 100.0 + (i * 61) % 205
            arcade.draw_circle_filled(sx, sy, 1.5 + i % 2, with_alpha((220, 234, 255), 110 + i % 3 * 35))
        cloud_x = wx + math.sin(t * 0.25) * 29.0
        draw_glow(cloud_x, wy - 43.0, 135.0, 31.0, (128, 151, 192), 60)
        draw_rect(wx, wy, 8.0, 260.0, (66, 53, 62))
        draw_rect(wx, wy - 10.0, 194.0, 8.0, (66, 53, 62))
        draw_round_rect(wx, wy - 145.0, 246.0, 18.0, (84, 59, 47), 6.0)

        # Полка с книгами и светящимися флаконами на противоположной стене.
        sx, sy = view.right - 235.0, view.top - 240.0
        draw_rect(sx, sy - 72.0, 330.0, 18.0, (92, 61, 45))
        draw_rect(sx, sy - 82.0, 346.0, 8.0, (50, 35, 34))
        for i in range(5):
            bx = sx - 120.0 + i * 58.0
            if i % 2 == 0:
                potion = POTION_DEFS[(i * 7 + 3) % len(POTION_DEFS)]
                draw_potion_bottle(bx, sy - 28.0 + math.sin(t * 1.4 + i) * 2.0,
                                   potion, scale=0.48, time=t, glow=True)
            else:
                for j in range(3):
                    draw_rect(bx + j * 10.0, sy - 31.0, 8.0, 65.0 - j * 8.0,
                              ((102, 65, 92), (62, 92, 103), (124, 84, 54))[j], -4 + j * 3)

        # Свечи: пламя и ореол не синхронизированы, поэтому сцена «дышит».
        for i, (cx, cy) in enumerate(((view.left + 410.0, view.top - 155.0),
                                      (view.right - 470.0, view.top - 145.0))):
            flick = math.sin(t * 9.0 + i * 2.7)
            draw_glow(cx, cy + 33.0, 238.0, 250.0, (255, 168, 75), 104 + flick * 9.0)
            draw_rect(cx, cy, 15.0, 48.0, (210, 190, 151))
            draw_rect(cx - 3.0, cy + 8.0, 4.0, 23.0, (238, 220, 180))
            arcade.draw_triangle_filled(cx - 6.0, cy + 25.0, cx + 6.0, cy + 25.0,
                                        cx + flick * 2.0, cy + 48.0 + flick * 3.0, (255, 184, 74))
            arcade.draw_circle_filled(cx, cy + 30.0, 4.0, (255, 239, 167))

        # Пылинки в лучах света — детерминированные, без нагрузки на частицы.
        for i in range(24):
            dx = view.left + ((i * 271.0 + t * (4.0 + i % 3)) % view.width)
            dy = 250.0 + (i * 137.0) % 650.0 + math.sin(t * 0.4 + i) * 28.0
            alpha = (24 + (i % 4) * 14) * (0.6 + 0.4 * math.sin(t * 0.9 + i))
            arcade.draw_circle_filled(dx, dy, 1.0 + (i % 3) * 0.5,
                                      with_alpha((244, 214, 164), alpha))

    def _draw_ambient_particles(self):
        self.particles.draw()

    def _draw_message(self, y: float = 375.0):
        if self.message and self.message_timer > 0.0:
            alpha = 255.0 * min(1.0, self.message_timer / 0.6)
            w = min(1200.0, max(300.0, text_width(self.message, 22.0) + 60.0))
            draw_panel(self.frame.center_x, y, w, 46.0, (30, 25, 48), None, alpha=alpha * 0.9, shadow=False)
            draw_text(self.message, self.frame.center_x, y, with_alpha(TEXT_COLOR, alpha), 22.0)

    def _draw_banner(self):
        if self.banner is None:
            return
        text, color, timer, total = self.banner
        age = total - timer
        appear = ease_out_back(age / 0.35)
        fade = clamp(timer / 0.5, 0.0, 1.0)
        y = self.frame.center_y + 220.0
        scale = max(0.2, appear)
        size = 64.0 * scale
        draw_rect(self.frame.center_x, y, self.frame.width, 130.0, with_alpha((10, 8, 18), 150 * fade * clamp(age / 0.2, 0, 1)))
        draw_wavy_text(text, self.frame.center_x, y, with_alpha(color, 255 * fade), size, self.game_time, 8.0)

    def _draw_flash(self):
        if self.flash > 0.0:
            draw_rect(self.frame.center_x, self.frame.center_y, self.frame.width, self.frame.height,
                      with_alpha(self.flash_color, 180 * clamp(self.flash, 0.0, 1.0)))
        if self.fade > 0.0:
            draw_rect(self.frame.center_x, self.frame.center_y, self.frame.width, self.frame.height,
                      with_alpha((8, 6, 14), 255 * self.fade ** 1.5))

    def _draw_vignette(self):
        view = self.frame
        for i in range(6):
            a = 30 - i * 4
            draw_outline(view.center_x, view.center_y, view.width - i * 40, view.height - i * 40, with_alpha((0, 0, 0), a), 20)
