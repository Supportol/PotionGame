from __future__ import annotations
import math
import arcade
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
