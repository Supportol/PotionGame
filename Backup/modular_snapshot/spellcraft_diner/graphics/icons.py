from __future__ import annotations
import math
import arcade
from ..constants import *
from ..data.ingredients import *
from ..data.potions import *
from .math_utils import *
from .drawing import *


def draw_heart(cx: float, cy: float, size: float, color):
    radius = size / 4.0
    top_y = cy + radius * 0.4
    arcade.draw_circle_filled(cx - radius, top_y, radius, color)
    arcade.draw_circle_filled(cx + radius, top_y, radius, color)
    arcade.draw_triangle_filled(cx - size / 2.0, top_y, cx + size / 2.0, top_y, cx, cy - size / 2.0, color)


def draw_round_rect(cx: float, cy: float, w: float, h: float, color, radius: float = 14.0):
    """Залитый прямоугольник со скруглёнными углами (3 полосы + 4 круга)."""
    r = clamp(radius, 0.0, min(w, h) / 2.0)
    draw_rect(cx, cy, w, h - 2.0 * r, color)                    # средняя полоса во всю ширину
    draw_rect(cx, cy, max(0.0, w - 2.0 * r), h, color)          # средний столб во всю высоту
    if r <= 0.0:
        return
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            arcade.draw_circle_filled(cx + sx * (w / 2.0 - r), cy + sy * (h / 2.0 - r), r, color)


def _auto_radius(w: float, h: float, base: float = 16.0) -> float:
    return max(2.0, min(base, w * 0.22, h * 0.3))


def draw_panel(cx, cy, w, h, fill=PANEL_COLOR, outline=(22, 19, 34), alpha=255, shadow=True, lw=2,
               radius: float | None = None):
    if radius is None:
        radius = _auto_radius(w, h)
    r = max(2.0, radius)
    if shadow:
        draw_round_rect(cx, cy - 6.0, w, h, with_alpha((0, 0, 0), alpha * 0.32), r + 2.0)
    if outline is not None:
        # «рамка»: рисуем большим цветом рамки, поверх — заливку на lw уже
        draw_round_rect(cx, cy, w, h, with_alpha(outline, alpha), r)
        draw_round_rect(cx, cy, max(1.0, w - 2.0 * lw), max(1.0, h - 2.0 * lw), with_alpha(fill, alpha), max(1.0, r - max(1.0, lw)))
    else:
        draw_round_rect(cx, cy, w, h, with_alpha(fill, alpha), r)
    if h >= 70.0 and w >= 90.0:
        draw_round_rect(cx, cy + h / 2.0 - 9.0, w - 14.0, 7.0, with_alpha((255, 255, 255), alpha * 0.07), 3.0)


def draw_coin(cx: float, cy: float, r: float = 10.0, alpha: int = 255):
    arcade.draw_circle_filled(cx, cy, r, with_alpha(GOLD_DARK, alpha))
    arcade.draw_circle_filled(cx, cy, r * 0.78, with_alpha(GOLD_COLOR, alpha))
    draw_rect(cx, cy, r * 0.28, r * 1.0, with_alpha(GOLD_DARK, alpha))


def draw_shield(cx: float, cy: float, size: float, color, alpha: int = 255):
    s = size / 2.0
    c = with_alpha(color, alpha)
    draw_rect(cx, cy + s * 0.25, s * 1.5, s * 1.1, c)
    arcade.draw_triangle_filled(cx - s * 0.75, cy - s * 0.3, cx + s * 0.75, cy - s * 0.3, cx, cy - s * 1.0, c)
    draw_rect(cx, cy + s * 0.1, s * 0.3, s * 1.0, with_alpha((255, 255, 255), alpha * 0.55))


def draw_hourglass(cx: float, cy: float, size: float, color, sand=GOLD_COLOR, fill: float = 1.0):
    s = size / 2.0
    draw_rect(cx, cy + s, s * 1.5, s * 0.22, color)
    draw_rect(cx, cy - s, s * 1.5, s * 0.22, color)
    arcade.draw_triangle_filled(cx - s * 0.65, cy + s * 0.9, cx + s * 0.65, cy + s * 0.9, cx, cy, with_alpha(color, 120))
    arcade.draw_triangle_filled(cx - s * 0.65, cy - s * 0.9, cx + s * 0.65, cy - s * 0.9, cx, cy, with_alpha(color, 120))
    top = clamp(fill, 0.0, 1.0)
    arcade.draw_triangle_filled(cx - s * 0.5 * top, cy + s * 0.8, cx + s * 0.5 * top, cy + s * 0.8, cx, cy + s * 0.05, sand)
    arcade.draw_triangle_filled(cx - s * 0.55, cy - s * 0.85, cx + s * 0.55, cy - s * 0.85, cx, cy - s * (0.85 - 0.8 * (1 - top)), sand)


