"""
Spellcraft Diner Deluxe — рабочая версия с настройками.
Добавлено:
- настройки в главном меню;
- громкость музыки;
- выбор разрешения экрана;
- помощь перенесена в настройки;
- сброс сохранения перенесён в настройки;
- сохранение настроек;
- масштабирование интерфейса под выбранное разрешение;
- боссы требуют сразу 2-3 зелья и платят за заказ x2;
- картинки боссов: положите .png/.jpg в папку assets/boss —
  они автоматически заменяют 2д-модели боссов.
"""

from __future__ import annotations

import json
import math
import random
import sys
from dataclasses import dataclass, field
from enum import Enum, auto
from pathlib import Path
from typing import Final

import arcade


# ---------------------------------------------------------------------------
# Базовые константы
# ---------------------------------------------------------------------------
WINDOW_WIDTH: Final[int] = 1280
WINDOW_HEIGHT: Final[int] = 820
SCREEN_TITLE: Final[str] = "Spellcraft Diner Deluxe"

BG_COLOR = (26, 22, 38)
PANEL_COLOR = (48, 41, 70)
PANEL_LIGHT = (58, 49, 84)
TEXT_COLOR = (242, 233, 213)
GOLD_COLOR = (240, 199, 92)
GOOD_COLOR = (115, 214, 133)
BAD_COLOR = (235, 96, 96)
MUTED_TEXT_COLOR = (198, 188, 220)
DISABLED_PANEL_COLOR = (62, 58, 78)
BOSS_COLOR = (96, 48, 100)

SAVE_PATH = Path.home() / ".spellcraft_diner_deluxe.json"


# ---------------------------------------------------------------------------
# Настройки: разрешение, музыка
# ---------------------------------------------------------------------------
BASE_WIDTH = WINDOW_WIDTH
BASE_HEIGHT = WINDOW_HEIGHT

DEFAULT_MUSIC_VOLUME = 0.35

AVAILABLE_RESOLUTIONS = [
    (1024, 768),
    (1280, 720),
    (1280, 820),
    (1366, 768),
    (1600, 900),
    (1920, 1080),
]

MUSIC_EXTENSIONS = (".ogg", ".mp3", ".wav")

# Картинки боссов. Кладите сюда .png / .jpg / .jpeg —
# игра сама подхватит их вместо 2д-моделей.
BOSS_IMAGE_EXTENSIONS = (".png", ".jpg", ".jpeg")

# Награда за заказ босса умножается на этот коэффициент.
BOSS_REWARD_MULT = 2


def resource_roots() -> list[Path]:
    """
    Папки, в которых ищутся ресурсы (assets).
    Когда игра собрана в .exe, сначала смотрим рядом с exe
    (чтобы можно было кидать туда картинки боссов и музыку),
    потом — внутрь собранного exe.
    """
    roots: list[Path] = []

    if getattr(sys, "frozen", False):
        try:
            roots.append(Path(sys.executable).resolve().parent)
        except Exception:
            pass

        meipass = getattr(sys, "_MEIPASS", None)

        if meipass:
            roots.append(Path(meipass))
    else:
        roots.append(Path(__file__).resolve().parent)

    return roots


def resource_folder(name: str) -> Path:
    """
    Возвращает путь к assets/<name>.
    Если такая папка есть рядом с exe — берётся она,
    иначе — встроенная внутрь exe.
    """
    roots = resource_roots()

    for root in roots:
        candidate = root / "assets" / name

        if candidate.exists():
            return candidate

    if roots:
        return roots[0] / "assets" / name

    return Path(__file__).resolve().parent / "assets" / name


MUSIC_FOLDER = resource_folder("music")
BOSS_FOLDER = resource_folder("boss")


def collect_music_paths():
    """
    Ищет музыкальные файлы для меню, магазина и игры.
    Сначала ищет:
        assets/music/menu.*
        assets/music/shop.*
        assets/music/game.*
    Если таких нет, берёт первые найденные музыкальные файлы.
    """
    paths = {
        "menu": None,
        "shop": None,
        "game": None,
    }

    if not MUSIC_FOLDER.exists():
        return paths

    for name in paths:
        for ext in MUSIC_EXTENSIONS:
            path = MUSIC_FOLDER / f"{name}{ext}"
            if path.exists():
                paths[name] = path
                break

    files = []

    try:
        for path in MUSIC_FOLDER.iterdir():
            if path.is_file() and path.suffix.lower() in MUSIC_EXTENSIONS:
                files.append(path)
    except Exception:
        files = []

    files.sort()

    if files:
        index = 0
        for name in paths:
            if paths[name] is None:
                paths[name] = files[index % len(files)]
                index += 1

    return paths


# ---------------------------------------------------------------------------
# ID ингредиентов
# ---------------------------------------------------------------------------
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


def with_alpha(color, alpha: int):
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


def xywh(x: float, y: float, w: float, h: float):
    try:
        return arcade.rect.XYWH(x, y, w, h)
    except Exception:
        try:
            return arcade.XYWH(x, y, w, h)
        except Exception:
            return (x, y, w, h)


def draw_rect(x: float, y: float, w: float, h: float, color, angle: float = 0.0):
    try:
        rect = xywh(x, y, w, h)
        if angle:
            arcade.draw_rect_filled(rect, color, angle)
        else:
            arcade.draw_rect_filled(rect, color)
    except Exception:
        if angle:
            arcade.draw_rect_filled(x, y, w, h, color, angle)
        else:
            arcade.draw_rect_filled(x, y, w, h, color)


def draw_outline(x: float, y: float, w: float, h: float, color, width: int = 1):
    try:
        rect = xywh(x, y, w, h)
        arcade.draw_rect_outline(rect, color, width)
    except Exception:
        arcade.draw_rect_outline(x, y, w, h, color, width)


def draw_text(
    text: str,
    x: float,
    y: float,
    color,
    size: float = 16.0,
    anchor_x: str = "center",
    anchor_y: str = "center",
    bold: bool = False,
):
    arcade.draw_text(
        text,
        x,
        y,
        color,
        size,
        anchor_x=anchor_x,
        anchor_y=anchor_y,
        bold=bold,
    )


def draw_texture_rect(texture, center_x: float, center_y: float, width: float, height: float, alpha: int = 255):
    """
    Рисует текстуру по центру с заданным размером.
    Работает и с новым API arcade, и со старым.
    """
    if texture is None:
        return

    rect = xywh(center_x, center_y, width, height)

    try:
        arcade.draw_texture_rect(texture, rect, alpha=alpha)
        return
    except TypeError:
        pass
    except Exception:
        pass

    try:
        arcade.draw_texture_rect(texture, rect)
        return
    except Exception:
        pass

    try:
        arcade.draw_texture_rect(texture, center_x, center_y, width, height)
    except Exception:
        pass


def draw_texture_fitted(
    texture,
    center_x: float,
    center_y: float,
    max_width: float,
    max_height: float,
    alpha: int = 255,
):
    """
    Рисует текстуру целиком, вписывая её в прямоугольник
    с сохранением пропорций (картинка не растягивается).
    """
    if texture is None:
        return

    try:
        image_width = float(texture.width)
        image_height = float(texture.height)
    except Exception:
        return

    if image_width <= 0.0 or image_height <= 0.0:
        return

    scale = min(max_width / image_width, max_height / image_height)

    draw_texture_rect(
        texture,
        center_x,
        center_y,
        image_width * scale,
        image_height * scale,
        alpha,
    )


# ---------------------------------------------------------------------------
# Картинки боссов
# ---------------------------------------------------------------------------
@dataclass(frozen=True, slots=True)
class BossArt:
    """Одна картинка босса из папки assets/boss."""

    id: str
    name: str
    path: Path


def collect_boss_arts() -> list[BossArt]:
    """
    Собирает список картинок боссов из assets/boss.
    Поддерживаются .png, .jpg и .jpeg.
    Если папки нет или она пустая — возвращается пустой список,
    и игра рисует боссов обычными 2д-моделями.
    """
    if not BOSS_FOLDER.exists():
        return []

    arts: list[BossArt] = []

    try:
        for path in BOSS_FOLDER.iterdir():
            if not path.is_file():
                continue

            if path.suffix.lower() not in BOSS_IMAGE_EXTENSIONS:
                continue

            stem = path.stem.strip() or "boss"
            name = stem.replace("_", " ").replace("-", " ").title()

            arts.append(BossArt(id=stem, name=name, path=path))
    except Exception as exc:
        print(f"[Боссы] Не удалось прочитать папку {BOSS_FOLDER}: {exc}")
        return arts

    arts.sort(key=lambda art: art.path.name.lower())
    return arts


# ---------------------------------------------------------------------------
# Данные ингредиентов
# ---------------------------------------------------------------------------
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
    # Базовые
    P("fire", "Огненное зелье", "Огонь", (236, 106, 62), 20, 0, (FIRE, FIRE)),
    P("ice", "Ледяное зелье", "Лёд", (104, 198, 238), 20, 0, (ICE, ICE)),
    P("heal", "Целебный эликсир", "Лечение", (102, 212, 132), 28, 0, (LEAF, LEAF)),
    P("steam", "Зелье Пара", "Пар", (207, 207, 222), 45, 0, (FIRE, ICE)),
    P("spicy_tea", "Острый чай", "Острота", (224, 132, 88), 24, 0, (FIRE, LEAF)),
    P("frost_leaf", "Ледяной лист", "Мороз", (136, 214, 190), 24, 0, (ICE, LEAF)),

    # Простые расширенные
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

    # Сложные из трёх ингредиентов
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

    # Особые из четырёх ингредиентов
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
]

UPGRADES_BY_ID = {u.id: u for u in UPGRADE_DEFS}


# ---------------------------------------------------------------------------
# Перечисления
# ---------------------------------------------------------------------------
class GameState(Enum):
    MENU = auto()
    SHOP = auto()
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
def default_save() -> dict:
    return {
        "version": 1,
        "coins": 0,
        "upgrades": {u.id: 0 for u in UPGRADE_DEFS},
        "ingredients": [ing.id for ing in INGREDIENT_DEFS if ing.base_unlocked],
        "potions": [p.id for p in POTION_DEFS if p.tier == 0],
        "best": {},
        "mode": "classic",
        "difficulty": "normal",
        "music_volume": DEFAULT_MUSIC_VOLUME,
        "resolution": [BASE_WIDTH, BASE_HEIGHT],
    }


def load_save() -> dict:
    data = default_save()

    try:
        if SAVE_PATH.exists():
            raw = json.loads(SAVE_PATH.read_text(encoding="utf-8"))

            if isinstance(raw, dict):
                if isinstance(raw.get("coins"), int):
                    data["coins"] = max(0, raw["coins"])

                if isinstance(raw.get("upgrades"), dict):
                    for u in UPGRADE_DEFS:
                        val = raw["upgrades"].get(u.id, 0)
                        if isinstance(val, int):
                            data["upgrades"][u.id] = int(clamp(val, 0, u.max_level))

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
                        if isinstance(v, int)
                    }

                if isinstance(raw.get("mode"), str):
                    data["mode"] = raw["mode"]

                if isinstance(raw.get("difficulty"), str):
                    data["difficulty"] = raw["difficulty"]

                if isinstance(raw.get("music_volume"), (int, float)):
                    data["music_volume"] = float(clamp(raw["music_volume"], 0.0, 1.0))

                if isinstance(raw.get("resolution"), list) and len(raw["resolution"]) == 2:
                    try:
                        rw = int(raw["resolution"][0])
                        rh = int(raw["resolution"][1])

                        if (rw, rh) in AVAILABLE_RESOLUTIONS:
                            data["resolution"] = [rw, rh]
                    except Exception:
                        pass
    except Exception:
        data = default_save()

    for ing in INGREDIENT_DEFS:
        if ing.base_unlocked and ing.id not in data["ingredients"]:
            data["ingredients"].append(ing.id)

    for potion in POTION_DEFS:
        if potion.tier == 0 and potion.id not in data["potions"]:
            data["potions"].append(potion.id)

    return data


