from __future__ import annotations
import math
from functools import lru_cache

import arcade
from PIL import Image
from ..constants import *
from .math_utils import *


def xywh(x: float, y: float, w: float, h: float):
    return arcade.rect.XYWH(x, y, w, h)


def draw_rect(x: float, y: float, w: float, h: float, color, angle: float = 0.0):
    if angle:
        arcade.draw_rect_filled(xywh(x, y, w, h), color, angle)
    else:
        arcade.draw_rect_filled(xywh(x, y, w, h), color)


def draw_outline(x: float, y: float, w: float, h: float, color, width: int = 1):
    arcade.draw_rect_outline(xywh(x, y, w, h), color, width)


@lru_cache(maxsize=1)
def _glow_texture() -> arcade.Texture:
    size = 96
    middle = (size - 1) / 2.0
    alpha = Image.new("L", (size, size))
    alpha.putdata([
        round(255 * max(0.0, 1.0 - ((x - middle) ** 2 + (y - middle) ** 2) / middle ** 2) ** 3)
        for y in range(size) for x in range(size)
    ])
    image = Image.new("RGBA", (size, size), (255, 255, 255, 0))
    image.putalpha(alpha)
    return arcade.Texture(image, hit_box_points=[])


def draw_glow(x: float, y: float, width: float, height: float, color: tuple, alpha: float) -> None:
    if alpha > 0.5:
        arcade.draw_texture_rect(_glow_texture(), xywh(x, y, width, height),
                                 color=arcade.types.Color(*color[:3], 255), alpha=alpha)


@lru_cache(maxsize=4)
def _gradient_texture(top: tuple, bottom: tuple) -> arcade.Texture:
    image = Image.new("RGBA", (2, 256))
    rows = [(*lerp_color(top, bottom, row / 255), 255) for row in range(256)]
    image.putdata([color for color in rows for _ in range(2)])
    return arcade.Texture(image, hit_box_points=[])


def draw_vertical_gradient(x: float, y: float, w: float, h: float, top: tuple, bottom: tuple) -> None:
    arcade.draw_texture_rect(_gradient_texture(top, bottom), xywh(x, y, w, h), blend=False)


@lru_cache(maxsize=1)
def _rounded_rect_program(ctx):
    return ctx.program(
        vertex_shader="""
            #version 330
            uniform WindowBlock { mat4 projection; mat4 view; } window;
            uniform vec4 rect;
            out vec2 offset;

            void main() {
                vec2 corner = vec2(gl_VertexID % 2, gl_VertexID / 2) * 2.0 - 1.0;
                offset = corner * (rect.zw * 0.5 + 2.0);
                gl_Position = window.projection * window.view * vec4(rect.xy + offset, 0.0, 1.0);
            }
        """,
        fragment_shader="""
            #version 330
            uniform vec4 rect;
            uniform float radius;
            uniform vec4 color;
            in vec2 offset;
            out vec4 fragment;

            void main() {
                vec2 corner = abs(offset) - rect.zw * 0.5 + radius;
                float distance_to_edge = length(max(corner, 0.0))
                    + min(max(corner.x, corner.y), 0.0) - radius;
                float feather = max(fwidth(distance_to_edge), 0.01);
                float coverage = 1.0 - smoothstep(-feather * 0.5, feather * 0.5, distance_to_edge);
                fragment = vec4(color.rgb, color.a * coverage);
            }
        """,
    )


def draw_round_rect(x: float, y: float, w: float, h: float, color, radius: float = 14.0) -> None:
    if w <= 0.0 or h <= 0.0:
        return
    ctx = arcade.get_window().ctx
    program = _rounded_rect_program(ctx)
    program["rect"] = x, y, w, h
    program["radius"] = clamp(radius, 0.0, min(w, h) / 2.0)
    program["color"] = arcade.types.Color.from_iterable(color).normalized
    with ctx.enabled(ctx.BLEND):
        ctx.geometry_empty.render(program, mode=ctx.TRIANGLE_STRIP, vertices=4)


# --- Текст: кэш объектов arcade.Text (draw_text в arcade медленный) ---------

_TEXT_CACHE: dict[tuple, list] = {}


def _get_text(text: str, size: float, anchor_x: str, anchor_y: str, bold: bool) -> list:
    key = (text, size, anchor_x, anchor_y, bold)
    entry = _TEXT_CACHE.get(key)
    if entry is None:
        if len(_TEXT_CACHE) > 900:
            _TEXT_CACHE.clear()
        obj = arcade.Text(
            text, 0.0, 0.0, (255, 255, 255, 255), size,
            anchor_x=anchor_x, anchor_y=anchor_y, bold=bold,
        )
        entry = [obj, 0.0, 0.0, (255, 255, 255, 255)]
        _TEXT_CACHE[key] = entry
    return entry


def _place_and_draw(entry: list, x: float, y: float, color) -> None:
    obj = entry[0]
    if len(color) == 3:
        color = (color[0], color[1], color[2], 255)
    else:
        color = (int(color[0]), int(color[1]), int(color[2]), int(color[3]))
    if entry[1] != x or entry[2] != y:
        obj.x = x
        obj.y = y
        entry[1] = x
        entry[2] = y
    if entry[3] != color:
        obj.color = color
        entry[3] = color
    obj.draw()


def draw_text(
    text,
    x: float,
    y: float,
    color,
    size: float = 16.0,
    anchor_x: str = "center",
    anchor_y: str = "center",
    bold: bool = False,
    shadow: bool = False,
):
    text = str(text)
    if not text:
        return
    entry = _get_text(text, float(round(size)), anchor_x, anchor_y, bold)
    if shadow:
        base_alpha = color[3] if len(color) > 3 else 255
        _place_and_draw(entry, x + 2.0, y - 2.0, (8, 6, 16, int(base_alpha * 0.7)))
    _place_and_draw(entry, x, y, color)


def text_width(text: str, size: float, bold: bool = False) -> float:
    entry = _get_text(str(text), float(round(size)), "left", "center", bold)
    try:
        return float(entry[0].content_width)
    except Exception:
        return len(text) * size * 0.55


def draw_wavy_text(text: str, cx: float, y: float, color, size: float, t: float, amp: float = 6.0, shadow: bool = True):
    widths = [text_width(ch, size, True) if ch != " " else size * 0.35 for ch in text]
    total = sum(widths)
    x = cx - total / 2.0
    for i, ch in enumerate(text):
        w = widths[i]
        if ch != " ":
            draw_text(ch, x, y + math.sin(t * 2.4 + i * 0.55) * amp, color, size,
                      anchor_x="left", bold=True, shadow=shadow)
        x += w
