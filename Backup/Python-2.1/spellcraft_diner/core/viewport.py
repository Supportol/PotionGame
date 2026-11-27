from __future__ import annotations
from dataclasses import dataclass
from typing import Final
from ..constants import *


@dataclass(frozen=True, slots=True)
class ScreenMode:
    """Вариант отображения игры: полный экран или окно."""

    key: str
    label: str
    width: int
    height: int
    fullscreen: bool


# Режимы экрана, переключаются по кругу кнопкой в меню.
# "native" - полный экран в разрешении монитора.
SCREEN_MODES: Final[tuple[ScreenMode, ...]] = (
    ScreenMode("native", "Полный экран", 0, 0, True),
    ScreenMode("fullhd", "FullHD 1920x1080", 1920, 1080, True),
    ScreenMode("wide900", "1440x900", 1440, 900, True),
    ScreenMode("window_fullhd", "Окно 1920x1080", 1920, 1080, False),
    ScreenMode("window_900", "Окно 1440x900", 1440, 900, False),
    ScreenMode("hd720", "1280x720", 1280, 720, True),
    ScreenMode("window_720", "Окно 1280x720", 1280, 720, False),
)


def find_screen_mode(key: str) -> ScreenMode:
    """Находит режим экрана по ключу (с запасным вариантом)."""
    for mode in SCREEN_MODES:
        if mode.key == key:
            return mode
    return SCREEN_MODES[0]


@dataclass(frozen=True, slots=True)
class Viewport:
    """Видимая область игрового мира в координатах дизайна.

    scale - сколько пикселей окна приходится на единицу дизайна.
    Границы заданы в тех же координатах, что и весь интерфейс,
    поэтому элементы, привязанные к краям экрана, можно считать
    от этих границ, а не от фиксированных 1920x1080.
    """

    scale: float
    left: float
    right: float
    bottom: float
    top: float

    @property
    def width(self) -> float:
        return self.right - self.left

    @property
    def height(self) -> float:
        return self.top - self.bottom

    @property
    def center_x(self) -> float:
        return (self.left + self.right) / 2.0

    @property
    def center_y(self) -> float:
        return (self.bottom + self.top) / 2.0


def make_viewport(window_width: float, window_height: float) -> Viewport:
    """Считает масштаб и видимую область мира под размер окна."""
    scale = min(window_width / DESIGN_WIDTH, window_height / DESIGN_HEIGHT)
    visible_width = window_width / scale
    visible_height = window_height / scale
    center_x = DESIGN_WIDTH / 2.0
    center_y = DESIGN_HEIGHT / 2.0
    return Viewport(
        scale=scale,
        left=center_x - visible_width / 2.0,
        right=center_x + visible_width / 2.0,
        bottom=center_y - visible_height / 2.0,
        top=center_y + visible_height / 2.0,
    )
