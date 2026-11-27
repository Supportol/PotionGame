"""
Spellcraft Diner Deluxe 2.0 — магическая таверна.

Что нового в 2.0:
- переработанное главное меню, экран подготовки (режим + сложность), настройки;
- Книга рецептов (рецепты / ингредиенты / статистика) и быстрая панель рецептов в игре;
- VFX: частицы, пузырьки, искры, монетки летят в кошелёк, тряска экрана, вспышки, баннеры;
- анимации: появление клиентов, прыжки кнопок, полёт ингредиентов в котёл, варка;
- процедурные звуковые эффекты (файлы не нужны) + громкость музыки/звуков в настройках;
- перетаскивание зелья пальцем/мышью (drag & drop), горячие клавиши;
- новые механики: чаевые за скорость, золотые клиенты, умение «Песочные часы», «Оберег»;
- исправлены баги (см. README).

Музыка: рядом положите menu.mp3, shop.mp3, game.mp3 (не обязательно).
Зависимости: Python 3.10+, arcade 3.x
"""

from __future__ import annotations

import json
import math
import random
import struct
import sys
import tempfile
import wave
from dataclasses import dataclass, field
from enum import Enum, auto
from pathlib import Path
from typing import Final

import arcade

# ---------------------------------------------------------------------------
# Базовые константы
# ---------------------------------------------------------------------------

DESIGN_WIDTH: Final[int] = 1920
DESIGN_HEIGHT: Final[int] = 1080
SCREEN_TITLE: Final[str] = "Spellcraft Diner Deluxe"
GAME_VERSION: Final[str] = "2.0"

WINDOW_RESOLUTIONS: Final[tuple[tuple[int, int], ...]] = (
    (1920, 1080),
    (1440, 900),
)

BG_COLOR = (26, 22, 38)
PANEL_COLOR = (48, 41, 70)
PANEL_LIGHT = (58, 49, 84)
TEXT_COLOR = (242, 233, 213)
GOLD_COLOR = (240, 199, 92)
GOLD_DARK = (176, 134, 48)
GOOD_COLOR = (115, 214, 133)
BAD_COLOR = (235, 96, 96)
MUTED_TEXT_COLOR = (198, 188, 220)
DISABLED_PANEL_COLOR = (62, 58, 78)
BOSS_COLOR = (96, 48, 100)
MAGIC_COLOR = (170, 140, 255)
ICE_COLOR = (150, 215, 255)

ADMIN_BG = (18, 14, 28)
ADMIN_PANEL = (40, 32, 56)
ADMIN_ACCENT = (255, 120, 220)
ADMIN_BTN = (68, 54, 92)
ADMIN_BTN_HOVER = (100, 78, 140)
ADMIN_ON = (86, 190, 110)
ADMIN_OFF = (170, 70, 80)

BREW_TIME: Final[float] = 0.55
MAX_PARTICLES: Final[int] = 700

# ---------------------------------------------------------------------------
# Разрешения и экраны
# ---------------------------------------------------------------------------




# ---------------------------------------------------------------------------
# Пути и сохранения
# ---------------------------------------------------------------------------

if getattr(sys, "frozen", False):
    BASE_DIR = Path(sys.executable).resolve().parent
else:
    BASE_DIR = Path(__file__).resolve().parent


def _pick_save_dir() -> Path:
    """Папка saves рядом с игрой; если писать туда нельзя — домашняя папка."""
    for candidate in (BASE_DIR / "saves", Path.home() / ".spellcraft_diner_deluxe"):
        try:
            candidate.mkdir(parents=True, exist_ok=True)
            probe = candidate / ".probe"
            probe.write_text("1", encoding="utf-8")
            probe.unlink()
            return candidate
        except Exception:
            continue
    return BASE_DIR


SAVE_DIR = _pick_save_dir()
SAVE_PATH = SAVE_DIR / "save.json"

FIRE = "fire"
ICE = "ice"
LEAF = "leaf"
MOON = "moon"
STONE = "stone"
HONEY = "honey"
SHADOW = "shadow"
STAR = "star"
BLOOD = "blood"


# ---------------------------------------------------------------------------
# Утилиты
# ---------------------------------------------------------------------------

def clamp(value: float, low: float, high: float) -> float:
    return max(low, min(high, value))


def with_alpha(color, alpha: float):
    return (color[0], color[1], color[2], int(clamp(alpha, 0, 255)))


def lerp(a: float, b: float, t: float) -> float:
    return a + (b - a) * clamp(t, 0.0, 1.0)


def lerp_color(c1, c2, t: float):
    t = clamp(t, 0.0, 1.0)
    return (
        int(lerp(c1[0], c2[0], t)),
        int(lerp(c1[1], c2[1], t)),
        int(lerp(c1[2], c2[2], t)),
    )


def ease_out_cubic(t: float) -> float:
    t = clamp(t, 0.0, 1.0)
    return 1.0 - (1.0 - t) ** 3


