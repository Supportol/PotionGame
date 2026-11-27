from __future__ import annotations
import math
import arcade
from ..constants import *
from .math_utils import *
from .drawing import *


def draw_cauldron_shape(x: float, y: float, s: float, liquid, time: float, active: bool,
                        heat: float = 0.0, flames: bool = True):

    # Магический круг и мягкий свет под котлом.
    arcade.draw_ellipse_filled(x, y - 68.0 * s, 250.0 * s, 72.0 * s, with_alpha(liquid, 18 if active else 8))
    arcade.draw_ellipse_outline(x, y - 69.0 * s, 228.0 * s, 58.0 * s,
                                with_alpha(lerp_color(liquid, (255, 255, 255), 0.35), 80 if active else 30), max(1.0, 2.0 * s))
    if active:
        for i in range(8):
            a = time * 0.45 + i * math.tau / 8.0
            rx = x + math.cos(a) * 104.0 * s
            ry = y - 69.0 * s + math.sin(a) * 24.0 * s
            draw_rect(rx, ry, 8.0 * s, 2.0 * s, with_alpha(GOLD_COLOR, 105), math.degrees(a))

    # Каменная подставка, ножки и живое пламя.
    draw_rect(x, y - 80.0 * s, 180.0 * s, 15.0 * s, (69, 48, 42))
    draw_rect(x, y - 76.0 * s, 172.0 * s, 4.0 * s, (129, 82, 54))
    for side in (-1.0, 1.0):
        draw_rect(x + side * 58.0 * s, y - 70.0 * s, 20.0 * s, 30.0 * s, (35, 36, 54), side * 12.0)
    if flames:
        for i, dx in enumerate((-36.0, -12.0, 12.0, 36.0)):
            flick = (15.0 + math.sin(time * 11.0 + i * 1.7) * 5.0 + heat * 12.0) * s
            arcade.draw_circle_filled(x + dx * s, y - 62.0 * s, flick * 1.25, with_alpha((255, 104, 44), 30))
            arcade.draw_triangle_filled(x + (dx - 10.0) * s, y - 73.0 * s,
                                        x + (dx + 10.0) * s, y - 73.0 * s,
                                        x + (dx + math.sin(time * 8.0 + i) * 5.0) * s,
                                        y - 73.0 * s + flick * 2.0, (238, 103, 47))
            arcade.draw_triangle_filled(x + (dx - 5.0) * s, y - 72.0 * s,
                                        x + (dx + 5.0) * s, y - 72.0 * s,
                                        x + dx * s, y - 72.0 * s + flick, (255, 216, 105))

    # Ручки, литой корпус, клепки и металлический блик.
    for side in (-1.0, 1.0):
        arcade.draw_circle_outline(x + side * 98.0 * s, y + 16.0 * s, 16.0 * s,
                                   (27, 30, 48), max(2, int(7 * s)))
        arcade.draw_circle_outline(x + side * 98.0 * s, y + 18.0 * s, 13.0 * s,
                                   (93, 99, 128), max(1, int(2 * s)))
    arcade.draw_ellipse_filled(x + 3.0 * s, y - 5.0 * s, 194.0 * s, 140.0 * s, with_alpha((0, 0, 0), 60))
    arcade.draw_ellipse_filled(x, y, 190.0 * s, 140.0 * s, (39, 43, 65))
    arcade.draw_ellipse_filled(x, y - 8.0 * s, 164.0 * s, 105.0 * s, (52, 58, 85))
    arcade.draw_ellipse_filled(x - 42.0 * s, y - 4.0 * s, 17.0 * s, 67.0 * s,
                               with_alpha((188, 205, 229), 32), 12.0)
    for i in range(5):
        a = math.pi * 0.12 + i * math.pi * 0.19
        arcade.draw_circle_filled(x + math.cos(a) * 82.0 * s, y - 20.0 * s - math.sin(a) * 38.0 * s,
                                  3.2 * s, (105, 113, 143))

    # Толстый обод и несколько слоёв колышущейся жидкости.
    arcade.draw_ellipse_filled(x, y + 48.0 * s, 174.0 * s, 45.0 * s, (29, 33, 52))
    arcade.draw_ellipse_filled(x, y + 51.0 * s, 162.0 * s, 36.0 * s, (92, 101, 133))
    arcade.draw_ellipse_filled(x, y + 49.0 * s, 142.0 * s, 29.0 * s, lerp_color(liquid, (0, 0, 0), 0.18))
    for i in range(3):
        wave = math.sin(time * (2.4 + i * 0.35) + i * 1.8) * 3.0 * s
        arcade.draw_ellipse_filled(x + (i - 1) * 24.0 * s, y + (50.0 + i * 1.2) * s + wave * 0.25,
                                   (72.0 - i * 8.0) * s, (10.0 - i) * s,
                                   with_alpha(lerp_color(liquid, (255, 255, 255), 0.30), 65 - i * 12))
    if active:
        arcade.draw_ellipse_filled(x, y + 51.0 * s, 152.0 * s, 39.0 * s, with_alpha(liquid, 25))
        for i in range(5):
            sx = x + math.sin(time * 1.5 + i * 1.9) * 43.0 * s
            rise = (time * (0.31 + i * 0.028) + i * 0.31) % 1.0
            sy = y + (56.0 + rise * 70.0) * s
            radius = (2.4 + rise * 4.5) * s
            fade = math.sin(rise * math.pi)
            arcade.draw_circle_filled(sx, sy, radius, with_alpha(liquid, 45 * fade))
            arcade.draw_circle_outline(sx, sy, radius,
                                       with_alpha(lerp_color(liquid, (255, 255, 255), 0.55), 130 * fade), max(1.0, s))
