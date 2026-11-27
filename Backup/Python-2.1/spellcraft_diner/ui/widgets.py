from __future__ import annotations
import math
from dataclasses import dataclass
import arcade
from ..constants import *
from ..data.ingredients import *
from ..graphics.math_utils import *
from ..graphics.drawing import *
from ..graphics.icons import *


@dataclass(frozen=True, slots=True)
class Rect:
    center_x: float
    center_y: float
    width: float
    height: float

    def contains(self, x: float, y: float) -> bool:
        return (
            abs(x - self.center_x) <= self.width / 2.0
            and abs(y - self.center_y) <= self.height / 2.0
        )

    @property
    def left(self) -> float:
        return self.center_x - self.width / 2.0

    @property
    def right(self) -> float:
        return self.center_x + self.width / 2.0

    @property
    def top(self) -> float:
        return self.center_y + self.height / 2.0

    @property
    def bottom(self) -> float:
        return self.center_y - self.height / 2.0


@dataclass(slots=True)
class Button:
    rect: Rect
    label: str
    color: tuple
    text_color: tuple = TEXT_COLOR
    enabled: bool = True
    font_size: float = 18.0
    action: str = ""
    icon: str = ""
    active: bool = False
    sub: str = ""

    def contains(self, x: float, y: float) -> bool:
        return self.enabled and self.rect.contains(x, y)

@dataclass(slots=True)
class IngredientButton:
    ing: IngredientDef
    rect: Rect
    press: float = 0.0   # «сквош» при нажатии
    hover: float = 0.0

    def update(self, dt: float, hovered: bool) -> None:
        self.press = max(0.0, self.press - dt * 4.1)
        self.hover = lerp(self.hover, float(hovered), 1.0 - math.exp(-17.0 * dt))

    def draw(self, unlocked: bool, enabled: bool, hotkey: int, time: float):
        rect = self.rect
        hover = ease_out_cubic(self.hover)
        squash = self.press ** 2
        w = rect.width * (1.0 + hover * 0.035 + squash * 0.036)
        h = rect.height * (1.0 + hover * 0.035 - squash * 0.10)
        cx = rect.center_x
        cy = rect.center_y + hover * 3.0 - squash * 2.0
        color = self.ing.color
        background = lerp_color((43, 37, 64), color, 0.08 + 0.12 * hover) if unlocked else (35, 32, 48)
        border = lerp_color((72, 62, 92), color, 0.38 + hover * 0.55) if unlocked else (51, 45, 65)

        draw_glow(cx, cy, w * 1.85, h * 1.64, color, hover * 103 + squash * 54)
        draw_panel(cx, cy, w, h, background, border, lw=2 if unlocked else 1, radius=12.0)
        if unlocked:
            bob = math.sin(time * 4.0 + hotkey) * hover * 2.5
            draw_glow(cx, cy + 10.0, 75.0, 58.0, color, 72 + hover * 68)
            draw_ingredient_icon(self.ing.id, cx, cy + 12.0 + bob, 1.0 + hover * 0.10 - squash * 0.10, background)
        draw_text(self.ing.short, cx, cy - h / 2.0 + 14.0, TEXT_COLOR if unlocked else MUTED_TEXT_COLOR, 12.0)
        if unlocked:
            key_label = INGREDIENT_HOTKEYS[hotkey - 1] if 0 < hotkey <= len(INGREDIENT_HOTKEYS) else ""
            draw_text(key_label, rect.left + 11.0, rect.top - 11.0, with_alpha(MUTED_TEXT_COLOR, 190), 11.0, bold=True)

        if not unlocked:
            draw_rect(cx, cy, w, h, with_alpha((26, 23, 38), 150))
            draw_text("Редкая находка" if self.ing.rare else "Закрыто", cx, cy + 8.0,
                      GOLD_COLOR if self.ing.rare else MUTED_TEXT_COLOR, 11.0)
            if not self.ing.rare:
                draw_text(f"{self.ing.unlock_cost}", cx - 6.0, cy - 14.0, GOLD_COLOR, 12.0)
                draw_coin(cx + 20.0, cy - 14.0, 6.0)
            else:
                draw_text("после заказа", cx, cy - 14.0, MUTED_TEXT_COLOR, 10.0)
        elif not enabled:
            draw_rect(cx, cy, w, h, with_alpha((38, 34, 54), 100))


# ---------------------------------------------------------------------------
# Клиент
# ---------------------------------------------------------------------------
