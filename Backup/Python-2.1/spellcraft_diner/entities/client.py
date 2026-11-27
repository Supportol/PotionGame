from __future__ import annotations
import math
import random
from dataclasses import dataclass, field
import arcade
from ..constants import *
from ..ui.widgets import Rect
from ..core.enums import *
from ..core.assets import *
from ..data.potions import *
from ..graphics.math_utils import *
from ..graphics.drawing import *
from ..graphics.icons import *


THANKS = ("Спасибо! Было вкусно!", "Великолепно!", "То, что нужно!", "Ммм, магия!", "Вы волшебник!")


@dataclass(slots=True)
class Client:
    uid: int
    species: Species
    desired_potion: PotionDef
    rect: Rect
    slot_index: int
    max_patience: float
    patience: float
    boss: bool = False
    golden: bool = False
    served_potion: PotionDef | None = None
    leave_timer: float = 0.0
    served_age: float = 0.0
    bob_seed: float = 0.0
    age: float = 0.0
    thanks: str = THANKS[0]
    gaze: tuple = (0.0, 0.0)
    queue: list = field(default_factory=list)       # оставшиеся зелья босса
    orders_all: list = field(default_factory=list)  # все зелья заказа (для полоски)
    total: int = 1
    sprite: arcade.Texture | None = None
    sprite_name: str = ""
    target_highlight: float = 0.0

    def update(self, dt: float, frozen: bool = False, targeted: bool = False):
        self.age += dt
        target = targeted and self.served_potion is None
        self.target_highlight = lerp(self.target_highlight, float(target), 1.0 - math.exp(-18.0 * dt))
        if self.served_potion is not None:
            self.leave_timer = max(0.0, self.leave_timer - dt)
            self.served_age += dt
        elif not frozen:
            self.patience = max(0.0, self.patience - dt)

    @property
    def expired(self) -> bool:
        return self.served_potion is None and self.patience <= 0.0

    @property
    def leaving(self) -> bool:
        return self.served_potion is not None and self.leave_timer <= 0.0

    @property
    def patience_ratio(self) -> float:
        if self.max_patience <= 0.0:
            return 0.0
        return clamp(self.patience / self.max_patience, 0.0, 1.0)

    def draw(self, mouse_x: float, mouse_y: float, carrying: bool, time: float,
             hints: bool = False, frozen: bool = False):
        rect = self.rect
        pop = ease_out_back(self.age / 0.5)
        fade = 1.0
        if self.served_potion is not None:
            fade = clamp(self.leave_timer / 0.35, 0.0, 1.0)
        a = 255.0 * fade
        ratio = self.patience_ratio
        danger = self.served_potion is None and ratio < 0.25
        dx = math.sin(time * 38.0 + self.bob_seed) * 2.0 if danger and not frozen else 0.0
        dy = (1.0 - pop) * -70.0
        if self.served_potion is not None:
            reaction = clamp(self.served_age / 0.44, 0.0, 1.0)
            dy += math.sin(reaction * math.pi) * 16.0 * (1.0 - reaction)
            dy += (1.0 - fade) ** 2 * 31.0
        cx = rect.center_x + dx
        cy = rect.center_y + dy
        hover = carrying and self.served_potion is None and rect.contains(mouse_x, mouse_y)
        highlight = self.target_highlight

        card_color = lerp_color((47, 40, 65), (77, 60, 99), highlight)
        outline = lerp_color((88, 72, 119), GOLD_COLOR, highlight)
        if self.boss:
            card_color = lerp_color(BOSS_COLOR, (113, 62, 121), highlight)
            outline = lerp_color((190, 110, 200), GOLD_COLOR, highlight)
        elif self.golden:
            card_color = lerp_color((78, 64, 54), (107, 85, 56), highlight)
            outline = GOLD_COLOR
        if danger:
            outline = lerp_color(outline, BAD_COLOR, 0.5 + 0.5 * math.sin(time * 9.0))
        if frozen and self.served_potion is None:
            outline = ICE_COLOR

        if highlight > 0.01:
            draw_glow(cx, cy, rect.width * 1.83, rect.height * 1.80, GOLD_COLOR, 100 * highlight)
        draw_panel(cx, cy, rect.width, rect.height, card_color, outline, alpha=a,
                   lw=3 if highlight > 0.5 or self.golden or self.boss else 2)
        portrait_color = self.served_potion.color if self.served_potion is not None else self.desired_potion.color
        draw_glow(cx, cy + rect.height * 0.20, rect.width * 0.97, rect.height * 0.67,
                  portrait_color, (35 + 36 * highlight) * fade)
        if frozen and self.served_potion is None:
            draw_rect(cx, cy, rect.width, rect.height, with_alpha(ICE_COLOR, 28))

        title = (self.sprite_name.upper() or "БОСС") if self.boss else ("ЗОЛОТОЙ КЛИЕНТ" if self.golden else self.species.label)
        title_color = GOLD_COLOR if (self.boss or self.golden) else MUTED_TEXT_COLOR
        draw_text(title, cx, cy + rect.height / 2.0 - 16.0, with_alpha(title_color, a), 13.0, bold=self.boss or self.golden)

        if self.boss and self.sprite is not None:
            self._draw_boss_sprite(cx, cy + rect.height / 2.0 - 84.0, time, pop, fade)
        elif self.sprite is not None:
            self._draw_portrait(cx, cy + rect.height / 2.0 - 88.0, time, pop, fade)
        else:
            self._draw_creature(cx, cy + rect.height / 2.0 - 92.0, time, mouse_x, mouse_y, pop, fade)

        bottom = cy - rect.height / 2.0
        if self.boss and self.served_potion is None:
            self._draw_boss_orders(cx, bottom, hover, time, frozen)
        elif self.served_potion is None:
            draw_potion_bottle(cx - 82.0, bottom + 66.0, self.desired_potion, scale=0.68, time=time)
            draw_text(self.desired_potion.short, cx + 20.0, bottom + 76.0, TEXT_COLOR, 16.0, bold=True)
            if hints:
                ing = self.desired_potion.recipe
                n = len(ing)
                start = cx + 20.0 - (n - 1) * 17.0
                for i, ing_id in enumerate(ing):
                    draw_ingredient_icon(ing_id, start + i * 34.0, bottom + 50.0, 0.5, card_color)
            if hover:
                draw_text("Отдать!", cx + 20.0, bottom + 50.0, GOLD_COLOR, 13.0 + math.sin(time * 8.0), bold=True)
            self._draw_patience_bar(cx, bottom + 22.0, rect.width - 42.0, time, frozen)
        else:
            draw_text(self.thanks, cx, bottom + 60.0, with_alpha(GOOD_COLOR, a), 14.0, bold=True)
            for i in range(3):
                angle = time * 3.0 + i * 2.1
                hx = cx + math.sin(angle) * 54.0
                hy = cy + rect.height / 2.0 - 92.0 + math.cos(angle) * 36.0
                draw_heart(hx, hy, 12.0, with_alpha(self.served_potion.color, 170 * fade))

    def _draw_creature(self, x: float, y: float, time: float, mx: float, my: float, pop: float, fade: float):
        scale = (1.22 if self.boss else 1.0) * clamp(pop, 0.0, 1.25) * (0.4 + 0.6 * fade)
        bob = math.sin(time * 2.2 + self.bob_seed) * 3.0
        if self.species is Species.GHOST:
            bob += math.sin(time * 3.4 + self.bob_seed) * 6.0
        if self.served_potion is not None:
            bob += math.sin(clamp(self.served_age / 0.55, 0.0, 1.0) * math.pi) * 22.0
        y += bob
        ratio = self.patience_ratio
        served = self.served_potion is not None
        sp = self.species

        if served:
            k = ease_out_cubic(self.served_age / 0.5)
            skin = lerp_color(sp.skin_color, self.served_potion.color, k)
            accent = lerp_color(sp.accent_color, (255, 255, 255), k)
            for i in range(3):
                radius = (48.0 + i * 12.0 + math.sin(time * 4.0 + i) * 4.0) * scale
                arcade.draw_circle_filled(x, y, radius, with_alpha(skin, max(18, 78 - i * 24) * fade))
        else:
            skin = sp.skin_color
            accent = sp.accent_color
            if self.boss:
                for i in range(3):
                    r = (58.0 + i * 12.0 + math.sin(time * 3.0 + i) * 5.0) * scale
                    arcade.draw_circle_filled(x, y, r, with_alpha((190, 70, 140), 40 - i * 10))
            if self.golden:
                arcade.draw_circle_filled(x, y, (54.0 + math.sin(time * 5.0) * 4.0) * scale, with_alpha(GOLD_COLOR, 46))
                skin = lerp_color(skin, GOLD_COLOR, 0.35)

        arcade.draw_ellipse_filled(x, y - 46.0 * scale, 70.0 * scale, 16.0 * scale, with_alpha((0, 0, 0), 70 * fade))

        if sp is Species.FAIRY and not served:
            flap = 1.0 + math.sin(time * 14.0) * 0.18
            arcade.draw_ellipse_filled(x - 36.0 * scale, y + 10.0, 22.0 * scale * flap, 38.0 * scale, with_alpha((220, 240, 255), 130), 20.0)
            arcade.draw_ellipse_filled(x + 36.0 * scale, y + 10.0, 22.0 * scale * flap, 38.0 * scale, with_alpha((220, 240, 255), 130), -20.0)

        if sp is Species.DRAGON:
            arcade.draw_triangle_filled(x - 38.0 * scale, y + 18.0, x - 14.0 * scale, y + 42.0, x - 4.0 * scale, y + 12.0, accent)
            arcade.draw_triangle_filled(x + 38.0 * scale, y + 18.0, x + 14.0 * scale, y + 42.0, x + 4.0 * scale, y + 12.0, accent)

        if sp is Species.KITSUNE:
            for i in (-1, 0, 1):
                sway = math.sin(time * 3.0 + i + self.bob_seed) * 5.0
                tx = x + i * 24.0 * scale
                arcade.draw_ellipse_filled(tx + sway, y - 13.0 * scale, 23.0 * scale, 68.0 * scale,
                                           skin, i * 24.0)
                arcade.draw_circle_filled(tx + sway + i * 8.0 * scale, y - 42.0 * scale, 9.0 * scale, accent)
        elif sp is Species.MERMAID:
            # Волосы и хвост движутся в противофазе.
            arcade.draw_circle_filled(x, y + 4.0 * scale, 37.0 * scale, accent)
            tail_sway = math.sin(time * 3.0 + self.bob_seed) * 8.0
            arcade.draw_ellipse_filled(x + 26.0 * scale, y - 30.0 * scale, 24.0 * scale, 62.0 * scale, accent, -28.0)
            arcade.draw_triangle_filled(x + 30.0 * scale + tail_sway, y - 52.0 * scale,
                                        x + 8.0 * scale + tail_sway, y - 42.0 * scale,
                                        x + 24.0 * scale + tail_sway, y - 26.0 * scale, accent)
            arcade.draw_triangle_filled(x + 30.0 * scale + tail_sway, y - 52.0 * scale,
                                        x + 52.0 * scale + tail_sway, y - 42.0 * scale,
                                        x + 24.0 * scale + tail_sway, y - 26.0 * scale, accent)
        elif sp is Species.WITCH:
            arcade.draw_circle_filled(x, y + 3.0 * scale, 36.0 * scale, (74, 54, 94))
            for side in (-1.0, 1.0):
                arcade.draw_ellipse_filled(x + side * 25.0 * scale, y - 14.0 * scale,
                                           14.0 * scale, 54.0 * scale, (116, 82, 142), side * 12.0)

        if sp is Species.SLIME:
            wob = 1.0 + math.sin(time * 3.0 + self.bob_seed) * 0.05
            arcade.draw_ellipse_filled(x, y, 74.0 * scale * wob, 56.0 * scale / wob, skin)
            arcade.draw_ellipse_filled(x - 14.0 * scale, y + 10.0 * scale, 18.0 * scale, 10.0 * scale, with_alpha((255, 255, 255), 120))
        elif sp is Species.GHOST:
            ghost_skin = with_alpha(skin, 205 + 35 * math.sin(time * 2.8 + self.bob_seed))
            arcade.draw_ellipse_filled(x, y + 5.0 * scale, 65.0 * scale, 70.0 * scale, ghost_skin)
            draw_rect(x, y - 18.0 * scale, 58.0 * scale, 30.0 * scale, ghost_skin)
            for i in (-1, 0, 1):
                arcade.draw_circle_filled(x + i * 19.0 * scale, y - 33.0 * scale,
                                          (10.0 + 2.0 * math.sin(time * 4.0 + i)) * scale, ghost_skin)
            arcade.draw_ellipse_filled(x - 12.0 * scale, y + 16.0 * scale, 17.0 * scale, 24.0 * scale,
                                       with_alpha((255, 255, 255), 42))
        else:
            arcade.draw_circle_filled(x, y, 32.0 * scale, skin)
            arcade.draw_circle_filled(x - 10.0 * scale, y + 12.0 * scale, 9.0 * scale, with_alpha((255, 255, 255), 38))
            # Мягкий контур отделяет персонажа от карточки.
            arcade.draw_circle_outline(x, y, 32.0 * scale, with_alpha(accent, 150), max(1.0, 2.0 * scale))

        if sp is Species.GOBLIN:
            arcade.draw_triangle_filled(x - 36.0 * scale, y + 18.0 * scale, x - 12.0 * scale, y + 30.0 * scale, x - 20.0 * scale, y + 2.0 * scale, accent)
            arcade.draw_triangle_filled(x + 36.0 * scale, y + 18.0 * scale, x + 12.0 * scale, y + 30.0 * scale, x + 20.0 * scale, y + 2.0 * scale, accent)
            arcade.draw_triangle_filled(x - 4.0 * scale, y - 2.0 * scale, x + 4.0 * scale, y - 2.0 * scale, x, y - 9.0 * scale, accent)
        elif sp is Species.FAIRY:
            arcade.draw_circle_filled(x, y + 32.0 * scale, 6.0 * scale, accent)
            arcade.draw_circle_filled(x, y + 32.0 * scale, 10.0 * scale, with_alpha(accent, 60))
        elif sp is Species.GOLEM:
            draw_rect(x, y + 25.0 * scale, 46.0 * scale, 10.0 * scale, accent)
            arcade.draw_line(x + 10.0 * scale, y + 30.0 * scale, x + 4.0 * scale, y + 14.0 * scale, accent, 2)
        elif sp is Species.MUSHROOM:
            arcade.draw_ellipse_filled(x, y + 24.0 * scale, 68.0 * scale, 32.0 * scale, accent)
            arcade.draw_circle_filled(x - 14.0 * scale, y + 28.0 * scale, 4.0 * scale, (250, 245, 235))
            arcade.draw_circle_filled(x + 12.0 * scale, y + 22.0 * scale, 5.0 * scale, (250, 245, 235))
        elif sp is Species.DRAGON:
            arcade.draw_triangle_filled(x - 14.0 * scale, y + 28.0 * scale, x - 4.0 * scale, y + 46.0 * scale, x + 4.0 * scale, y + 26.0 * scale, accent)
            arcade.draw_triangle_filled(x + 14.0 * scale, y + 28.0 * scale, x + 4.0 * scale, y + 46.0 * scale, x - 4.0 * scale, y + 26.0 * scale, accent)
            arcade.draw_ellipse_filled(x, y + 6.0 * scale, 22.0 * scale, 14.0 * scale, accent)
        elif sp is Species.WITCH:
            tilt = math.sin(time * 1.8 + self.bob_seed) * 2.0
            arcade.draw_ellipse_filled(x, y + 28.0 * scale, 86.0 * scale, 15.0 * scale, accent)
            arcade.draw_triangle_filled(x - 26.0 * scale, y + 30.0 * scale,
                                        x + 22.0 * scale, y + 30.0 * scale,
                                        x + tilt, y + 66.0 * scale, accent)
            draw_rect(x, y + 34.0 * scale, 43.0 * scale, 7.0 * scale, GOLD_DARK)
            draw_rect(x + 7.0 * scale, y + 34.0 * scale, 9.0 * scale, 9.0 * scale, GOLD_COLOR)
            arcade.draw_circle_filled(x + tilt, y + 66.0 * scale, 4.0 * scale, MAGIC_COLOR)
        elif sp is Species.MERMAID:
            for side in (-1.0, 1.0):
                arcade.draw_ellipse_filled(x + side * 13.0 * scale, y - 20.0 * scale,
                                           20.0 * scale, 11.0 * scale, (235, 132, 157), side * 18.0)
            arcade.draw_circle_filled(x, y + 31.0 * scale, 5.0 * scale, GOLD_COLOR)
            for side in (-1.0, 1.0):
                arcade.draw_circle_filled(x + side * 18.0 * scale, y + 27.0 * scale, 3.5 * scale, ICE_COLOR)
        elif sp is Species.KITSUNE:
            for side in (-1.0, 1.0):
                arcade.draw_triangle_filled(x + side * 26.0 * scale, y + 20.0 * scale,
                                            x + side * 12.0 * scale, y + 49.0 * scale,
                                            x + side * 4.0 * scale, y + 23.0 * scale, skin)
                arcade.draw_triangle_filled(x + side * 21.0 * scale, y + 25.0 * scale,
                                            x + side * 13.0 * scale, y + 41.0 * scale,
                                            x + side * 9.0 * scale, y + 25.0 * scale, (210, 111, 105))
            draw_rect(x, y - 20.0 * scale, 32.0 * scale, 7.0 * scale, (177, 72, 70))
            arcade.draw_circle_filled(x, y - 20.0 * scale, 4.0 * scale, GOLD_COLOR)

        # глаза следят за курсором
        gx, gy = clamp((mx - x) * 0.02, -2.5, 2.5), clamp((my - y) * 0.02, -2.0, 2.0)
        blink = (time + self.bob_seed * 3.0) % 3.6 < 0.12
        eye_y = y + 4.0 * scale
        for ex in (-11.0, 11.0):
            if blink:
                draw_rect(x + ex * scale, eye_y, 9.0 * scale, 2.0, (35, 32, 45))
            else:
                arcade.draw_circle_filled(x + ex * scale, eye_y, 5.5 * scale, (250, 250, 250))
                arcade.draw_circle_filled(x + ex * scale + gx, eye_y + gy, 2.4 * scale, (35, 32, 45))
                arcade.draw_circle_filled(x + ex * scale + gx - 0.7, eye_y + gy + 0.8, 0.8 * scale, (255, 255, 255))
        if sp is not Species.GHOST:
            for side in (-1.0, 1.0):
                arcade.draw_ellipse_filled(x + side * 21.0 * scale, y - 5.0 * scale,
                                           10.0 * scale, 5.0 * scale, with_alpha((242, 116, 133), 48))

        my_ = y - 12.0 * scale
        if served:
            arcade.draw_triangle_filled(x - 9.0 * scale, my_ + 1.0, x + 9.0 * scale, my_ + 1.0, x, my_ - 8.0 * scale, (60, 40, 50))
        elif ratio < 0.25:
            arcade.draw_line(x - 8.0 * scale, my_ - 3.0, x, my_ + 1.0, (60, 40, 50), 3)
            arcade.draw_line(x, my_ + 1.0, x + 8.0 * scale, my_ - 3.0, (60, 40, 50), 3)
            arcade.draw_line(x - 17.0 * scale, eye_y + 10.0, x - 5.0 * scale, eye_y + 6.0, (60, 40, 50), 3)
            arcade.draw_line(x + 17.0 * scale, eye_y + 10.0, x + 5.0 * scale, eye_y + 6.0, (60, 40, 50), 3)
            sx = x + 26.0 * scale
            sy = y + 14.0 * scale - ((time * 30.0) % 14.0)
            arcade.draw_circle_filled(sx, sy, 4.0, (130, 200, 255))
        elif ratio < 0.5:
            draw_rect(x, my_, 14.0 * scale, 3.0, (60, 40, 50))
        else:
            arcade.draw_line(x - 8.0 * scale, my_ + 1.0, x, my_ - 3.0, (60, 40, 50), 3)
            arcade.draw_line(x, my_ - 3.0, x + 8.0 * scale, my_ + 1.0, (60, 40, 50), 3)

        if self.boss:
            top = y + 46.0 * scale
            arcade.draw_triangle_filled(x - 18.0 * scale, top, x - 10.0 * scale, top + 18.0 * scale, x - 2.0 * scale, top, GOLD_COLOR)
            arcade.draw_triangle_filled(x - 6.0 * scale, top, x, top + 22.0 * scale, x + 6.0 * scale, top, GOLD_COLOR)
            arcade.draw_triangle_filled(x + 2.0 * scale, top, x + 10.0 * scale, top + 18.0 * scale, x + 18.0 * scale, top, GOLD_COLOR)
            arcade.draw_circle_filled(x, top + 2.0, 3.0 * scale, BAD_COLOR)

    def _draw_portrait(self, cx: float, cy: float, time: float, pop: float, fade: float) -> None:
        texture = self.sprite
        scale = clamp(pop, 0.04, 1.13) * (0.90 + fade * 0.10)
        phase = time * 2.2 + self.bob_seed
        height = 116.0 * scale * (1.0 + 0.025 * math.sin(phase))
        width = 116.0 * scale * texture.width / texture.height
        lift = math.sin(clamp(self.served_age / 0.52, 0.0, 1.0) * math.pi) * 13.0
        arcade.draw_texture_rect(texture, xywh(cx, cy + lift + math.sin(phase) * 3.5, width, height),
                                 angle=math.sin(phase * 0.7) * 2.8, alpha=round(fade * 255))

    def _draw_boss_sprite(self, cx: float, cy: float, time: float, pop: float, fade: float):
        tex = self.sprite
        size = 84.0 * clamp(pop, 0.0, 1.15)
        if size <= 1.0 or tex is None:
            return
        bob = math.sin(time * 2.2 + self.bob_seed) * 3.0
        aspect = tex.width / max(1, tex.height)
        w, h = (size * aspect, size) if aspect >= 1.0 else (size, size / aspect)
        glow = GOLD_COLOR if self.golden else (190, 70, 140)
        arcade.draw_circle_filled(cx, cy + bob, size * 0.62, with_alpha(glow, 46 * clamp(fade, 0, 1)))
        arcade.draw_texture_rect(tex, xywh(cx, cy + bob, w, h), alpha=int(255 * clamp(fade, 0.0, 1.0)))

    def _draw_boss_orders(self, cx: float, bottom: float, hover: bool, time: float, frozen: bool):
        total = max(1, self.total)
        done = total - len(self.queue)
        spacing = 44.0
        y = bottom + 58.0
        start = cx - (total - 1) * spacing / 2.0
        for i in range(total):
            potion = self.orders_all[i] if i < len(self.orders_all) else None
            x = start + i * spacing
            alpha = 255 if i >= done else 90
            draw_potion_bottle(x, y, potion, scale=0.4, alpha=alpha, time=time, glow=(i == done))
            if i < done:
                arcade.draw_circle_filled(x + 12.0, y + 14.0, 6.0, GOOD_COLOR)
        name = self.queue[0].short if self.queue else ""
        draw_text(f"Нужно: {name}", cx, bottom + 36.0, GOLD_COLOR if hover else TEXT_COLOR, 15.0, bold=True)
        self._draw_patience_bar(cx, bottom + 18.0, self.rect.width - 42.0, time, frozen)

    def _draw_patience_bar(self, cx: float, cy: float, width: float, time: float, frozen: bool):
        height = 12.0
        draw_rect(cx, cy, width, height, (26, 22, 38))
        ratio = self.patience_ratio
        if ratio > 0.0:
            if frozen:
                color = ICE_COLOR
            elif ratio > 0.5:
                color = GOOD_COLOR
            elif ratio > 0.25:
                color = (238, 190, 86)
            else:
                color = lerp_color(BAD_COLOR, (255, 170, 150), 0.5 + 0.5 * math.sin(time * 12.0))
            fw = width * ratio
            draw_rect(cx - width / 2.0 + fw / 2.0, cy, fw, height, color)
            draw_rect(cx - width / 2.0 + fw / 2.0, cy + 3.0, fw, 3.0, with_alpha((255, 255, 255), 60))
        draw_outline(cx, cy, width, height, (70, 62, 96), 1)


# ---------------------------------------------------------------------------
# Котёл
# ---------------------------------------------------------------------------
