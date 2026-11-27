from __future__ import annotations
import math
from dataclasses import dataclass
import arcade
from ..constants import *
from ..data.ingredients import INGREDIENTS
from ..graphics.math_utils import *
from ..graphics.drawing import *
from ..graphics.icons import *


@dataclass(slots=True)
class FlyingItem:
    """Ингредиент, который летит из кнопки в котёл."""
    kind: str
    x0: float
    y0: float
    x1: float
    y1: float
    t: float = 0.0
    dur: float = 0.38

    @property
    def done(self) -> bool:
        return self.t >= self.dur

    @property
    def pos(self) -> tuple[float, float]:
        return self.position_at(self.t)

    def position_at(self, age: float) -> tuple[float, float]:
        progress = clamp(age / self.dur, 0.0, 1.0)
        k = ease_in_out(progress)
        arc = 76.0 + min(abs(self.x1 - self.x0) * 0.10, 65.0)
        return (lerp(self.x0, self.x1, k),
                lerp(self.y0, self.y1, k) + math.sin(progress * math.pi) * arc)

    def draw(self, quality: float) -> None:
        color = INGREDIENTS[self.kind].color
        trail_points = round(6 * quality)
        for i in range(trail_points, 0, -1):
            age = self.t - i * 0.022
            if age <= 0.0:
                continue
            x, y = self.position_at(age)
            arcade.draw_circle_filled(x, y, 8.0 - i * 0.85, with_alpha(color, 120 - i * 14))
        x, y = self.pos
        progress = clamp(self.t / self.dur, 0.0, 1.0)
        scale = 0.72 + math.sin(progress * math.pi) * 0.10 - progress * 0.26
        draw_glow(x, y, 63.0, 63.0, color, 160)
        draw_ingredient_icon(self.kind, x, y, scale, PANEL_COLOR)


@dataclass(slots=True)
class FloatingText:
    x: float
    y: float
    text: str
    color: tuple
    timer: float
    total: float
    size: float = 20.0

    def update(self, dt: float) -> None:
        self.timer = max(0.0, self.timer - dt)
        self.y += 42.0 * dt

    @property
    def dead(self) -> bool:
        return self.timer <= 0.0

    def draw(self) -> None:
        age = self.total - self.timer
        alpha = 255.0 * ease_out_cubic(age / 0.11) * ease_in_out(self.timer / 0.42)
        pop = 0.76 + 0.24 * ease_out_back(age / 0.28)
        draw_text(self.text, self.x, self.y, with_alpha(self.color, alpha), self.size * pop, bold=True, shadow=True)




# ---------------------------------------------------------------------------
# UI примитивы
# ---------------------------------------------------------------------------