def draw_icon(name: str, cx: float, cy: float, size: float, color) -> None:
    s = size / 2.0
    if name == "play":
        arcade.draw_triangle_filled(cx - s * 0.6, cy - s, cx - s * 0.6, cy + s, cx + s, cy, color)
    elif name == "shop":
        draw_coin(cx, cy, s)
    elif name == "book":
        draw_rect(cx - s * 0.5, cy, s * 0.95, s * 1.5, color)
        draw_rect(cx + s * 0.5, cy, s * 0.95, s * 1.5, with_alpha(color, 190))
        draw_rect(cx, cy, 2.0, s * 1.5, (30, 24, 44))
    elif name == "gear":
        arcade.draw_circle_filled(cx, cy, s * 0.8, color)
        for i in range(8):
            a = i * 45.0
            draw_rect(cx + math.cos(math.radians(a)) * s * 0.9, cy + math.sin(math.radians(a)) * s * 0.9,
                      s * 0.5, s * 0.5, color, a)
        arcade.draw_circle_filled(cx, cy, s * 0.35, (30, 24, 44))
    elif name == "help":
        draw_text("?", cx, cy, color, size * 1.2, bold=True)
    elif name == "exit":
        arcade.draw_line(cx - s * 0.7, cy - s * 0.7, cx + s * 0.7, cy + s * 0.7, color, 4)
        arcade.draw_line(cx - s * 0.7, cy + s * 0.7, cx + s * 0.7, cy - s * 0.7, color, 4)
    elif name == "back":
        arcade.draw_triangle_filled(cx + s * 0.6, cy - s, cx + s * 0.6, cy + s, cx - s, cy, color)
    elif name == "home":
        arcade.draw_triangle_filled(cx - s, cy, cx + s, cy, cx, cy + s, color)
        draw_rect(cx, cy - s * 0.4, s * 1.3, s * 0.9, color)
    elif name == "pause":
        draw_rect(cx - s * 0.35, cy, s * 0.42, s * 1.6, color)
        draw_rect(cx + s * 0.35, cy, s * 0.42, s * 1.6, color)
    elif name == "star":
        draw_rect(cx, cy, s * 1.7, s * 0.44, color, 45.0)
        draw_rect(cx, cy, s * 1.7, s * 0.44, color, -45.0)
        arcade.draw_circle_filled(cx, cy, s * 0.3, lerp_color(color, (255, 252, 235), 0.6))
    elif name == "sound":
        draw_rect(cx - s * 0.7, cy, s * 0.5, s * 0.8, color)
        arcade.draw_triangle_filled(cx - s * 0.35, cy, cx - s * 0.35, cy + s * 0.85,
                                    cx + s * 0.12, cy + s * 0.85, color)
        arcade.draw_triangle_filled(cx - s * 0.35, cy, cx - s * 0.35, cy - s * 0.85,
                                    cx + s * 0.12, cy - s * 0.85, color)
        arcade.draw_circle_filled(cx + s * 0.55, cy + s * 0.42, s * 0.16, with_alpha(color, 140))
        arcade.draw_circle_filled(cx + s * 0.75, cy, s * 0.16, color)


