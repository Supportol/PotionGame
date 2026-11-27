from __future__ import annotations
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

    def draw(self, mouse_x: float, mouse_y: float, unlocked: bool, enabled: bool, hotkey: int, time: float):
        rect = self.rect
        hover = unlocked and enabled and rect.contains(mouse_x, mouse_y)
        k = 1.0 + (0.05 if hover else 0.0) - self.press * 0.10
        w, h = rect.width * k, rect.height * k
        cx = rect.center_x
        cy = rect.center_y + (4.0 if hover else 0.0) * 0.0 + (2.0 if hover else 0.0)
        background = PANEL_COLOR if unlocked else (40, 37, 56)

        draw_panel(cx, cy, w, h, background, GOLD_COLOR if hover else (25, 22, 36), lw=2 if hover else 1)
        if hover:
            draw_rect(cx, cy, w, h, with_alpha((255, 255, 255), 22))

        bob = math.sin(time * 2.0 + hotkey) * 2.0 if hover else 0.0
        if unlocked:
            draw_ingredient_icon(self.ing.id, cx, cy + 12.0 + bob, 1.0 * k, background)
        draw_text(self.ing.short, cx, cy - h / 2.0 + 14.0, TEXT_COLOR, 12.0)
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