def ease_in_out(t: float) -> float:
    t = clamp(t, 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def ease_out_back(t: float) -> float:
    t = clamp(t, 0.0, 1.0)
    c1 = 1.70158
    c3 = c1 + 1.0
    return 1.0 + c3 * (t - 1.0) ** 3 + c1 * (t - 1.0) ** 2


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

# Определяем папку, где находится сам скрипт (игра)
# В собранном .exe (PyInstaller) это папка рядом с Game.exe,
# иначе сохранения писались бы во временную папку распаковки и терялись.

@dataclass(frozen=True, slots=True)
class IngredientDef:
    id: str
    name: str
    short: str
    color: tuple[int, int, int]
    unlock_cost: int
    base_unlocked: bool


INGREDIENT_DEFS = [
    IngredientDef(FIRE, "Красный корень", "Корень", (216, 85, 74), 0, True),
    IngredientDef(ICE, "Синий кристалл", "Кристалл", (93, 181, 235), 0, True),
    IngredientDef(LEAF, "Зелёный лист", "Лист", (97, 205, 122), 0, True),
    IngredientDef(MOON, "Лунная пыль", "Пыль", (196, 203, 246), 100, False),
    IngredientDef(STONE, "Каменная пудра", "Пудра", (170, 158, 148), 120, False),
    IngredientDef(HONEY, "Солнечный мёд", "Мёд", (240, 190, 80), 140, False),
    IngredientDef(SHADOW, "Теневая ягода", "Ягода", (120, 92, 150), 170, False),
    IngredientDef(STAR, "Звёздный фрукт", "Фрукт", (250, 214, 120), 200, False),
    IngredientDef(BLOOD, "Кровавая роза", "Роза", (210, 70, 90), 240, False),
]

INGREDIENTS = {item.id: item for item in INGREDIENT_DEFS}


# ---------------------------------------------------------------------------
# Данные зелий
# ---------------------------------------------------------------------------

@dataclass(frozen=True, slots=True)
class PotionDef:
    id: str
    name: str
    short: str
    color: tuple[int, int, int]
    price: int
    tier: int
    ingredients: tuple[str, ...]
    boss_only: bool = False

    @property
    def recipe(self) -> tuple[str, ...]:
        return tuple(sorted(self.ingredients))


def P(pid, name, short, color, price, tier, ingredients, boss_only=False):
    return PotionDef(pid, name, short, color, price, tier, tuple(ingredients), boss_only)


POTION_DEFS = [
    P("fire", "Огненное зелье", "Огонь", (236, 106, 62), 20, 0, (FIRE, FIRE)),
    P("ice", "Ледяное зелье", "Лёд", (104, 198, 238), 20, 0, (ICE, ICE)),
    P("heal", "Целебный эликсир", "Лечение", (102, 212, 132), 28, 0, (LEAF, LEAF)),
    P("steam", "Зелье Пара", "Пар", (207, 207, 222), 45, 0, (FIRE, ICE)),
    P("spicy_tea", "Острый чай", "Острота", (224, 132, 88), 24, 0, (FIRE, LEAF)),
    P("frost_leaf", "Ледяной лист", "Мороз", (136, 214, 190), 24, 0, (ICE, LEAF)),

    P("ash_broth", "Пепельный отвар", "Пепел", (168, 102, 84), 32, 1, (FIRE, MOON)),
    P("frost_venom", "Морозный яд", "Яд", (122, 188, 226), 34, 1, (ICE, SHADOW)),
    P("stone_skin", "Каменная кожа", "Камень", (166, 152, 141), 34, 1, (STONE, LEAF)),
    P("honey_heart", "Медовое сердце", "Мёд", (240, 190, 92), 34, 1, (HONEY, LEAF)),
    P("moon_glow", "Лунное сияние", "Луна", (214, 220, 255), 36, 1, (MOON, STAR)),
    P("shadow_cloak", "Плащ теней", "Тень", (116, 96, 146), 36, 1, (SHADOW, MOON)),
    P("star_fall", "Звездопад", "Звезда", (250, 214, 120), 38, 1, (STAR, FIRE)),
    P("blood_strength", "Кровавая сила", "Кровь", (214, 84, 84), 38, 1, (BLOOD, FIRE)),
    P("golden_shield", "Золотой щит", "Щит", (236, 192, 94), 38, 1, (STONE, HONEY)),
    P("mist_veil", "Туманная дымка", "Туман", (188, 204, 220), 34, 1, (ICE, MOON)),
    P("thunder_tonic", "Громовой настой", "Гром", (226, 184, 86), 38, 1, (FIRE, STONE)),
    P("love_nectar", "Любовный нектар", "Нектар", (244, 158, 192), 40, 1, (HONEY, BLOOD)),
    P("night_vision", "Ночное зрение", "Ночь", (126, 110, 180), 36, 1, (SHADOW, LEAF)),
    P("sunburst", "Солнечный всплеск", "Солнце", (250, 200, 90), 38, 1, (FIRE, HONEY)),
    P("glacier", "Ледник", "Ледник", (120, 190, 220), 34, 1, (ICE, STONE)),
    P("forest_spirit", "Лесной дух", "Лес", (120, 200, 140), 34, 1, (LEAF, MOON)),
    P("dream_mead", "Сонный мёд", "Сон", (226, 204, 240), 38, 1, (MOON, HONEY)),
    P("nightmare", "Кошмар", "Кошмар", (94, 74, 120), 42, 1, (SHADOW, BLOOD)),
    P("comet", "Комета", "Комета", (150, 214, 240), 38, 1, (STAR, ICE)),
    P("meteor", "Метеор", "Метеор", (216, 150, 100), 38, 1, (STAR, STONE)),
    P("vampire_elixir", "Вампирский эликсир", "Вампир", (178, 70, 100), 42, 1, (BLOOD, MOON)),

    P("phoenix_rebirth", "Возрождение Феникса", "Феникс", (255, 140, 70), 60, 2, (FIRE, BLOOD, STAR)),
    P("world_tree", "Древо Мира", "Древо", (120, 220, 160), 62, 2, (LEAF, MOON, STAR)),
    P("titan_might", "Мощь Титана", "Титан", (190, 140, 110), 62, 2, (STONE, BLOOD, FIRE)),
    P("aurora_sky", "Аврора", "Аврора", (140, 220, 230), 64, 2, (ICE, MOON, STAR)),
    P("tempest", "Буря", "Буря", (170, 180, 240), 64, 2, (FIRE, ICE, STAR)),
    P("golem_heart", "Сердце Голема", "Голем", (170, 160, 150), 60, 2, (STONE, SHADOW, HONEY)),
    P("alchemist_gold", "Золото Алхимика", "Золото", (240, 210, 120), 62, 2, (HONEY, STONE, MOON)),
    P("black_frost", "Чёрный мороз", "Чёрный лёд", (90, 120, 160), 62, 2, (ICE, SHADOW, MOON)),
    P("white_flame", "Белое пламя", "Белый огонь", (240, 230, 220), 62, 2, (FIRE, MOON, HONEY)),
    P("green_storm", "Зелёный шторм", "Шторм", (110, 210, 120), 60, 2, (LEAF, ICE, STONE)),
    P("royal_jelly", "Королевское желе", "Желе", (250, 200, 140), 66, 2, (HONEY, STAR, BLOOD)),
    P("eternal_winter", "Вечная зима", "Зима", (170, 220, 240), 64, 2, (ICE, ICE, MOON)),
    P("dragon_breath", "Дыхание Дракона", "Дракон", (236, 90, 60), 66, 2, (FIRE, FIRE, STONE)),
    P("shadow_serpent", "Теневой змей", "Змей", (100, 80, 130), 62, 2, (SHADOW, SHADOW, LEAF)),
    P("star_blood", "Звёздная кровь", "Кровь звёзд", (220, 120, 150), 66, 2, (BLOOD, STAR, MOON)),

    P("rainbow_chaos", "Радужный хаос", "Хаос", (220, 160, 220), 90, 3, (FIRE, ICE, LEAF, STAR)),
    P("void_crown", "Корона Пустоты", "Пустота", (90, 60, 120), 110, 3, (SHADOW, BLOOD, MOON, STAR), boss_only=True),
    P("cosmic_soup", "Космический суп", "Космос", (150, 140, 220), 100, 3, (ICE, LEAF, HONEY, STAR), boss_only=True),
]

POTION_BY_ID = {p.id: p for p in POTION_DEFS}

RECIPE_TO_POTION_ID: dict[tuple[str, ...], str] = {}
for _potion in POTION_DEFS:
    _key = _potion.recipe
    if _key not in RECIPE_TO_POTION_ID:
        RECIPE_TO_POTION_ID[_key] = _potion.id


def potion_unlock_cost(potion: PotionDef) -> int:
    if potion.tier <= 0:
        return 0
    if potion.tier == 1:
        return 55
    if potion.tier == 2:
        return 120
    return 230


# ---------------------------------------------------------------------------
# Апгрейды
# ---------------------------------------------------------------------------




TIER_NAMES = ("Базовые", "Продвинутые", "Сложные", "Легендарные")


# ---------------------------------------------------------------------------
# Апгрейды
# ---------------------------------------------------------------------------

@dataclass(frozen=True, slots=True)
class UpgradeDef:
    id: str
    name: str
    desc: str
    base_cost: int
    max_level: int


UPGRADE_DEFS = [
    UpgradeDef("capacity", "Вместимость котла", "+1 слот для ингредиентов", 140, 2),
    UpgradeDef("patience", "Амулет терпения", "+1.2 сек. терпения клиентов", 90, 5),
    UpgradeDef("wealth", "Золотой черпак", "+10% монет за заказы", 110, 5),
    UpgradeDef("charm", "Колокольчик тишины", "Клиенты приходят немного реже", 100, 5),
    UpgradeDef("life", "Запасное сердце", "+1 жизнь", 160, 3),
    UpgradeDef("ward", "Оберег алхимика", "Прощает 1 ошибку за смену (за уровень)", 180, 2),
    UpgradeDef("hourglass", "Песочные часы", "Умение [Пробел]: останавливает терпение клиентов", 150, 3),
]

UPGRADES_BY_ID = {u.id: u for u in UPGRADE_DEFS}


class GameState(Enum):
    MENU = auto()
    SETUP = auto()
    SHOP = auto()
    BOOK = auto()
    SETTINGS = auto()
    HELP = auto()
    PLAYING = auto()
    PAUSE = auto()
    GAME_OVER = auto()



class ShopTab(Enum):
    UPGRADES = auto()
    INGREDIENTS = auto()
    POTIONS = auto()


class GameMode(Enum):
    CLASSIC = auto()
    RUSH = auto()
    ZEN = auto()

    @property
    def label(self) -> str:
        if self is GameMode.CLASSIC:
            return "Классика"
        if self is GameMode.RUSH:
            return "Раш"
        return "Дзен"

    @property
    def spawn_mult(self) -> float:
        if self is GameMode.RUSH:
            return 0.62
        if self is GameMode.ZEN:
            return 1.08
        return 1.0

    @property
    def patience_mult(self) -> float:
        if self is GameMode.RUSH:
            return 0.85
        if self is GameMode.ZEN:
            return 1.18
        return 1.0

    @property
    def score_mult(self) -> float:
        if self is GameMode.RUSH:
            return 1.25
        return 1.0


class Difficulty(Enum):
    EASY = auto()
    NORMAL = auto()
    HARD = auto()

    @property
    def label(self) -> str:
        if self is Difficulty.EASY:
            return "Легко"
        if self is Difficulty.NORMAL:
            return "Нормально"
        return "Тяжело"

    @property
    def base_lives(self) -> int:
        if self is Difficulty.EASY:
            return 4
        if self is Difficulty.NORMAL:
            return 3
        return 2

    @property
    def spawn_mult(self) -> float:
        if self is Difficulty.EASY:
            return 1.12
        if self is Difficulty.NORMAL:
            return 1.0
        return 0.84

    @property
    def patience_mult(self) -> float:
        if self is Difficulty.EASY:
            return 1.22
        if self is Difficulty.NORMAL:
            return 1.0
        return 0.8

    @property
    def score_mult(self) -> float:
        if self is Difficulty.EASY:
            return 0.8
        if self is Difficulty.NORMAL:
            return 1.0
        return 1.35


class Species(Enum):
    GOBLIN = auto()
    FAIRY = auto()
    GOLEM = auto()
    MUSHROOM = auto()
    SLIME = auto()
    DRAGON = auto()

    @property
    def label(self) -> str:
        if self is Species.GOBLIN:
            return "Гоблин"
        if self is Species.FAIRY:
            return "Фея"
        if self is Species.GOLEM:
            return "Голем"
        if self is Species.MUSHROOM:
            return "Грибочел"
        if self is Species.SLIME:
            return "Слизень"
        if self is Species.DRAGON:
            return "Дракон"
        return "Существо"

    @property
    def skin_color(self):
        if self is Species.GOBLIN:
            return (122, 186, 106)
        if self is Species.FAIRY:
            return (240, 206, 234)
        if self is Species.GOLEM:
            return (166, 152, 141)
        if self is Species.MUSHROOM:
            return (228, 197, 158)
        if self is Species.SLIME:
            return (132, 214, 192)
        if self is Species.DRAGON:
            return (190, 92, 86)
        return (180, 180, 180)

    @property
    def accent_color(self):
        if self is Species.GOBLIN:
            return (74, 128, 68)
        if self is Species.FAIRY:
            return (156, 122, 214)
        if self is Species.GOLEM:
            return (108, 98, 92)
        if self is Species.MUSHROOM:
            return (214, 92, 86)
        if self is Species.SLIME:
            return (230, 250, 245)
        if self is Species.DRAGON:
            return (240, 180, 90)
        return (120, 120, 120)


# ---------------------------------------------------------------------------
# Сохранения



# ---------------------------------------------------------------------------
# Сохранения
# ---------------------------------------------------------------------------

DEFAULT_SETTINGS: Final[dict] = {
    "music": 0.7,
    "sfx": 0.8,
    "shake": True,
    "particles": 2,   # 0 — выкл, 1 — мало, 2 — много
    "hints": False,   # подсказки рецептов на карточках клиентов
}

DEFAULT_STATS: Final[dict] = {
    "games": 0,
    "served": 0,
    "brewed": 0,
    "exploded": 0,
    "best_combo": 0,
    "play_time": 0.0,
    "coins_earned": 0,
    "bosses": 0,
    "golden": 0,
}


def default_save() -> dict:
    return {
        "version": 2,
        "coins": 0,
        "upgrades": {u.id: 0 for u in UPGRADE_DEFS},
        "ingredients": [ing.id for ing in INGREDIENT_DEFS if ing.base_unlocked],
        "potions": [p.id for p in POTION_DEFS if p.tier == 0],
        "best": {},
        "mode": "classic",
        "difficulty": "normal",
        "screen_mode": "native",
        "settings": dict(DEFAULT_SETTINGS),
        "stats": dict(DEFAULT_STATS),
    }


def _is_number(value) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def load_save() -> dict:
    data = default_save()
    try:
        if SAVE_PATH.exists():
            raw = json.loads(SAVE_PATH.read_text(encoding="utf-8"))
            if isinstance(raw, dict):
                if _is_number(raw.get("coins")):
                    data["coins"] = max(0, int(raw["coins"]))

                if isinstance(raw.get("upgrades"), dict):
                    for u in UPGRADE_DEFS:
                        val = raw["upgrades"].get(u.id, 0)
                        if _is_number(val):
                            data["upgrades"][u.id] = int(clamp(int(val), 0, u.max_level))

                if isinstance(raw.get("ingredients"), list):
                    data["ingredients"] = [
                        item for item in raw["ingredients"]
                        if isinstance(item, str) and item in INGREDIENTS
                    ]

                if isinstance(raw.get("potions"), list):
                    data["potions"] = [
                        item for item in raw["potions"]
                        if isinstance(item, str) and item in POTION_BY_ID
                    ]

                if isinstance(raw.get("best"), dict):
                    data["best"] = {
                        str(k): int(v)
                        for k, v in raw["best"].items()
                        if _is_number(v)
                    }

                if isinstance(raw.get("mode"), str):
                    data["mode"] = raw["mode"]
                if isinstance(raw.get("difficulty"), str):
                    data["difficulty"] = raw["difficulty"]
                if isinstance(raw.get("screen_mode"), str):
                    data["screen_mode"] = find_screen_mode(raw["screen_mode"]).key

                if isinstance(raw.get("settings"), dict):
                    s = raw["settings"]
                    for key in ("music", "sfx"):
                        if _is_number(s.get(key)):
                            data["settings"][key] = clamp(float(s[key]), 0.0, 1.0)
                    for key in ("shake", "hints"):
                        if isinstance(s.get(key), bool):
                            data["settings"][key] = s[key]
                    if _is_number(s.get("particles")):
                        data["settings"]["particles"] = int(clamp(int(s["particles"]), 0, 2))

                if isinstance(raw.get("stats"), dict):
                    for key, default in DEFAULT_STATS.items():
                        val = raw["stats"].get(key)
                        if _is_number(val):
                            data["stats"][key] = float(val) if isinstance(default, float) else int(val)
    except Exception:
        data = default_save()

    for ing in INGREDIENT_DEFS:
        if ing.base_unlocked and ing.id not in data["ingredients"]:
            data["ingredients"].append(ing.id)
    for potion in POTION_DEFS:
        if potion.tier == 0 and potion.id not in data["potions"]:
            data["potions"].append(potion.id)
    return data


def save_game(data: dict) -> None:
    try:
        tmp = SAVE_PATH.with_suffix(".tmp")
        tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
        tmp.replace(SAVE_PATH)   # атомарная запись: сохранение не портится при вылете
    except Exception:
        pass


def mode_from_name(name: str) -> GameMode:
    name = str(name).lower()
    for mode in GameMode:
        if mode.name.lower() == name:
            return mode
    return GameMode.CLASSIC


def difficulty_from_name(name: str) -> Difficulty:
    name = str(name).lower()
    for diff in Difficulty:
        if diff.name.lower() == name:
            return diff
    return Difficulty.NORMAL


# ---------------------------------------------------------------------------
# Музыка
# ---------------------------------------------------------------------------

def _find_music_dir() -> Path:
    if not getattr(sys, "frozen", False):
        return Path(__file__).resolve().parent
    exe_dir = Path(sys.executable).resolve().parent
    if any((exe_dir / name).exists() for name in ("menu.mp3", "game.mp3", "shop.mp3")):
        return exe_dir
    return Path(getattr(sys, "_MEIPASS", exe_dir))


MUSIC_DIR: Final[Path] = _find_music_dir()
MUSIC_FILES: Final[dict[str, Path]] = {
    "menu": MUSIC_DIR / "menu.mp3",
    "shop": MUSIC_DIR / "shop.mp3",
    "game": MUSIC_DIR / "game.mp3",
}
MUSIC_TARGET_VOLUME: Final[float] = 0.55
MUSIC_FADE_SPEED: Final[float] = 0.9


class MusicManager:
    """Фоновая музыка с плавными переходами, громкостью и «приглушением» на паузе."""

    def __init__(self) -> None:
        self.sounds: dict[str, arcade.Sound | None] = {}
        self.player = None
        self.current_track: str | None = None
        self.desired_track: str | None = None
        self.volume = 0.0
        self.master = 0.7
        self.duck = 1.0
        self.duck_target = 1.0

    def load_all(self) -> None:
        for name, path in MUSIC_FILES.items():
            try:
                self.sounds[name] = arcade.Sound(str(path), streaming=False) if path.exists() else None
            except Exception as exc:
                print(f"[music] Не удалось загрузить {path}: {exc}")
                self.sounds[name] = None

    def play(self, track_name: str) -> None:
        self.desired_track = track_name

    @property
    def target(self) -> float:
        return MUSIC_TARGET_VOLUME * self.master * self.duck

    def stop(self) -> None:
        self.desired_track = None
        self._stop_player()
        self.current_track = None
        self.volume = 0.0

    def _stop_player(self) -> None:
        if self.player is not None:
            try:
                arcade.stop_sound(self.player)
            except Exception:
                pass
        self.player = None

    def _apply(self) -> None:
        if self.player is not None:
            try:
                self.player.volume = self.volume
            except Exception:
                pass

    def update(self, dt: float) -> None:
        self.duck += (self.duck_target - self.duck) * min(1.0, dt * 6.0)
        if self.desired_track is None:
            return

        if self.current_track != self.desired_track:
            if self.player is not None:
                self.volume -= MUSIC_FADE_SPEED * dt
                if self.volume <= 0.0:
                    self.volume = 0.0
                    self._stop_player()
                    self.current_track = None
                    self._start_track(self.desired_track)
                else:
                    self._apply()
            else:
                self._start_track(self.desired_track)
            return

        if self.player is not None:
            target = self.target
            if self.volume < target:
                self.volume = min(target, self.volume + MUSIC_FADE_SPEED * dt)
            elif self.volume > target:
                self.volume = max(target, self.volume - 3.0 * dt)
            self._apply()

    def _start_track(self, name: str) -> None:
        sound = self.sounds.get(name)
        self.current_track = name
        self.volume = 0.0
        if sound is None:
            self.player = None
            return
        try:
            self.player = sound.play(volume=0.0, loop=True)
        except Exception as exc:
            print(f"[music] Не удалось запустить {name}: {exc}")
            self.player = None


# ---------------------------------------------------------------------------
# Звуковые эффекты: синтезируются при запуске (внешние файлы не нужны)
# ---------------------------------------------------------------------------

SAMPLE_RATE: Final[int] = 22050

# слой: (старт, длительность, f0, f1, форма, громкость, атака)
_NOTE = {"C5": 523.25, "D5": 587.33, "E5": 659.25, "G5": 783.99, "A5": 880.0,
         "B5": 987.77, "C6": 1046.5, "E6": 1318.5, "G6": 1568.0, "A4": 440.0,
         "E4": 329.6, "C4": 261.6, "G4": 392.0}


def _arp(notes, step=0.07, dur=0.16, shape="tri", vol=0.5):
    return [(i * step, dur, _NOTE[n], _NOTE[n], shape, vol, 0.004) for i, n in enumerate(notes)]


SFX_DEFS: Final[dict[str, tuple[float, list]]] = {
    "click": (0.09, [(0.0, 0.07, 700, 950, "tri", 0.5, 0.003)]),
    "tick": (0.05, [(0.0, 0.04, 1200, 1200, "sine", 0.25, 0.002)]),
    "pop": (0.14, [(0.0, 0.11, 380, 780, "sine", 0.7, 0.003)]),
    "whoosh": (0.2, [(0.0, 0.18, 0, 0, "noise", 0.25, 0.04)]),
    "brew": (0.6, [(0.0, 0.5, 150, 420, "tri", 0.35, 0.05), (0.0, 0.5, 0, 0, "noise", 0.12, 0.1)]),
    "ready": (0.5, _arp(["C5", "E5", "G5", "C6"], 0.07, 0.2)),
    "boom": (0.7, [(0.0, 0.65, 0, 0, "rumble", 1.0, 0.002), (0.0, 0.5, 140, 38, "sine", 0.9, 0.002)]),
    "coin": (0.3, [(0.0, 0.06, 988, 988, "square", 0.3, 0.002), (0.06, 0.2, 1319, 1319, "square", 0.3, 0.002)]),
    "serve": (0.6, _arp(["G5", "B5", "D5", "G6"], 0.06, 0.22)[:3] + [(0.18, 0.3, _NOTE["G6"], _NOTE["G6"], "tri", 0.5, 0.004)]),
    "lose": (0.55, [(0.0, 0.4, 420, 130, "saw", 0.45, 0.004), (0.0, 0.4, 210, 65, "square", 0.3, 0.004)]),
    "combo": (0.4, _arp(["E5", "G5", "C6"], 0.06, 0.16, "square", 0.3)),
    "boss": (1.0, [(0.0, 0.9, 98, 82, "saw", 0.5, 0.05), (0.0, 0.9, 147, 123, "square", 0.25, 0.05), (0.45, 0.4, 0, 0, "rumble", 0.5, 0.01)]),
    "gold": (0.6, _arp(["E5", "A5", "C6", "E6"], 0.07, 0.25, "sine", 0.4)),
    "gameover": (1.1, _arp(["G4", "E4", "C4"], 0.28, 0.5, "tri", 0.55)),
    "buy": (0.6, [(0.0, 0.06, 988, 988, "square", 0.25, 0.002)] + _arp(["C6", "E6", "G6"], 0.05, 0.2, "sine", 0.35)),
    "error": (0.3, [(0.0, 0.1, 160, 160, "square", 0.35, 0.003), (0.14, 0.12, 130, 130, "square", 0.35, 0.003)]),
    "hourglass": (0.9, [(0.0, 0.8, 260, 1000, "sine", 0.4, 0.05), (0.0, 0.7, 0, 0, "noise", 0.1, 0.2)]),
    "shield": (0.5, [(0.0, 0.4, 900, 300, "tri", 0.5, 0.003), (0.0, 0.3, 0, 0, "noise", 0.2, 0.003)]),
}


def _render_sound(total: float, layers: list) -> bytes:
    n = max(1, int(total * SAMPLE_RATE))
    buf = [0.0] * n
    rng = random.Random(11)
    for t0, dur, f0, f1, shape, vol, attack in layers:
        start = int(t0 * SAMPLE_RATE)
        count = max(1, int(dur * SAMPLE_RATE))
        phase = 0.0
        low = 0.0
        att = max(1.0, attack * SAMPLE_RATE)
        for i in range(count):
            idx = start + i
            if idx >= n:
                break
            p = i / count
            phase += (f0 + (f1 - f0) * p) / SAMPLE_RATE
            ph = phase % 1.0
            if shape == "sine":
                s = math.sin(ph * math.tau)
            elif shape == "square":
                s = 0.6 if ph < 0.5 else -0.6
            elif shape == "tri":
                s = 4.0 * abs(ph - 0.5) - 1.0
            elif shape == "saw":
                s = (2.0 * ph - 1.0) * 0.7
            elif shape == "rumble":
                low += (rng.uniform(-1, 1) - low) * 0.07
                s = low * 3.0
            else:
                low += (rng.uniform(-1, 1) - low) * 0.45
                s = low * 1.6
            env = min(1.0, i / att) * (1.0 - p) ** 2
            buf[idx] += s * vol * env
    peak = max(1e-6, max(abs(v) for v in buf))
    gain = 0.85 / peak if peak > 0.85 else 1.0
    return b"".join(struct.pack("<h", int(clamp(v * gain, -1.0, 1.0) * 32767)) for v in buf)


class SfxManager:
    def __init__(self) -> None:
        self.sounds: dict[str, arcade.Sound] = {}
        self.volume = 0.8
        self.clock = 0.0
        self._last: dict[str, float] = {}
        self._tmp = None

    def build(self) -> None:
        try:
            self._tmp = tempfile.TemporaryDirectory(prefix="sdd_sfx_")
            root = Path(self._tmp.name)
        except Exception:
            return
        for name, (total, layers) in SFX_DEFS.items():
            try:
                path = root / f"{name}.wav"
                with wave.open(str(path), "wb") as wf:
                    wf.setnchannels(1)
                    wf.setsampwidth(2)
                    wf.setframerate(SAMPLE_RATE)
                    wf.writeframes(_render_sound(total, layers))
                self.sounds[name] = arcade.Sound(str(path), streaming=False)
            except Exception as exc:
                print(f"[sfx] {name}: {exc}")

    def tick(self, dt: float) -> None:
        self.clock += dt

    def play(self, name: str, volume: float = 1.0, speed: float = 1.0, gap: float = 0.03) -> None:
        sound = self.sounds.get(name)
        vol = self.volume * volume
        if sound is None or vol <= 0.01:
            return
        if self.clock - self._last.get(name, -9.0) < gap:
            return
        self._last[name] = self.clock
        try:
            sound.play(volume=clamp(vol, 0.0, 1.0), speed=speed)
        except Exception:
            pass

    def close(self) -> None:
        try:
            if self._tmp is not None:
                self._tmp.cleanup()
        except Exception:
            pass


# ---------------------------------------------------------------------------
# Частицы и визуальные эффекты
# ---------------------------------------------------------------------------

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

    def ring(self, x, y, color, life=0.5, size=10.0, grow=360.0):
        if self.quality <= 0.0:
            return
        self._add(Particle("ring", x, y, 0, 0, life, life, size, color, grow=grow))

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
                arcade.draw_circle_outline(p.x, p.y, max(1.0, p.size), with_alpha(p.color, 220 * t), 3)
            elif kind == "bubble":
                arcade.draw_circle_filled(p.x, p.y, p.size, with_alpha(p.color, 90 * t))
                arcade.draw_circle_outline(p.x, p.y, p.size, with_alpha((255, 255, 255), 170 * t), 1)
            elif kind == "smoke":
                arcade.draw_circle_filled(p.x, p.y, p.size, with_alpha(p.color, 60 * t))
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

    def contains(self, x: float, y: float) -> bool:
        return self.enabled and self.rect.contains(x, y)


def draw_heart(cx: float, cy: float, size: float, color):
    radius = size / 4.0
    top_y = cy + radius * 0.4
    arcade.draw_circle_filled(cx - radius, top_y, radius, color)
    arcade.draw_circle_filled(cx + radius, top_y, radius, color)
    arcade.draw_triangle_filled(cx - size / 2.0, top_y, cx + size / 2.0, top_y, cx, cy - size / 2.0, color)


def draw_panel(cx, cy, w, h, fill=PANEL_COLOR, outline=(22, 19, 34), alpha=255, shadow=True, lw=2):
    if shadow:
        draw_rect(cx, cy - 5.0, w, h, with_alpha((0, 0, 0), alpha * 0.35))
    draw_rect(cx, cy, w, h, with_alpha(fill, alpha))
    draw_rect(cx, cy + h / 2.0 - 3.0, w - 4.0, 4.0, with_alpha((255, 255, 255), alpha * 0.10))
    if outline is not None:
        draw_outline(cx, cy, w, h, with_alpha(outline, alpha), lw)


def draw_coin(cx: float, cy: float, r: float = 10.0, alpha: int = 255):
    arcade.draw_circle_filled(cx, cy, r, with_alpha(GOLD_DARK, alpha))
    arcade.draw_circle_filled(cx, cy, r * 0.78, with_alpha(GOLD_COLOR, alpha))
    draw_rect(cx, cy, r * 0.28, r * 1.0, with_alpha(GOLD_DARK, alpha))


def draw_shield(cx: float, cy: float, size: float, color, alpha: int = 255):
    s = size / 2.0
    c = with_alpha(color, alpha)
    draw_rect(cx, cy + s * 0.25, s * 1.5, s * 1.1, c)
    arcade.draw_triangle_filled(cx - s * 0.75, cy - s * 0.3, cx + s * 0.75, cy - s * 0.3, cx, cy - s * 1.0, c)
    draw_rect(cx, cy + s * 0.1, s * 0.3, s * 1.0, with_alpha((255, 255, 255), alpha * 0.55))


def draw_hourglass(cx: float, cy: float, size: float, color, sand=GOLD_COLOR, fill: float = 1.0):
    s = size / 2.0
    draw_rect(cx, cy + s, s * 1.5, s * 0.22, color)
    draw_rect(cx, cy - s, s * 1.5, s * 0.22, color)
    arcade.draw_triangle_filled(cx - s * 0.65, cy + s * 0.9, cx + s * 0.65, cy + s * 0.9, cx, cy, with_alpha(color, 120))
    arcade.draw_triangle_filled(cx - s * 0.65, cy - s * 0.9, cx + s * 0.65, cy - s * 0.9, cx, cy, with_alpha(color, 120))
    top = clamp(fill, 0.0, 1.0)
    arcade.draw_triangle_filled(cx - s * 0.5 * top, cy + s * 0.8, cx + s * 0.5 * top, cy + s * 0.8, cx, cy + s * 0.05, sand)
    arcade.draw_triangle_filled(cx - s * 0.55, cy - s * 0.85, cx + s * 0.55, cy - s * 0.85, cx, cy - s * (0.85 - 0.8 * (1 - top)), sand)


def draw_icon(name: str, cx: float, cy: float, size: float, color) -> None:
    s = size / 2.0
    if name == "play":
        arcade.draw_triangle_filled(cx - s * 0.6, cy - s, cx - s * 0.6, cy + s, cx + s, cy, color)
    elif name == "shop":
        draw_coin(cx, cy, s)
    elif name == "book":
        draw_rect(cx - s * 0.5, cy, s * 0.95, s * 1.5, color)
        draw_rect(cx + s * 0.5, cy, s * 0.95, s * 1.5, with_alpha(color, 190))
        draw_rect(cx, cy, 2.0, s * 1.5, (30, 24, 44))
    elif name == "gear":
        arcade.draw_circle_filled(cx, cy, s * 0.8, color)
        for i in range(8):
            a = i * 45.0
            draw_rect(cx + math.cos(math.radians(a)) * s * 0.9, cy + math.sin(math.radians(a)) * s * 0.9,
                      s * 0.5, s * 0.5, color, a)
        arcade.draw_circle_filled(cx, cy, s * 0.35, (30, 24, 44))
    elif name == "help":
        draw_text("?", cx, cy, color, size * 1.2, bold=True)
    elif name == "exit":
        arcade.draw_line(cx - s * 0.7, cy - s * 0.7, cx + s * 0.7, cy + s * 0.7, color, 4)
        arcade.draw_line(cx - s * 0.7, cy + s * 0.7, cx + s * 0.7, cy - s * 0.7, color, 4)
    elif name == "back":
        arcade.draw_triangle_filled(cx + s * 0.6, cy - s, cx + s * 0.6, cy + s, cx - s, cy, color)
    elif name == "home":
        arcade.draw_triangle_filled(cx - s, cy, cx + s, cy, cx, cy + s, color)
        draw_rect(cx, cy - s * 0.4, s * 1.3, s * 0.9, color)


def draw_ingredient_icon(ing_id: str, cx: float, cy: float, s: float = 1.0, bg=PANEL_COLOR, alpha: int = 255):
    color = with_alpha(INGREDIENTS[ing_id].color, alpha)
    if ing_id == FIRE:
        arcade.draw_circle_filled(cx, cy, 17.0 * s, color)
        draw_rect(cx, cy - 22.0 * s, 7.0 * s, 13.0 * s, with_alpha((156, 88, 62), alpha))
        arcade.draw_circle_filled(cx + 6.0 * s, cy + 6.0 * s, 4.0 * s, with_alpha((255, 216, 190), alpha))
    elif ing_id == ICE:
        draw_rect(cx, cy, 26.0 * s, 26.0 * s, color, 45.0)
        draw_rect(cx - 4.0 * s, cy - 4.0 * s, 9.0 * s, 9.0 * s, with_alpha((255, 255, 255), alpha * 0.75), 45.0)
    elif ing_id == LEAF:
        arcade.draw_ellipse_filled(cx, cy, 36.0 * s, 20.0 * s, color, -28.0)
        draw_rect(cx, cy, 22.0 * s, 3.0 * s, with_alpha((38, 122, 66), alpha), -28.0)
    elif ing_id == MOON:
        arcade.draw_circle_filled(cx, cy, 15.0 * s, color)
        arcade.draw_circle_filled(cx + 7.0 * s, cy - 4.0 * s, 11.0 * s, bg)
    elif ing_id == STONE:
        arcade.draw_triangle_filled(cx - 16.0 * s, cy + 10.0 * s, cx + 16.0 * s, cy + 10.0 * s, cx, cy - 14.0 * s, color)
    elif ing_id == HONEY:
        arcade.draw_ellipse_filled(cx, cy, 30.0 * s, 24.0 * s, color)
        arcade.draw_circle_filled(cx - 5.0 * s, cy - 4.0 * s, 3.0 * s, with_alpha((255, 240, 190), alpha))
    elif ing_id == SHADOW:
        arcade.draw_circle_filled(cx, cy, 15.0 * s, color)
        arcade.draw_circle_filled(cx - 6.0 * s, cy - 3.0 * s, 3.0 * s, with_alpha((210, 190, 255), alpha))
        arcade.draw_circle_filled(cx + 6.0 * s, cy + 4.0 * s, 2.5 * s, with_alpha((210, 190, 255), alpha))
    elif ing_id == STAR:
        draw_rect(cx, cy, 30.0 * s, 8.0 * s, color, 45.0)
        draw_rect(cx, cy, 30.0 * s, 8.0 * s, color, -45.0)
        arcade.draw_circle_filled(cx, cy, 5.0 * s, with_alpha((255, 250, 220), alpha))
    elif ing_id == BLOOD:
        arcade.draw_ellipse_filled(cx, cy, 18.0 * s, 26.0 * s, color)
        arcade.draw_circle_filled(cx - 3.0 * s, cy - 5.0 * s, 3.0 * s, with_alpha((255, 190, 200), alpha))


def draw_potion_bottle(cx: float, cy: float, potion: PotionDef | None, scale: float = 1.0,
                       alpha: int = 255, time: float = 0.0, glow: bool = False):
    s = scale
    if potion is None:
        glass = with_alpha((92, 92, 112), alpha * 0.8)
        draw_rect(cx, cy - 10.0 * s, 40.0 * s, 44.0 * s, glass)
        arcade.draw_ellipse_filled(cx, cy - 32.0 * s, 40.0 * s, 14.0 * s, glass)
        draw_rect(cx, cy + 17.0 * s, 14.0 * s, 16.0 * s, glass)
        draw_rect(cx, cy + 30.0 * s, 20.0 * s, 9.0 * s, with_alpha((126, 96, 64), alpha))
        return

    if glow:
        arcade.draw_circle_filled(cx, cy - 4.0 * s, 52.0 * s, with_alpha(potion.color, 34 + 16 * math.sin(time * 4.0)))
    glass = with_alpha((214, 228, 240), alpha * 0.55)
    liquid = with_alpha(potion.color, alpha)
    light = with_alpha(lerp_color(potion.color, (255, 255, 255), 0.45), alpha)
    dark = with_alpha(lerp_color(potion.color, (0, 0, 0), 0.25), alpha)
    cork = with_alpha((172, 128, 88), alpha)

    draw_rect(cx, cy - 10.0 * s, 44.0 * s, 46.0 * s, glass)
    arcade.draw_ellipse_filled(cx, cy - 32.0 * s, 44.0 * s, 16.0 * s, glass)
    arcade.draw_ellipse_filled(cx, cy - 31.0 * s, 36.0 * s, 12.0 * s, dark)
    draw_rect(cx, cy - 14.0 * s, 36.0 * s, 32.0 * s, liquid)
    arcade.draw_ellipse_filled(cx, cy + 2.0 * s, 36.0 * s, 8.0 * s, light)
    draw_rect(cx, cy + 17.0 * s, 15.0 * s, 16.0 * s, glass)
    draw_rect(cx, cy + 26.0 * s, 22.0 * s, 5.0 * s, with_alpha((235, 244, 250), alpha * 0.7))
    draw_rect(cx, cy + 32.0 * s, 20.0 * s, 10.0 * s, cork)
    draw_rect(cx - 11.0 * s, cy - 8.0 * s, 5.0 * s, 24.0 * s, with_alpha((255, 255, 255), min(170, alpha)))
    by = cy - 20.0 * s + ((time * 18.0 + hash(potion.id) % 17) % 22.0) * s
    arcade.draw_circle_filled(cx + 6.0 * s, by, 2.2 * s, with_alpha((255, 255, 255), alpha * 0.55))



# ---------------------------------------------------------------------------
# Кнопка ингредиента
# ---------------------------------------------------------------------------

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
            draw_text(str(hotkey), rect.left + 11.0, rect.top - 11.0, with_alpha(MUTED_TEXT_COLOR, 150), 11.0)

        if not unlocked:
            draw_rect(cx, cy, w, h, with_alpha((26, 23, 38), 150))
            draw_text("Закрыто", cx, cy + 8.0, MUTED_TEXT_COLOR, 12.0)
            draw_text(f"{self.ing.unlock_cost}", cx - 6.0, cy - 14.0, GOLD_COLOR, 12.0)
            draw_coin(cx + 20.0, cy - 14.0, 6.0)
        elif not enabled:
            draw_rect(cx, cy, w, h, with_alpha((38, 34, 54), 100))


# ---------------------------------------------------------------------------
# Клиент
# ---------------------------------------------------------------------------

THANKS = ("Спасибо! Было вкусно!", "Великолепно!", "То, что нужно!", "Ммм, магия!", "Вы волшебник!")


@dataclass(slots=True)
class Client:
    uid: int
    species: Species
    desired_potion: PotionDef
    rect: Rect
    slot_index: int
    max_patience: float
    patience: float
    boss: bool = False
    golden: bool = False
    served_potion: PotionDef | None = None
    leave_timer: float = 0.0
    served_age: float = 0.0
    bob_seed: float = 0.0
    age: float = 0.0
    thanks: str = THANKS[0]
    gaze: tuple = (0.0, 0.0)

    def update(self, dt: float, frozen: bool = False):
        self.age += dt
        if self.served_potion is not None:
            self.leave_timer = max(0.0, self.leave_timer - dt)
            self.served_age += dt
        elif not frozen:
            self.patience = max(0.0, self.patience - dt)

    @property
    def expired(self) -> bool:
        return self.served_potion is None and self.patience <= 0.0

    @property
    def leaving(self) -> bool:
        return self.served_potion is not None and self.leave_timer <= 0.0

    @property
    def patience_ratio(self) -> float:
        if self.max_patience <= 0.0:
            return 0.0
        return clamp(self.patience / self.max_patience, 0.0, 1.0)

    def draw(self, mouse_x: float, mouse_y: float, carrying: bool, time: float,
             hints: bool = False, frozen: bool = False):
        rect = self.rect
        pop = ease_out_back(self.age / 0.5)
        fade = 1.0
        if self.served_potion is not None:
            fade = clamp(self.leave_timer / 0.35, 0.0, 1.0)
        a = 255.0 * fade
        ratio = self.patience_ratio
        danger = self.served_potion is None and ratio < 0.25
        dx = math.sin(time * 38.0 + self.bob_seed) * 2.0 if danger and not frozen else 0.0
        dy = (1.0 - pop) * -70.0
        cx = rect.center_x + dx
        cy = rect.center_y + dy
        hover = carrying and self.served_potion is None and rect.contains(mouse_x, mouse_y)

        card_color = (64, 54, 96) if hover else PANEL_LIGHT
        outline = GOLD_COLOR if hover else (72, 63, 100)
        if self.boss:
            card_color = (84, 46, 92) if hover else BOSS_COLOR
            outline = (190, 110, 200) if not hover else GOLD_COLOR
        elif self.golden:
            card_color = (96, 78, 52) if hover else (78, 64, 54)
            outline = GOLD_COLOR
        if danger:
            outline = lerp_color(outline, BAD_COLOR, 0.5 + 0.5 * math.sin(time * 9.0))
        if frozen and self.served_potion is None:
            outline = ICE_COLOR

        draw_panel(cx, cy, rect.width, rect.height, card_color, outline, alpha=a, lw=3 if hover or self.golden or self.boss else 2)
        if hover:
            draw_rect(cx, cy, rect.width, rect.height, with_alpha(GOLD_COLOR, 18 * fade))
        if frozen and self.served_potion is None:
            draw_rect(cx, cy, rect.width, rect.height, with_alpha(ICE_COLOR, 28))

        title = "БОСС" if self.boss else ("ЗОЛОТОЙ КЛИЕНТ" if self.golden else self.species.label)
        title_color = GOLD_COLOR if (self.boss or self.golden) else MUTED_TEXT_COLOR
        draw_text(title, cx, cy + rect.height / 2.0 - 16.0, with_alpha(title_color, a), 13.0, bold=self.boss or self.golden)

        self._draw_creature(cx, cy + rect.height / 2.0 - 92.0, time, mouse_x, mouse_y, pop, fade)

        bottom = cy - rect.height / 2.0
        if self.served_potion is None:
            draw_potion_bottle(cx - 82.0, bottom + 66.0, self.desired_potion, scale=0.68, time=time)
            draw_text(self.desired_potion.short, cx + 20.0, bottom + 76.0, TEXT_COLOR, 16.0, bold=True)
            if hints:
                ing = self.desired_potion.recipe
                n = len(ing)
                start = cx + 20.0 - (n - 1) * 17.0
                for i, ing_id in enumerate(ing):
                    draw_ingredient_icon(ing_id, start + i * 34.0, bottom + 50.0, 0.5, card_color)
            if hover:
                draw_text("Отдать!", cx + 20.0, bottom + 50.0, GOLD_COLOR, 13.0 + math.sin(time * 8.0), bold=True)
            self._draw_patience_bar(cx, bottom + 22.0, rect.width - 42.0, time, frozen)
        else:
            draw_text(self.thanks, cx, bottom + 60.0, with_alpha(GOOD_COLOR, a), 14.0, bold=True)
            for i in range(3):
                angle = time * 3.0 + i * 2.1
                hx = cx + math.sin(angle) * 54.0
                hy = cy + rect.height / 2.0 - 92.0 + math.cos(angle) * 36.0
                draw_heart(hx, hy, 12.0, with_alpha(self.served_potion.color, 170 * fade))

    def _draw_creature(self, x: float, y: float, time: float, mx: float, my: float, pop: float, fade: float):
        scale = (1.22 if self.boss else 1.0) * clamp(pop, 0.0, 1.25) * (0.4 + 0.6 * fade)
        bob = math.sin(time * 2.2 + self.bob_seed) * 3.0
        y += bob
        ratio = self.patience_ratio
        served = self.served_potion is not None
        sp = self.species

        if served:
            k = ease_out_cubic(self.served_age / 0.5)
            skin = lerp_color(sp.skin_color, self.served_potion.color, k)
            accent = lerp_color(sp.accent_color, (255, 255, 255), k)
            for i in range(3):
                radius = (48.0 + i * 12.0 + math.sin(time * 4.0 + i) * 4.0) * scale
                arcade.draw_circle_filled(x, y, radius, with_alpha(skin, max(18, 78 - i * 24) * fade))
        else:
            skin = sp.skin_color
            accent = sp.accent_color
            if self.boss:
                for i in range(3):
                    r = (58.0 + i * 12.0 + math.sin(time * 3.0 + i) * 5.0) * scale
                    arcade.draw_circle_filled(x, y, r, with_alpha((190, 70, 140), 40 - i * 10))
            if self.golden:
                arcade.draw_circle_filled(x, y, (54.0 + math.sin(time * 5.0) * 4.0) * scale, with_alpha(GOLD_COLOR, 46))
                skin = lerp_color(skin, GOLD_COLOR, 0.35)

        arcade.draw_ellipse_filled(x, y - 46.0 * scale, 70.0 * scale, 16.0 * scale, with_alpha((0, 0, 0), 70 * fade))

        if sp is Species.FAIRY and not served:
            flap = 1.0 + math.sin(time * 14.0) * 0.18
            arcade.draw_ellipse_filled(x - 36.0 * scale, y + 10.0, 22.0 * scale * flap, 38.0 * scale, with_alpha((220, 240, 255), 130), 20.0)
            arcade.draw_ellipse_filled(x + 36.0 * scale, y + 10.0, 22.0 * scale * flap, 38.0 * scale, with_alpha((220, 240, 255), 130), -20.0)

        if sp is Species.DRAGON:
            arcade.draw_triangle_filled(x - 38.0 * scale, y + 18.0, x - 14.0 * scale, y + 42.0, x - 4.0 * scale, y + 12.0, accent)
            arcade.draw_triangle_filled(x + 38.0 * scale, y + 18.0, x + 14.0 * scale, y + 42.0, x + 4.0 * scale, y + 12.0, accent)

        if sp is Species.SLIME:
            wob = 1.0 + math.sin(time * 3.0 + self.bob_seed) * 0.05
            arcade.draw_ellipse_filled(x, y, 74.0 * scale * wob, 56.0 * scale / wob, skin)
            arcade.draw_ellipse_filled(x - 14.0 * scale, y + 10.0 * scale, 18.0 * scale, 10.0 * scale, with_alpha((255, 255, 255), 120))
        else:
            arcade.draw_circle_filled(x, y, 32.0 * scale, skin)
            arcade.draw_circle_filled(x - 10.0 * scale, y + 12.0 * scale, 9.0 * scale, with_alpha((255, 255, 255), 28))

        if sp is Species.GOBLIN:
            arcade.draw_triangle_filled(x - 36.0 * scale, y + 18.0 * scale, x - 12.0 * scale, y + 30.0 * scale, x - 20.0 * scale, y + 2.0 * scale, accent)
            arcade.draw_triangle_filled(x + 36.0 * scale, y + 18.0 * scale, x + 12.0 * scale, y + 30.0 * scale, x + 20.0 * scale, y + 2.0 * scale, accent)
            arcade.draw_triangle_filled(x - 4.0 * scale, y - 2.0 * scale, x + 4.0 * scale, y - 2.0 * scale, x, y - 9.0 * scale, accent)
        elif sp is Species.FAIRY:
            arcade.draw_circle_filled(x, y + 32.0 * scale, 6.0 * scale, accent)
            arcade.draw_circle_filled(x, y + 32.0 * scale, 10.0 * scale, with_alpha(accent, 60))
        elif sp is Species.GOLEM:
            draw_rect(x, y + 25.0 * scale, 46.0 * scale, 10.0 * scale, accent)
            arcade.draw_line(x + 10.0 * scale, y + 30.0 * scale, x + 4.0 * scale, y + 14.0 * scale, accent, 2)
        elif sp is Species.MUSHROOM:
            arcade.draw_ellipse_filled(x, y + 24.0 * scale, 68.0 * scale, 32.0 * scale, accent)
            arcade.draw_circle_filled(x - 14.0 * scale, y + 28.0 * scale, 4.0 * scale, (250, 245, 235))
            arcade.draw_circle_filled(x + 12.0 * scale, y + 22.0 * scale, 5.0 * scale, (250, 245, 235))
        elif sp is Species.DRAGON:
            arcade.draw_triangle_filled(x - 14.0 * scale, y + 28.0 * scale, x - 4.0 * scale, y + 46.0 * scale, x + 4.0 * scale, y + 26.0 * scale, accent)
            arcade.draw_triangle_filled(x + 14.0 * scale, y + 28.0 * scale, x + 4.0 * scale, y + 46.0 * scale, x - 4.0 * scale, y + 26.0 * scale, accent)
            arcade.draw_ellipse_filled(x, y + 6.0 * scale, 22.0 * scale, 14.0 * scale, accent)

        # глаза следят за курсором
        gx, gy = clamp((mx - x) * 0.02, -2.5, 2.5), clamp((my - y) * 0.02, -2.0, 2.0)
        blink = (time + self.bob_seed * 3.0) % 3.6 < 0.12
        eye_y = y + 4.0 * scale
        for ex in (-11.0, 11.0):
            if blink:
                draw_rect(x + ex * scale, eye_y, 9.0 * scale, 2.0, (35, 32, 45))
            else:
                arcade.draw_circle_filled(x + ex * scale, eye_y, 5.5 * scale, (250, 250, 250))
                arcade.draw_circle_filled(x + ex * scale + gx, eye_y + gy, 2.4 * scale, (35, 32, 45))

        my_ = y - 12.0 * scale
        if served:
            arcade.draw_triangle_filled(x - 9.0 * scale, my_ + 1.0, x + 9.0 * scale, my_ + 1.0, x, my_ - 8.0 * scale, (60, 40, 50))
        elif ratio < 0.25:
            arcade.draw_line(x - 8.0 * scale, my_ - 3.0, x, my_ + 1.0, (60, 40, 50), 3)
            arcade.draw_line(x, my_ + 1.0, x + 8.0 * scale, my_ - 3.0, (60, 40, 50), 3)
            arcade.draw_line(x - 17.0 * scale, eye_y + 10.0, x - 5.0 * scale, eye_y + 6.0, (60, 40, 50), 3)
            arcade.draw_line(x + 17.0 * scale, eye_y + 10.0, x + 5.0 * scale, eye_y + 6.0, (60, 40, 50), 3)
            sx = x + 26.0 * scale
            sy = y + 14.0 * scale - ((time * 30.0) % 14.0)
            arcade.draw_circle_filled(sx, sy, 4.0, (130, 200, 255))
        elif ratio < 0.5:
            draw_rect(x, my_, 14.0 * scale, 3.0, (60, 40, 50))
        else:
            arcade.draw_line(x - 8.0 * scale, my_ + 1.0, x, my_ - 3.0, (60, 40, 50), 3)
            arcade.draw_line(x, my_ - 3.0, x + 8.0 * scale, my_ + 1.0, (60, 40, 50), 3)

        if self.boss:
            top = y + 46.0 * scale
            arcade.draw_triangle_filled(x - 18.0 * scale, top, x - 10.0 * scale, top + 18.0 * scale, x - 2.0 * scale, top, GOLD_COLOR)
            arcade.draw_triangle_filled(x - 6.0 * scale, top, x, top + 22.0 * scale, x + 6.0 * scale, top, GOLD_COLOR)
            arcade.draw_triangle_filled(x + 2.0 * scale, top, x + 10.0 * scale, top + 18.0 * scale, x + 18.0 * scale, top, GOLD_COLOR)
            arcade.draw_circle_filled(x, top + 2.0, 3.0 * scale, BAD_COLOR)

    def _draw_patience_bar(self, cx: float, cy: float, width: float, time: float, frozen: bool):
        height = 12.0
        draw_rect(cx, cy, width, height, (26, 22, 38))
        ratio = self.patience_ratio
        if ratio > 0.0:
            if frozen:
                color = ICE_COLOR
            elif ratio > 0.5:
                color = GOOD_COLOR
            elif ratio > 0.25:
                color = (238, 190, 86)
            else:
                color = lerp_color(BAD_COLOR, (255, 170, 150), 0.5 + 0.5 * math.sin(time * 12.0))
            fw = width * ratio
            draw_rect(cx - width / 2.0 + fw / 2.0, cy, fw, height, color)
            draw_rect(cx - width / 2.0 + fw / 2.0, cy + 3.0, fw, 3.0, with_alpha((255, 255, 255), 60))
        draw_outline(cx, cy, width, height, (70, 62, 96), 1)


# ---------------------------------------------------------------------------
# Котёл
# ---------------------------------------------------------------------------

def draw_cauldron_shape(x: float, y: float, s: float, liquid, time: float, active: bool, shake: float = 0.0, flames: bool = True):
    x += math.sin(time * 70.0) * 3.0 * shake
    draw_rect(x, y - 78.0 * s, 170.0 * s, 16.0 * s, (84, 58, 44))
    if flames:
        for i, dx in enumerate((-30.0, 0.0, 30.0)):
            flick = (7.0 + math.sin(time * 10.0 + i * 1.7) * 2.5 + shake * 4.0) * s
            arcade.draw_circle_filled(x + dx * s, y - 64.0 * s, flick * 1.6, with_alpha((240, 110, 50), 70))
            arcade.draw_circle_filled(x + dx * s, y - 64.0 * s, flick, (240, 140, 60))
            arcade.draw_circle_filled(x + dx * s, y - 66.0 * s, flick * 0.55, (255, 214, 120))
    # ручки
    arcade.draw_circle_outline(x - 98.0 * s, y + 16.0 * s, 14.0 * s, (38, 40, 62), max(2, int(5 * s)))
    arcade.draw_circle_outline(x + 98.0 * s, y + 16.0 * s, 14.0 * s, (38, 40, 62), max(2, int(5 * s)))
    arcade.draw_ellipse_filled(x, y, 190.0 * s, 140.0 * s, (52, 54, 80))
    arcade.draw_ellipse_filled(x, y - 10.0 * s, 160.0 * s, 100.0 * s, (62, 65, 96))
    arcade.draw_ellipse_filled(x - 44.0 * s, y - 6.0 * s, 20.0 * s, 70.0 * s, with_alpha((255, 255, 255), 26), 12.0)
    arcade.draw_ellipse_filled(x, y + 48.0 * s, 168.0 * s, 42.0 * s, (74, 78, 108))
    arcade.draw_ellipse_filled(x, y + 48.0 * s, 138.0 * s, 28.0 * s, liquid)
    arcade.draw_ellipse_filled(x - 18.0 * s, y + 50.0 * s, 60.0 * s, 10.0 * s, with_alpha((255, 255, 255), 50))
    if active:
        for i in range(4):
            sx = x + math.sin(time * 1.5 + i * 1.9) * 34.0 * s
            sy = y + 62.0 * s + ((time * 26.0 + i * 23.0) % 70.0) * s
            arcade.draw_circle_filled(sx, sy, (10.0 + (sy - y) * 0.05) * s, with_alpha((235, 235, 250), 22))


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

        if self.ready_potion is not None:
            glow = with_alpha(self.ready_potion.color, 46 + int(24 * math.sin(time * 4.0)))
            arcade.draw_circle_filled(self.x, self.y + 44.0, 84.0, glow)

        if self.explosion_timer > 0.0:
            alpha = 220.0 * clamp(self.explosion_timer / 0.7, 0.0, 1.0)
            arcade.draw_circle_filled(self.x, self.y + 30.0, 86.0, with_alpha((255, 190, 80), alpha))
            arcade.draw_circle_filled(self.x, self.y + 30.0, 50.0, with_alpha((255, 100, 60), alpha))





# ---------------------------------------------------------------------------
# Окно игры
# ---------------------------------------------------------------------------

MENU_CAULDRON = (1400.0, 400.0)
MENU_CAULDRON_SCALE = 1.7
COIN_HUD_POS_X = 700.0
RECIPES_PER_PAGE = 6


class GameWindow(arcade.Window):
    def __init__(self, screen_mode_key: str = "native"):
        mode = find_screen_mode(screen_mode_key)

        start_width = mode.width if mode.width else DESIGN_WIDTH
        start_height = mode.height if mode.height else DESIGN_HEIGHT

        super().__init__(
            start_width,
            start_height,
            SCREEN_TITLE,
            resizable=True,
            center_window=not mode.fullscreen,
        )
        self.background_color = BG_COLOR

        self.mouse_x = 0.0
        self.mouse_y = 0.0
        self.mouse_down = False
        self.game_time = 0.0
        self.dt = 1.0 / 60.0
        self._rng = random.Random()

        # Камера: равномерно масштабирует мир дизайна под окно
        self.camera = arcade.Camera2D(
            viewport=arcade.LBWH(0, 0, self.width, self.height),
            position=(0.0, 0.0),
            projection=arcade.LRBT(
                -DESIGN_WIDTH / 2.0,
                DESIGN_WIDTH / 2.0,
                -DESIGN_HEIGHT / 2.0,
                DESIGN_HEIGHT / 2.0,
            ),
        )
        self.frame = make_viewport(self.width, self.height)
        self.screen_mode_key = mode.key
        self.requested_screen_mode_key = mode.key

        self.save_data = load_save()
        self.wallet = int(self.save_data.get("coins", 0))
        self.mode = mode_from_name(self.save_data.get("mode", "classic"))
        self.difficulty = difficulty_from_name(self.save_data.get("difficulty", "normal"))

        self.state = GameState.MENU
        self.state_time = 0.0
        self.shop_tab = ShopTab.UPGRADES
        self.shop_page = 0
        self.shop_filter = 0
        self.book_tab = 0
        self.book_page = 0
        self.book_filter = 0
        self.settings_return = GameState.MENU
        self.confirm_reset = False

        # Админ-панель
        self.admin_open = False
        self.admin_god_mode = False
        self.admin_freeze_patience = False
        self.admin_no_explosion = False

        # Игровой UI
        self.client_slots = self._create_client_slots()
        self.potion_rect = Rect(1150.0, 210.0, 180.0, 190.0)
        self.ingredient_buttons = self._create_ingredient_buttons()
        self.brew_button = Button(Rect(790.0, 60.0, 170.0, 50.0), "Сварить", (116, 88, 166), action="brew")
        self.reset_button = Button(Rect(1000.0, 60.0, 200.0, 50.0), "Сбросить котёл", (150, 70, 78), action="reset")
        self.skill_rect = Rect(1190.0, 60.0, 130.0, 50.0)
        self.panel_rect = Rect(1620.0, 232.0, 520.0, 340.0)
        self.pause_button = Button(Rect(1215.0, 0.0, 110.0, 44.0), "Пауза", (74, 64, 102), font_size=14.0)

        # Эффекты
        self.floaters: list[FloatingText] = []
        self.particles = ParticleSystem()
        self.flying: list[FlyingItem] = []
        self.fade = 0.9
        self.trauma = 0.0
        self.flash = 0.0
        self.flash_color = (255, 255, 255)
        self.banner: tuple[str, tuple, float, float] | None = None
        self.disp_score = 0.0
        self.disp_wallet = float(self.wallet)
        self.score_bump = 0.0
        self.wallet_bump = 0.0
        self.carry_pos = (0.0, 0.0)
        self.drag_active = False
        self.drag_start = (0.0, 0.0)
        self.slider_drag: str | None = None
        self.buy_flash: dict[str, float] = {}
        self._hover: dict = {}
        self.panel_page = 0
        self.new_record = False
        self.unknown_recipe = False

        # Звук
        self.music = MusicManager()
        self.music.load_all()
        self.music.play("menu")
        self.sfx = SfxManager()
        self.sfx.build()

        self._reset_run()
        self.state = GameState.MENU

        # Применяем выбранный режим экрана и окончательно пересчитываем вьюпорт
        self.apply_screen_mode(self.screen_mode_key, save=False)
        self._sync_viewport()

    # -----------------------------------------------------------------------
    # Разрешение, камера и полный экран
    # -----------------------------------------------------------------------


    def _sync_viewport(self, width: int | None = None, height: int | None = None) -> None:
        """Пересчитывает масштаб мира под текущий размер окна."""
        if width is None or height is None:
            width, height = self.get_size()
        self.frame = make_viewport(width, height)

        self.camera.viewport = arcade.LBWH(0, 0, width, height)
        self.camera.projection = arcade.LRBT(
            self.frame.left,
            self.frame.right,
            self.frame.bottom,
            self.frame.top,
        )

        # Кнопка паузы привязана к правому верхнему углу экрана
        if hasattr(self, "pause_button"):
            self.pause_button.rect = Rect(
                self.frame.right - 115.0,
                self.frame.top - 35.0,
                110.0,
                44.0,
            )

    def _to_design(self, x: float, y: float) -> tuple[float, float]:
        """Переводит координаты окна (пиксели) в координаты дизайна."""
        width, height = self.get_size()
        scale = self.frame.scale
        return (
            (x - width / 2.0) / scale + DESIGN_WIDTH / 2.0,
            (y - height / 2.0) / scale + DESIGN_HEIGHT / 2.0,
        )

    def apply_screen_mode(self, key: str, save: bool = True) -> None:
        """Переключает игру в нужный режим экрана."""
        mode = find_screen_mode(key)
        self.screen_mode_key = mode.key
        self.requested_screen_mode_key = mode.key

        if mode.fullscreen:
            screen = None
            target_mode = None
            try:
                screen = self.get_window_screen()
            except Exception:
                screen = None

            if screen is not None and mode.width:
                try:
                    for candidate in screen.get_modes():
                        if candidate.width == mode.width and candidate.height == mode.height:
                            target_mode = candidate
                            break
                except Exception:
                    target_mode = None

            if mode.width and target_mode is None:
                # Монитор не умеет такое разрешение - остаёмся на нативном
                self.screen_mode_key = "native"
                try:
                    self.set_fullscreen(True, screen=screen)
                except Exception:
                    self.set_fullscreen(True)
            else:
                try:
                    self.set_fullscreen(True, screen=screen, mode=target_mode)
                except Exception:
                    self.set_fullscreen(True)
        else:
            try:
                self.set_fullscreen(False)
            except Exception:
                pass
            try:
                self.set_size(mode.width, mode.height)
                self.center_window()
            except Exception:
                pass

        self._sync_viewport()

        if save:
            self.save_data["screen_mode"] = self.screen_mode_key
            self.save_current()

    def cycle_screen_mode(self) -> None:
        """Переключает режим экрана по кругу."""
        keys = [mode.key for mode in SCREEN_MODES]
        try:
            index = keys.index(self.requested_screen_mode_key)
        except ValueError:
            index = 0
        self.apply_screen_mode(keys[(index + 1) % len(keys)])

    @property
    def screen_mode_label(self) -> str:
        return find_screen_mode(self.screen_mode_key).label

    # -----------------------------------------------------------------------
    # Вспомогательные свойства
    # -----------------------------------------------------------------------

    def upgrade_level(self, upgrade_id: str) -> int:
        return int(self.save_data["upgrades"].get(upgrade_id, 0))

    def capacity_level(self) -> int:
        return 3 + self.upgrade_level("capacity")

    def wealth_mult(self) -> float:
        return 1.0 + 0.1 * self.upgrade_level("wealth")

    def patience_bonus(self) -> float:
        return 1.2 * self.upgrade_level("patience")

    def charm_bonus(self) -> float:
        return 0.25 * self.upgrade_level("charm")

    def max_lives(self) -> int:
        if self.mode is GameMode.ZEN:
            return 99
        return self.difficulty.base_lives + self.upgrade_level("life")

    def owned_ingredient(self, ingredient_id: str) -> bool:
        return ingredient_id in self.save_data["ingredients"]

    def owned_potion(self, potion_id: str) -> bool:
        return potion_id in self.save_data["potions"]

    @property
    def best_key(self) -> str:
        return f"{self.mode.name.lower()}_{self.difficulty.name.lower()}"

    # -----------------------------------------------------------------------
    # Создание UI
    # -----------------------------------------------------------------------

    @staticmethod
    def _create_client_slots() -> list[Rect]:
        count = 4
        card_width = 270.0
        card_height = 220.0
        gap = 20.0
        total_width = count * card_width + (count - 1) * gap
        start_x = (DESIGN_WIDTH - total_width) / 2.0 + card_width / 2.0
        center_y = 560.0
        return [
            Rect(start_x + i * (card_width + gap), center_y, card_width, card_height)
            for i in range(count)
        ]

    @staticmethod
    def _create_ingredient_buttons() -> list[IngredientButton]:
        buttons: list[IngredientButton] = []
        for idx, ing in enumerate(INGREDIENT_DEFS):
            row = idx // 5
            col = idx % 5
            x = 75.0 + col * 110.0
            y = 250.0 - row * 115.0
            buttons.append(IngredientButton(ing, Rect(x, y, 100.0, 95.0)))
        return buttons

    # -----------------------------------------------------------------------
    # Управление запуском



    # -----------------------------------------------------------------------
    # Настройки, переходы, управление запуском
    # -----------------------------------------------------------------------

    def setting(self, key: str):
        return self.save_data.get("settings", {}).get(key, DEFAULT_SETTINGS[key])

    def stat_add(self, key: str, value=1) -> None:
        stats = self.save_data.setdefault("stats", dict(DEFAULT_STATS))
        stats[key] = stats.get(key, 0) + value

    def _go(self, state: GameState) -> None:
        if state is not self.state:
            self.state = state
            self.state_time = 0.0
            self.fade = max(self.fade, 0.8)
            self._hover.clear()
            self.slider_drag = None
            self.confirm_reset = False

    @property
    def skill_level(self) -> int:
        return self.upgrade_level("hourglass")

    def _reset_run(self):
        self.score = 0
        self.lives = self.max_lives()
        self.clients: list[Client] = []
        self.carried_potion: PotionDef | None = None
        self.spawn_timer = 1.2
        self.elapsed = 0.0
        self._next_client_id = 0
        self.next_boss_score = 500
        self.boss_active = False
        self.combo = 0
        self.combo_timer = 0.0
        self.message = ""
        self.message_timer = 0.0
        self.floaters.clear()
        self.flying.clear()
        self.particles.clear()
        self.banner = None
        self.shields = self.upgrade_level("ward")
        self.skill_cd = 0.0
        self.skill_cd_max = 1.0
        self.freeze_timer = 0.0
        self.drag_active = False
        self.new_record = False
        self.disp_score = 0.0
        self.panel_page = 0
        self.run_stats = {"served": 0, "best_combo": 0, "coins": 0, "brewed": 0}

        self.cauldron = Cauldron(x=800.0, y=210.0, capacity=self.capacity_level())
        self._set_message("Смешайте ингредиенты, сварите зелье и отдайте клиенту!", 6.0)

    def start_game(self):
        self._reset_run()
        self._go(GameState.PLAYING)
        self.save_data["mode"] = self.mode.name.lower()
        self.save_data["difficulty"] = self.difficulty.name.lower()
        self.stat_add("games")
        self.save_current()
        self.sfx.play("click")

    def return_to_menu(self):
        if self.state in (GameState.PAUSE, GameState.PLAYING):
            self._update_best()
        self.save_current()
        self._go(GameState.MENU)

    def save_current(self):
        self.save_data["coins"] = int(self.wallet)
        save_game(self.save_data)

    def _update_best(self) -> bool:
        best = self.save_data.setdefault("best", {})
        key = self.best_key
        if self.score > int(best.get(key, 0)):
            best[key] = int(self.score)
            return True
        return False

    def _set_message(self, text: str, duration: float = 4.0):
        self.message = text
        self.message_timer = duration

    def _sync_music(self):
        if self.state in (GameState.PLAYING, GameState.PAUSE, GameState.GAME_OVER):
            self.music.play("game")
        elif self.state is GameState.SHOP:
            self.music.play("shop")
        else:
            self.music.play("menu")

    # -----------------------------------------------------------------------
    # Эффекты
    # -----------------------------------------------------------------------

    def add_trauma(self, amount: float) -> None:
        self.trauma = min(1.0, self.trauma + amount)

    def do_flash(self, color, strength: float = 0.6) -> None:
        self.flash = max(self.flash, strength)
        self.flash_color = color

    def show_banner(self, text: str, color=GOLD_COLOR, duration: float = 2.0) -> None:
        self.banner = (text, color, duration, duration)

    def _coin_target(self) -> tuple[float, float]:
        return (COIN_HUD_POS_X, self.frame.top - 35.0)

    def _poof(self, rect: Rect, color=(220, 215, 240), n: int = 14) -> None:
        self.particles.burst(rect.center_x, rect.center_y + 20.0, color, n=n, speed=(40, 200),
                             size=(8, 18), life=(0.5, 0.9), gravity=-40.0, kind="smoke", drag=1.2, grow=30.0)
        self.particles.burst(rect.center_x, rect.center_y + 20.0, (255, 255, 255), n=8, speed=(80, 260),
                             size=(2, 4), life=(0.3, 0.6), gravity=200.0, kind="star")

    def _cauldron_ambient(self, dt: float) -> None:
        c = self.cauldron
        if c.contents or c.ready_potion is not None or c.busy:
            rate = 12.0 if c.busy else 6.0
            if self._rng.random() < dt * rate:
                self.particles.bubble(c.x + self._rng.uniform(-48, 48), c.y + 50.0, c.liquid_color)
            if self._rng.random() < dt * 2.0:
                self.particles.smoke(c.x + self._rng.uniform(-30, 30), c.y + 70.0, size=12.0)
        if c.ready_potion is not None and self._rng.random() < dt * 8.0:
            pr = self.potion_rect
            self.particles.sparkle(pr.center_x + self._rng.uniform(-50, 50), pr.center_y + self._rng.uniform(-60, 60),
                                   lerp_color(c.ready_potion.color, (255, 255, 255), 0.5))
        if c.busy and self._rng.random() < dt * 40.0:
            a = self._rng.uniform(0, math.tau)
            self.particles.burst(c.x + math.cos(a) * 60.0, c.y + 50.0, lerp_color(c.liquid_color, (255, 255, 255), 0.4),
                                 n=1, speed=(30, 90), size=(2, 4), life=(0.3, 0.5), gravity=-120.0, kind="spark")

    # -----------------------------------------------------------------------
    # Обновление
    # -----------------------------------------------------------------------

    def on_update(self, delta_time: float):
        dt = min(delta_time, 0.05)
        self.dt = dt
        self.game_time += dt
        self.state_time += dt

        self.sfx.tick(dt)
        self.sfx.volume = float(self.setting("sfx"))
        self.music.master = float(self.setting("music"))
        self.music.duck_target = 0.4 if self.state is GameState.PAUSE else 1.0
        self._sync_music()
        self.music.update(dt)
        self.particles.quality = (0.0, 0.5, 1.0)[int(self.setting("particles"))]

        self.fade = max(0.0, self.fade - dt / 0.4)
        self.trauma = max(0.0, self.trauma - dt * 1.5)
        self.flash = max(0.0, self.flash - dt * 2.2)
        self.score_bump = max(0.0, self.score_bump - dt * 3.0)
        self.wallet_bump = max(0.0, self.wallet_bump - dt * 4.0)
        if self.banner is not None:
            text, color, timer, total = self.banner
            timer -= dt
            self.banner = (text, color, timer, total) if timer > 0.0 else None
        if self.message_timer > 0.0:
            self.message_timer = max(0.0, self.message_timer - dt)

        self.disp_score += (self.score - self.disp_score) * min(1.0, dt * 8.0)
        if abs(self.score - self.disp_score) < 0.6:
            self.disp_score = float(self.score)
        self.disp_wallet += (self.wallet - self.disp_wallet) * min(1.0, dt * 6.0)
        if abs(self.wallet - self.disp_wallet) < 0.6:
            self.disp_wallet = float(self.wallet)

        for key in list(self.buy_flash):
            self.buy_flash[key] -= dt
            if self.buy_flash[key] <= 0.0:
                del self.buy_flash[key]
        for ib in self.ingredient_buttons:
            ib.press = max(0.0, ib.press - dt * 6.0)

        if self.state is not GameState.PAUSE:
            self.particles.update(dt)
            arrived = self.particles.pop_arrived()
            if arrived:
                self.sfx.play("coin", 0.5, gap=0.06)
                self.wallet_bump = 1.0
            for item in self.flying:
                item.t += dt
            for item in [i for i in self.flying if i.done]:
                self.flying.remove(item)
                self.particles.burst(item.x1, item.y1, INGREDIENTS[item.kind].color, n=8, speed=(60, 200),
                                     size=(3, 6), life=(0.3, 0.6), gravity=500.0)
            for floater in self.floaters:
                floater.update(dt)
            self.floaters = [f for f in self.floaters if not f.dead]

        # красивый перенос зелья к курсору
        if self.carried_potion is not None:
            k = min(1.0, dt * 18.0)
            self.carry_pos = (lerp(self.carry_pos[0], self.mouse_x, k), lerp(self.carry_pos[1], self.mouse_y, k))
            if self._rng.random() < dt * 22.0:
                self.particles.sparkle(self.carry_pos[0] + self._rng.uniform(-14, 14), self.carry_pos[1] + self._rng.uniform(-20, 20),
                                       lerp_color(self.carried_potion.color, (255, 255, 255), 0.4), size=5.0, life=0.5)

        if self.state is GameState.MENU and self._rng.random() < dt * 9.0:
            mx, my = MENU_CAULDRON
            self.particles.bubble(mx + self._rng.uniform(-70, 70), my + 48.0 * MENU_CAULDRON_SCALE, (150, 120, 230))
            if self._rng.random() < 0.3:
                self.particles.sparkle(mx + self._rng.uniform(-160, 160), my + self._rng.uniform(40, 260), MAGIC_COLOR)

        if self.state is GameState.PLAYING:
            self._update_playing(dt)

    def _update_playing(self, dt: float):
        self.elapsed += dt
        self.stat_add("play_time", dt)

        event = self.cauldron.update(dt)
        if event == "ready":
            self._on_brew_ready()
        elif event == "boom":
            self._on_brew_boom()
        self._cauldron_ambient(dt)

        self.skill_cd = max(0.0, self.skill_cd - dt)
        if self.freeze_timer > 0.0:
            self.freeze_timer = max(0.0, self.freeze_timer - dt)
            if self._rng.random() < dt * 16.0:
                x = self._rng.uniform(self.frame.left, self.frame.right)
                self.particles.burst(x, self.frame.top, ICE_COLOR, n=1, speed=(10, 40), size=(2, 4),
                                     life=(1.2, 2.0), gravity=60.0, kind="snow", spread=0.5, direction=-math.pi / 2)

        if self.combo > 0:
            self.combo_timer -= dt
            if self.combo_timer <= 0.0:
                self.combo = 0
                self.combo_timer = 0.0

        self._update_spawning(dt)
        self._maybe_spawn_boss()

        frozen = self.admin_freeze_patience or self.freeze_timer > 0.0
        for client in list(self.clients):
            client.update(dt, frozen)
            if client.golden and client.served_potion is None and self._rng.random() < dt * 10.0:
                r = client.rect
                self.particles.sparkle(r.center_x + self._rng.uniform(-r.width / 2, r.width / 2),
                                       r.center_y + self._rng.uniform(-r.height / 2, r.height / 2), GOLD_COLOR)
            if client.leaving:
                self._poof(client.rect, client.served_potion.color if client.served_potion else (220, 215, 240), 10)
                self.clients.remove(client)
                if client.boss:
                    self.boss_active = False
            elif client.expired:
                self._client_expired(client)
                if self.state is not GameState.PLAYING:
                    break

    def _client_expired(self, client: Client):
        if client in self.clients:
            self.clients.remove(client)
        if client.boss:
            self.boss_active = False
        self.combo = 0
        self.combo_timer = 0.0
        self._poof(client.rect, (230, 110, 110), 14)
        self._lose_life(
            "Босс ушёл, не дождавшись зелья!" if client.boss else "Клиент ушёл, не дождавшись зелья!",
            count=2 if client.boss else 1,
        )

    # -----------------------------------------------------------------------

    def _update_spawning(self, delta_time: float):
        self.spawn_timer -= delta_time
        if self.spawn_timer > 0.0:
            return

        if len(self.clients) >= len(self.client_slots):
            self.spawn_timer = 0.4
            return

        self._spawn_client(False)

        base_interval = max(2.0, 5.2 - self.elapsed * 0.035)
        interval = (
            base_interval
            * self.mode.spawn_mult
            * self.difficulty.spawn_mult
            + self.charm_bonus()
            + self._rng.uniform(-0.4, 0.8)
        )
        self.spawn_timer = max(1.0, interval)

    def _maybe_spawn_boss(self):
        if (
            self.score >= self.next_boss_score
            and not self.boss_active
            and len(self.clients) < len(self.client_slots)
        ):
            self._spawn_client(True)
            self.next_boss_score += 600



    def _spawn_client(self, boss: bool):
        occupied = {client.slot_index for client in self.clients}
        free_indices = [i for i in range(len(self.client_slots)) if i not in occupied]
        if not free_indices:
            return

        slot_index = self._rng.choice(free_indices)
        desired_potion = self._choose_desired_potion(boss)

        golden = (
            not boss
            and self.score >= 120
            and not any(c.golden for c in self.clients)
            and self._rng.random() < 0.07
        )

        if boss:
            species = Species.DRAGON
        else:
            species = self._rng.choice([
                Species.GOBLIN,
                Species.FAIRY,
                Species.GOLEM,
                Species.MUSHROOM,
                Species.SLIME,
            ])

        patience = self._roll_patience(desired_potion, boss)
        if golden:
            patience = max(5.0, patience * 0.75)

        client = Client(
            uid=self._next_client_id,
            species=species,
            desired_potion=desired_potion,
            rect=self.client_slots[slot_index],
            slot_index=slot_index,
            max_patience=patience,
            patience=patience,
            boss=boss,
            golden=golden,
            bob_seed=self._rng.uniform(0.0, math.tau),
            thanks=self._rng.choice(THANKS),
        )

        self.clients.append(client)
        self._next_client_id += 1
        self._poof(client.rect, (200, 190, 240), 6)

        if boss:
            self.boss_active = True
            self._set_message("Босс прибыл! Ему нужно особое зелье!", 5.0)
            self.show_banner("БОСС!", (230, 110, 150), 2.2)
            self.sfx.play("boss")
            self.add_trauma(0.55)
            self.do_flash((190, 60, 120), 0.35)
        elif golden:
            self._set_message("Золотой клиент! Награда x3, но он торопится!", 5.0)
            self.show_banner("ЗОЛОТОЙ КЛИЕНТ!", GOLD_COLOR, 1.8)
            self.sfx.play("gold")
            self.stat_add("golden")

    # -----------------------------------------------------------------------
    # Игровые действия
    # -----------------------------------------------------------------------

    def _add_ingredient(self, index: int) -> None:
        if not (0 <= index < len(self.ingredient_buttons)):
            return
        ib = self.ingredient_buttons[index]
        c = self.cauldron
        if not self.owned_ingredient(ib.ing.id):
            self._set_message(f"«{ib.ing.name}» закрыт. Откройте его в магазине.", 3.0)
            self.sfx.play("error")
            return
        if c.busy:
            return
        if c.ready_potion is not None:
            self._set_message("Сначала заберите готовое зелье.", 3.0)
            self.sfx.play("error")
            return
        if c.add(ib.ing.id):
            ib.press = 1.0
            self.flying.append(FlyingItem(ib.ing.id, ib.rect.center_x, ib.rect.center_y, c.x, c.y + 60.0))
            self.sfx.play("pop", 0.8, speed=0.9 + 0.12 * len(c.contents))
        else:
            self._set_message("Котёл полон! Варите или сбросьте.", 2.5)
            self.sfx.play("error")

    def _clear_cauldron(self) -> None:
        c = self.cauldron
        if c.busy:
            return
        if c.contents or c.ready_potion is not None:
            self.particles.burst(c.x, c.y + 50.0, c.liquid_color, n=14, speed=(60, 200), size=(3, 6),
                                 life=(0.3, 0.7), gravity=500.0, spread=math.pi, direction=math.pi / 2)
            self.sfx.play("whoosh", 0.6)
        c.clear()

    def _brew(self):
        c = self.cauldron
        if c.busy:
            return
        if c.ready_potion is not None:
            self._set_message("Сначала заберите готовое зелье.", 3.0)
            self.sfx.play("error")
            return
        if len(c.contents) < 2:
            self._set_message("Нужно минимум 2 ингредиента.", 3.0)
            self.sfx.play("error")
            return

        key = tuple(sorted(c.contents))
        potion_id = RECIPE_TO_POTION_ID.get(key)
        potion = POTION_BY_ID.get(potion_id) if potion_id else None
        self.unknown_recipe = False
        if potion is not None and not self.owned_potion(potion.id):
            potion = None
            self.unknown_recipe = True   # рецепт существует, но не куплен
        if potion is None and self.admin_no_explosion:
            potion = self._rng.choice(POTION_DEFS)
            self._set_message("[ADMIN] Неверный рецепт → случайное зелье.", 3.0)

        c.start_brew(potion)
        self.sfx.play("brew")
        self.stat_add("brewed")
        self.run_stats["brewed"] += 1

    def _on_brew_ready(self):
        c = self.cauldron
        potion = c.ready_potion
        if potion is None:
            return
        self.sfx.play("ready")
        self.particles.burst(c.x, c.y + 50.0, potion.color, n=24, speed=(100, 340), size=(3, 7),
                             life=(0.5, 1.0), gravity=300.0)
        self.particles.burst(c.x, c.y + 60.0, (255, 245, 200), n=10, speed=(60, 200), size=(5, 9),
                             life=(0.5, 0.9), gravity=-30.0, kind="star")
        self.particles.ring(c.x, c.y + 50.0, potion.color, 0.6, 20.0, 380.0)
        self.floaters.append(FloatingText(c.x, c.y + 120.0, "Готово!", GOOD_COLOR, 1.1, 1.1, 24.0))
        self._set_message(f"Готово: {potion.name}. Заберите зелье справа!", 4.0)

    def _on_brew_boom(self):
        c = self.cauldron
        self.sfx.play("boom")
        self.add_trauma(0.5)
        self.do_flash((255, 170, 70), 0.45)
        self.stat_add("exploded")
        self.particles.burst(c.x, c.y + 50.0, (255, 170, 60), n=34, speed=(160, 520), size=(3, 7),
                             life=(0.4, 0.9), gravity=500.0, kind="spark")
        self.particles.burst(c.x, c.y + 50.0, (90, 85, 100), n=14, speed=(40, 180), size=(14, 28),
                             life=(0.8, 1.4), gravity=-60.0, kind="smoke", grow=40.0)
        self.particles.ring(c.x, c.y + 50.0, (255, 200, 100), 0.5, 20.0, 700.0)
        if self.unknown_recipe:
            self._set_message("Рецепт не изучен! Купите его в магазине. Ингредиенты потеряны.", 4.5)
        else:
            self._set_message("Бабах! Такого рецепта нет. Ингредиенты потеряны.", 4.0)

    def _take_potion(self, x: float, y: float):
        potion = self.cauldron.take_potion()
        if potion is None:
            return
        self.carried_potion = potion
        self.carry_pos = (self.potion_rect.center_x, self.potion_rect.center_y)
        self.drag_active = True
        self.drag_start = (x, y)
        self.sfx.play("whoosh", 0.7)
        self._set_message("Перетащите зелье к клиенту (или кликните по нему).", 4.0)

    def _return_potion(self):
        if self.carried_potion is not None:
            if self.cauldron.ready_potion is None and not self.cauldron.busy:
                self.cauldron.ready_potion = self.carried_potion
            self.carried_potion = None
            self.sfx.play("click", 0.6)

    def _use_skill(self):
        if self.state is not GameState.PLAYING:
            return
        lvl = self.skill_level
        if lvl <= 0:
            self._set_message("Умение закрыто: купите «Песочные часы» в магазине.", 3.5)
            self.sfx.play("error")
            return
        if self.skill_cd > 0.0 or self.freeze_timer > 0.0:
            self.sfx.play("error", 0.6)
            return
        self.freeze_timer = 4.0 + 1.5 * lvl
        self.skill_cd_max = float(max(10, 45 - 6 * lvl))
        self.skill_cd = self.skill_cd_max
        self.sfx.play("hourglass")
        self.do_flash(ICE_COLOR, 0.4)
        self.show_banner("Время остановлено!", ICE_COLOR, 1.6)
        for r in self.client_slots:
            self.particles.ring(r.center_x, r.center_y, ICE_COLOR, 0.7, 20.0, 260.0)

    def _serve_client(self, client: Client):
        given = self.carried_potion
        if given is None or client.served_potion is not None:
            return
        r = client.rect

        if given.id == client.desired_potion.id:
            self.combo += 1
            self.combo_timer = 7.0
            ratio = client.patience_ratio

            base_reward = client.desired_potion.price
            if client.boss:
                base_reward += 120
            if client.golden:
                base_reward *= 3

            combo_mult = 1.0 + min(max(self.combo - 1, 0), 10) * 0.05
            speed_mult = 1.0 + 0.25 * max(0.0, (ratio - 0.5) / 0.5)   # чаевые за скорость
            reward = int(
                base_reward
                * self.wealth_mult()
                * self.mode.score_mult
                * self.difficulty.score_mult
                * combo_mult
                * speed_mult
            )

            self.score += reward
            self.wallet += reward
            self.save_data["coins"] = int(self.wallet)
            self.score_bump = 1.0
            self.stat_add("served")
            self.stat_add("coins_earned", reward)
            if client.boss:
                self.stat_add("bosses")
            self.run_stats["served"] += 1
            self.run_stats["coins"] += reward
            self.run_stats["best_combo"] = max(self.run_stats["best_combo"], self.combo)
            if self.combo > int(self.save_data["stats"].get("best_combo", 0)):
                self.save_data["stats"]["best_combo"] = self.combo

            client.served_potion = given
            client.leave_timer = 1.4

            color = given.color
            self.particles.burst(r.center_x, r.center_y + 30.0, color, n=26, speed=(120, 420), size=(4, 8),
                                 life=(0.6, 1.2), gravity=520.0, kind="confetti")
            self.particles.burst(r.center_x, r.center_y + 30.0, (255, 255, 255), n=6, speed=(60, 220), size=(5, 9),
                                 life=(0.5, 0.9), gravity=-20.0, kind="star")
            self.particles.burst(r.center_x, r.center_y + 40.0, (255, 120, 150), n=4, speed=(30, 120), size=(5, 8),
                                 life=(0.8, 1.2), gravity=-120.0, kind="heart")
            self.particles.ring(r.center_x, r.center_y + 30.0, color, 0.5, 30.0, 380.0)
            for _ in range(min(12, 3 + reward // 25)):
                self.particles.coin(r.center_x, r.center_y + 30.0, self._coin_target())

            self.floaters.append(FloatingText(r.center_x, r.top + 14.0, f"+{reward}", GOLD_COLOR, 1.5, 1.5, 30.0))
            if ratio > 0.75:
                self.floaters.append(FloatingText(r.center_x - 70.0, r.top - 8.0, "Быстро!", ICE_COLOR, 1.2, 1.2, 18.0))
            if self.combo > 1:
                self.floaters.append(FloatingText(r.center_x + 70.0, r.top - 8.0, f"Комбо x{self.combo}", GOOD_COLOR, 1.2, 1.2, 18.0))
            self.sfx.play("serve")
            if self.combo >= 5 and self.combo % 5 == 0:
                self.show_banner(f"КОМБО x{self.combo}!", GOOD_COLOR, 1.5)
                self.sfx.play("combo")
                self.do_flash(GOOD_COLOR, 0.25)
            if client.boss:
                self.add_trauma(0.3)
                self.show_banner("БОСС ПОБЕЖДЁН!", GOLD_COLOR, 1.8)
            self._set_message(f"{client.desired_potion.name} принято!", 3.0)
        else:
            self.clients.remove(client)
            if client.boss:
                self.boss_active = False
            self.combo = 0
            self.combo_timer = 0.0
            self._poof(r, (230, 110, 110), 14)
            self._lose_life(
                f"Не тот рецепт: нужно было {client.desired_potion.name.lower()}.",
                count=2 if client.boss else 1,
            )

        self.carried_potion = None
        self.drag_active = False

    def _lose_life(self, reason: str, count: int = 1):
        if self.admin_god_mode:
            self._set_message(f"[ADMIN] {reason}", 3.0)
            return

        if self.mode is GameMode.ZEN:
            self._set_message(reason, 4.0)
            self.sfx.play("error")
            return

        if self.shields > 0:
            self.shields -= 1
            self.sfx.play("shield")
            self.do_flash((120, 190, 255), 0.35)
            self.particles.burst(150.0, self.frame.top - 35.0, (140, 200, 255), n=16, speed=(80, 260),
                                 size=(3, 6), life=(0.4, 0.8), gravity=300.0)
            self._set_message(f"Оберег спас вас от ошибки! {reason}", 5.0)
            self.floaters.append(FloatingText(self.frame.center_x, self.frame.top - 110.0, "Оберег!", (140, 200, 255), 1.3, 1.3, 26.0))
            return

        self.lives -= count
        self._set_message(reason, 5.0)
        self.sfx.play("lose")
        self.add_trauma(0.5)
        self.do_flash(BAD_COLOR, 0.5)
        self.floaters.append(
            FloatingText(self.frame.center_x, self.frame.top - 110.0, f"-{count} жизнь", BAD_COLOR, 1.3, 1.3, 28.0)
        )
        hx = 45.0 + max(0, self.lives) * 38.0
        self.particles.burst(hx, self.frame.top - 35.0, BAD_COLOR, n=14, speed=(60, 220), size=(3, 6),
                             life=(0.4, 0.9), gravity=400.0)

        if self.lives <= 0:
            self._game_over()

    def _game_over(self):
        self.lives = 0
        self.carried_potion = None
        self.drag_active = False
        self.new_record = self._update_best()
        self.save_current()
        self._go(GameState.GAME_OVER)
        self.sfx.play("gameover")
        self.add_trauma(0.7)

    def _choose_desired_potion(self, boss: bool) -> PotionDef:
        owned_potions = self.save_data["potions"]
        owned_ingredients = self.save_data["ingredients"]
        capacity = self.capacity_level()

        available: list[PotionDef] = []

        for potion in POTION_DEFS:
            if potion.id not in owned_potions:
                continue
            if any(ing not in owned_ingredients for ing in potion.ingredients):
                continue
            if len(potion.recipe) > capacity:
                continue
            if potion.boss_only and not boss:
                continue
            if boss and potion.tier == 0:
                continue
            available.append(potion)

        if not available:
            return POTION_BY_ID["fire"]

        if boss:
            advanced = [p for p in available if p.tier >= 2]
            if advanced:
                available = advanced

        weights: list[float] = []
        for potion in available:
            weight = [1.0, 2.4, 5.5, 10.0][min(potion.tier, 3)]
            if len(potion.ingredients) >= 3:
                weight *= 1.5
            if len(potion.ingredients) >= 4:
                weight *= 2.0
            weights.append(weight)

        return self._rng.choices(available, weights=weights, k=1)[0]

    def _roll_patience(self, potion: PotionDef, boss: bool) -> float:
        if boss:
            base = 32.0 + potion.tier * 3.0
        else:
            base = [16.0, 19.0, 23.0, 28.0][min(potion.tier, 3)]

        base += self.patience_bonus()
        base *= self.difficulty.patience_mult * self.mode.patience_mult

        penalty = (self.score // 200) * 0.6
        value = base - penalty

        return max(5.0, value)



    # -----------------------------------------------------------------------
    # Геометрия экранов
    # -----------------------------------------------------------------------

    def _shop_tab_buttons(self) -> list[Button]:
        names = [("Улучшения", ShopTab.UPGRADES), ("Ингредиенты", ShopTab.INGREDIENTS), ("Рецепты", ShopTab.POTIONS)]
        buttons = []
        for i, (label, tab) in enumerate(names):
            rect = Rect(self.frame.center_x - 300.0 + i * 300.0, self.frame.top - 150.0, 280.0, 56.0)
            buttons.append(Button(rect, label, PANEL_LIGHT, action=f"tab:{tab.name}", active=self.shop_tab is tab))
        return buttons

    def _shop_back_rect(self) -> Rect:
        return Rect(self.frame.left + 120.0, self.frame.top - 60.0, 200.0, 50.0)

    def _shop_page_rects(self) -> tuple[Rect, Rect]:
        y = self.frame.bottom + 70.0
        return Rect(self.frame.center_x - 150.0, y, 120.0, 50.0), Rect(self.frame.center_x + 150.0, y, 120.0, 50.0)

    def _shop_visible_items(self):
        items = []
        cx = self.frame.center_x
        if self.shop_tab is ShopTab.UPGRADES:
            for i, upgrade in enumerate(UPGRADE_DEFS):
                col, row = i % 2, i // 2
                x = cx - 300.0 if col == 0 else cx + 300.0
                y = self.frame.top - 270.0 - row * 128.0
                level = self.upgrade_level(upgrade.id)
                maxed = level >= upgrade.max_level
                cost = upgrade.base_cost * (level + 1)
                items.append((Rect(x, y, 560.0, 110.0), f"upgrade:{upgrade.id}", (not maxed) and self.wallet >= cost, not maxed))

        elif self.shop_tab is ShopTab.INGREDIENTS:
            for i, ing in enumerate(INGREDIENT_DEFS):
                col, row = i % 2, i // 2
                x = cx - 300.0 if col == 0 else cx + 300.0
                y = self.frame.top - 270.0 - row * 120.0
                owned = self.owned_ingredient(ing.id)
                items.append((Rect(x, y, 560.0, 104.0), f"ingredient:{ing.id}", (not owned) and self.wallet >= ing.unlock_cost, not owned))

        else:
            page_size = 6
            max_page = max(0, (len(POTION_DEFS) - 1) // page_size)
            self.shop_page = int(clamp(self.shop_page, 0, max_page))
            subset = POTION_DEFS[self.shop_page * page_size:self.shop_page * page_size + page_size]
            for i, potion in enumerate(subset):
                col, row = i % 2, i // 2
                x = cx - 300.0 if col == 0 else cx + 300.0
                y = self.frame.top - 270.0 - row * 132.0
                owned = self.owned_potion(potion.id)
                known = all(self.owned_ingredient(ing) for ing in potion.ingredients)
                cost = potion_unlock_cost(potion)
                items.append((Rect(x, y, 560.0, 116.0), f"potion:{potion.id}", (not owned) and known and self.wallet >= cost, not owned))
        return items

    def _book_tab_rects(self) -> list[Rect]:
        return [Rect(self.frame.center_x - 300.0 + i * 300.0, self.frame.top - 150.0, 280.0, 56.0) for i in range(3)]

    def _book_page_rects(self) -> tuple[Rect, Rect]:
        y = self.frame.bottom + 70.0
        return Rect(self.frame.center_x - 150.0, y, 120.0, 50.0), Rect(self.frame.center_x + 150.0, y, 120.0, 50.0)

    def _book_back_rect(self) -> Rect:
        return Rect(self.frame.left + 120.0, self.frame.top - 60.0, 200.0, 50.0)

    def _book_filter_rects(self) -> list[Rect]:
        return [Rect(self.frame.center_x - 300.0 + i * 300.0, self.frame.top - 225.0, 220.0, 40.0) for i in range(3)]

    def _book_recipe_list(self):
        """Все зелья, отфильтрованные по статусу: 0 — все, 1 — открытые, 2 — закрытые."""
        out = []
        for potion in POTION_DEFS:
            owned = self.owned_potion(potion.id)
            if self.book_filter == 1 and not owned:
                continue
            if self.book_filter == 2 and owned:
                continue
            out.append(potion)
        return out

    def _setup_geometry(self):
        cx, top = self.frame.center_x, self.frame.top
        mode_btns = []
        for i, m in enumerate(GameMode):
            mode_btns.append(Button(Rect(cx - 420.0 + i * 420.0, top - 360.0, 360.0, 110.0), m.label,
                                    PANEL_LIGHT, action=f"mode:{m.name}", active=self.mode is m, font_size=26.0))
        diff_btns = []
        for i, d in enumerate(Difficulty):
            diff_btns.append(Button(Rect(cx - 360.0 + i * 360.0, top - 570.0, 300.0, 90.0), d.label,
                                    PANEL_LIGHT, action=f"diff:{d.name}", active=self.difficulty is d, font_size=22.0))
        start = Button(Rect(cx, self.frame.bottom + 160.0, 420.0, 96.0), "В бой!", (116, 88, 166),
                       action="start", font_size=32.0)
        back = Button(Rect(self.frame.left + 120.0, top - 60.0, 200.0, 50.0), "Назад", PANEL_LIGHT,
                      action="back_menu", font_size=18.0)
        return mode_btns, diff_btns, start, back

    def _settings_rows(self):
        """(ключ, подпись, тип) — тип: slider / toggle / cycle / action."""
        return [
            ("music", "Музыка", "slider"),
            ("sfx", "Звуки", "slider"),
            ("shake", "Тряска экрана", "toggle"),
            ("particles", "Частицы", "cycle"),
            ("hints", "Подсказки рецептов", "toggle"),
            ("screen", "Экран", "cycle"),
            ("reset", "Сбросить прогресс", "action"),
        ]

    def _settings_row_rect(self, index: int) -> Rect:
        return Rect(self.frame.center_x, self.frame.top - 250.0 - index * 98.0, 900.0, 78.0)

    def _menu_buttons(self) -> list[Button]:
        cx, top = self.frame.center_x, self.frame.top
        specs = [
            ("play", "Играть", "Начать смену", (116, 88, 166)),
            ("shop", "Магазин", "Улучшения и рецепты", PANEL_LIGHT),
            ("book", "Книга рецептов", "Рецепты и статистика", PANEL_LIGHT),
            ("settings", "Настройки", "Звук, экран, графика", PANEL_LIGHT),
            ("help", "Как играть", "Правила и управление", PANEL_LIGHT),
            ("exit", "Выход", "", (120, 60, 70)),
        ]
        buttons = []
        for i, (action, label, sub, color) in enumerate(specs):
            buttons.append(Button(Rect(cx - 300.0 if i < 3 else cx + 0.0, 0.0, 1.0, 1.0), label, color,
                                  action=action, font_size=26.0, icon=sub))
        # раскладка 2 колонки x 3 строки
        cols = [cx - 240.0, cx + 240.0]
        rows = [top - 380.0, top - 520.0, top - 660.0]
        out = []
        for i, b in enumerate(buttons):
            col = 0 if i < 3 else 1
            row = i % 3
            out.append(Button(Rect(cols[0] if col == 0 else cols[1], rows[row], 440.0, 110.0),
                              b.label, b.color, action=b.action, font_size=26.0, icon=b.icon))
        return out

    def _pause_buttons(self) -> list[Button]:
        cx, cy = self.frame.center_x, self.frame.center_y
        return [
            Button(Rect(cx, cy + 40.0, 360.0, 84.0), "Продолжить", (116, 88, 166), action="resume", font_size=26.0),
            Button(Rect(cx, cy - 70.0, 360.0, 84.0), "В меню", PANEL_LIGHT, action="menu", font_size=24.0),
        ]

    def _game_over_buttons(self) -> list[Button]:
        cx, cy = self.frame.center_x, self.frame.center_y - 110.0
        return [
            Button(Rect(cx - 210.0, cy, 380.0, 84.0), "Ещё раз", (116, 88, 166), action="again", font_size=26.0),
            Button(Rect(cx + 210.0, cy, 380.0, 84.0), "В меню", PANEL_LIGHT, action="menu", font_size=24.0),
        ]

    def _playing_buttons(self):
        return [
            (self.brew_button, self.brew_button.action),
            (self.reset_button, "reset"),
        ]

    # -----------------------------------------------------------------------
    # Мышь
    # -----------------------------------------------------------------------

    def on_mouse_motion(self, x: float, y: float, dx: float, dy: float):
        self.mouse_x, self.mouse_y = self._to_design(x, y)

    def on_mouse_drag(self, x: float, y: float, dx: float, dy: float, buttons: int, modifiers: int):
        self.mouse_x, self.mouse_y = self._to_design(x, y)
        if self.slider_drag is not None:
            self._drag_slider(self.slider_drag, self.mouse_x)

    def on_mouse_release(self, x: float, y: float, button: int, modifiers: int):
        mx, my = self._to_design(x, y)
        self.mouse_x, self.mouse_y = mx, my
        self.slider_drag = None
        if self.state is GameState.PLAYING and self.drag_active and self.carried_potion is not None:
            moved = math.hypot(mx - self.drag_start[0], my - self.drag_start[1])
            if moved > 18.0:
                self.drag_active = False
                target = next((c for c in self.clients if c.rect.contains(mx, my)), None)
                if target is not None:
                    self._serve_client(target)
                else:
                    self._set_message("Зелье вернулось в котёл.", 2.0)
                    self._return_potion()

    def on_mouse_press(self, x: float, y: float, button: int, modifiers: int):
        mx, my = self._to_design(x, y)
        self.mouse_x, self.mouse_y = mx, my
        self.mouse_down = True

        if self.admin_open:
            self._handle_admin_click(mx, my)
            return

        if self.state is GameState.MENU:
            self._handle_menu_click(mx, my)
        elif self.state is GameState.SETUP:
            self._handle_setup_click(mx, my)
        elif self.state is GameState.SHOP:
            self._handle_shop_click(mx, my)
        elif self.state is GameState.BOOK:
            self._handle_book_click(mx, my)
        elif self.state is GameState.SETTINGS:
            self._handle_settings_click(mx, my)
        elif self.state is GameState.HELP:
            if self._help_back_rect().contains(mx, my):
                self._go(GameState.MENU)
                self.sfx.play("click")
        elif self.state is GameState.PLAYING:
            self._handle_playing_click(mx, my)
        elif self.state is GameState.PAUSE:
            self._handle_pause_click(mx, my)
        elif self.state is GameState.GAME_OVER:
            self._handle_game_over_click(mx, my)

    # --- меню -------------------------------------------------------------

    def _handle_menu_click(self, x: float, y: float):
        for btn in self._menu_buttons():
            if not btn.contains(x, y):
                continue
            self.sfx.play("click")
            if btn.action == "play":
                self._go(GameState.SETUP)
            elif btn.action == "shop":
                self._go(GameState.SHOP)
            elif btn.action == "book":
                self._go(GameState.BOOK)
            elif btn.action == "settings":
                self.settings_return = GameState.MENU
                self._go(GameState.SETTINGS)
            elif btn.action == "help":
                self._go(GameState.HELP)
            elif btn.action == "exit":
                self.on_close()
                arcade.exit()
            return

    def _handle_setup_click(self, x: float, y: float):
        mode_btns, diff_btns, start, back = self._setup_geometry()
        for btn in mode_btns + diff_btns:
            if btn.contains(x, y):
                kind, value = btn.action.split(":", 1)
                if kind == "mode":
                    self.mode = GameMode[value]
                else:
                    self.difficulty = Difficulty[value]
                self.sfx.play("click", 0.8)
                return
        if start.contains(x, y):
            self.sfx.play("buy", 0.7)
            self.start_game()
        elif back.contains(x, y):
            self.sfx.play("click")
            self._go(GameState.MENU)

    def _handle_shop_click(self, x: float, y: float):
        if self._shop_back_rect().contains(x, y):
            self.sfx.play("click")
            self.save_current()
            self._go(GameState.MENU)
            return
        for btn in self._shop_tab_buttons():
            if btn.contains(x, y):
                self.shop_tab = ShopTab[btn.action.split(":", 1)[1]]
                self.shop_page = 0
                self.sfx.play("click", 0.8)
                return
        if self.shop_tab is ShopTab.POTIONS:
            prev_rect, next_rect = self._shop_page_rects()
            max_page = max(0, (len(POTION_DEFS) - 1) // 6)
            if prev_rect.contains(x, y) and self.shop_page > 0:
                self.shop_page -= 1
                self.sfx.play("click", 0.6)
                return
            if next_rect.contains(x, y) and self.shop_page < max_page:
                self.shop_page += 1
                self.sfx.play("click", 0.6)
                return
        for rect, action, can_buy, active in self._shop_visible_items():
            if rect.contains(x, y):
                if can_buy:
                    self._buy_action(action)
                    self.buy_flash[action] = 0.6
                    self.sfx.play("buy")
                    self.do_flash(GOLD_COLOR, 0.12)
                    self.particles.burst(rect.center_x, rect.center_y, GOLD_COLOR, n=18, speed=(80, 260),
                                         size=(3, 6), life=(0.5, 0.9), gravity=300.0, kind="star")
                    self.particles.coin(rect.center_x + 240.0, rect.center_y, self._coin_target())
                else:
                    self.sfx.play("error", 0.6)
                    self.buy_flash[action] = -0.2  # тряска «не хватает»
                return

    def _buy_action(self, action: str):
        kind, obj_id = action.split(":", 1)

        if kind == "upgrade":
            upgrade = UPGRADES_BY_ID[obj_id]
            level = self.upgrade_level(obj_id)
            if level >= upgrade.max_level:
                return
            cost = upgrade.base_cost * (level + 1)
            if self.wallet < cost:
                return
            self.wallet -= cost
            self.save_data["upgrades"][obj_id] = level + 1
            self._set_message(f"Куплено: {upgrade.name}", 3.0)
            self.show_banner(upgrade.name, GOOD_COLOR, 1.4)

        elif kind == "ingredient":
            ing = INGREDIENTS[obj_id]
            if self.owned_ingredient(obj_id) or self.wallet < ing.unlock_cost:
                return
            self.wallet -= ing.unlock_cost
            self.save_data["ingredients"].append(obj_id)
            self._set_message(f"Ингредиент открыт: {ing.name}", 3.0)

        elif kind == "potion":
            potion = POTION_BY_ID[obj_id]
            cost = potion_unlock_cost(potion)
            if self.owned_potion(obj_id) or self.wallet < cost:
                return
            if not all(self.owned_ingredient(ing) for ing in potion.ingredients):
                return
            self.wallet -= cost
            self.save_data["potions"].append(obj_id)
            self._set_message(f"Рецепт открыт: {potion.name}", 3.0)

        self.save_current()

    def _handle_book_click(self, x: float, y: float):
        if self._book_back_rect().contains(x, y):
            self.sfx.play("click")
            self._go(GameState.MENU)
            return
        for i, rect in enumerate(self._book_tab_rects()):
            if rect.contains(x, y):
                self.book_tab = i
                self.book_page = 0
                self.sfx.play("click", 0.8)
                return
        if self.book_tab == 0:
            for i, rect in enumerate(self._book_filter_rects()):
                if rect.contains(x, y):
                    self.book_filter = i
                    self.book_page = 0
                    self.sfx.play("click", 0.6)
                    return
            prev_rect, next_rect = self._book_page_rects()
            total = max(1, (len(self._book_recipe_list()) + 5) // 6)
            if prev_rect.contains(x, y) and self.book_page > 0:
                self.book_page -= 1
                self.sfx.play("click", 0.6)
            elif next_rect.contains(x, y) and self.book_page < total - 1:
                self.book_page += 1
                self.sfx.play("click", 0.6)

    def _handle_settings_click(self, x: float, y: float):
        if self._book_back_rect().contains(x, y):
            self.sfx.play("click")
            self.save_current()
            self._go(self.settings_return)
            return
        s = self.save_data["settings"]
        for i, (key, _label, kind) in enumerate(self._settings_rows()):
            rect = self._settings_row_rect(i)
            if not rect.contains(x, y):
                continue
            if kind == "slider":
                self.slider_drag = key
                self._drag_slider(key, x)
                return
            if kind == "toggle":
                s[key] = not s[key]
            elif key == "particles":
                s["particles"] = (s["particles"] + 1) % 3
            elif key == "screen":
                self.cycle_screen_mode()
            elif key == "reset":
                if not self.confirm_reset:
                    self.confirm_reset = True
                    self._set_message("Нажмите ещё раз, чтобы стереть весь прогресс.", 3.0)
                    return
                self.save_data = default_save()
                self.wallet = 0
                self.disp_wallet = 0.0
                self.confirm_reset = False
                save_game(self.save_data)
                self._set_message("Прогресс сброшен", 2.5)
            self.sfx.play("click", 0.7)
            self.save_current()
            return

    def _drag_slider(self, key: str, x: float):
        index = [r[0] for r in self._settings_rows()].index(key)
        rect = self._settings_row_rect(index)
        track_left = rect.center_x - 120.0
        value = clamp((x - track_left) / 240.0, 0.0, 1.0)
        self.save_data["settings"][key] = round(value, 2)

    def _handle_playing_click(self, x: float, y: float):
        if self.pause_button.contains(x, y):
            self._go(GameState.PAUSE)
            self.sfx.play("click")
            return

        if self.skill_rect.contains(x, y):
            self._use_skill()
            return

        if self.carried_potion is not None:
            target = next((c for c in self.clients if c.rect.contains(x, y)), None)
            if target is not None:
                self._serve_client(target)
                return
            if self.potion_rect.contains(x, y):
                self._return_potion()
                return

        if self.brew_button.contains(x, y):
            self.sfx.play("click", 0.7)
            self._brew()
            return
        if self.reset_button.contains(x, y):
            self.sfx.play("click", 0.7)
            self._clear_cauldron()
            return

        for index, ib in enumerate(self.ingredient_buttons):
            if ib.rect.contains(x, y):
                self._add_ingredient(index)
                ib.press = 1.0
                return

        if self.cauldron.ready_potion is not None and self.potion_rect.contains(x, y):
            self._take_potion(x, y)
            return

        if self.cauldron.ready_potion is None and self.carried_potion is None:
            if self.potion_rect.contains(x, y):
                self._set_message("Тут появится готовое зелье.", 2.0)

        if self.carried_potion is not None:
            self._set_message("Зелье нужно отдать клиенту (или вернуть в котёл).", 2.5)

    def _handle_pause_click(self, x: float, y: float):
        for btn in self._pause_buttons():
            if btn.contains(x, y):
                self.sfx.play("click")
                if btn.action == "resume":
                    self._go(GameState.PLAYING)
                else:
                    self.return_to_menu()
                return

    def _handle_game_over_click(self, x: float, y: float):
        for btn in self._game_over_buttons():
            if btn.contains(x, y):
                self.sfx.play("click")
                if btn.action == "again":
                    self.start_game()
                else:
                    self.return_to_menu()
                return

    # -----------------------------------------------------------------------
    # Клавиатура
    # -----------------------------------------------------------------------

    def on_key_press(self, symbol: int, modifiers: int):
        if symbol == arcade.key.F8:
            self.admin_open = not self.admin_open
            return

        if self.admin_open:
            if symbol == arcade.key.ESCAPE:
                self.admin_open = False
            return

        if symbol == arcade.key.F11:
            self.cycle_screen_mode()
            return

        if self.state is GameState.PLAYING:
            if symbol in (arcade.key.ESCAPE, arcade.key.P):
                self._go(GameState.PAUSE)
                return
            if symbol == arcade.key.B:
                self._brew()
                return
            if symbol == arcade.key.R:
                self._clear_cauldron()
                return
            if symbol == arcade.key.SPACE:
                self._use_skill()
                return
            if arcade.key.KEY_1 <= symbol <= arcade.key.KEY_9:
                self._add_ingredient(symbol - arcade.key.KEY_1)
                return
            return

        if self.state is GameState.PAUSE:
            if symbol in (arcade.key.ESCAPE, arcade.key.P):
                self._go(GameState.PLAYING)
            return

        if self.state is GameState.GAME_OVER:
            if symbol in (arcade.key.ENTER, arcade.key.SPACE):
                self.start_game()
            elif symbol == arcade.key.ESCAPE:
                self.return_to_menu()
            return

        if symbol == arcade.key.ESCAPE:
            if self.state in (GameState.SETUP, GameState.SHOP, GameState.BOOK, GameState.HELP, GameState.SETTINGS):
                if self.state is GameState.SETTINGS:
                    self.save_current()
                    self._go(self.settings_return)
                else:
                    self._go(GameState.MENU)
                self.sfx.play("click", 0.6)
            return

        if symbol == arcade.key.ENTER and self.state is GameState.SETUP:
            self.start_game()

    def on_key_release(self, symbol: int, modifiers: int):
        pass

    def on_close(self):
        if self.state in (GameState.PLAYING, GameState.PAUSE):
            self._update_best()
        self.save_current()
        self.sfx.close()
        super().on_close()


    def _admin_panel_rect(self) -> Rect:
        view = self.frame
        return Rect(
            view.center_x,
            view.center_y,
            min(1200.0, view.width - 60.0),
            min(860.0, view.height - 60.0),
        )

    def _admin_buttons(self):
        """Список кортежей (rect, label, action, kind).
        kind = 'action' | 'toggle_on' | 'toggle_off'."""
        buttons = []
        panel = self._admin_panel_rect()
        left = panel.left + 60.0
        top = panel.top - 130.0
        bw, bh = 270.0, 58.0
        gap_x, gap_y = 18.0, 16.0

        def row(y, items):
            x = left
            for label, action, kind in items:
                rect = Rect(x + bw / 2.0, y - bh / 2.0, bw, bh)
                buttons.append((rect, label, action, kind))
                x += bw + gap_x

        # Ресурсы
        row(top, [
            ("+100 монет", "coins_100", "action"),
            ("+1000 монет", "coins_1000", "action"),
            ("+10000 монет", "coins_10000", "action"),
        ])
        row(top - (bh + gap_y), [
            ("+500 очков", "score_500", "action"),
            ("+5000 очков", "score_5000", "action"),
            ("+1 жизнь", "life_plus", "action"),
        ])
        row(top - 2 * (bh + gap_y), [
            ("Макс. жизни", "life_max", "action"),
            ("Очистить котёл", "clear_cauldron", "action"),
            ("Случ. зелье в котёл", "spawn_potion", "action"),
        ])

        # Разблокировка
        row(top - 3 * (bh + gap_y) - 40.0, [
            ("Открыть все ингредиенты", "unlock_ingredients", "action"),
            ("Открыть все рецепты", "unlock_potions", "action"),
            ("Макс. апгрейды", "max_upgrades", "action"),
        ])

        # Читы
        row(top - 4 * (bh + gap_y) - 80.0, [
            (
                f"God Mode: {'ВКЛ' if self.admin_god_mode else 'ВЫКЛ'}",
                "toggle_god",
                "toggle_on" if self.admin_god_mode else "toggle_off",
            ),
            (
                f"Заморозка терпения: {'ВКЛ' if self.admin_freeze_patience else 'ВЫКЛ'}",
                "toggle_freeze",
                "toggle_on" if self.admin_freeze_patience else "toggle_off",
            ),
            (
                f"Без взрывов: {'ВКЛ' if self.admin_no_explosion else 'ВЫКЛ'}",
                "toggle_no_boom",
                "toggle_on" if self.admin_no_explosion else "toggle_off",
            ),
        ])

        # Действия
        row(top - 5 * (bh + gap_y) - 120.0, [
            ("Спавн клиента", "spawn_client", "action"),
            ("Спавн босса", "spawn_boss", "action"),
            ("Убить всех клиентов", "kill_all_clients", "action"),
        ])

        # Низ
        row(panel.bottom + 80.0, [
            ("СБРОСИТЬ СОХРАНЕНИЕ", "reset_save", "action"),
            ("Закрыть (F8)", "close", "action"),
        ])

        return buttons

    def _handle_admin_click(self, x: float, y: float):
        for rect, label, action, kind in self._admin_buttons():
            if not rect.contains(x, y):
                continue

            if action == "close":
                self.admin_open = False
                return
            elif action == "coins_100":
                self.wallet += 100
                self._set_message("[ADMIN] +100 монет", 2.5)
            elif action == "coins_1000":
                self.wallet += 1000
                self._set_message("[ADMIN] +1000 монет", 2.5)
            elif action == "coins_10000":
                self.wallet += 10000
                self._set_message("[ADMIN] +10000 монет", 2.5)
            elif action == "score_500":
                self.score += 500
                self._set_message("[ADMIN] +500 очков", 2.5)
            elif action == "score_5000":
                self.score += 5000
                self._set_message("[ADMIN] +5000 очков", 2.5)
            elif action == "life_plus":
                self.lives += 1
                self._set_message("[ADMIN] +1 жизнь", 2.5)
            elif action == "life_max":
                self.lives = self.max_lives()
                self._set_message("[ADMIN] Жизни восстановлены", 2.5)
            elif action == "clear_cauldron":
                self.cauldron.clear()
                self._set_message("[ADMIN] Котёл очищен", 2.5)
            elif action == "spawn_potion":
                self.cauldron.contents.clear()
                self.cauldron.ready_potion = self._rng.choice(POTION_DEFS)
                self._set_message("[ADMIN] Случайное зелье готово", 2.0)
            elif action == "unlock_ingredients":
                for ing in INGREDIENT_DEFS:
                    if ing.id not in self.save_data["ingredients"]:
                        self.save_data["ingredients"].append(ing.id)
                self._set_message("[ADMIN] Все ингредиенты открыты", 2.5)
            elif action == "unlock_potions":
                for potion in POTION_DEFS:
                    if potion.id not in self.save_data["potions"]:
                        self.save_data["potions"].append(potion.id)
                self._set_message("[ADMIN] Все рецепты открыты", 2.5)
            elif action == "max_upgrades":
                for u in UPGRADE_DEFS:
                    self.save_data["upgrades"][u.id] = u.max_level
                self.cauldron.capacity = self.capacity_level()
                self._set_message("[ADMIN] Все апгрейды максимальны", 2.5)
            elif action == "toggle_god":
                self.admin_god_mode = not self.admin_god_mode
                self._set_message(
                    f"[ADMIN] God Mode: {'ВКЛ' if self.admin_god_mode else 'ВЫКЛ'}", 2.0
                )
            elif action == "toggle_freeze":
                self.admin_freeze_patience = not self.admin_freeze_patience
                self._set_message(
                    f"[ADMIN] Заморозка терпения: {'ВКЛ' if self.admin_freeze_patience else 'ВЫКЛ'}",
                    2.0,
                )
            elif action == "toggle_no_boom":
                self.admin_no_explosion = not self.admin_no_explosion
                self._set_message(
                    f"[ADMIN] Без взрывов: {'ВКЛ' if self.admin_no_explosion else 'ВЫКЛ'}",
                    2.0,
                )
            elif action == "spawn_client":
                if self.state is GameState.PLAYING:
                    self._spawn_client(False)
                    self._set_message("[ADMIN] Клиент добавлен", 2.0)
                else:
                    self._set_message("[ADMIN] Начните игру", 2.0)
            elif action == "spawn_boss":
                if self.state is GameState.PLAYING:
                    self._spawn_client(True)
                    self._set_message("[ADMIN] Босс добавлен", 2.0)
                else:
                    self._set_message("[ADMIN] Начните игру", 2.0)
            elif action == "kill_all_clients":
                for client in self.clients:
                    if client.boss:
                        self.boss_active = False
                self.clients.clear()
                self._set_message("[ADMIN] Все клиенты удалены", 2.0)
            elif action == "reset_save":
                self.save_data = default_save()
                self.wallet = 0
                save_game(self.save_data)
                self._set_message("[ADMIN] Сохранение сброшено", 3.0)

            self.save_data["coins"] = int(self.wallet)
            return

    def _draw_admin_panel(self):
        view = self.frame
        draw_rect(
            view.center_x, view.center_y,
            view.width, view.height,
            with_alpha(ADMIN_BG, 180),
        )

        panel = self._admin_panel_rect()
        draw_rect(panel.center_x, panel.center_y, panel.width, panel.height, with_alpha(ADMIN_PANEL, 250))
        draw_outline(panel.center_x, panel.center_y, panel.width, panel.height, ADMIN_ACCENT, 3)

        draw_text("АДМИН-ПАНЕЛЬ", panel.center_x, panel.top - 40.0, ADMIN_ACCENT, 36.0, bold=True)
        draw_text("F8 — открыть/закрыть   |   ESC — закрыть", panel.center_x, panel.top - 78.0, MUTED_TEXT_COLOR, 16.0)

        panel_left = panel.left + 60.0
        top = panel.top - 130.0
        bh = 58.0
        gap_y = 16.0

        draw_text("РЕСУРСЫ", panel_left, top + 30.0, MUTED_TEXT_COLOR, 15.0, anchor_x="left", bold=True)
        draw_text(
            "РАЗБЛОКИРОВКА", panel_left,
            top - 3 * (bh + gap_y) - 10.0,
            MUTED_TEXT_COLOR, 15.0, anchor_x="left", bold=True,
        )
        draw_text(
            "ЧИТЫ (переключатели)", panel_left,
            top - 4 * (bh + gap_y) - 50.0,
            MUTED_TEXT_COLOR, 15.0, anchor_x="left", bold=True,
        )
        draw_text(
            "ДЕЙСТВИЯ", panel_left,
            top - 5 * (bh + gap_y) - 90.0,
            MUTED_TEXT_COLOR, 15.0, anchor_x="left", bold=True,
        )

        for rect, label, action, kind in self._admin_buttons():
            hover = rect.contains(self.mouse_x, self.mouse_y)

            if kind == "toggle_on":
                color = ADMIN_ON
            elif kind == "toggle_off":
                color = ADMIN_OFF
            elif action == "reset_save":
                color = (150, 60, 70)
            elif action == "close":
                color = (90, 70, 120)
            else:
                color = ADMIN_BTN_HOVER if hover else ADMIN_BTN

            draw_rect(rect.center_x, rect.center_y, rect.width, rect.height, color)
            if hover:
                draw_rect(
                    rect.center_x, rect.center_y, rect.width, rect.height,
                    with_alpha((255, 255, 255), 30),
                )

            outline = ADMIN_ACCENT if hover else (24, 20, 36)
            draw_outline(rect.center_x, rect.center_y, rect.width, rect.height, outline, 2 if hover else 1)

            font_size = 14.5 if len(label) > 22 else 16.0
            draw_text(label, rect.center_x, rect.center_y, TEXT_COLOR, font_size)

    # -----------------------------------------------------------------------
    # Отрисовка: общая
    # -----------------------------------------------------------------------


    # -----------------------------------------------------------------------
    # Отрисовка: общая
    # -----------------------------------------------------------------------

    def on_resize(self, width: int, height: int):
        self._sync_viewport(width, height)

    def _help_back_rect(self) -> Rect:
        return Rect(self.frame.left + 120.0, self.frame.top - 60.0, 200.0, 50.0)

    def _draw_background(self, game: bool):
        view = self.frame
        top = (42, 30, 66) if game else (34, 28, 58)
        bottom = (14, 12, 24)
        bands = 14
        for i in range(bands):
            t = i / (bands - 1)
            y0 = view.bottom + (view.height / bands) * i
            draw_rect(view.center_x, y0 + view.height / bands / 2.0, view.width, view.height / bands + 2,
                      lerp_color(bottom, top, t))
        # мягкое свечение сверху
        arcade.draw_circle_filled(view.center_x, view.top + 60.0, 720.0, with_alpha((120, 80, 200), 34))
        arcade.draw_circle_filled(view.center_x, view.top + 60.0, 480.0, with_alpha((160, 110, 230), 26))
        # звёзды-мерцалки
        for i in range(40):
            sx = view.left + ((i * 397.0) % view.width)
            sy = view.bottom + ((i * 233.0) % view.height)
            a = 60 + 60 * math.sin(self.game_time * 1.6 + i)
            arcade.draw_circle_filled(sx, sy, 1.6 + (i % 3) * 0.4, with_alpha((230, 225, 255), a))

    def _draw_ambient_particles(self):
        self.particles.draw()

    def _draw_message(self, y: float = 375.0):
        if self.message and self.message_timer > 0.0:
            alpha = 255.0 * min(1.0, self.message_timer / 0.6)
            w = min(1200.0, max(300.0, text_width(self.message, 22.0) + 60.0))
            draw_panel(self.frame.center_x, y, w, 46.0, (30, 25, 48), None, alpha=alpha * 0.9, shadow=False)
            draw_text(self.message, self.frame.center_x, y, with_alpha(TEXT_COLOR, alpha), 22.0)

    def _draw_banner(self):
        if self.banner is None:
            return
        text, color, timer, total = self.banner
        age = total - timer
        appear = ease_out_back(age / 0.35)
        fade = clamp(timer / 0.5, 0.0, 1.0)
        y = self.frame.center_y + 220.0
        scale = max(0.2, appear)
        size = 64.0 * scale
        draw_rect(self.frame.center_x, y, self.frame.width, 130.0, with_alpha((10, 8, 18), 150 * fade * clamp(age / 0.2, 0, 1)))
        draw_wavy_text(text, self.frame.center_x, y, with_alpha(color, 255 * fade), size, self.game_time, 8.0)

    def _draw_flash(self):
        if self.flash > 0.0:
            draw_rect(self.frame.center_x, self.frame.center_y, self.frame.width, self.frame.height,
                      with_alpha(self.flash_color, 180 * clamp(self.flash, 0.0, 1.0)))
        if self.fade > 0.0:
            draw_rect(self.frame.center_x, self.frame.center_y, self.frame.width, self.frame.height,
                      with_alpha((8, 6, 14), 255 * self.fade))

    def _draw_vignette(self):
        view = self.frame
        for i in range(6):
            a = 30 - i * 4
            draw_outline(view.center_x, view.center_y, view.width - i * 40, view.height - i * 40, with_alpha((0, 0, 0), a), 20)

    # -----------------------------------------------------------------------
    # Главное меню
    # -----------------------------------------------------------------------

    def _draw_menu(self):
        view = self.frame
        t = self.game_time
        draw_wavy_text("SPELLCRAFT", view.center_x, view.top - 150.0, GOLD_COLOR, 88.0, t, 8.0)
        draw_wavy_text("DINER DELUXE", view.center_x, view.top - 240.0, TEXT_COLOR, 44.0, t + 1.0, 4.0)
        draw_text(f"версия {GAME_VERSION}", view.center_x, view.top - 290.0, MUTED_TEXT_COLOR, 16.0)

        mx, my = self.mouse_x, self.mouse_y
        for btn in self._menu_buttons():
            self._draw_button(btn, mx, my, t)
            hover = btn.contains(mx, my)
            if btn.icon and hover:
                draw_text(btn.icon, btn.rect.center_x, btn.rect.bottom + 16.0, MUTED_TEXT_COLOR, 14.0)

        # котёл-декор справа
        mx0, my0 = MENU_CAULDRON
        draw_cauldron_shape(mx0, my0, MENU_CAULDRON_SCALE, lerp_color((120, 200, 255), (190, 140, 255), 0.5 + 0.5 * math.sin(t)),
                            t, active=True)

        self._draw_ambient_particles()
        draw_text(f"Монеты: {int(self.disp_wallet)}", view.left + 160.0, view.bottom + 40.0, GOLD_COLOR, 24.0, bold=True)
        draw_text(f"Рекорд: {int(self.save_data['best'].get(self.best_key, 0))}  ({self.mode.label}, {self.difficulty.label})",
                  view.right - 330.0, view.bottom + 40.0, MUTED_TEXT_COLOR, 18.0)

    def _draw_button(self, btn: Button, mx: float, my: float, t: float):
        rect = btn.rect
        hover = btn.contains(mx, my)
        press = 0.04 if hover and self.mouse_down else 0.0
        k = (1.0 + (0.035 if hover else 0.0)) - press
        w, h = rect.width * k, rect.height * k
        base = btn.color
        if not btn.enabled:
            base = DISABLED_PANEL_COLOR
        elif btn.active:
            base = lerp_color(base, GOLD_DARK, 0.4)
        draw_panel(rect.center_x, rect.center_y + (2.0 if hover else 0.0), w, h,
                   base, GOLD_COLOR if hover else (22, 19, 34), lw=3 if hover else 2)
        if hover:
            draw_rect(rect.center_x, rect.center_y, w, h, with_alpha((255, 255, 255), 16))
        text_color = TEXT_COLOR if btn.enabled else MUTED_TEXT_COLOR
        if btn.label:
            draw_text(btn.label, rect.center_x, rect.center_y, text_color, btn.font_size, bold=True, shadow=True)

    # -----------------------------------------------------------------------
    # Подготовка к смене
    # -----------------------------------------------------------------------

    def _draw_setup(self):
        view = self.frame
        t = self.game_time
        draw_text("Подготовка к смене", view.center_x, view.top - 110.0, GOLD_COLOR, 46.0, bold=True, shadow=True)
        mode_btns, diff_btns, start, back = self._setup_geometry()

        draw_text("Режим", view.center_x, view.top - 255.0, MUTED_TEXT_COLOR, 22.0)
        descs = {
            GameMode.CLASSIC: "Обычная смена, клиенты приходят в своём темпе",
            GameMode.RUSH: "Клиенты чаще, но терпения меньше. Очки x1.25",
            GameMode.ZEN: "Без жизней. Спокойная готовка",
        }
        for btn in mode_btns:
            self._draw_button(btn, self.mouse_x, self.mouse_y, t)
        active_mode = self.mode
        draw_text(descs[active_mode], view.center_x, view.top - 475.0, TEXT_COLOR, 18.0)

        draw_text("Сложность", view.center_x, view.top - 515.0, MUTED_TEXT_COLOR, 22.0)
        for btn in diff_btns:
            self._draw_button(btn, self.mouse_x, self.mouse_y, t)

        self._draw_button(start, self.mouse_x, self.mouse_y, t)
        self._draw_button(back, self.mouse_x, self.mouse_y, t)
        self._draw_ambient_particles()

    # -----------------------------------------------------------------------
    # Магазин
    # -----------------------------------------------------------------------

    def _draw_shop(self):
        view = self.frame
        t = self.game_time
        draw_text("Магазин", view.center_x, view.top - 60.0, GOLD_COLOR, 44.0, bold=True, shadow=True)
        draw_coin(view.right - 140.0, view.top - 62.0, 14.0)
        draw_text(f"{int(self.disp_wallet)}", view.right - 115.0, view.top - 62.0, GOLD_COLOR, 30.0, anchor_x="left", bold=True)

        self._draw_button(self._back_button(self._shop_back_rect()), self.mouse_x, self.mouse_y, t)
        for btn in self._shop_tab_buttons():
            self._draw_button(btn, self.mouse_x, self.mouse_y, t)

        for rect, action, can_buy, active in self._shop_visible_items():
            flash = self.buy_flash.get(action, 0.0)
            shake = 0.0
            if flash < 0.0:
                shake = math.sin(-flash * 80.0) * 6.0
            kind, obj_id = action.split(":", 1)
            hover = rect.contains(self.mouse_x, self.mouse_y)
            cx = rect.center_x + shake
            cy = rect.center_y + (2.0 if hover else 0.0)
            outline = GOLD_COLOR if hover else (22, 19, 34)
            fill = PANEL_LIGHT if active else (42, 38, 60)
            draw_panel(cx, cy, rect.width, rect.height, fill, outline, lw=2)
            if flash > 0.0:
                draw_rect(cx, cy, rect.width, rect.height, with_alpha(GOOD_COLOR, 50 * clamp(flash / 0.6, 0, 1)))

            if kind == "upgrade":
                upg = UPGRADES_BY_ID[obj_id]
                level = self.upgrade_level(obj_id)
                draw_text(upg.name, cx - rect.width / 2.0 + 26.0, cy + 22.0, TEXT_COLOR, 24.0, anchor_x="left", bold=True)
                draw_text(upg.desc, cx - rect.width / 2.0 + 26.0, cy - 14.0, MUTED_TEXT_COLOR, 16.0, anchor_x="left")
                for i in range(upg.max_level):
                    filled = i < level
                    arcade.draw_circle_filled(cx + rect.width / 2.0 - 30.0 - i * 22.0, cy + 26.0, 8.0,
                                              GOLD_COLOR if filled else (60, 54, 84))
                if active:
                    cost = upg.base_cost * (level + 1)
                    self._draw_price(cx + rect.width / 2.0 - 110.0, cy - 30.0, cost, can_buy)
                else:
                    draw_text("МАКС", cx + rect.width / 2.0 - 60.0, cy - 30.0, GOOD_COLOR, 18.0, bold=True)

            elif kind == "ingredient":
                ing = INGREDIENTS[obj_id]
                draw_ingredient_icon(ing.id, cx - rect.width / 2.0 + 50.0, cy, 1.1, fill)
                draw_text(ing.name, cx - rect.width / 2.0 + 100.0, cy + 14.0, TEXT_COLOR, 24.0, anchor_x="left", bold=True)
                draw_text("Открывает ингредиент для котла", cx - rect.width / 2.0 + 100.0, cy - 16.0, MUTED_TEXT_COLOR, 15.0, anchor_x="left")
                if active:
                    self._draw_price(cx + rect.width / 2.0 - 100.0, cy, ing.unlock_cost, can_buy)
                else:
                    draw_text("КУПЛЕНО", cx + rect.width / 2.0 - 70.0, cy, GOOD_COLOR, 18.0, bold=True)

            else:
                potion = POTION_BY_ID[obj_id]
                draw_potion_bottle(cx - rect.width / 2.0 + 48.0, cy - 2.0, potion, scale=0.62, alpha=255 if active else 140)
                draw_text(potion.name, cx - rect.width / 2.0 + 100.0, cy + 22.0, TEXT_COLOR, 22.0, anchor_x="left", bold=True)
                recipe_names = ", ".join(INGREDIENTS[i].short for i in potion.recipe)
                draw_text(recipe_names, cx - rect.width / 2.0 + 100.0, cy - 6.0, MUTED_TEXT_COLOR, 15.0, anchor_x="left")
                ok_ing = all(self.owned_ingredient(i) for i in potion.ingredients)
                if active:
                    if not ok_ing:
                        draw_text("Сначала откройте ингредиенты", cx - rect.width / 2.0 + 100.0, cy - 32.0, BAD_COLOR, 14.0, anchor_x="left")
                    else:
                        self._draw_price(cx + rect.width / 2.0 - 100.0, cy - 2.0, potion_unlock_cost(potion), can_buy)
                else:
                    draw_text("ОТКРЫТО", cx + rect.width / 2.0 - 70.0, cy, GOOD_COLOR, 18.0, bold=True)

        if self.shop_tab is ShopTab.POTIONS:
            prev_rect, next_rect = self._shop_page_rects()
            max_page = max(0, (len(POTION_DEFS) - 1) // 6)
            self._draw_button(Button(prev_rect, "← Назад", PANEL_LIGHT, enabled=self.shop_page > 0), self.mouse_x, self.mouse_y, t)
            self._draw_button(Button(next_rect, "Дальше →", PANEL_LIGHT, enabled=self.shop_page < max_page), self.mouse_x, self.mouse_y, t)
            draw_text(f"Страница {self.shop_page + 1} / {max_page + 1}", view.center_x, prev_rect.center_y, MUTED_TEXT_COLOR, 18.0)
        self._draw_ambient_particles()
        self._draw_message(view.bottom + 28.0)

    def _back_button(self, rect: Rect) -> Button:
        return Button(rect, "Назад", PANEL_LIGHT, font_size=18.0)

    def _draw_price(self, x: float, y: float, cost: int, can_buy: bool):
        color = GOLD_COLOR if can_buy else BAD_COLOR
        draw_coin(x - 26.0, y, 11.0)
        draw_text(f"{cost}", x - 8.0, y, color, 22.0, anchor_x="left", bold=True)

    # -----------------------------------------------------------------------
    # Книга рецептов
    # -----------------------------------------------------------------------

    def _draw_book(self):
        view = self.frame
        t = self.game_time
        draw_text("Книга рецептов", view.center_x, view.top - 60.0, GOLD_COLOR, 44.0, bold=True, shadow=True)
        self._draw_button(self._back_button(self._book_back_rect()), self.mouse_x, self.mouse_y, t)
        tabs = ["Рецепты", "Ингредиенты", "Статистика"]
        for i, rect in enumerate(self._book_tab_rects()):
            self._draw_button(Button(rect, tabs[i], PANEL_LIGHT, active=self.book_tab == i), self.mouse_x, self.mouse_y, t)

        if self.book_tab == 0:
            filters = ["Все", "Открытые", "Закрытые"]
            for i, rect in enumerate(self._book_filter_rects()):
                self._draw_button(Button(rect, filters[i], PANEL_LIGHT, font_size=16.0, active=self.book_filter == i),
                                  self.mouse_x, self.mouse_y, t)
            recipes = self._book_recipe_list()
            total = max(1, (len(recipes) + 5) // 6)
            self.book_page = int(clamp(self.book_page, 0, total - 1))
            subset = recipes[self.book_page * 6:self.book_page * 6 + 6]
            for i, potion in enumerate(subset):
                col, row = i % 2, i // 2
                x = view.center_x - 300.0 if col == 0 else view.center_x + 300.0
                y = view.top - 390.0 - row * 130.0
                rect = Rect(x, y, 560.0, 116.0)
                owned = self.owned_potion(potion.id)
                draw_panel(x, y, 560.0, 116.0, PANEL_LIGHT if owned else (40, 36, 56), (22, 19, 34), lw=2)
                draw_potion_bottle(x - 228.0, y - 2.0, potion if owned else None, scale=0.55, alpha=255)
                if owned:
                    draw_text(potion.name, x - 180.0, y + 26.0, TEXT_COLOR, 22.0, anchor_x="left", bold=True)
                    for j, ing_id in enumerate(potion.recipe):
                        draw_ingredient_icon(ing_id, x - 176.0 + j * 42.0, y - 22.0, 0.6, PANEL_LIGHT)
                else:
                    draw_text("???", x - 180.0, y + 26.0, MUTED_TEXT_COLOR, 22.0, anchor_x="left", bold=True)
                    draw_text("Купите в магазине", x - 180.0, y - 16.0, MUTED_TEXT_COLOR, 15.0, anchor_x="left")
                if potion.boss_only:
                    draw_text("БОСС", x + 240.0, y + 34.0, GOLD_COLOR, 14.0, bold=True)
            if not subset:
                draw_text("Ничего не найдено", view.center_x, view.center_y, MUTED_TEXT_COLOR, 24.0)
            prev_rect, next_rect = self._book_page_rects()
            self._draw_button(Button(prev_rect, "← Назад", PANEL_LIGHT, enabled=self.book_page > 0), self.mouse_x, self.mouse_y, t)
            self._draw_button(Button(next_rect, "Дальше →", PANEL_LIGHT, enabled=self.book_page < total - 1), self.mouse_x, self.mouse_y, t)
            draw_text(f"Страница {self.book_page + 1} / {total}", view.center_x, prev_rect.center_y, MUTED_TEXT_COLOR, 18.0)

        elif self.book_tab == 1:
            owned_n = sum(1 for ing in INGREDIENT_DEFS if self.owned_ingredient(ing.id))
            draw_text(f"Открыто: {owned_n} из {len(INGREDIENT_DEFS)}", view.center_x, view.top - 240.0, MUTED_TEXT_COLOR, 20.0)
            for i, ing in enumerate(INGREDIENT_DEFS):
                col, row = i % 3, i // 3
                x = view.center_x - 480.0 + col * 480.0
                y = view.top - 400.0 - row * 180.0
                owned = self.owned_ingredient(ing.id)
                draw_panel(x, y, 440.0, 150.0, PANEL_LIGHT if owned else (40, 36, 56), (22, 19, 34), lw=2)
                draw_ingredient_icon(ing.id, x - 150.0, y, 1.7, PANEL_LIGHT if owned else (40, 36, 56), alpha=255 if owned else 110)
                draw_text(ing.name if owned else "???", x - 60.0, y + 26.0, TEXT_COLOR, 22.0, anchor_x="left", bold=True)
                draw_text(f"Открыть: {ing.unlock_cost}" if not owned and ing.unlock_cost else ("Открыто" if owned else "Базовый"),
                          x - 60.0, y - 16.0, GOOD_COLOR if owned else MUTED_TEXT_COLOR, 16.0, anchor_x="left")

        else:
            s = self.save_data["stats"]
            rows = [
                ("Смен начато", int(s.get("games", 0))),
                ("Зелий сварено", int(s.get("brewed", 0))),
                ("Клиентов обслужено", int(s.get("served", 0))),
                ("Взрывов котла", int(s.get("exploded", 0))),
                ("Лучшее комбо", int(s.get("best_combo", 0))),
                ("Заработано монет", int(s.get("coins_earned", 0))),
                ("Боссов побеждено", int(s.get("bosses", 0))),
                ("Золотых клиентов", int(s.get("golden", 0))),
                ("Время в игре", self._fmt_time(float(s.get("play_time", 0.0)))),
            ]
            for i, (label, value) in enumerate(rows):
                col, row = i % 2, i // 2
                x = view.center_x - 300.0 if col == 0 else view.center_x + 300.0
                y = view.top - 260.0 - row * 110.0
                draw_panel(x, y, 560.0, 82.0, PANEL_LIGHT, (22, 19, 34), lw=2)
                draw_text(label, x - 250.0, y, MUTED_TEXT_COLOR, 20.0, anchor_x="left")
                draw_text(str(value), x + 250.0, y, GOLD_COLOR, 26.0, anchor_x="right", bold=True)
        self._draw_ambient_particles()

    @staticmethod
    def _fmt_time(seconds: float) -> str:
        m, s = divmod(int(seconds), 60)
        h, m = divmod(m, 60)
        return f"{h}ч {m:02d}м" if h else f"{m}м {s:02d}с"

    # -----------------------------------------------------------------------
    # Настройки
    # -----------------------------------------------------------------------

    def _draw_settings(self):
        view = self.frame
        t = self.game_time
        draw_text("Настройки", view.center_x, view.top - 60.0, GOLD_COLOR, 44.0, bold=True, shadow=True)
        self._draw_button(self._back_button(self._book_back_rect()), self.mouse_x, self.mouse_y, t)
        s = self.save_data["settings"]
        particle_names = ["Выкл", "Мало", "Много"]
        for i, (key, label, kind) in enumerate(self._settings_rows()):
            rect = self._settings_row_rect(i)
            hover = rect.contains(self.mouse_x, self.mouse_y)
            draw_panel(rect.center_x, rect.center_y, rect.width, rect.height, PANEL_LIGHT if hover else PANEL_COLOR,
                       GOLD_COLOR if hover else (22, 19, 34), lw=2)
            draw_text(label, rect.left + 40.0, rect.center_y, TEXT_COLOR, 24.0, anchor_x="left", bold=True)
            if kind == "slider":
                val = float(s[key])
                track_left = rect.center_x - 120.0
                draw_rect(rect.center_x, rect.center_y, 240.0, 10.0, (30, 26, 46))
                draw_rect(track_left + val * 120.0, rect.center_y, val * 240.0, 10.0, GOLD_COLOR)
                arcade.draw_circle_filled(track_left + val * 240.0, rect.center_y, 14.0, TEXT_COLOR)
                draw_text(f"{int(val * 100)}%", rect.right - 60.0, rect.center_y, GOLD_COLOR, 22.0, bold=True)
            elif kind == "toggle":
                on = bool(s[key])
                draw_rect(rect.right - 90.0, rect.center_y, 90.0, 40.0, ADMIN_ON if on else (80, 74, 100))
                arcade.draw_circle_filled(rect.right - 90.0 + (22.0 if on else -22.0), rect.center_y, 16.0, TEXT_COLOR)
            elif key == "particles":
                draw_text(particle_names[int(s["particles"])], rect.right - 60.0, rect.center_y, GOLD_COLOR, 22.0, bold=True)
            elif key == "screen":
                draw_text(self.screen_mode_label, rect.right - 60.0, rect.center_y, GOLD_COLOR, 22.0, bold=True)
            elif key == "reset":
                draw_text("Нажмите дважды" if self.confirm_reset else "Стереть", rect.right - 60.0, rect.center_y,
                          BAD_COLOR, 20.0, bold=True)
        self._draw_ambient_particles()
        self._draw_message(view.bottom + 28.0)

    # -----------------------------------------------------------------------
    # Помощь
    # -----------------------------------------------------------------------

    def _draw_help(self):
        view = self.frame
        t = self.game_time
        draw_text("Как играть", view.center_x, view.top - 60.0, GOLD_COLOR, 44.0, bold=True, shadow=True)
        self._draw_button(self._back_button(self._help_back_rect()), self.mouse_x, self.mouse_y, t)
        blocks = [
            ("Цель", "Клиенты приходят за зельями. Варите нужный рецепт и отдайте его."),
            ("Варка", "Кликайте по ингредиентам (или 1-9), затем «Сварить» (B). Неверный рецепт — взрыв."),
            ("Выдача", "Заберите готовое зелье справа и перетащите его на клиента (или кликните дважды)."),
            ("Терпение", "Полоска над клиентом. Быстрая выдача даёт чаевые. Ушедший клиент — потеря жизни."),
            ("Комбо", "Серия правильных выдач увеличивает награду. Каждые 5 комбо — бонус."),
            ("Управление", "1-9 ингредиенты · B сварить · R очистить котёл · Пробел умение · P/Esc пауза · F11 экран"),
        ]
        for i, (title, body) in enumerate(blocks):
            y = view.top - 190.0 - i * 120.0
            draw_panel(view.center_x, y, 1200.0, 100.0, PANEL_LIGHT, (22, 19, 34), lw=2)
            draw_text(title, view.center_x - 560.0, y + 20.0, GOLD_COLOR, 24.0, anchor_x="left", bold=True)
            draw_text(body, view.center_x - 560.0, y - 18.0, TEXT_COLOR, 18.0, anchor_x="left")
        self._draw_ambient_particles()

    # -----------------------------------------------------------------------
    # Игровая сцена
    # -----------------------------------------------------------------------

    def _draw_game_scene(self):
        view = self.frame
        t = self.game_time
        frozen = self.freeze_timer > 0.0
        # стол и полки
        draw_rect(view.center_x, 110.0, view.width, 220.0, (44, 34, 30))
        draw_rect(view.center_x, 220.0, view.width, 6.0, (98, 70, 52))
        draw_rect(view.center_x, 700.0, view.width, 4.0, (80, 60, 92))

        for client in self.clients:
            client.draw(self.mouse_x, self.mouse_y, self.carried_potion is not None, t,
                        hints=bool(self.setting("hints")), frozen=frozen)

        self.cauldron.draw(t)
        for ib in self.ingredient_buttons:
            ib.draw(self.mouse_x, self.mouse_y, self.owned_ingredient(ib.ing.id),
                    not self.cauldron.busy, self.ingredient_buttons.index(ib) + 1, t)
        self._draw_kitchen_buttons()
        self._draw_potion_panel()
        self._draw_hud()

        for item in self.flying:
            x, y = item.pos
            arcade.draw_circle_filled(x, y, 14.0, with_alpha(INGREDIENTS[item.kind].color, 60))
            draw_ingredient_icon(item.kind, x, y, 0.7, PANEL_COLOR)

        if self.carried_potion is not None:
            x, y = self.carry_pos
            bob = math.sin(t * 6.0) * 4.0
            arcade.draw_circle_filled(x, y + bob, 46.0, with_alpha(self.carried_potion.color, 50))
            draw_potion_bottle(x, y + bob, self.carried_potion, scale=0.8, glow=True, time=t)

        for f in self.floaters:
            f.draw()
        self._draw_ambient_particles()
        self._draw_banner()
        self._draw_message(375.0)

    def _draw_kitchen_buttons(self):
        t = self.game_time
        mx, my = self.mouse_x, self.mouse_y
        self._draw_button(self.brew_button, mx, my, t)
        self.brew_button.enabled = not self.cauldron.busy
        self._draw_button(self.reset_button, mx, my, t)

        skill = self.skill_rect
        lvl = self.skill_level
        ready = lvl > 0 and self.skill_cd <= 0.0 and self.freeze_timer <= 0.0
        base = (60, 110, 150) if ready else (46, 44, 64)
        draw_panel(skill.center_x, skill.center_y, skill.width, skill.height, base,
                   ICE_COLOR if ready else (22, 19, 34), lw=2)
        draw_hourglass(skill.center_x - 36.0, skill.center_y, 30.0, ICE_COLOR if lvl else MUTED_TEXT_COLOR,
                       fill=(1.0 - self.skill_cd / max(0.01, self.skill_cd_max)) if lvl else 0.0)
        if lvl > 0 and self.skill_cd > 0.0:
            draw_text(f"{self.skill_cd:0.0f}", skill.center_x + 22.0, skill.center_y, TEXT_COLOR, 20.0, bold=True)
        else:
            draw_text("Пробел" if lvl else "Закрыто", skill.center_x + 22.0, skill.center_y, TEXT_COLOR, 15.0, bold=True)

        pr = self.pause_button.rect
        self._draw_button(self.pause_button, mx, my, t)

    def _draw_potion_panel(self):
        pr = self.potion_rect
        t = self.game_time
        ready = self.cauldron.ready_potion
        draw_panel(pr.center_x, pr.center_y, pr.width, pr.height, PANEL_COLOR, (22, 19, 34), lw=2)
        draw_text("Готово", pr.center_x, pr.top - 22.0, MUTED_TEXT_COLOR, 16.0, bold=True)
        if ready is not None:
            hover = pr.contains(self.mouse_x, self.mouse_y)
            if hover:
                draw_rect(pr.center_x, pr.center_y, pr.width, pr.height, with_alpha(GOLD_COLOR, 22))
            draw_potion_bottle(pr.center_x, pr.center_y - 8.0 + math.sin(t * 3.0) * 3.0, ready, scale=0.85, time=t, glow=True)
            draw_text(ready.short, pr.center_x, pr.bottom + 18.0, TEXT_COLOR, 16.0, bold=True)
        else:
            draw_potion_bottle(pr.center_x, pr.center_y - 6.0, None, scale=0.85)
            draw_text("пусто", pr.center_x, pr.bottom + 18.0, MUTED_TEXT_COLOR, 14.0)

    def _draw_hud(self):
        view = self.frame
        t = self.game_time
        top = view.top
        # жизни (сердца)
        lives_total = self.max_lives()
        if self.mode is GameMode.ZEN:
            draw_text("∞ Дзен", 110.0, top - 35.0, GOOD_COLOR, 20.0, anchor_x="left", bold=True)
        else:
            for i in range(min(lives_total, 8)):
                alive = i < self.lives
                beat = 1.0 + (0.12 * math.sin(t * 5.0) if alive and self.lives == 1 else 0.0)
                draw_heart(45.0 + i * 38.0, top - 35.0, 30.0 * beat, BAD_COLOR if alive else (70, 60, 80))
        if self.shields > 0:
            draw_shield(45.0 + 8 * 38.0 + 10.0, top - 35.0, 26.0, (140, 200, 255))
            draw_text(f"x{self.shields}", 45.0 + 8 * 38.0 + 36.0, top - 35.0, (140, 200, 255), 18.0, anchor_x="left", bold=True)

        # очки и монеты
        score_scale = 1.0 + 0.25 * self.score_bump
        draw_text(f"Очки: {int(self.disp_score)}", view.center_x - 200.0, top - 35.0, TEXT_COLOR,
                  26.0 * score_scale, anchor_x="left", bold=True)
        wallet_scale = 1.0 + 0.2 * self.wallet_bump
        draw_coin(COIN_HUD_POS_X - 16.0, top - 35.0, 13.0)
        draw_text(f"{int(self.disp_wallet)}", COIN_HUD_POS_X + 2.0, top - 35.0, GOLD_COLOR, 26.0 * wallet_scale, anchor_x="left", bold=True)

        # комбо
        if self.combo > 1:
            k = min(1.0, self.combo_timer / 7.0)
            draw_text(f"Комбо x{self.combo}", view.center_x + 180.0, top - 35.0,
                      lerp_color(MUTED_TEXT_COLOR, GOOD_COLOR, k), 22.0, anchor_x="left", bold=True)
        mode_text = f"{self.mode.label} · {self.difficulty.label}"
        draw_text(mode_text, view.center_x + 430.0 if self.combo > 1 else view.center_x + 220.0, top - 35.0,
                  MUTED_TEXT_COLOR, 16.0, anchor_x="left")

        # ошибка от клиента на краю — полоска босса
        boss = next((c for c in self.clients if c.boss), None)
        if boss is not None:
            draw_text("БОСС", view.center_x, top - 84.0, (230, 130, 200), 18.0, bold=True)
            draw_rect(view.center_x, top - 104.0, 360.0, 10.0, (30, 22, 40))
            draw_rect(view.center_x - 180.0 + 360.0 * boss.patience_ratio / 2.0, top - 104.0,
                      360.0 * boss.patience_ratio, 10.0, (230, 90, 170))

        # котёл — подпись
        draw_text("Котёл", self.cauldron.x, self.cauldron.y - 120.0, MUTED_TEXT_COLOR, 16.0, bold=True)
        if self.cauldron.busy:
            draw_text("Варится...", self.cauldron.x, self.cauldron.y - 146.0, GOLD_COLOR, 18.0, bold=True)

    def _draw_pause_overlay(self):
        view = self.frame
        draw_rect(view.center_x, view.center_y, view.width, view.height, with_alpha((8, 6, 14), 170))
        draw_panel(view.center_x, view.center_y + 40.0, 620.0, 380.0, PANEL_LIGHT, GOLD_COLOR, lw=3)
        draw_text("Пауза", view.center_x, view.center_y + 150.0, GOLD_COLOR, 48.0, bold=True, shadow=True)
        draw_text(f"Очки: {int(self.score)}   Монеты: {int(self.wallet)}", view.center_x, view.center_y + 92.0, TEXT_COLOR, 20.0)
        for btn in self._pause_buttons():
            self._draw_button(btn, self.mouse_x, self.mouse_y, self.game_time)

    def _draw_game_over(self):
        view = self.frame
        t = self.game_time
        draw_rect(view.center_x, view.center_y, view.width, view.height, with_alpha((10, 6, 18), 200))
        title = "Смена окончена" if self.mode is not GameMode.ZEN else "Конец дзена"
        draw_wavy_text(title, view.center_x, view.center_y + 230.0, GOLD_COLOR, 56.0, t, 6.0)
        draw_panel(view.center_x, view.center_y + 20.0, 760.0, 320.0, PANEL_LIGHT, (22, 19, 34), lw=2)
        stats = [
            ("Очки", int(self.score)),
            ("Монеты за смену", int(self.run_stats["coins"])),
            ("Клиентов обслужено", int(self.run_stats["served"])),
            ("Лучшее комбо", int(self.run_stats["best_combo"])),
        ]
        for i, (label, value) in enumerate(stats):
            y = view.center_y + 110.0 - i * 56.0
            draw_text(label, view.center_x - 250.0, y, MUTED_TEXT_COLOR, 22.0, anchor_x="left")
            draw_text(str(value), view.center_x + 250.0, y, GOLD_COLOR, 26.0, anchor_x="right", bold=True)
        if self.new_record:
            draw_wavy_text("НОВЫЙ РЕКОРД!", view.center_x, view.center_y - 150.0, GOOD_COLOR, 30.0, t * 1.2, 5.0)
        for btn in self._game_over_buttons():
            self._draw_button(btn, self.mouse_x, self.mouse_y, t)

    # -----------------------------------------------------------------------
    # Главный цикл отрисовки
    # -----------------------------------------------------------------------

    def on_draw(self):
        self.clear()
        self.camera.use()

        # тряска экрана (уважает настройку)
        shake_on = bool(self.setting("shake"))
        amp = (self.trauma ** 2) * 26.0 if shake_on else 0.0
        if amp > 0.01:
            ox = (self._rng.random() - 0.5) * 2.0 * amp
            oy = (self._rng.random() - 0.5) * 2.0 * amp
        else:
            ox = oy = 0.0
        self.camera.position = (ox, oy)

        game_bg = self.state in (GameState.PLAYING, GameState.PAUSE, GameState.GAME_OVER)
        self._draw_background(game=game_bg)

        if self.state is GameState.MENU:
            self._draw_menu()
        elif self.state is GameState.SETUP:
            self._draw_setup()
        elif self.state is GameState.SHOP:
            self._draw_shop()
        elif self.state is GameState.BOOK:
            self._draw_book()
        elif self.state is GameState.SETTINGS:
            self._draw_settings()
        elif self.state is GameState.HELP:
            self._draw_help()
        else:
            self._draw_game_scene()
            if self.state is GameState.PAUSE:
                self._draw_pause_overlay()
            elif self.state is GameState.GAME_OVER:
                self._draw_game_over()

        self._draw_vignette()
        self._draw_flash()
        self.camera.position = (0.0, 0.0)
        self.camera.use()

        if self.admin_open:
            self._draw_admin_panel()


def main():
    # Режим экрана: из сохранения, но его можно переопределить аргументом.
    # "Game.exe --windowed" - запустить в окне, а не на весь экран.
    argv = sys.argv[1:]
    if "--windowed" in argv:
        screen_mode = "window_fullhd"
    else:
        screen_mode = str(load_save().get("screen_mode", "native"))

    game = GameWindow(find_screen_mode(screen_mode).key)
    arcade.run()


if __name__ == "__main__":
    main()