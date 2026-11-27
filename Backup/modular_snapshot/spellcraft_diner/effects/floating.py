from __future__ import annotations
import math
from dataclasses import dataclass
from ..constants import *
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
        k = ease_in_out(self.t / self.dur)
        return (lerp(self.x0, self.x1, k),
                lerp(self.y0, self.y1, k) + math.sin(k * math.pi) * 110.0)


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
        alpha = 255.0 * clamp(self.timer / max(0.001, self.total) * 1.8, 0.0, 1.0)
        pop = 1.0 + 0.55 * max(0.0, 1.0 - age / 0.18)
        draw_text(self.text, self.x, self.y, with_alpha(self.color, alpha), self.size * pop, bold=True, shadow=True)




# ---------------------------------------------------------------------------
# UI примитивы
# ---------------------------------------------------------------------------