def draw_ingredient_icon(ing_id: str, cx: float, cy: float, s: float = 1.0, bg=PANEL_COLOR, alpha: int = 255):
    color = with_alpha(INGREDIENTS[ing_id].color, alpha)
    if ing_id == DUST:
        arcade.draw_circle_filled(cx, cy, 25.0 * s, with_alpha(INGREDIENTS[ing_id].color, alpha * 0.12))
        arcade.draw_circle_filled(cx, cy, 19.0 * s, with_alpha(INGREDIENTS[ing_id].color, alpha * 0.16))
    if ing_id == FIRE:
        arcade.draw_circle_filled(cx, cy, 17.0 * s, color)
        draw_rect(cx, cy - 22.0 * s, 7.0 * s, 13.0 * s, with_alpha((156, 88, 62), alpha))
        arcade.draw_circle_filled(cx + 6.0 * s, cy + 6.0 * s, 4.0 * s, with_alpha((255, 216, 190), alpha))
    elif ing_id == ICE:
        draw_rect(cx, cy, 26.0 * s, 26.0 * s, color, 45.0)
        draw_rect(cx - 4.0 * s, cy - 4.0 * s, 9.0 * s, 9.0 * s, with_alpha((255, 255, 255), alpha * 0.75), 45.0)
    elif ing_id == LEAF:
        arcade.draw_ellipse_filled(cx, cy, 36.0 * s, 20.0 * s, color, -28.0)
        draw_rect(cx, cy, 22.0 * s, 3.0 * s, with_alpha((38, 122, 66), alpha), -28.0)
    elif ing_id == MOON:
        arcade.draw_circle_filled(cx, cy, 15.0 * s, color)
        arcade.draw_circle_filled(cx + 7.0 * s, cy - 4.0 * s, 11.0 * s, bg)
    elif ing_id == STONE:
        arcade.draw_triangle_filled(cx - 16.0 * s, cy + 10.0 * s, cx + 16.0 * s, cy + 10.0 * s, cx, cy - 14.0 * s, color)
    elif ing_id == HONEY:
        arcade.draw_ellipse_filled(cx, cy, 30.0 * s, 24.0 * s, color)
        arcade.draw_circle_filled(cx - 5.0 * s, cy - 4.0 * s, 3.0 * s, with_alpha((255, 240, 190), alpha))
    elif ing_id == SHADOW:
        arcade.draw_circle_filled(cx, cy, 15.0 * s, color)
        arcade.draw_circle_filled(cx - 6.0 * s, cy - 3.0 * s, 3.0 * s, with_alpha((210, 190, 255), alpha))
        arcade.draw_circle_filled(cx + 6.0 * s, cy + 4.0 * s, 2.5 * s, with_alpha((210, 190, 255), alpha))
    elif ing_id == STAR:
        draw_rect(cx, cy, 30.0 * s, 8.0 * s, color, 45.0)
        draw_rect(cx, cy, 30.0 * s, 8.0 * s, color, -45.0)
        arcade.draw_circle_filled(cx, cy, 5.0 * s, with_alpha((255, 250, 220), alpha))
    elif ing_id == BLOOD:
        arcade.draw_ellipse_filled(cx, cy, 18.0 * s, 26.0 * s, color)
        arcade.draw_circle_filled(cx - 3.0 * s, cy - 5.0 * s, 3.0 * s, with_alpha((255, 190, 200), alpha))
    elif ing_id == STORM:
        arcade.draw_ellipse_filled(cx - 2.0 * s, cy, 18.0 * s, 42.0 * s, color, -28.0)
        arcade.draw_line(cx - 12.0 * s, cy - 18.0 * s, cx + 10.0 * s, cy + 20.0 * s,
                         with_alpha((225, 239, 255), alpha), max(1.0, 2.0 * s))
        for side in (-1.0, 1.0):
            arcade.draw_line(cx, cy + side * 8.0 * s, cx + 10.0 * s, cy + side * 12.0 * s,
                             with_alpha((71, 100, 184), alpha), max(1.0, 2.0 * s))
    elif ing_id == DEW:
        arcade.draw_circle_filled(cx, cy - 5.0 * s, 14.0 * s, color)
        arcade.draw_triangle_filled(cx - 13.0 * s, cy + 1.0 * s, cx + 13.0 * s, cy + 1.0 * s,
                                    cx, cy + 25.0 * s, color)
        arcade.draw_circle_filled(cx - 5.0 * s, cy + 2.0 * s, 4.0 * s, with_alpha((255, 255, 255), alpha * 0.8))
    elif ing_id == VOID:
        draw_rect(cx, cy, 25.0 * s, 25.0 * s, with_alpha((35, 25, 58), alpha), 45.0)
        draw_rect(cx, cy, 19.0 * s, 19.0 * s, color, 45.0)
        arcade.draw_circle_filled(cx + 4.0 * s, cy - 4.0 * s, 4.0 * s, with_alpha((220, 190, 255), alpha))
        for i in range(3):
            a = i * math.tau / 3.0
            arcade.draw_circle_filled(cx + math.cos(a) * 21.0 * s, cy + math.sin(a) * 21.0 * s,
                                      2.0 * s, with_alpha((190, 150, 255), alpha))
    elif ing_id == DUST:
        for i in range(7):
            a = i * math.tau / 7.0
            r = 13.0 if i % 2 else 18.0
            draw_rect(cx + math.cos(a) * r * s, cy + math.sin(a) * r * s,
                      7.0 * s, 2.0 * s, color, math.degrees(a))
        draw_rect(cx, cy, 25.0 * s, 5.0 * s, with_alpha((255, 250, 218), alpha), 45.0)
        draw_rect(cx, cy, 25.0 * s, 5.0 * s, with_alpha((255, 250, 218), alpha), -45.0)
        arcade.draw_circle_filled(cx, cy, 4.0 * s, with_alpha((255, 255, 255), alpha))


