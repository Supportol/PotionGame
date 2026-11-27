from __future__ import annotations
import math
import random
from dataclasses import dataclass, field
from ..constants import *
from ..data.potions import *
from ..data.ingredients import *
from ..graphics.math_utils import *
from ..graphics.cauldron import *


@dataclass(slots=True)
class Cauldron:
    x: float
    y: float
    capacity: int = 3
    contents: list[str] = field(default_factory=list)
    ready_potion: PotionDef | None = None
    explosion_timer: float = 0.0
    brew_timer: float = 0.0
    pending: PotionDef | None = None
    splash: float = 0.0

    @property
    def busy(self) -> bool:
        return self.brew_timer > 0.0

    def update(self, dt: float) -> str | None:
        """Возвращает 'ready' или 'boom', когда варка закончилась."""
        self.splash = max(0.0, self.splash - dt)
        if self.explosion_timer > 0.0:
            self.explosion_timer = max(0.0, self.explosion_timer - dt)
        if self.brew_timer > 0.0:
            self.brew_timer -= dt
            if self.brew_timer <= 0.0:
                self.brew_timer = 0.0
                self.contents.clear()
                if self.pending is not None:
                    self.ready_potion = self.pending
                    self.pending = None
                    return "ready"
                self.explosion_timer = 0.7
                return "boom"
        return None

    def add(self, kind: str) -> bool:
        if self.busy or self.ready_potion is not None or len(self.contents) >= self.capacity:
            return False
        self.contents.append(kind)
        self.splash = 0.35
        return True

    def clear(self):
        self.contents.clear()
        self.ready_potion = None
        self.explosion_timer = 0.0
        self.brew_timer = 0.0
        self.pending = None

    def take_potion(self) -> PotionDef | None:
        potion = self.ready_potion
        self.ready_potion = None
        return potion

    def start_brew(self, potion: PotionDef | None) -> None:
        self.pending = potion
        self.brew_timer = BREW_TIME

    @property
    def liquid_color(self):
        if self.explosion_timer > 0.0:
            return (255, 160, 70)
        if self.ready_potion is not None:
            return self.ready_potion.color
        if not self.contents:
            return (58, 56, 80)
        r = g = b = 0
        for kind in self.contents:
            c = INGREDIENTS[kind].color
            r += c[0]
            g += c[1]
            b += c[2]
        n = len(self.contents)
        return (r // n, g // n, b // n)

    def draw(self, time: float):
        liquid = self.liquid_color
        if self.busy:
            liquid = lerp_color(liquid, (255, 255, 255), 0.25 + 0.2 * math.sin(time * 20.0))
        shake = (self.brew_timer / BREW_TIME) if self.busy else 0.0
        splash = self.splash / 0.35
        draw_cauldron_shape(self.x, self.y, 1.0, liquid, time,
                            active=bool(self.contents) or self.ready_potion is not None,
                            shake=shake, flames=self.explosion_timer <= 0.0)
        if splash > 0.0:
            arcade.draw_ellipse_filled(self.x, self.y + 48.0, 150.0 + splash * 20.0, 34.0 + splash * 10.0,
                                       with_alpha((255, 255, 255), 55 * splash))

        start_x = self.x - (self.capacity - 1) * 22.0
        for i in range(self.capacity):
            slot_x = start_x + i * 44.0
            if i < len(self.contents):
                arcade.draw_circle_filled(slot_x, self.y + 100.0, 15.0, (20, 18, 30))
                draw_ingredient_icon(self.contents[i], slot_x, self.y + 100.0, 0.55, (20, 18, 30))
            else:
                arcade.draw_circle_outline(slot_x, self.y + 100.0, 13.0, (86, 80, 112), 2)

        if self.busy:
            progress = 1.0 - self.brew_timer / BREW_TIME
            arcade.draw_arc_outline(self.x, self.y + 12.0, 226.0, 176.0,
                                    with_alpha(GOLD_COLOR, 190), -90.0, -90.0 + 360.0 * progress, 5)
        if self.ready_potion is not None:
            glow = with_alpha(self.ready_potion.color, 46 + int(24 * math.sin(time * 4.0)))
            arcade.draw_circle_filled(self.x, self.y + 44.0, 84.0, glow)
            for i in range(10):
                a = time * 0.35 + i * math.tau / 10.0
                inner = 102.0 + 4.0 * math.sin(time * 3.0 + i)
                outer = inner + 14.0
                arcade.draw_line(self.x + math.cos(a) * inner, self.y + 44.0 + math.sin(a) * inner,
                                 self.x + math.cos(a) * outer, self.y + 44.0 + math.sin(a) * outer,
                                 with_alpha(self.ready_potion.color, 95), 2)

        if self.explosion_timer > 0.0:
            alpha = 220.0 * clamp(self.explosion_timer / 0.7, 0.0, 1.0)
            arcade.draw_circle_filled(self.x, self.y + 30.0, 86.0, with_alpha((255, 190, 80), alpha))
            arcade.draw_circle_filled(self.x, self.y + 30.0, 50.0, with_alpha((255, 100, 60), alpha))





# ---------------------------------------------------------------------------
# Окно игры
# ---------------------------------------------------------------------------
