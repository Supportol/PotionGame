from __future__ import annotations
import math
from dataclasses import dataclass, field
from ..constants import *
from ..data.potions import *
from ..data.ingredients import *
from ..graphics.math_utils import *
from ..graphics.cauldron import *
from ..graphics.icons import draw_ingredient_icon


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
    splash_color: tuple = MAGIC_COLOR
    ready_age: float = 0.0
    liquid_tint: tuple = field(default=(58.0, 56.0, 80.0), init=False)
    slot_pulses: list[float] = field(default_factory=list, init=False)

    @property
    def busy(self) -> bool:
        return self.brew_timer > 0.0

    def update(self, dt: float) -> str | None:
        """Возвращает 'ready' или 'boom', когда варка закончилась."""
        self.splash = max(0.0, self.splash - dt)
        self.slot_pulses = [max(0.0, pulse - dt * 4.5) for pulse in self.slot_pulses]
        if self.ready_potion is not None:
            self.ready_age += dt
        blend = 1.0 - math.exp(-14.0 * dt)
        self.liquid_tint = tuple(lerp(old, new, blend) for old, new in zip(self.liquid_tint, self.liquid_color))
        if self.explosion_timer > 0.0:
            self.explosion_timer = max(0.0, self.explosion_timer - dt)
        if self.brew_timer > 0.0:
            self.brew_timer -= dt
            if self.brew_timer <= 0.0:
                self.brew_timer = 0.0
                self.contents.clear()
                self.slot_pulses.clear()
                if self.pending is not None:
                    self.ready_potion = self.pending
                    self.ready_age = 0.0
                    self.pending = None
                    return "ready"
                self.explosion_timer = 0.7
                return "boom"
        return None

    def add(self, kind: str) -> bool:
        if self.busy or self.ready_potion is not None or len(self.contents) >= self.capacity:
            return False
        self.contents.append(kind)
        self.slot_pulses.append(1.0)
        return True

    def splash_ingredient(self, color: tuple) -> None:
        self.splash = 0.35
        self.splash_color = color

    def clear(self):
        self.contents.clear()
        self.slot_pulses.clear()
        self.ready_potion = None
        self.ready_age = 0.0
        self.explosion_timer = 0.0
        self.brew_timer = 0.0
        self.pending = None
        self.splash = 0.0

    def take_potion(self) -> PotionDef | None:
        potion = self.ready_potion
        self.ready_potion = None
        self.ready_age = 0.0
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

    def draw(self, time: float, quality: float = 1.0):
        liquid = tuple(round(channel) for channel in self.liquid_tint)
        heat = 0.0
        if self.busy:
            heat = clamp(1.0 - self.brew_timer / BREW_TIME, 0.0, 1.0)
            liquid = lerp_color(liquid, (255, 236, 190), 0.12 + 0.38 * heat)
        lit = bool(self.contents) or self.ready_potion is not None
        if lit:
            draw_glow(self.x, self.y + 34.0, 375.0 + heat * 120.0, 255.0 + heat * 80.0, liquid,
                      60 + heat * 64)
        splash = self.splash / 0.35
        draw_cauldron_shape(self.x, self.y, 1.0, liquid, time,
                            active=lit, heat=heat, flames=self.explosion_timer <= 0.0)
        if splash > 0.0:
            spread = 1.0 - splash
            color = lerp_color(self.splash_color, (255, 245, 218), 0.45)
            arcade.draw_ellipse_outline(self.x, self.y + 51.0, 38.0 + spread * 107.0,
                                        10.0 + spread * 23.0, with_alpha(color, 210 * splash ** 2), 2)
            draw_glow(self.x, self.y + 55.0, 164.0, 58.0, color, 112 * splash ** 2)

        start_x = self.x - (self.capacity - 1) * 22.0
        for i in range(self.capacity):
            slot_x = start_x + i * 44.0
            if i < len(self.contents):
                ingredient = self.contents[i]
                color = INGREDIENTS[ingredient].color
                pulse = self.slot_pulses[i] if i < len(self.slot_pulses) else 0.0
                slot_y = self.y + 100.0 + math.sin(pulse * math.pi) * 6.0
                if pulse > 0.0:
                    draw_glow(slot_x, slot_y, 67.0, 67.0, color, 126 * pulse)
                arcade.draw_circle_filled(slot_x, slot_y, 16.0, (26, 22, 38))
                arcade.draw_circle_outline(slot_x, slot_y, 16.0, with_alpha(color, 95 + 115 * pulse), 1.5)
                draw_ingredient_icon(ingredient, slot_x, slot_y, 0.55 + 0.12 * pulse, (26, 22, 38))
            else:
                arcade.draw_circle_outline(slot_x, self.y + 100.0, 13.0, (86, 80, 112), 2)

        if self.busy and heat > 0.0:
            arcade.draw_ellipse_outline(self.x, self.y - 4.0, 238.0, 148.0, with_alpha(GOLD_COLOR, 40), 2)
            arcade.draw_arc_outline(self.x, self.y - 4.0, 238.0, 148.0,
                                    with_alpha(GOLD_COLOR, 220), -90.0, -90.0 + 360.0 * heat, 4)
            if quality > 0.0:
                self._draw_brew_orbits(time, liquid, heat, 2 if quality >= 1.0 else 1)

        if self.explosion_timer > 0.0:
            energy = clamp(self.explosion_timer / 0.7, 0.0, 1.0)
            draw_glow(self.x, self.y + 74.0, 410.0 - energy * 155.0, 245.0, (255, 107, 62), 245 * energy ** 3)

    def _draw_brew_orbits(self, time: float, liquid: tuple, heat: float, count: int) -> None:
        color = lerp_color(liquid, (255, 243, 193), 0.45)
        for i in range(count):
            angle = time * (4.5 + i) + i * math.pi
            points = []
            for j in range(18):
                a = angle - j * 0.12
                points.append((self.x + math.cos(a) * (83.0 + i * 18.0),
                               self.y + 55.0 + i * 25.0 + math.sin(a) * (13.0 + i * 5.0)))
            arcade.draw_line_strip(points, with_alpha(color, 72 + heat * 115), 2.0)
            arcade.draw_circle_filled(*points[0], 2.6 + heat * 1.8, with_alpha((255, 248, 217), 125 + heat * 130))





# ---------------------------------------------------------------------------
# Окно игры
# ---------------------------------------------------------------------------
