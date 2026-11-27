from __future__ import annotations
import math
import random
from dataclasses import dataclass
import arcade
from ..constants import *
from ..graphics.math_utils import *
from ..graphics.drawing import *
from ..graphics.icons import draw_heart


@dataclass(slots=True)
class Particle:
    kind: str
    x: float
    y: float
    vx: float
    vy: float
    life: float
    total: float
    size: float
    color: tuple
    gravity: float = 0.0
    drag: float = 0.0
    angle: float = 0.0
    spin: float = 0.0
    grow: float = 0.0
    target: tuple | None = None
    delay: float = 0.0
    aspect: float = 1.0


class ParticleSystem:
    def __init__(self) -> None:
        self.items: list[Particle] = []
        self.quality = 1.0
        self.arrived = 0
        self.rng = random.Random()

    def clear(self) -> None:
        self.items.clear()
        self.arrived = 0

    def pop_arrived(self) -> int:
        n = self.arrived
        self.arrived = 0
        return n

    def _add(self, p: Particle) -> None:
        if len(self.items) < MAX_PARTICLES:
            self.items.append(p)

    def count(self, n: float) -> int:
        if self.quality <= 0.0:
            return 0
        return max(1, int(n * self.quality))

    def burst(self, x, y, color, n=14, speed=(80, 280), size=(3, 7), life=(0.4, 0.9),
              gravity=420.0, kind="dot", drag=0.6, spread=math.tau, direction=0.0, grow=0.0):
        r = self.rng
        for _ in range(self.count(n)):
            ang = direction + r.uniform(-spread / 2, spread / 2)
            sp = r.uniform(*speed)
            lf = r.uniform(*life)
            self._add(Particle(kind, x, y, math.cos(ang) * sp, math.sin(ang) * sp, lf, lf,
                               r.uniform(*size), color, gravity, drag,
                               r.uniform(0, 360), r.uniform(-300, 300), grow))

    def ring(self, x, y, color, life=0.5, size=10.0, grow=360.0, *, aspect=1.0):
        if self.quality <= 0.0:
            return
        self._add(Particle("ring", x, y, 0, 0, life, life, size, color, grow=grow, aspect=aspect))

    def bubble(self, x, y, color):
        r = self.rng
        if self.quality <= 0.0:
            return
        lf = r.uniform(0.6, 1.1)
        self._add(Particle("bubble", x, y, r.uniform(-14, 14), r.uniform(30, 70), lf, lf,
                           r.uniform(3, 7), color, 0.0, 0.2))

    def smoke(self, x, y, color=(210, 205, 230), size=14.0, life=1.2, vy=40.0):
        r = self.rng
        if self.quality <= 0.0:
            return
        lf = life * r.uniform(0.8, 1.2)
        self._add(Particle("smoke", x, y, r.uniform(-14, 14), vy, lf, lf, size, color, 0.0, 0.5, grow=24.0))

    def sparkle(self, x, y, color=(255, 240, 180), size=7.0, life=0.8, vy=22.0):
        r = self.rng
        if self.quality <= 0.0:
            return
        lf = life * r.uniform(0.7, 1.2)
        self._add(Particle("star", x, y, r.uniform(-12, 12), vy, lf, lf, size * r.uniform(0.6, 1.2), color,
                           0.0, 0.3, r.uniform(0, 90), r.uniform(-120, 120)))

    def coin(self, x, y, target):
        r = self.rng
        ang = r.uniform(0.3, math.pi - 0.3)
        sp = r.uniform(240, 520)
        self._add(Particle("coin", x, y, math.cos(ang) * sp, math.sin(ang) * sp, 3.0, 3.0, 11.0,
                           GOLD_COLOR, 900.0, 1.5, 0.0, r.uniform(500, 900), 0.0, target, r.uniform(0.3, 0.5)))

    def update(self, dt: float) -> None:
        alive: list[Particle] = []
        for p in self.items:
            p.life -= dt
            if p.kind == "coin" and p.target is not None:
                if p.total - p.life > p.delay:
                    dx = p.target[0] - p.x
                    dy = p.target[1] - p.y
                    dist = math.hypot(dx, dy)
                    if dist < 34.0 or p.life <= 0.0:
                        self.arrived += 1
                        continue
                    pull = 4200.0 * dt
                    p.vx += dx / dist * pull
                    p.vy += dy / dist * pull
                    p.gravity = 0.0
                    p.vx *= 0.93
                    p.vy *= 0.93
            elif p.life <= 0.0:
                continue
            p.vy -= p.gravity * dt
            damp = 1.0 / (1.0 + p.drag * dt)
            p.vx *= damp
            p.vy *= damp
            p.x += p.vx * dt
            p.y += p.vy * dt
            p.angle += p.spin * dt
            p.size = max(0.0, p.size + p.grow * dt) if p.kind not in ("ring",) else p.size + p.grow * dt
            alive.append(p)
        self.items = alive

    def draw(self) -> None:
        for p in self.items:
            t = clamp(p.life / max(0.001, p.total), 0.0, 1.0)
            kind = p.kind
            if kind == "dot":
                arcade.draw_circle_filled(p.x, p.y, max(0.5, p.size * (0.4 + 0.6 * t)), with_alpha(p.color, 255 * min(1.0, t * 1.6)))
            elif kind == "spark":
                ex = p.x - p.vx * 0.035
                ey = p.y - p.vy * 0.035
                arcade.draw_line(p.x, p.y, ex, ey, with_alpha(p.color, 255 * t), max(1.0, p.size * 0.5))
            elif kind == "star":
                a = 255 * math.sin(t * math.pi)
                s = p.size
                draw_rect(p.x, p.y, s * 2.6, s * 0.55, with_alpha(p.color, a), p.angle)
                draw_rect(p.x, p.y, s * 2.6, s * 0.55, with_alpha(p.color, a), p.angle + 90.0)
                arcade.draw_circle_filled(p.x, p.y, s * 0.45, with_alpha((255, 255, 255), a))
            elif kind == "ring":
                diameter = max(2.0, p.size * 2.0)
                arcade.draw_ellipse_outline(p.x, p.y, diameter, diameter * p.aspect,
                                            with_alpha(p.color, 225 * t ** 2), 1.0 + t * 2.0)
            elif kind == "bubble":
                arcade.draw_circle_filled(p.x, p.y, p.size, with_alpha(p.color, 90 * t))
                arcade.draw_circle_outline(p.x, p.y, p.size, with_alpha((255, 255, 255), 170 * t), 1)
            elif kind == "smoke":
                draw_glow(p.x, p.y, p.size * 2.8, p.size * 2.35, p.color, 105 * t * (1.0 - t * 0.65))
            elif kind == "coin":
                w = max(3.0, abs(math.cos(math.radians(p.angle))) * p.size * 2.0)
                arcade.draw_ellipse_filled(p.x, p.y, w, p.size * 2.0, GOLD_DARK)
                arcade.draw_ellipse_filled(p.x, p.y, w * 0.7, p.size * 1.5, GOLD_COLOR)
            elif kind == "heart":
                draw_heart(p.x, p.y, p.size * 2.0, with_alpha(p.color, 230 * min(1.0, t * 2.0)))
            elif kind == "confetti":
                draw_rect(p.x, p.y, p.size * 1.6, p.size * 0.8, with_alpha(p.color, 255 * min(1.0, t * 2.5)), p.angle)
            elif kind == "snow":
                arcade.draw_circle_filled(p.x, p.y, p.size, with_alpha((235, 248, 255), 220 * min(1.0, t * 2.0)))
            elif kind == "glow":
                draw_glow(p.x, p.y, p.size * 3.6, p.size * 3.6, p.color, 125 * t)
            elif kind == "rune":
                a = 190 * math.sin(t * math.pi)
                arcade.draw_circle_outline(p.x, p.y, p.size, with_alpha(p.color, a), 2)
                draw_rect(p.x, p.y, p.size * 1.25, 2.0, with_alpha(p.color, a), p.angle)
                draw_rect(p.x, p.y, p.size * 1.25, 2.0, with_alpha(p.color, a), p.angle + 90.0)