def draw_potion_bottle(cx: float, cy: float, potion: PotionDef | None, scale: float = 1.0,
                       alpha: int = 255, time: float = 0.0, glow: bool = False):
    """Стеклянный флакон с живой жидкостью; форма зависит от редкости."""
    s = scale
    if potion is None:
        glass = with_alpha((92, 92, 112), alpha * 0.55)
        arcade.draw_ellipse_filled(cx, cy - 10.0 * s, 44.0 * s, 52.0 * s, glass)
        arcade.draw_ellipse_outline(cx, cy - 10.0 * s, 44.0 * s, 52.0 * s,
                                    with_alpha((150, 155, 180), alpha * 0.45), max(1.0, 2.0 * s))
        draw_rect(cx, cy + 18.0 * s, 15.0 * s, 19.0 * s, glass)
        draw_rect(cx, cy + 31.0 * s, 22.0 * s, 9.0 * s, with_alpha((126, 96, 64), alpha))
        return

    if glow:
        pulse = 0.5 + 0.5 * math.sin(time * 4.0)
        arcade.draw_circle_filled(cx, cy - 4.0 * s, (54.0 + pulse * 5.0) * s, with_alpha(potion.color, alpha * 0.07))
        arcade.draw_circle_filled(cx, cy - 4.0 * s, 40.0 * s, with_alpha(potion.color, alpha * 0.10))

    glass = with_alpha((198, 222, 238), alpha * 0.34)
    edge = with_alpha((226, 241, 250), alpha * 0.72)
    liquid = with_alpha(potion.color, alpha * 0.92)
    light = with_alpha(lerp_color(potion.color, (255, 255, 255), 0.48), alpha)
    dark = with_alpha(lerp_color(potion.color, (20, 12, 35), 0.30), alpha)
    cork = with_alpha((151, 103, 70), alpha)
    width = 46.0 if potion.tier < 2 else 52.0
    body_y = cy - 10.0 * s

    # Мягкая тень, тело и толстый стеклянный контур.
    arcade.draw_ellipse_filled(cx + 2.0 * s, cy - 35.0 * s, width * 0.9 * s, 10.0 * s,
                               with_alpha((0, 0, 0), alpha * 0.22))
    arcade.draw_ellipse_filled(cx, body_y, width * s, 55.0 * s, glass)
    arcade.draw_ellipse_filled(cx, cy - 18.0 * s, (width - 7.0) * s, 34.0 * s, dark)
    draw_rect(cx, cy - 14.0 * s, (width - 8.0) * s, 23.0 * s, liquid)
    wave = math.sin(time * 3.2 + potion.tier) * 1.5 * s
    arcade.draw_ellipse_filled(cx, cy - 1.0 * s + wave, (width - 8.0) * s, 9.0 * s, light)
    arcade.draw_ellipse_outline(cx, body_y, width * s, 55.0 * s, edge, max(1.0, 2.0 * s))

    # Горлышко, металлическое кольцо и пробка с печатью редкости.
    draw_rect(cx, cy + 17.0 * s, 16.0 * s, 20.0 * s, glass)
    draw_outline(cx, cy + 17.0 * s, 16.0 * s, 20.0 * s, edge, max(1, int(1.5 * s)))
    ring_color = GOLD_COLOR if potion.tier >= 2 else (190, 203, 214)
    draw_rect(cx, cy + 25.0 * s, 23.0 * s, 5.0 * s, with_alpha(ring_color, alpha * 0.85))
    draw_rect(cx, cy + 33.0 * s, 20.0 * s, 11.0 * s, cork)
    draw_rect(cx - 5.0 * s, cy + 33.0 * s, 3.0 * s, 9.0 * s, with_alpha((224, 177, 122), alpha * 0.65))
    draw_rect(cx - width * 0.27 * s, cy - 7.0 * s, 4.0 * s, 24.0 * s,
              with_alpha((255, 255, 255), alpha * 0.65))
    arcade.draw_circle_filled(cx - width * 0.18 * s, cy + 10.0 * s, 3.0 * s,
                              with_alpha((255, 255, 255), alpha * 0.72))

    # Пузырьки и руна внутри редких зелий.
    for i in range(2 + min(potion.tier, 2)):
        phase = (time * (12.0 + i * 2.0) + i * 11.0 + sum(map(ord, potion.id)) % 13) % 26.0
        bx = cx + (-7.0 + i * 7.0) * s
        by = cy - 25.0 * s + phase * s
        arcade.draw_circle_outline(bx, by, (1.8 + i * 0.35) * s,
                                   with_alpha((255, 255, 255), alpha * 0.62), max(1.0, s))
    if potion.tier >= 2:
        draw_rect(cx, cy - 15.0 * s, 12.0 * s, 3.0 * s, with_alpha((255, 248, 210), alpha * 0.75), 45.0)
        draw_rect(cx, cy - 15.0 * s, 12.0 * s, 3.0 * s, with_alpha((255, 248, 210), alpha * 0.75), -45.0)
    if potion.boss_only:
        arcade.draw_circle_filled(cx, cy + 33.0 * s, 3.2 * s, with_alpha(MAGIC_COLOR, alpha))



# ---------------------------------------------------------------------------
# Кнопка ингредиента
# ---------------------------------------------------------------------------