def save_game(data: dict):
    try:
        SAVE_PATH.write_text(
            json.dumps(data, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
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
    color: tuple[int, int, int]
    text_color: tuple[int, int, int] = TEXT_COLOR
    enabled: bool = True
    font_size: float = 16.0
    action: str = ""

    def contains(self, x: float, y: float) -> bool:
        return self.rect.contains(x, y)

    def draw(self, mouse_x: float, mouse_y: float):
        rect = self.rect
        hover = self.enabled and self.contains(mouse_x, mouse_y)

        base_color = self.color if self.enabled else DISABLED_PANEL_COLOR
        text_color = self.text_color if self.enabled else (146, 142, 158)

        draw_rect(rect.center_x, rect.center_y, rect.width, rect.height, base_color)

        if hover:
            draw_rect(
                rect.center_x,
                rect.center_y,
                rect.width,
                rect.height,
                with_alpha((255, 255, 255), 26),
            )

        outline_color = GOLD_COLOR if hover else (22, 19, 34)
        draw_outline(
            rect.center_x,
            rect.center_y,
            rect.width,
            rect.height,
            outline_color,
            2 if hover else 1,
        )

        draw_text(
            self.label,
            rect.center_x,
            rect.center_y,
            text_color,
            self.font_size,
        )


@dataclass(slots=True)
class FloatingText:
    x: float
    y: float
    text: str
    color: tuple[int, int, int]
    timer: float
    total: float

    def update(self, delta_time: float):
        self.timer = max(0.0, self.timer - delta_time)
        self.y += 30.0 * delta_time

    @property
    def dead(self) -> bool:
        return self.timer <= 0.0

    def draw(self):
        alpha = int(255.0 * clamp(self.timer / max(0.001, self.total), 0.0, 1.0))

        draw_text(
            self.text,
            self.x,
            self.y,
            with_alpha(self.color, alpha),
            18.0,
            bold=True,
        )


def draw_heart(center_x: float, center_y: float, size: float, color):
    radius = size / 4.0
    top_y = center_y + radius * 0.4

    arcade.draw_circle_filled(center_x - radius, top_y, radius, color)
    arcade.draw_circle_filled(center_x + radius, top_y, radius, color)

    arcade.draw_triangle_filled(
        center_x - size / 2.0,
        top_y,
        center_x + size / 2.0,
        top_y,
        center_x,
        center_y - size / 2.0,
        color,
    )


def draw_potion_bottle(
    center_x: float,
    center_y: float,
    potion: PotionDef | None,
    scale: float = 1.0,
    alpha: int = 255,
):
    if potion is None:
        glass = with_alpha((92, 92, 112), alpha)

        draw_rect(center_x, center_y - 8.0 * scale, 38.0 * scale, 44.0 * scale, glass)
        draw_rect(center_x, center_y + 18.0 * scale, 14.0 * scale, 16.0 * scale, glass)
        draw_rect(
            center_x,
            center_y + 30.0 * scale,
            20.0 * scale,
            9.0 * scale,
            with_alpha((126, 96, 64), alpha),
        )
        return

    glass = with_alpha((212, 226, 236), alpha)
    liquid = with_alpha(potion.color, alpha)
    cork = with_alpha((172, 128, 88), alpha)
    highlight = with_alpha((255, 255, 255), min(160, alpha))

    draw_rect(center_x, center_y - 10.0 * scale, 42.0 * scale, 46.0 * scale, glass)
    draw_rect(center_x, center_y - 14.0 * scale, 32.0 * scale, 34.0 * scale, liquid)
    draw_rect(center_x, center_y + 17.0 * scale, 14.0 * scale, 16.0 * scale, glass)
    draw_rect(center_x, center_y + 29.0 * scale, 22.0 * scale, 10.0 * scale, cork)
    draw_rect(
        center_x - 11.0 * scale,
        center_y - 8.0 * scale,
        5.0 * scale,
        24.0 * scale,
        highlight,
    )


# ---------------------------------------------------------------------------
# Кнопка ингредиента
# ---------------------------------------------------------------------------
@dataclass(slots=True)
class IngredientButton:
    ing: IngredientDef
    rect: Rect

    def draw(self, mouse_x: float, mouse_y: float, unlocked: bool, enabled: bool):
        rect = self.rect
        hover = unlocked and enabled and rect.contains(mouse_x, mouse_y)
        background = PANEL_COLOR if unlocked else (40, 37, 56)

        draw_rect(rect.center_x, rect.center_y, rect.width, rect.height, background)

        if hover:
            draw_rect(
                rect.center_x,
                rect.center_y,
                rect.width,
                rect.height,
                with_alpha((255, 255, 255), 24),
            )

        outline_color = GOLD_COLOR if hover else (25, 22, 36)
        draw_outline(
            rect.center_x,
            rect.center_y,
            rect.width,
            rect.height,
            outline_color,
            2 if hover else 1,
        )

        icon_y = rect.center_y + 12.0
        color = self.ing.color

        if self.ing.id == FIRE:
            arcade.draw_circle_filled(rect.center_x, icon_y, 17.0, color)
            draw_rect(rect.center_x, icon_y - 22.0, 7.0, 13.0, (156, 88, 62))
            arcade.draw_circle_filled(rect.center_x + 6.0, icon_y + 6.0, 4.0, (255, 216, 190))

        elif self.ing.id == ICE:
            draw_rect(rect.center_x, icon_y, 26.0, 26.0, color, 45.0)
            draw_rect(
                rect.center_x - 4.0,
                icon_y - 4.0,
                9.0,
                9.0,
                with_alpha((255, 255, 255), 190),
                45.0,
            )

        elif self.ing.id == LEAF:
            arcade.draw_ellipse_filled(rect.center_x, icon_y, 36.0, 20.0, color, -28.0)
            draw_rect(rect.center_x, icon_y, 22.0, 3.0, (38, 122, 66), -28.0)

        elif self.ing.id == MOON:
            arcade.draw_circle_filled(rect.center_x, icon_y, 15.0, color)
            arcade.draw_circle_filled(rect.center_x + 7.0, icon_y - 4.0, 11.0, background)

        elif self.ing.id == STONE:
            arcade.draw_triangle_filled(
                rect.center_x - 16.0,
                icon_y + 10.0,
                rect.center_x + 16.0,
                icon_y + 10.0,
                rect.center_x,
                icon_y - 14.0,
                color,
            )

        elif self.ing.id == HONEY:
            arcade.draw_ellipse_filled(rect.center_x, icon_y, 30.0, 24.0, color)
            arcade.draw_circle_filled(rect.center_x - 5.0, icon_y - 4.0, 3.0, (255, 240, 190))

        elif self.ing.id == SHADOW:
            arcade.draw_circle_filled(rect.center_x, icon_y, 15.0, color)
            arcade.draw_circle_filled(rect.center_x - 6.0, icon_y - 3.0, 3.0, (210, 190, 255))
            arcade.draw_circle_filled(rect.center_x + 6.0, icon_y + 4.0, 2.5, (210, 190, 255))

        elif self.ing.id == STAR:
            draw_rect(rect.center_x, icon_y, 30.0, 8.0, color, 45.0)
            draw_rect(rect.center_x, icon_y, 30.0, 8.0, color, -45.0)
            arcade.draw_circle_filled(rect.center_x, icon_y, 5.0, (255, 250, 220))

        elif self.ing.id == BLOOD:
            arcade.draw_ellipse_filled(rect.center_x, icon_y, 18.0, 26.0, color)
            arcade.draw_circle_filled(rect.center_x - 3.0, icon_y - 5.0, 3.0, (255, 190, 200))

        draw_text(
            self.ing.short,
            rect.center_x,
            rect.bottom + 14.0,
            TEXT_COLOR,
            11.0,
        )

        if not unlocked:
            draw_rect(
                rect.center_x,
                rect.center_y,
                rect.width,
                rect.height,
                with_alpha((26, 23, 38), 145),
            )
            draw_text("Замок", rect.center_x, rect.center_y - 8.0, MUTED_TEXT_COLOR, 12.0)
            draw_text(
                f"{self.ing.unlock_cost} монет",
                rect.center_x,
                rect.center_y + 12.0,
                GOLD_COLOR,
                11.0,
            )
        elif not enabled:
            draw_rect(
                rect.center_x,
                rect.center_y,
                rect.width,
                rect.height,
                with_alpha((38, 34, 54), 90),
            )


# ---------------------------------------------------------------------------
# Клиент
# ---------------------------------------------------------------------------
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
    served_potion: PotionDef | None = None
    leave_timer: float = 0.0
    bob_seed: float = 0.0
    # Все зелья, которые нужно выдать клиенту (у босса их 2-3).
    requested: list[PotionDef] = field(default_factory=list)
    # Уже выданные зелья.
    served: list[PotionDef] = field(default_factory=list)
    # Картинка босса (если есть) и её текстура.
    boss_art: BossArt | None = None
    boss_texture: arcade.Texture | None = None
    # Накопленная награда за заказ (для босса умножается на BOSS_REWARD_MULT).
    earned: int = 0

    def update(self, delta_time: float):
        if self.served_potion is not None:
            self.leave_timer = max(0.0, self.leave_timer - delta_time)
        else:
            self.patience = max(0.0, self.patience - delta_time)

    @property
    def requested_potions(self) -> list[PotionDef]:
        """Список всех зелий, которые нужно выдать клиенту."""
        if self.requested:
            return self.requested
        return [self.desired_potion]

    @property
    def pending_potions(self) -> list[PotionDef]:
        """Зелья, которые ещё не выданы."""
        served_ids = {potion.id for potion in self.served}
        return [p for p in self.requested_potions if p.id not in served_ids]

    @property
    def fully_served(self) -> bool:
        """Все ли нужные зелья выданы."""
        return not self.pending_potions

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

    def draw(self, mouse_x: float, mouse_y: float, carrying: bool, time: float):
        if self.boss:
            self._draw_boss_card(mouse_x, mouse_y, carrying, time)
            return

        rect = self.rect
        hover = carrying and self.served_potion is None and rect.contains(mouse_x, mouse_y)

        card_color = (64, 54, 96) if hover else PANEL_LIGHT

        draw_rect(rect.center_x, rect.center_y, rect.width, rect.height, card_color)

        outline_color = GOLD_COLOR if hover else (72, 63, 100)
        draw_outline(
            rect.center_x,
            rect.center_y,
            rect.width,
            rect.height,
            outline_color,
            3 if hover else 2,
        )

        title = self.species.label
        draw_text(title, rect.center_x, rect.top - 16.0, MUTED_TEXT_COLOR, 13.0)

        self._draw_creature(rect.center_x, rect.top - 92.0, time)

        if self.served_potion is None:
            potion_x = rect.center_x - 72.0
            potion_y = rect.bottom + 64.0

            draw_potion_bottle(potion_x, potion_y, self.desired_potion, scale=0.68)

            draw_text(
                self.desired_potion.short,
                rect.center_x + 20.0,
                potion_y,
                TEXT_COLOR,
                15.0,
            )

            if hover:
                draw_text(
                    "Кликните, чтобы отдать",
                    rect.center_x,
                    rect.bottom + 92.0,
                    GOLD_COLOR,
                    11.0,
                )

            self._draw_patience_bar(rect.center_x, rect.bottom + 24.0, rect.width - 42.0)
        else:
            draw_text(
                "Спасибо! Облик изменён!",
                rect.center_x,
                rect.bottom + 60.0,
                GOOD_COLOR,
                14.0,
                bold=True,
            )

            for i in range(3):
                angle = time * 3.0 + i * 2.1
                hx = rect.center_x + math.sin(angle) * 54.0
                hy = rect.top - 92.0 + math.cos(angle) * 36.0
                draw_heart(hx, hy, 12.0, with_alpha(self.served_potion.color, 170))

    def _draw_boss_card(self, mouse_x: float, mouse_y: float, carrying: bool, time: float):
        """
        Карточка босса: картинка из assets/boss (или 2д-модель),
        список нужных зелий и полоска терпения.
        """
        rect = self.rect
        finished = self.fully_served
        hover = carrying and not finished and rect.contains(mouse_x, mouse_y)

        card_color = (88, 48, 98) if hover else BOSS_COLOR

        draw_rect(rect.center_x, rect.center_y, rect.width, rect.height, card_color)
        draw_outline(
            rect.center_x,
            rect.center_y,
            rect.width,
            rect.height,
            GOLD_COLOR if hover else (112, 62, 120),
            3 if hover else 2,
        )

        title = "БОСС"

        if self.boss_art is not None and self.boss_art.name:
            title = f"БОСС · {self.boss_art.name}"

        draw_text(title, rect.center_x, rect.top - 16.0, GOLD_COLOR, 14.0, bold=True)

        art_center_y = rect.top - 92.0
        art_max_width = rect.width - 54.0
        art_max_height = 112.0

        if self.boss_texture is not None:
            pulse = 0.5 + 0.5 * math.sin(time * 2.2)

            arcade.draw_circle_filled(
                rect.center_x,
                art_center_y,
                art_max_height * 0.5,
                with_alpha((198, 104, 214), 24 + int(20 * pulse)),
            )

            draw_texture_fitted(
                self.boss_texture,
                rect.center_x,
                art_center_y,
                art_max_width,
                art_max_height,
                alpha=170 if finished else 255,
            )
        else:
            self._draw_creature(rect.center_x, art_center_y, time)

        if finished:
            draw_text(
                "Босс доволен!",
                rect.center_x,
                rect.bottom + 106.0,
                GOOD_COLOR,
                16.0,
                bold=True,
            )

            color = self.served[-1].color if self.served else GOLD_COLOR

            for i in range(3):
                angle = time * 3.0 + i * 2.1
                hx = rect.center_x + math.sin(angle) * 54.0
                hy = art_center_y + math.cos(angle) * 36.0
                draw_heart(hx, hy, 12.0, with_alpha(color, 170))

            return

        served_ids = {potion.id for potion in self.served}
        row_y = rect.bottom + 106.0

        for i, potion in enumerate(self.requested_potions):
            y = row_y - i * 26.0
            is_served = potion.id in served_ids

            draw_potion_bottle(
                rect.left + 32.0,
                y,
                potion,
                scale=0.4,
                alpha=110 if is_served else 255,
            )

            draw_text(
                potion.short,
                rect.left + 54.0,
                y,
                MUTED_TEXT_COLOR if is_served else TEXT_COLOR,
                13.0,
                anchor_x="left",
            )

            draw_text(
                "готово" if is_served else "нужно",
                rect.right - 16.0,
                y,
                GOOD_COLOR if is_served else MUTED_TEXT_COLOR,
                11.0,
                anchor_x="right",
            )

        self._draw_patience_bar(rect.center_x, rect.bottom + 26.0, rect.width - 42.0)

        if hover:
            draw_text(
                "Кликните, чтобы отдать",
                rect.center_x,
                rect.bottom + 6.0,
                GOLD_COLOR,
                11.0,
            )

    def _draw_creature(self, x: float, y: float, time: float):
        scale = 1.22 if self.boss else 1.0
        bob = math.sin(time * 2.2 + self.bob_seed) * 3.0
        y += bob

        if self.served_potion is not None:
            skin = self.served_potion.color
            accent = (255, 255, 255)

            for i in range(3):
                radius = (48.0 + i * 12.0 + math.sin(time * 4.0 + i) * 4.0) * scale
                arcade.draw_circle_filled(
                    x,
                    y,
                    radius,
                    with_alpha(skin, max(18, 78 - i * 24)),
                )
        else:
            skin = self.species.skin_color
            accent = self.species.accent_color

        arcade.draw_ellipse_filled(
            x,
            y - 46.0 * scale,
            70.0 * scale,
            16.0 * scale,
            with_alpha((0, 0, 0), 70),
        )

        if self.species is Species.FAIRY and self.served_potion is None:
            arcade.draw_circle_filled(
                x - 34.0 * scale,
                y + 8.0,
                17.0 * scale,
                with_alpha((220, 240, 255), 130),
            )
            arcade.draw_circle_filled(
                x + 34.0 * scale,
                y + 8.0,
                17.0 * scale,
                with_alpha((220, 240, 255), 130),
            )

        if self.species is Species.DRAGON:
            arcade.draw_triangle_filled(
                x - 38.0 * scale,
                y + 18.0,
                x - 14.0 * scale,
                y + 42.0,
                x - 4.0 * scale,
                y + 12.0,
                accent,
            )
            arcade.draw_triangle_filled(
                x + 38.0 * scale,
                y + 18.0,
                x + 14.0 * scale,
                y + 42.0,
                x + 4.0 * scale,
                y + 12.0,
                accent,
            )

        if self.species is Species.SLIME:
            arcade.draw_ellipse_filled(x, y, 74.0 * scale, 56.0 * scale, skin)
            arcade.draw_ellipse_filled(
                x - 14.0 * scale,
                y - 10.0 * scale,
                18.0 * scale,
                10.0 * scale,
                with_alpha((255, 255, 255), 120),
            )
        else:
            arcade.draw_circle_filled(x, y, 32.0 * scale, skin)

        if self.species is Species.GOBLIN:
            arcade.draw_triangle_filled(
                x - 36.0 * scale,
                y + 18.0,
                x - 12.0 * scale,
                y + 30.0,
                x - 20.0 * scale,
                y + 2.0,
                accent,
            )
            arcade.draw_triangle_filled(
                x + 36.0 * scale,
                y + 18.0,
                x + 12.0 * scale,
                y + 30.0,
                x + 20.0 * scale,
                y + 2.0,
                accent,
            )
        elif self.species is Species.FAIRY:
            arcade.draw_circle_filled(x, y + 32.0 * scale, 6.0 * scale, accent)
        elif self.species is Species.GOLEM:
            draw_rect(x, y + 25.0 * scale, 46.0 * scale, 10.0 * scale, accent)
        elif self.species is Species.MUSHROOM:
            arcade.draw_ellipse_filled(x, y + 24.0 * scale, 68.0 * scale, 32.0 * scale, accent)
            arcade.draw_circle_filled(x - 14.0 * scale, y + 28.0 * scale, 4.0, (250, 245, 235))
            arcade.draw_circle_filled(x + 12.0 * scale, y + 22.0 * scale, 5.0, (250, 245, 235))
        elif self.species is Species.DRAGON:
            arcade.draw_triangle_filled(
                x - 14.0 * scale,
                y + 28.0 * scale,
                x - 4.0 * scale,
                y + 46.0 * scale,
                x + 4.0 * scale,
                y + 26.0 * scale,
                accent,
            )
            arcade.draw_triangle_filled(
                x + 14.0 * scale,
                y + 28.0 * scale,
                x + 4.0 * scale,
                y + 46.0 * scale,
                x - 4.0 * scale,
                y + 26.0 * scale,
                accent,
            )
            arcade.draw_ellipse_filled(x, y + 6.0 * scale, 22.0 * scale, 14.0 * scale, accent)

        eye_y = y + 4.0

        arcade.draw_circle_filled(x - 11.0 * scale, eye_y, 5.0, (250, 250, 250))
        arcade.draw_circle_filled(x + 11.0 * scale, eye_y, 5.0, (250, 250, 250))
        arcade.draw_circle_filled(x - 11.0 * scale, eye_y, 2.0, (35, 32, 45))
        arcade.draw_circle_filled(x + 11.0 * scale, eye_y, 2.0, (35, 32, 45))

        if self.served_potion is not None:
            arcade.draw_triangle_filled(
                x - 8.0,
                y - 10.0,
                x + 8.0,
                y - 10.0,
                x,
                y - 18.0,
                (60, 40, 50),
            )
        else:
            draw_rect(x, y - 12.0 * scale, 16.0 * scale, 3.0, (60, 40, 50))

        if self.boss:
            arcade.draw_triangle_filled(
                x - 16.0,
                y + 46.0,
                x - 8.0,
                y + 62.0,
                x,
                y + 46.0,
                GOLD_COLOR,
            )
            arcade.draw_triangle_filled(
                x,
                y + 46.0,
                x + 8.0,
                y + 62.0,
                x + 16.0,
                y + 46.0,
                GOLD_COLOR,
            )

    def _draw_patience_bar(self, center_x: float, center_y: float, width: float):
        height = 12.0
        draw_rect(center_x, center_y, width, height, (26, 22, 38))

        ratio = self.patience_ratio

        if ratio > 0.0:
            if ratio > 0.5:
                color = GOOD_COLOR
            elif ratio > 0.25:
                color = (238, 190, 86)
            else:
                color = BAD_COLOR

            filled_width = width * ratio
            left = center_x - width / 2.0
            fill_center = left + filled_width / 2.0
            draw_rect(fill_center, center_y, filled_width, height, color)

        draw_outline(center_x, center_y, width, height, (70, 62, 96), 1)


# ---------------------------------------------------------------------------
# Котёл
# ---------------------------------------------------------------------------
@dataclass(slots=True)
class Cauldron:
    x: float
    y: float
    capacity: int = 3
    contents: list[str] = field(default_factory=list)
    ready_potion: PotionDef | None = None
    explosion_timer: float = 0.0

    def update(self, delta_time: float):
        if self.explosion_timer > 0.0:
            self.explosion_timer = max(0.0, self.explosion_timer - delta_time)

    def add(self, kind: str) -> bool:
        if self.ready_potion is not None or len(self.contents) >= self.capacity:
            return False

        self.contents.append(kind)
        return True

    def clear(self):
        self.contents.clear()
        self.ready_potion = None
        self.explosion_timer = 0.0

    def take_potion(self) -> PotionDef | None:
        potion = self.ready_potion
        self.ready_potion = None
        return potion

    @property
    def liquid_color(self):
        if self.explosion_timer > 0.0:
            return (255, 160, 70)

        if self.ready_potion is not None:
            return self.ready_potion.color

        if not self.contents:
            return (58, 56, 80)

        red = green = blue = 0

        for kind in self.contents:
            color = INGREDIENTS[kind].color
            red += color[0]
            green += color[1]
            blue += color[2]

        count = len(self.contents)
        return (red // count, green // count, blue // count)

    def brew(self) -> tuple[bool, str]:
        if self.ready_potion is not None:
            return False, "Сначала заберите готовое зелье!"

        if len(self.contents) < 2:
            return False, "Добавьте минимум два ингредиента."

        key = tuple(sorted(self.contents))
        potion_id = RECIPE_TO_POTION_ID.get(key)

        if potion_id is None:
            self.contents.clear()
            self.explosion_timer = 0.7
            return False, "Бабах! Неверный рецепт. Котел очищен."

        potion = POTION_BY_ID[potion_id]
        self.contents.clear()
        self.ready_potion = potion

        return True, f"{potion.name} готово!"

    def draw(self, time: float):
        draw_rect(self.x, self.y - 78.0, 170.0, 16.0, (84, 58, 44))

        if self.explosion_timer <= 0.0:
            for i, dx in enumerate((-26.0, 0.0, 26.0)):
                flick = 7.0 + math.sin(time * 10.0 + i * 1.7) * 2.0
                arcade.draw_circle_filled(self.x + dx, self.y - 64.0, flick, (240, 140, 60))
                arcade.draw_circle_filled(self.x + dx, self.y - 66.0, flick * 0.55, (255, 214, 120))

        arcade.draw_ellipse_filled(self.x, self.y, 190.0, 140.0, (52, 54, 80))
        arcade.draw_ellipse_filled(self.x, self.y + 48.0, 168.0, 42.0, (74, 78, 108))
        arcade.draw_ellipse_filled(self.x, self.y + 48.0, 138.0, 28.0, self.liquid_color)

        if self.contents or self.ready_potion is not None:
            for i in range(5):
                bx = self.x + math.sin(time * 2.0 + i * 1.7) * 42.0
                by = self.y + 46.0 + math.sin(time * 3.0 + i * 2.3) * 6.0
                radius = 2.5 + (i % 3)
                arcade.draw_circle_filled(bx, by, radius, with_alpha((255, 255, 255), 80))

        start_x = self.x - (self.capacity - 1) * 22.0

        for i in range(self.capacity):
            slot_x = start_x + i * 44.0

            if i < len(self.contents):
                color = INGREDIENTS[self.contents[i]].color
            else:
                color = (46, 43, 64)

            arcade.draw_circle_filled(slot_x, self.y + 92.0, 13.0, color)

        if self.ready_potion is not None:
            glow = with_alpha(self.ready_potion.color, 46 + int(24 * math.sin(time * 4.0)))
            arcade.draw_circle_filled(self.x, self.y + 44.0, 84.0, glow)

        if self.explosion_timer > 0.0:
            alpha = int(220.0 * clamp(self.explosion_timer / 0.7, 0.0, 1.0))
            arcade.draw_circle_filled(self.x, self.y + 30.0, 86.0, with_alpha((255, 190, 80), alpha))
            arcade.draw_circle_filled(self.x, self.y + 30.0, 50.0, with_alpha((255, 100, 60), alpha))


# ---------------------------------------------------------------------------
# Игровое окно
# ---------------------------------------------------------------------------
class GameWindow(arcade.Window):
    def __init__(self):
        super().__init__(WINDOW_WIDTH, WINDOW_HEIGHT, SCREEN_TITLE)
        self.background_color = BG_COLOR

        # Базовая логическая сетка интерфейса.
        # Всё рисуется в размере 1280x820, затем масштабируется камерой.
        self.base_width = BASE_WIDTH
        self.base_height = BASE_HEIGHT
        self.view_scale = 1.0
        self.camera = None
        self.camera_type = 0

        self.mouse_x = 0.0
        self.mouse_y = 0.0
        self.game_time = 0.0
        self._rng = random.Random()

        self.save_data = load_save()
        self.wallet = int(self.save_data.get("coins", 0))
        self.mode = mode_from_name(self.save_data.get("mode", "classic"))
        self.difficulty = difficulty_from_name(self.save_data.get("difficulty", "normal"))

        # Настройки
        self.music_volume = float(self.save_data.get("music_volume", DEFAULT_MUSIC_VOLUME))
        saved_resolution = self.save_data.get("resolution", [BASE_WIDTH, BASE_HEIGHT])
        self._set_window_size(saved_resolution[0], saved_resolution[1])
        self._create_camera()

        self.state = GameState.MENU
        self.shop_tab = ShopTab.UPGRADES
        self.shop_page = 0
        self.confirm_reset = False

        self.client_slots = self._create_client_slots()
        self.potion_rect = Rect(1150.0, 210.0, 180.0, 190.0)
        self.ingredient_buttons = self._create_ingredient_buttons()

        self.cauldron = Cauldron(x=800.0, y=210.0, capacity=self.capacity_level())
        self.brew_button = Button(Rect(790.0, 60.0, 170.0, 50.0), "Сварить", (116, 88, 166), action="brew")
        self.reset_button = Button(Rect(1000.0, 60.0, 200.0, 50.0), "Сбросить котел", (150, 70, 78), action="reset")
        self.pause_button = Button(
            Rect(1215.0, WINDOW_HEIGHT - 35.0, 110.0, 44.0),
            "Пауза",
            (74, 64, 102),
            font_size=14.0,
        )

        self.floaters: list[FloatingText] = []

        # Картинки боссов из assets/boss (если папки нет — обычные 2д-модели).
        self.boss_arts: list[BossArt] = collect_boss_arts()
        self.boss_textures: dict[str, arcade.Texture] = {}

        self._reset_run()
        self.state = GameState.MENU

        self._init_music()

    # -----------------------------------------------------------------------
    # Боссы: картинки
    # -----------------------------------------------------------------------
    def _load_boss_texture(self, art: BossArt):
        try:
            return arcade.load_texture(art.path)
        except Exception as exc:
            print(f"[Боссы] Не удалось загрузить картинку {art.path}: {exc}")
            return None

    def _pick_boss_art(self) -> tuple[BossArt | None, arcade.Texture | None]:
        """
        Выбирает случайную картинку босса и её текстуру.
        Текстуры кэшируются, чтобы не грузить файлы каждый раз.
        """
        if not self.boss_arts:
            return None, None

        art = self._rng.choice(self.boss_arts)
        texture = self.boss_textures.get(art.id)

        if texture is None:
            texture = self._load_boss_texture(art)

            if texture is not None:
                self.boss_textures[art.id] = texture

        return art, texture

    # -----------------------------------------------------------------------
    # Музыка
    # -----------------------------------------------------------------------
    def _init_music(self):
        self.music_enabled = True
        self.current_music_name = ""
        self.current_music_handle = None
        self.current_music_sound = None

        music_paths = collect_music_paths()

        self.music_tracks = {
            name: self._load_music(path)
            for name, path in music_paths.items()
        }

    def _load_music(self, path):
        if path is None:
            return None

        try:
            return arcade.load_sound(str(path))
        except Exception as exc:
            print(f"[Музыка] Не удалось загрузить файл {path}: {exc}")
            return None

    def _stop_music(self):
        if self.current_music_handle is not None:
            try:
                arcade.stop_sound(self.current_music_handle)
            except Exception:
                pass

        self.current_music_handle = None
        self.current_music_sound = None
        self.current_music_name = ""

    def play_music(self, name: str):
        if not self.music_enabled:
            self._stop_music()
            return

        if self.current_music_name == name and self.current_music_handle is not None:
            self._apply_music_volume()
            return

        sound = self.music_tracks.get(name)

        self._stop_music()
        self.current_music_name = name

        if sound is None:
            return

        self.current_music_sound = sound

        try:
            self.current_music_handle = sound.play(
                volume=self.music_volume,
                loop=True,
            )
        except Exception:
            try:
                self.current_music_handle = arcade.play_sound(
                    sound,
                    volume=self.music_volume,
                    loop=True,
                )
            except Exception as exc:
                print(f"[Музыка] Не удалось воспроизвести дорожку {name}: {exc}")
                self.current_music_handle = None

    def _set_music_for_state(self):
        if self.state in (GameState.MENU, GameState.SETTINGS, GameState.HELP):
            self.play_music("menu")
        elif self.state is GameState.SHOP:
            self.play_music("shop")
        elif self.state in (GameState.PLAYING, GameState.PAUSE, GameState.GAME_OVER):
            self.play_music("game")
        else:
            self.play_music("menu")

    def _apply_music_volume(self):
        """
        Применяет новую громкость к текущей музыке.
        Если текущий проигрыватель не поддерживает смену громкости,
        музыка перезапускается с новой громкостью.
        """
        if self.current_music_handle is not None:
            try:
                self.current_music_handle.volume = self.music_volume
                return
            except Exception:
                pass

        self.current_music_name = ""
        self._set_music_for_state()

    def on_close(self):
        self._stop_music()

    # -----------------------------------------------------------------------
    # Разрешение экрана и масштабирование интерфейса
    # -----------------------------------------------------------------------
    def _create_camera(self):
        """
        Создаёт камеру, которая будет масштабировать базовый интерфейс
        1280x820 под текущий размер окна.
        """
        self.camera = None
        self.camera_type = 0

        try:
            self.camera = arcade.camera.Camera2D()
            self.camera_type = 2
            return
        except Exception:
            pass

        try:
            self.camera = arcade.Camera(self.width, self.height)
            self.camera_type = 1
        except Exception:
            self.camera = None

    def _apply_camera(self):
        """
        Настраивает масштаб так, чтобы базовый интерфейс 1280x820
        помещался в текущее окно с сохранением пропорций.
        """
        scale = min(
            self.width / self.base_width,
            self.height / self.base_height,
        )

        self.view_scale = max(0.1, scale)

        if self.camera is None:
            self.view_scale = 1.0
            return

        try:
            center_x = self.base_width / 2.0
            center_y = self.base_height / 2.0

            if self.camera_type == 2:
                self.camera.position = (center_x, center_y)
                self.camera.zoom = self.view_scale
                self.camera.use()
            else:
                self.camera.resize(self.width, self.height)

                try:
                    self.camera.move_to((center_x, center_y))
                except TypeError:
                    self.camera.move_to((center_x, center_y), 0)

                self.camera.zoom = self.view_scale
                self.camera.use()
        except Exception:
            self.camera = None
            self.view_scale = 1.0

    def _to_world(self, x: float, y: float):
        """
        Переводит координаты мыши из экранного разрешения
        в базовые игровые координаты 1280x820.
        """
        if self.camera is not None:
            try:
                return self.camera.screen_to_world((x, y))
            except Exception:
                pass

            try:
                return self.camera.screen_coordinates_to_world((x, y))
            except Exception:
                pass

            if self.view_scale != 0.0:
                return (
                    (x - self.width / 2.0) / self.view_scale + self.base_width / 2.0,
                    (y - self.height / 2.0) / self.view_scale + self.base_height / 2.0,
                )

        return x, y

    def _set_window_size(self, width: int, height: int):
        try:
            self.set_size(width, height)
        except Exception:
            try:
                arcade.set_window_size(width, height)
            except Exception:
                pass

    def on_resize(self, width: float, height: float):
        self._create_camera()

    # -----------------------------------------------------------------------
    # Настройки
    # -----------------------------------------------------------------------
    def _change_music_volume(self, delta: float):
        self.music_volume = clamp(self.music_volume + delta, 0.0, 1.0)
        self.save_data["music_volume"] = float(self.music_volume)
        self._apply_music_volume()
        self.save_current()

    def _set_resolution(self, width: int, height: int):
        if (width, height) not in AVAILABLE_RESOLUTIONS:
            return

        self._set_window_size(width, height)
        self.save_data["resolution"] = [width, height]
        self.save_current()
        self._create_camera()

    def _settings_buttons(self) -> list[Button]:
        buttons = [
            Button(
                Rect(100.0, 750.0, 150.0, 46.0),
                "Назад",
                PANEL_COLOR,
                action="back",
            ),
            Button(
                Rect(1160.0, 750.0, 180.0, 46.0),
                "Помощь",
                (74, 68, 108),
                action="help",
            ),
            Button(
                Rect(460.0, 640.0, 70.0, 46.0),
                "-",
                PANEL_COLOR,
                action="vol_down",
                font_size=20.0,
            ),
            Button(
                Rect(820.0, 640.0, 70.0, 46.0),
                "+",
                PANEL_COLOR,
                action="vol_up",
                font_size=20.0,
            ),
            Button(
                Rect(WINDOW_WIDTH / 2.0, 120.0, 380.0, 50.0),
                "Точно сбросить!" if self.confirm_reset else "Сброс сохранения",
                (120, 58, 64),
                action="reset",
            ),
        ]

        for i, (w, h) in enumerate(AVAILABLE_RESOLUTIONS):
            col = i % 2
            row = i // 2

            x = 360.0 if col == 0 else 920.0
            y = 490.0 - row * 70.0

            buttons.append(
                Button(
                    Rect(x, y, 420.0, 52.0),
                    f"{w} x {h}",
                    PANEL_LIGHT,
                    action=f"res:{w}x{h}",
                    font_size=15.0,
                )
            )

        return buttons

    def _handle_settings_click(self, x: float, y: float):
        for button in self._settings_buttons():
            if not button.contains(x, y):
                continue

            if button.action == "back":
                self.confirm_reset = False
                self.state = GameState.MENU

            elif button.action == "help":
                self.state = GameState.HELP

            elif button.action == "vol_down":
                self._change_music_volume(-0.1)

            elif button.action == "vol_up":
                self._change_music_volume(0.1)

            elif button.action == "reset":
                if self.confirm_reset:
                    self.save_data = default_save()
                    self.wallet = 0
                    self.mode = GameMode.CLASSIC
                    self.difficulty = Difficulty.NORMAL
                    self.music_volume = float(self.save_data.get("music_volume", DEFAULT_MUSIC_VOLUME))

                    self._set_window_size(BASE_WIDTH, BASE_HEIGHT)
                    self.save_data["resolution"] = [BASE_WIDTH, BASE_HEIGHT]
                    self.save_current()

                    self._create_camera()
                    self._apply_music_volume()

                    self.confirm_reset = False
                    self._set_message("Сохранение сброшено.", 4.0)
                else:
                    self.confirm_reset = True
                    self._set_message("Нажмите ещё раз для сброса.", 4.0)

            elif button.action.startswith("res:"):
                try:
                    size_text = button.action.split(":", 1)[1]
                    w_text, h_text = size_text.split("x")
                    self._set_resolution(int(w_text), int(h_text))
                except Exception:
                    pass

            return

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
        start_x = (WINDOW_WIDTH - total_width) / 2.0 + card_width / 2.0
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
        self.cauldron = Cauldron(x=800.0, y=210.0, capacity=self.capacity_level())
        self._set_message("Смешайте ингредиенты, сварите зелье и выдайте клиенту!", 6.0)

    def start_game(self):
        self._reset_run()
        self.state = GameState.PLAYING
        self.save_data["mode"] = self.mode.name.lower()
        self.save_data["difficulty"] = self.difficulty.name.lower()
        self.save_current()

    def return_to_menu(self):
        if self.state in (GameState.PLAYING, GameState.PAUSE, GameState.GAME_OVER):
            self._update_best()

        self.save_current()
        self.state = GameState.MENU
        self.confirm_reset = False

    def save_current(self):
        self.save_data["coins"] = int(self.wallet)
        self.save_data["mode"] = self.mode.name.lower()
        self.save_data["difficulty"] = self.difficulty.name.lower()
        self.save_data["music_volume"] = float(getattr(self, "music_volume", DEFAULT_MUSIC_VOLUME))

        if "resolution" not in self.save_data:
            self.save_data["resolution"] = [int(self.width), int(self.height)]

        save_game(self.save_data)

    def _update_best(self):
        key = self.best_key
        old = int(self.save_data["best"].get(key, 0))

        if self.score > old:
            self.save_data["best"][key] = int(self.score)

    def _set_message(self, text: str, duration: float = 4.0):
        self.message = text
        self.message_timer = duration

    # -----------------------------------------------------------------------
    # Обновление
    # -----------------------------------------------------------------------
    def on_update(self, delta_time: float):
        self.game_time += delta_time
        self._set_music_for_state()

        if self.message_timer > 0.0:
            self.message_timer = max(0.0, self.message_timer - delta_time)

        for floater in self.floaters[:]:
            floater.update(delta_time)
            if floater.dead:
                self.floaters.remove(floater)

        if self.state is not GameState.PLAYING:
            return

        self.elapsed += delta_time
        self.cauldron.update(delta_time)

        if self.combo_timer > 0.0:
            self.combo_timer = max(0.0, self.combo_timer - delta_time)
            if self.combo_timer <= 0.0:
                self.combo = 0

        self._update_spawning(delta_time)

        for client in self.clients[:]:
            client.update(delta_time)

        for client in self.clients[:]:
            if client.leaving:
                self.clients.remove(client)
                if client.boss:
                    self.boss_active = False
            elif client.expired:
                self.clients.remove(client)
                if client.boss:
                    self.boss_active = False

                if client.boss:
                    reason = (
                        "Босс ушёл: не дождались "
                        f"{len(client.requested_potions)} зелий."
                    )
                else:
                    reason = (
                        "Клиент ушёл: не дождались "
                        f"{client.desired_potion.name.lower()}."
                    )

                self._lose_life(reason, count=2 if client.boss else 1)

            if self.state is not GameState.PLAYING:
                break

        if self.state is GameState.PLAYING:
            self._maybe_spawn_boss()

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
        slot = self.client_slots[slot_index]

        boss_art = None
        boss_texture = None
        requested: list[PotionDef] = []

        if boss:
            boss_art, boss_texture = self._pick_boss_art()
            requested = self._choose_boss_potions()

            # Карточка босса выше обычной — там помещается список зелий.
            rect = Rect(slot.center_x, slot.center_y + 30.0, slot.width, slot.height + 60.0)
            species = Species.DRAGON
        else:
            requested = [self._choose_desired_potion(False)]
            rect = slot

            species = self._rng.choice([
                Species.GOBLIN,
                Species.FAIRY,
                Species.GOLEM,
                Species.MUSHROOM,
                Species.SLIME,
            ])

        desired_potion = requested[0]
        patience = self._roll_patience(desired_potion, boss, len(requested))

        client = Client(
            uid=self._next_client_id,
            species=species,
            desired_potion=desired_potion,
            rect=rect,
            slot_index=slot_index,
            max_patience=patience,
            patience=patience,
            boss=boss,
            bob_seed=self._rng.uniform(0.0, math.tau),
            requested=list(requested),
            boss_art=boss_art,
            boss_texture=boss_texture,
        )

        self.clients.append(client)
        self._next_client_id += 1

        if boss:
            self.boss_active = True
            self._set_message(
                f"Босс прибыл! Он хочет {len(requested)} зелья — награда x{BOSS_REWARD_MULT}!",
                5.0,
            )

    def _available_potions(self, boss: bool) -> list[PotionDef]:
        """Зелья, которые игрок уже открыл и может сварить."""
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

        return available

    def _choose_desired_potion(self, boss: bool) -> PotionDef:
        available = self._available_potions(boss)

        if not available:
            return POTION_BY_ID["fire"]

        weights: list[float] = []

        for potion in available:
            weight = [1.0, 2.4, 5.5, 10.0][min(potion.tier, 3)]

            if len(potion.ingredients) >= 3:
                weight *= 1.5

            if len(potion.ingredients) >= 4:
                weight *= 2.0

            weights.append(weight)

        return self._rng.choices(available, weights=weights, k=1)[0]

    def _choose_boss_potions(self) -> list[PotionDef]:
        """
        Босс требует сразу 2-3 разных зелья.
        Порядок не важен: выдать можно любое из заказанных.
        """
        available = self._available_potions(True)

        if not available:
            # Нет сложных зелий — берём любые доступные.
            available = self._available_potions(False)

        if not available:
            return [POTION_BY_ID["fire"]]

        count = min(self._rng.choice([2, 3]), len(available))

        pool = list(available)
        pool_weights: list[float] = []

        for potion in pool:
            weight = [1.0, 2.4, 5.5, 10.0][min(potion.tier, 3)]

            if len(potion.ingredients) >= 3:
                weight *= 1.5

            if len(potion.ingredients) >= 4:
                weight *= 2.0

            pool_weights.append(weight)

        chosen: list[PotionDef] = []

        for _ in range(count):
            pick = self._rng.choices(pool, weights=pool_weights, k=1)[0]
            chosen.append(pick)

            index = pool.index(pick)
            pool.pop(index)
            pool_weights.pop(index)

        return chosen

    def _roll_patience(self, potion: PotionDef, boss: bool, count: int = 1) -> float:
        if boss:
            # На каждый дополнительный заказ боссу нужно больше времени.
            base = 26.0 + potion.tier * 3.0 + 12.0 * max(1, count)
        else:
            base = [16.0, 19.0, 23.0, 28.0][min(potion.tier, 3)]

        base += self.patience_bonus()
        base *= self.difficulty.patience_mult * self.mode.patience_mult

        # Каждые 200 очков терпение немного снижается, но не ниже 5 секунд.
        penalty = (self.score // 200) * 0.6
        value = base - penalty

        return max(5.0, value)

    # -----------------------------------------------------------------------
    # Игровые действия
    # -----------------------------------------------------------------------
    def _brew(self):
        success, message = self.cauldron.brew()
        self._set_message(message, 4.0)

        if success:
            self.floaters.append(
                FloatingText(
                    self.cauldron.x,
                    self.cauldron.y + 120.0,
                    "Готово!",
                    GOOD_COLOR,
                    1.0,
                    1.0,
                )
            )

    def _serve_client(self, client: Client):
        given = self.carried_potion

        if given is None or client.fully_served:
            return

        served_ids = {potion.id for potion in client.served}
        target = None

        for potion in client.requested_potions:
            if potion.id == given.id and potion.id not in served_ids:
                target = potion
                break

        if target is None and given.id in served_ids:
            # Такое зелье боссу уже выдавали — просто не принимаем его.
            self._set_message("Это зелье уже выдано. Нужно другое.", 2.5)
            return

        if target is None:
            # Не тот рецепт — клиент (и босс) уходят.
            self.clients.remove(client)

            if client.boss:
                self.boss_active = False

            self.combo = 0
            self.combo_timer = 0.0

            if client.boss:
                wanted = ", ".join(p.name.lower() for p in client.requested_potions)
                reason = f"Не тот рецепт: босс хотел {wanted}."
            else:
                reason = f"Не тот рецепт: нужно было {client.desired_potion.name.lower()}."

            self._lose_life(reason, count=2 if client.boss else 1)

            self.carried_potion = None
            return

        self.combo += 1
        self.combo_timer = 7.0

        base_reward = target.price

        combo_mult = 1.0 + min(max(self.combo - 1, 0), 10) * 0.05

        reward = int(
            base_reward
            * self.wealth_mult()
            * self.mode.score_mult
            * self.difficulty.score_mult
            * combo_mult
        )

        client.served.append(target)
        client.earned += reward

        float_y = min(client.rect.top + 18.0, 690.0)

        if client.boss and not client.fully_served:
            # Босс ждёт остальные зелья.
            self.floaters.append(
                FloatingText(
                    client.rect.center_x,
                    float_y,
                    f"+{reward}",
                    GOLD_COLOR,
                    1.4,
                    1.4,
                )
            )

            remaining = len(client.pending_potions)
            self._set_message(
                f"{target.name} принято! Босс ждёт ещё {remaining} зелье.",
                3.5,
            )

            self.carried_potion = None
            return

        # Заказ выполнен полностью.
        total = client.earned * BOSS_REWARD_MULT if client.boss else reward

        self.score += total
        self.wallet += total
        self.save_data["coins"] = int(self.wallet)

        client.served_potion = given
        client.leave_timer = 1.4

        self.floaters.append(
            FloatingText(
                client.rect.center_x,
                float_y,
                f"+{total}",
                GOLD_COLOR,
                1.4,
                1.4,
            )
        )

        if client.boss:
            self.floaters.append(
                FloatingText(
                    client.rect.center_x,
                    float_y - 24.0,
                    f"Босс x{BOSS_REWARD_MULT}",
                    GOOD_COLOR,
                    1.8,
                    1.8,
                )
            )

        if self.combo > 1:
            self.floaters.append(
                FloatingText(
                    client.rect.center_x,
                    float_y - 24.0,
                    f"Комбо x{self.combo}",
                    GOOD_COLOR,
                    1.2,
                    1.2,
                )
            )

        self._set_message(f"{client.desired_potion.name} принято!", 3.0)

        self.carried_potion = None

    def _lose_life(self, reason: str, count: int = 1):
        if self.mode is GameMode.ZEN:
            self._set_message(reason, 4.0)
            return

        self.lives -= count
        self._set_message(reason, 5.0)

        self.floaters.append(
            FloatingText(
                WINDOW_WIDTH / 2.0,
                WINDOW_HEIGHT - 110.0,
                f"-{count} жизнь",
                BAD_COLOR,
                1.3,
                1.3,
            )
        )

        if self.lives <= 0:
            self.lives = 0
            self.state = GameState.GAME_OVER
            self.carried_potion = None
            self._update_best()
            self.save_current()

    # -----------------------------------------------------------------------
    # Ввод
    # -----------------------------------------------------------------------
    def on_key_press(self, symbol: int, modifiers: int):
        if symbol == arcade.key.ESCAPE:
            if self.state is GameState.PLAYING:
                self.state = GameState.PAUSE
            elif self.state is GameState.PAUSE:
                self.state = GameState.PLAYING
            elif self.state is GameState.SHOP:
                self.state = GameState.MENU
            elif self.state is GameState.SETTINGS:
                self.confirm_reset = False
                self.state = GameState.MENU
            elif self.state is GameState.HELP:
                self.state = GameState.SETTINGS
            return

        if self.state is GameState.GAME_OVER:
            if symbol == arcade.key.R:
                self.start_game()
        elif self.state is GameState.PAUSE:
            if symbol == arcade.key.R:
                self.start_game()

    def on_mouse_motion(self, x: float, y: float, dx: float, dy: float):
        world_x, world_y = self._to_world(x, y)
        self.mouse_x = world_x
        self.mouse_y = world_y

    def on_mouse_press(self, x: float, y: float, button: int, modifiers: int):
        if button != 1:
            return

        world_x, world_y = self._to_world(x, y)

        if self.state is GameState.MENU:
            self._handle_menu_click(world_x, world_y)
        elif self.state is GameState.SETTINGS:
            self._handle_settings_click(world_x, world_y)
        elif self.state is GameState.HELP:
            if Rect(WINDOW_WIDTH / 2.0, 80.0, 220.0, 52.0).contains(world_x, world_y):
                self.state = GameState.SETTINGS
        elif self.state is GameState.SHOP:
            self._handle_shop_click(world_x, world_y)
        elif self.state is GameState.PLAYING:
            self._handle_playing_click(world_x, world_y)
        elif self.state is GameState.PAUSE:
            self._handle_pause_click(world_x, world_y)
        elif self.state is GameState.GAME_OVER:
            self._handle_game_over_click(world_x, world_y)

    # -----------------------------------------------------------------------
    # Клики: меню
    # -----------------------------------------------------------------------
    def _menu_buttons(self) -> list[Button]:
        cx = WINDOW_WIDTH / 2.0

        return [
            Button(Rect(cx, 570.0, 380.0, 56.0), "Играть", (86, 160, 110), text_color=(18, 24, 18), action="play"),
            Button(Rect(cx, 500.0, 380.0, 56.0), f"Режим: {self.mode.label}", PANEL_COLOR, action="mode"),
            Button(Rect(cx, 430.0, 380.0, 56.0), f"Сложность: {self.difficulty.label}", PANEL_COLOR, action="difficulty"),
            Button(Rect(cx, 360.0, 380.0, 56.0), "Магазин", (140, 108, 60), action="shop"),
            Button(Rect(cx, 290.0, 380.0, 56.0), "Настройки", (70, 92, 120), action="settings"),
            Button(Rect(cx, 220.0, 380.0, 56.0), "Выход", (70, 56, 74), action="quit"),
        ]

    def _handle_menu_click(self, x: float, y: float):
        for button in self._menu_buttons():
            if not button.contains(x, y):
                continue

            if button.action == "play":
                self.start_game()
            elif button.action == "mode":
                modes = list(GameMode)
                index = modes.index(self.mode)
                self.mode = modes[(index + 1) % len(modes)]
                self.save_current()
            elif button.action == "difficulty":
                diffs = list(Difficulty)
                index = diffs.index(self.difficulty)
                self.difficulty = diffs[(index + 1) % len(diffs)]
                self.save_current()
            elif button.action == "shop":
                self.state = GameState.SHOP
                self.shop_tab = ShopTab.UPGRADES
                self.shop_page = 0
            elif button.action == "settings":
                self.state = GameState.SETTINGS
            elif button.action == "quit":
                self.save_current()
                self.close()

            return

    # -----------------------------------------------------------------------
    # Клики: магазин
    # -----------------------------------------------------------------------
    def _shop_back_rect(self) -> Rect:
        return Rect(100.0, 750.0, 150.0, 46.0)

    def _shop_tab_buttons(self) -> list[Button]:
        return [
            Button(Rect(300.0, 750.0, 190.0, 46.0), "Улучшения", PANEL_LIGHT, action="tab_upgrades", font_size=15.0),
            Button(Rect(510.0, 750.0, 190.0, 46.0), "Ингредиенты", PANEL_LIGHT, action="tab_ingredients", font_size=15.0),
            Button(Rect(720.0, 750.0, 190.0, 46.0), "Зелья", PANEL_LIGHT, action="tab_potions", font_size=15.0),
        ]

    def _shop_page_rects(self) -> tuple[Rect, Rect]:
        return Rect(920.0, 80.0, 120.0, 44.0), Rect(1060.0, 80.0, 120.0, 44.0)

    def _shop_visible_items(self):
        items = []

        if self.shop_tab is ShopTab.UPGRADES:
            for i, upgrade in enumerate(UPGRADE_DEFS):
                col = i % 2
                row = i // 2
                x = 340.0 if col == 0 else 940.0
                y = 620.0 - row * 120.0
                rect = Rect(x, y, 560.0, 105.0)

                level = self.upgrade_level(upgrade.id)
                maxed = level >= upgrade.max_level
                cost = upgrade.base_cost * (level + 1)
                can_buy = (not maxed) and self.wallet >= cost

                items.append((rect, f"upgrade:{upgrade.id}", can_buy, not maxed))

        elif self.shop_tab is ShopTab.INGREDIENTS:
            for i, ing in enumerate(INGREDIENT_DEFS):
                col = i % 2
                row = i // 2
                x = 340.0 if col == 0 else 940.0
                y = 620.0 - row * 115.0
                rect = Rect(x, y, 560.0, 100.0)

                owned = self.owned_ingredient(ing.id)
                can_buy = (not owned) and self.wallet >= ing.unlock_cost

                items.append((rect, f"ingredient:{ing.id}", can_buy, not owned))

        else:
            page_size = 6
            max_page = max(0, (len(POTION_DEFS) - 1) // page_size)
            self.shop_page = int(clamp(self.shop_page, 0, max_page))

            start = self.shop_page * page_size
            subset = POTION_DEFS[start:start + page_size]

            for i, potion in enumerate(subset):
                col = i % 2
                row = i // 2
                x = 340.0 if col == 0 else 940.0
                y = 620.0 - row * 130.0
                rect = Rect(x, y, 560.0, 115.0)

                owned = self.owned_potion(potion.id)
                ingredients_known = all(self.owned_ingredient(ing) for ing in potion.ingredients)
                cost = potion_unlock_cost(potion)
                can_buy = (not owned) and ingredients_known and self.wallet >= cost

                items.append((rect, f"potion:{potion.id}", can_buy, not owned))

        return items

    def _handle_shop_click(self, x: float, y: float):
        if self._shop_back_rect().contains(x, y):
            self.state = GameState.MENU
            self.save_current()
            return

        for button in self._shop_tab_buttons():
            if button.contains(x, y):
                if button.action == "tab_upgrades":
                    self.shop_tab = ShopTab.UPGRADES
                elif button.action == "tab_ingredients":
                    self.shop_tab = ShopTab.INGREDIENTS
                else:
                    self.shop_tab = ShopTab.POTIONS

                self.shop_page = 0
                return

        if self.shop_tab is ShopTab.POTIONS:
            prev_rect, next_rect = self._shop_page_rects()
            max_page = max(0, (len(POTION_DEFS) - 1) // 6)

            if prev_rect.contains(x, y):
                self.shop_page = max(0, self.shop_page - 1)
                return

            if next_rect.contains(x, y):
                self.shop_page = min(max_page, self.shop_page + 1)
                return

        for rect, action, can_buy, _active in self._shop_visible_items():
            if rect.contains(x, y):
                if can_buy:
                    self._buy_action(action)
                else:
                    self._set_message("Недостаточно монет или не открыты ингредиенты.", 3.0)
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

        self.save_data["coins"] = int(self.wallet)
        save_game(self.save_data)

    # -----------------------------------------------------------------------
    # Клики: игра
    # -----------------------------------------------------------------------
    def _handle_playing_click(self, x: float, y: float):
        if self.pause_button.contains(x, y):
            self.state = GameState.PAUSE
            return

        carried = self.carried_potion

        if carried is not None:
            for client in self.clients:
                if client.rect.contains(x, y) and client.served_potion is None:
                    self._serve_client(client)
                    return

            if self.cauldron.ready_potion is None:
                self.cauldron.ready_potion = carried
                self._set_message("Зелье возвращено на стойку.", 3.0)
            else:
                self._set_message("Зелье выброшено: место уже занято.", 3.0)

            self.carried_potion = None
            return

        if self.brew_button.enabled and self.brew_button.contains(x, y):
            self._brew()
            return

        if self.reset_button.enabled and self.reset_button.contains(x, y):
            self.cauldron.clear()
            self._set_message("Котел очищен.", 3.0)
            return

        if self.cauldron.ready_potion is not None and self.potion_rect.contains(x, y):
            self.carried_potion = self.cauldron.take_potion()
            return

        for ingredient in self.ingredient_buttons:
            if ingredient.rect.contains(x, y):
                if not self.owned_ingredient(ingredient.ing.id):
                    self._set_message("Ингредиент закрыт. Купите его в магазине.", 3.0)
                    return

                if self.cauldron.add(ingredient.ing.id):
                    self._set_message(f"Добавлено: {ingredient.ing.name.lower()}.", 2.5)
                else:
                    self._set_message("Котел полон или уже есть готовое зелье.", 3.0)

                return

    def _pause_buttons(self) -> list[Button]:
        cx = WINDOW_WIDTH / 2.0

        return [
            Button(Rect(cx, 470.0, 320.0, 54.0), "Продолжить", (86, 160, 110), text_color=(18, 24, 18), action="continue"),
            Button(Rect(cx, 400.0, 320.0, 54.0), "Заново", (116, 88, 166), action="restart"),
            Button(Rect(cx, 330.0, 320.0, 54.0), "В меню", (120, 58, 64), action="menu"),
        ]

    def _handle_pause_click(self, x: float, y: float):
        for button in self._pause_buttons():
            if not button.contains(x, y):
                continue

            if button.action == "continue":
                self.state = GameState.PLAYING
            elif button.action == "restart":
                self.start_game()
            elif button.action == "menu":
                self.return_to_menu()

            return

    def _game_over_buttons(self) -> list[Button]:
        cx = WINDOW_WIDTH / 2.0

        return [
            Button(Rect(cx, 360.0, 320.0, 54.0), "Сыграть ещё раз", (86, 160, 110), text_color=(18, 24, 18), action="restart"),
            Button(Rect(cx, 290.0, 320.0, 54.0), "В меню", (116, 88, 166), action="menu"),
        ]

    def _handle_game_over_click(self, x: float, y: float):
        for button in self._game_over_buttons():
            if not button.contains(x, y):
                continue

            if button.action == "restart":
                self.start_game()
            elif button.action == "menu":
                self.return_to_menu()

            return

    # -----------------------------------------------------------------------
    # Отрисовка: общая
    # -----------------------------------------------------------------------
    def on_draw(self):
        self.clear()
        self._apply_camera()

        if self.state in (GameState.MENU, GameState.SHOP, GameState.SETTINGS, GameState.HELP):
            self._draw_menu_background()
        else:
            self._draw_game_background()

        if self.state is GameState.MENU:
            self._draw_menu()
        elif self.state is GameState.SETTINGS:
            self._draw_settings()
        elif self.state is GameState.HELP:
            self._draw_help()
        elif self.state is GameState.SHOP:
            self._draw_shop()
        else:
            self._draw_game_scene()

            if self.state is GameState.PAUSE:
                self._draw_pause_overlay()
            elif self.state is GameState.GAME_OVER:
                self._draw_game_over()

    def _draw_menu_background(self):
        band_h = 137.0

        for i in range(6):
            t = i / 5.0
            color = lerp_color((56, 45, 92), (26, 22, 42), t)
            y = WINDOW_HEIGHT - (i + 0.5) * band_h
            draw_rect(WINDOW_WIDTH / 2.0, y, WINDOW_WIDTH, band_h + 2.0, color)

        for i in range(18):
            x = (i * 173.0) % WINDOW_WIDTH
            y = (i * 211.0 + 80.0) % WINDOW_HEIGHT
            alpha = 45 + int(30 * math.sin(self.game_time * 2.0 + i))
            arcade.draw_circle_filled(x, y, 3.0 + (i % 3), with_alpha((220, 214, 255), alpha))

        for i in range(5):
            x = 160.0 + i * 240.0
            y = 120.0 + math.sin(self.game_time + i) * 14.0
            potion = POTION_DEFS[(i * 7) % len(POTION_DEFS)]
            draw_potion_bottle(x, y, potion, scale=0.8, alpha=160)

    def _draw_game_background(self):
        wall_h = 100.0

        for i in range(5):
            color = lerp_color((60, 48, 94), (36, 30, 58), i / 4.0)
            y = WINDOW_HEIGHT - wall_h / 2.0 - i * wall_h
            draw_rect(WINDOW_WIDTH / 2.0, y, WINDOW_WIDTH, wall_h + 2.0, color)

        floor_h = 80.0

        for i in range(4):
            color = lerp_color((52, 43, 66), (34, 28, 46), i / 3.0)
            y = 280.0 - i * floor_h
            draw_rect(WINDOW_WIDTH / 2.0, y, WINDOW_WIDTH, floor_h + 2.0, color)

        # Окно с луной
        draw_rect(180.0, 650.0, 180.0, 130.0, (30, 28, 50))
        draw_rect(180.0, 650.0, 160.0, 110.0, (20, 24, 44))
        arcade.draw_circle_filled(210.0, 670.0, 22.0, (235, 230, 200))
        arcade.draw_circle_filled(220.0, 676.0, 18.0, (20, 24, 44))

        for i in range(6):
            sx = 130.0 + i * 20.0
            sy = 620.0 + (i % 3) * 20.0
            arcade.draw_circle_filled(sx, sy, 1.6, (230, 230, 255))

        draw_outline(180.0, 650.0, 180.0, 130.0, (88, 70, 110), 4)

        # Полка с зельями
        draw_rect(1070.0, 650.0, 280.0, 16.0, (78, 56, 66))

        for i, pid in enumerate(["fire", "ice", "heal", "steam", "moon_glow"]):
            potion = POTION_BY_ID.get(pid)
            if potion is not None:
                draw_potion_bottle(970.0 + i * 50.0, 680.0, potion, scale=0.55, alpha=220)

        # Магические огоньки
        arcade.draw_circle_filled(1180.0, 730.0, 28.0, with_alpha((220, 214, 255), 54))
        arcade.draw_circle_filled(80.0, 740.0, 20.0, with_alpha((220, 214, 255), 44))

        # Стойка
        draw_rect(WINDOW_WIDTH / 2.0, 435.0, WINDOW_WIDTH, 36.0, (83, 62, 94))
        draw_rect(WINDOW_WIDTH / 2.0, 418.0, WINDOW_WIDTH, 8.0, (104, 80, 118))

        # Подложки слотов
        for slot in self.client_slots:
            draw_rect(slot.center_x, slot.center_y, slot.width, slot.height, with_alpha((255, 255, 255), 8))

    def _draw_message(self, y: float = 375.0):
        if self.message_timer <= 0.0 or not self.message:
            return

        alpha = int(255.0 * clamp(self.message_timer / 1.0, 0.0, 1.0))

        draw_rect(
            WINDOW_WIDTH / 2.0,
            y,
            960.0,
            40.0,
            with_alpha((18, 16, 28), min(220, alpha)),
        )

        draw_text(
            self.message,
            WINDOW_WIDTH / 2.0,
            y,
            with_alpha(TEXT_COLOR, alpha),
            16.0,
        )

    def _draw_floaters(self):
        for floater in self.floaters:
            floater.draw()

    # -----------------------------------------------------------------------
    # Отрисовка: меню
    # -----------------------------------------------------------------------
    def _draw_menu(self):
        draw_text("Spellcraft Diner Deluxe", WINDOW_WIDTH / 2.0, 700.0, GOLD_COLOR, 54.0, bold=True)

        draw_text(
            "Магическая таверна, сложные рецепты и боссы",
            WINDOW_WIDTH / 2.0,
            648.0,
            MUTED_TEXT_COLOR,
            18.0,
        )

        best = int(self.save_data["best"].get(self.best_key, 0))

        draw_text(
            f"Монеты: {self.wallet}    Лучший счёт: {best}",
            WINDOW_WIDTH / 2.0,
            606.0,
            TEXT_COLOR,
            18.0,
        )

        for button in self._menu_buttons():
            button.draw(self.mouse_x, self.mouse_y)

        self._draw_message(90.0)

    # -----------------------------------------------------------------------
    # Отрисовка: настройки
    # -----------------------------------------------------------------------
    def _draw_settings(self):
        draw_rect(
            WINDOW_WIDTH / 2.0,
            WINDOW_HEIGHT / 2.0,
            WINDOW_WIDTH - 40.0,
            WINDOW_HEIGHT - 40.0,
            with_alpha((24, 20, 38), 225),
        )

        draw_text("Настройки", WINDOW_WIDTH / 2.0, 760.0, GOLD_COLOR, 34.0, bold=True)

        draw_text(
            f"Громкость музыки: {int(self.music_volume * 100)}%",
            WINDOW_WIDTH / 2.0,
            640.0,
            TEXT_COLOR,
            20.0,
        )

        draw_text(
            "Разрешение экрана:",
            WINDOW_WIDTH / 2.0,
            560.0,
            TEXT_COLOR,
            20.0,
        )

        current_resolution = tuple(
            self.save_data.get("resolution", [BASE_WIDTH, BASE_HEIGHT])
        )

        for button in self._settings_buttons():
            if button.action == f"res:{current_resolution[0]}x{current_resolution[1]}":
                button.color = (94, 76, 130)

            button.draw(self.mouse_x, self.mouse_y)

        self._draw_message(50.0)

    # -----------------------------------------------------------------------
    # Отрисовка: помощь
    # -----------------------------------------------------------------------
    def _draw_help(self):
        draw_rect(
            WINDOW_WIDTH / 2.0,
            WINDOW_HEIGHT / 2.0,
            WINDOW_WIDTH - 60.0,
            WINDOW_HEIGHT - 60.0,
            with_alpha((24, 20, 38), 230),
        )

        draw_text("Помощь", WINDOW_WIDTH / 2.0, 720.0, GOLD_COLOR, 36.0, bold=True)

        lines = [
            "ЛКМ — добавлять ингредиенты, варить, брать и выдавать зелье.",
            "ESC — пауза в игре, назад в меню/магазине.",
            "R — перезапуск после поражения.",
            "",
            "Клиенты заказывают зелья. Если не успеть — теряется жизнь.",
            "Правильное зелье превращает клиента и даёт монеты.",
            "Каждые 200 очков терпение клиентов немного снижается, но не ниже 5 секунд.",
            "",
            "В магазине открывайте ингредиенты, рецепты и апгрейды.",
            "Сложные рецепты из 3-4 ингредиентов требуют вместимость котла.",
            "Босс требует сразу 2-3 зелья: выдайте любое из заказанных.",
            "За заказ босса платят в два раза больше (x2).",
            "Картинки боссов кладутся в папку assets/boss (png/jpg).",
            "",
            "Режим Дзен не отнимает жизни, Раш быстрее и опаснее.",
            "Комбо повышает награду, если обслуживать клиентов подряд.",
        ]

        y = 660.0

        for line in lines:
            draw_text(line, WINDOW_WIDTH / 2.0, y, TEXT_COLOR, 16.0)
            y -= 30.0

        back_rect = Rect(WINDOW_WIDTH / 2.0, 80.0, 220.0, 52.0)
        hover = back_rect.contains(self.mouse_x, self.mouse_y)

        draw_rect(back_rect.center_x, back_rect.center_y, back_rect.width, back_rect.height, PANEL_COLOR)
        draw_outline(
            back_rect.center_x,
            back_rect.center_y,
            back_rect.width,
            back_rect.height,
            GOLD_COLOR if hover else (22, 19, 34),
            2 if hover else 1,
        )
        draw_text("Назад", back_rect.center_x, back_rect.center_y, TEXT_COLOR, 18.0)

    # -----------------------------------------------------------------------
    # Отрисовка: магазин
    # -----------------------------------------------------------------------
    def _draw_shop(self):
        draw_rect(
            WINDOW_WIDTH / 2.0,
            WINDOW_HEIGHT / 2.0,
            WINDOW_WIDTH - 40.0,
            WINDOW_HEIGHT - 40.0,
            with_alpha((24, 20, 38), 225),
        )

        draw_text("Магазин", WINDOW_WIDTH / 2.0, 760.0, GOLD_COLOR, 34.0, bold=True)
        draw_text(f"Монеты: {self.wallet}", 1160.0, 750.0, GOLD_COLOR, 20.0, anchor_x="right")

        back = self._shop_back_rect()
        back_hover = back.contains(self.mouse_x, self.mouse_y)

        draw_rect(back.center_x, back.center_y, back.width, back.height, PANEL_COLOR)
        draw_outline(
            back.center_x,
            back.center_y,
            back.width,
            back.height,
            GOLD_COLOR if back_hover else (22, 19, 34),
            2 if back_hover else 1,
        )
        draw_text("Назад", back.center_x, back.center_y, TEXT_COLOR, 16.0)

        for button in self._shop_tab_buttons():
            active = (
                (button.action == "tab_upgrades" and self.shop_tab is ShopTab.UPGRADES)
                or (button.action == "tab_ingredients" and self.shop_tab is ShopTab.INGREDIENTS)
                or (button.action == "tab_potions" and self.shop_tab is ShopTab.POTIONS)
            )

            if active:
                button.color = (94, 76, 130)
            else:
                button.color = PANEL_LIGHT

            button.draw(self.mouse_x, self.mouse_y)

        items = self._shop_visible_items()

        for rect, action, can_buy, active in items:
            kind, obj_id = action.split(":", 1)
            hover = can_buy and rect.contains(self.mouse_x, self.mouse_y)

            background = PANEL_COLOR if active else (42, 38, 60)
            draw_rect(rect.center_x, rect.center_y, rect.width, rect.height, background)

            if hover:
                draw_rect(
                    rect.center_x,
                    rect.center_y,
                    rect.width,
                    rect.height,
                    with_alpha((255, 255, 255), 22),
                )

            outline_color = GOLD_COLOR if hover else (26, 22, 38)
            draw_outline(
                rect.center_x,
                rect.center_y,
                rect.width,
                rect.height,
                outline_color,
                2 if hover else 1,
            )

            if kind == "upgrade":
                upgrade = UPGRADES_BY_ID[obj_id]
                level = self.upgrade_level(obj_id)
                maxed = level >= upgrade.max_level
                cost = upgrade.base_cost * (level + 1)

                draw_text(upgrade.name, rect.left + 16.0, rect.top - 22.0, TEXT_COLOR, 18.0, anchor_x="left", bold=True)
                draw_text(upgrade.desc, rect.left + 16.0, rect.center_y, MUTED_TEXT_COLOR, 14.0, anchor_x="left")
                draw_text(
                    f"Уровень: {level}/{upgrade.max_level}",
                    rect.left + 16.0,
                    rect.bottom + 20.0,
                    TEXT_COLOR,
                    13.0,
                    anchor_x="left",
                )

                if maxed:
                    draw_text("МАКС", rect.right - 20.0, rect.center_y, GOOD_COLOR, 18.0, anchor_x="right", bold=True)
                else:
                    draw_text(f"{cost} монет", rect.right - 20.0, rect.center_y, GOLD_COLOR, 16.0, anchor_x="right")

            elif kind == "ingredient":
                ing = INGREDIENTS[obj_id]
                owned = self.owned_ingredient(obj_id)

                arcade.draw_circle_filled(rect.left + 42.0, rect.center_y, 18.0, ing.color)

                draw_text(ing.name, rect.left + 76.0, rect.top - 24.0, TEXT_COLOR, 17.0, anchor_x="left", bold=True)
                draw_text(
                    "Новый ингредиент для рецептов",
                    rect.left + 76.0,
                    rect.center_y,
                    MUTED_TEXT_COLOR,
                    13.0,
                    anchor_x="left",
                )

                if owned:
                    draw_text("Куплено", rect.right - 20.0, rect.center_y, GOOD_COLOR, 16.0, anchor_x="right", bold=True)
                else:
                    draw_text(
                        f"{ing.unlock_cost} монет",
                        rect.right - 20.0,
                        rect.center_y,
                        GOLD_COLOR,
                        16.0,
                        anchor_x="right",
                    )

            else:
                potion = POTION_BY_ID[obj_id]
                owned = self.owned_potion(obj_id)
                ingredients_known = all(self.owned_ingredient(ing) for ing in potion.ingredients)
                cost = potion_unlock_cost(potion)

                draw_potion_bottle(rect.left + 44.0, rect.center_y, potion, scale=0.72)

                draw_text(potion.name, rect.left + 94.0, rect.top - 24.0, TEXT_COLOR, 16.0, anchor_x="left", bold=True)

                recipe_text = " + ".join(INGREDIENTS[ing].short for ing in potion.recipe)

                draw_text(
                    f"Рецепт: {recipe_text}",
                    rect.left + 94.0,
                    rect.center_y + 4.0,
                    MUTED_TEXT_COLOR,
                    12.0,
                    anchor_x="left",
                )

                draw_text(
                    f"Награда: {potion.price}",
                    rect.left + 94.0,
                    rect.bottom + 20.0,
                    TEXT_COLOR,
                    13.0,
                    anchor_x="left",
                )

                if owned:
                    draw_text("Куплено", rect.right - 20.0, rect.center_y, GOOD_COLOR, 16.0, anchor_x="right", bold=True)
                elif not ingredients_known:
                    draw_text(
                        "Нужны ингредиенты",
                        rect.right - 20.0,
                        rect.center_y,
                        BAD_COLOR,
                        13.0,
                        anchor_x="right",
                    )
                else:
                    draw_text(f"{cost} монет", rect.right - 20.0, rect.center_y, GOLD_COLOR, 16.0, anchor_x="right")

        if self.shop_tab is ShopTab.POTIONS:
            prev_rect, next_rect = self._shop_page_rects()
            max_page = max(0, (len(POTION_DEFS) - 1) // 6)

            prev_hover = prev_rect.contains(self.mouse_x, self.mouse_y)
            next_hover = next_rect.contains(self.mouse_x, self.mouse_y)

            draw_rect(prev_rect.center_x, prev_rect.center_y, prev_rect.width, prev_rect.height, PANEL_COLOR)
            draw_outline(
                prev_rect.center_x,
                prev_rect.center_y,
                prev_rect.width,
                prev_rect.height,
                GOLD_COLOR if prev_hover else (22, 19, 34),
            )
            draw_text("<", prev_rect.center_x, prev_rect.center_y, TEXT_COLOR, 20.0)

            draw_rect(next_rect.center_x, next_rect.center_y, next_rect.width, next_rect.height, PANEL_COLOR)
            draw_outline(
                next_rect.center_x,
                next_rect.center_y,
                next_rect.width,
                next_rect.height,
                GOLD_COLOR if next_hover else (22, 19, 34),
            )
            draw_text(">", next_rect.center_x, next_rect.center_y, TEXT_COLOR, 20.0)

            draw_text(
                f"Страница {self.shop_page + 1}/{max_page + 1}",
                800.0,
                80.0,
                MUTED_TEXT_COLOR,
                14.0,
            )

        self._draw_message(90.0)

    # -----------------------------------------------------------------------
    # Отрисовка: игра
    # -----------------------------------------------------------------------
    def _draw_game_scene(self):
        self._draw_hud()

        for client in self.clients:
            client.draw(
                self.mouse_x,
                self.mouse_y,
                carrying=self.carried_potion is not None,
                time=self.game_time,
            )

        self._draw_kitchen()
        self._draw_floaters()
        self._draw_message(375.0)

        if self.carried_potion is not None:
            draw_potion_bottle(
                self.mouse_x,
                self.mouse_y + 18.0,
                self.carried_potion,
                scale=1.0,
                alpha=230,
            )

    def _draw_hud(self):
        draw_rect(
            WINDOW_WIDTH / 2.0,
            WINDOW_HEIGHT - 35.0,
            WINDOW_WIDTH,
            70.0,
            with_alpha((24, 20, 36), 215),
        )

        if self.mode is GameMode.ZEN:
            draw_text("Жизни: ∞", 60.0, WINDOW_HEIGHT - 35.0, GOOD_COLOR, 18.0, anchor_x="left")
        elif self.lives <= 5:
            for i in range(5):
                color = (235, 90, 100) if i < self.lives else (70, 66, 82)
                draw_heart(45.0 + i * 38.0, WINDOW_HEIGHT - 35.0, 26.0, color)
        else:
            draw_text(f"Жизни: {self.lives}", 60.0, WINDOW_HEIGHT - 35.0, GOOD_COLOR, 18.0, anchor_x="left")

        draw_text(f"Счёт: {self.score}", 240.0, WINDOW_HEIGHT - 35.0, GOLD_COLOR, 20.0, anchor_x="left")
        draw_text(f"Монеты: {self.wallet}", 420.0, WINDOW_HEIGHT - 35.0, GOLD_COLOR, 18.0, anchor_x="left")

        if self.combo > 1:
            draw_text(f"Комбо x{self.combo}", 600.0, WINDOW_HEIGHT - 35.0, GOOD_COLOR, 18.0, anchor_x="left")

        draw_text(
            "Spellcraft Diner Deluxe",
            WINDOW_WIDTH / 2.0 + 60.0,
            WINDOW_HEIGHT - 35.0,
            TEXT_COLOR,
            22.0,
        )

        draw_text(
            f"{self.mode.label} / {self.difficulty.label}",
            1040.0,
            WINDOW_HEIGHT - 35.0,
            MUTED_TEXT_COLOR,
            14.0,
        )

        self.pause_button.enabled = self.state is GameState.PLAYING
        self.pause_button.draw(self.mouse_x, self.mouse_y)

    def _draw_kitchen(self):
        known_recipes = 0

        for potion in POTION_DEFS:
            if self.owned_potion(potion.id) and all(self.owned_ingredient(ing) for ing in potion.ingredients):
                known_recipes += 1

        draw_text(
            f"Открыто рецептов: {known_recipes}. Клиенты чаще просят сложные зелья.",
            30.0,
            340.0,
            MUTED_TEXT_COLOR,
            13.0,
            anchor_x="left",
        )

        interactive = self.state is GameState.PLAYING and self.carried_potion is None

        for ingredient in self.ingredient_buttons:
            unlocked = self.owned_ingredient(ingredient.ing.id)
            enabled = (
                interactive
                and unlocked
                and self.cauldron.ready_potion is None
                and len(self.cauldron.contents) < self.cauldron.capacity
            )

            ingredient.draw(self.mouse_x, self.mouse_y, unlocked=unlocked, enabled=enabled)

        self.cauldron.draw(self.game_time)

        self.brew_button.enabled = (
            interactive
            and self.cauldron.ready_potion is None
            and len(self.cauldron.contents) >= 2
        )

        self.reset_button.enabled = (
            interactive
            and (bool(self.cauldron.contents) or self.cauldron.ready_potion is not None)
        )

        self.brew_button.draw(self.mouse_x, self.mouse_y)
        self.reset_button.draw(self.mouse_x, self.mouse_y)
        self._draw_ready_potion_panel()

    def _draw_ready_potion_panel(self):
        rect = self.potion_rect
        hover = self.cauldron.ready_potion is not None and rect.contains(self.mouse_x, self.mouse_y)

        panel_color = (56, 49, 80) if hover else PANEL_COLOR
        outline_color = GOLD_COLOR if hover else (70, 62, 96)

        draw_rect(rect.center_x, rect.center_y, rect.width, rect.height, panel_color)
        draw_outline(rect.center_x, rect.center_y, rect.width, rect.height, outline_color, 2)

        draw_text("Готовое зелье", rect.center_x, rect.top - 16.0, TEXT_COLOR, 13.0)

        if self.cauldron.ready_potion is not None:
            draw_potion_bottle(rect.center_x, rect.center_y + 6.0, self.cauldron.ready_potion, scale=1.35)
            draw_text("Кликните, чтобы взять", rect.center_x, rect.bottom + 16.0, MUTED_TEXT_COLOR, 11.0)
        else:
            draw_potion_bottle(rect.center_x, rect.center_y + 6.0, None, scale=1.35)
            draw_text("Пусто", rect.center_x, rect.bottom + 16.0, (140, 132, 158), 12.0)

    def _draw_pause_overlay(self):
        draw_rect(
            WINDOW_WIDTH / 2.0,
            WINDOW_HEIGHT / 2.0,
            WINDOW_WIDTH,
            WINDOW_HEIGHT,
            with_alpha((8, 6, 14), 170),
        )

        draw_text("Пауза", WINDOW_WIDTH / 2.0, 560.0, GOLD_COLOR, 44.0, bold=True)

        for button in self._pause_buttons():
            button.draw(self.mouse_x, self.mouse_y)

    def _draw_game_over(self):
        draw_rect(
            WINDOW_WIDTH / 2.0,
            WINDOW_HEIGHT / 2.0,
            WINDOW_WIDTH,
            WINDOW_HEIGHT,
            with_alpha((10, 8, 16), 190),
        )

        draw_text(
            "Игра окончена",
            WINDOW_WIDTH / 2.0,
            WINDOW_HEIGHT / 2.0 + 120.0,
            GOLD_COLOR,
            54.0,
            bold=True,
        )

        draw_text(
            f"Ваш счёт: {self.score}",
            WINDOW_WIDTH / 2.0,
            WINDOW_HEIGHT / 2.0 + 50.0,
            TEXT_COLOR,
            28.0,
        )

        best = int(self.save_data["best"].get(self.best_key, 0))

        draw_text(
            f"Лучший счёт: {best}",
            WINDOW_WIDTH / 2.0,
            WINDOW_HEIGHT / 2.0 + 10.0,
            MUTED_TEXT_COLOR,
            20.0,
        )

        for button in self._game_over_buttons():
            button.draw(self.mouse_x, self.mouse_y)


# ---------------------------------------------------------------------------
# Точка входа
# ---------------------------------------------------------------------------
def main():
    GameWindow()
    arcade.run()


if __name__ == "__main__":
    main()