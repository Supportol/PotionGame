from __future__ import annotations
from enum import Enum, auto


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
    WITCH = auto()
    GHOST = auto()
    MERMAID = auto()
    KITSUNE = auto()

    @property
    def label(self) -> str:
        return {
            Species.GOBLIN: "Гоблин",
            Species.FAIRY: "Фея",
            Species.GOLEM: "Голем",
            Species.MUSHROOM: "Грибочел",
            Species.SLIME: "Слизень",
            Species.DRAGON: "Дракон",
            Species.WITCH: "Ведьма",
            Species.GHOST: "Призрак",
            Species.MERMAID: "Русалка",
            Species.KITSUNE: "Кицунэ",
        }[self]

    @property
    def skin_color(self):
        return {
            Species.GOBLIN: (122, 186, 106),
            Species.FAIRY: (240, 206, 234),
            Species.GOLEM: (166, 152, 141),
            Species.MUSHROOM: (228, 197, 158),
            Species.SLIME: (132, 214, 192),
            Species.DRAGON: (190, 92, 86),
            Species.WITCH: (224, 188, 176),
            Species.GHOST: (174, 220, 235),
            Species.MERMAID: (232, 184, 172),
            Species.KITSUNE: (238, 183, 116),
        }[self]

    @property
    def accent_color(self):
        return {
            Species.GOBLIN: (74, 128, 68),
            Species.FAIRY: (156, 122, 214),
            Species.GOLEM: (108, 98, 92),
            Species.MUSHROOM: (214, 92, 86),
            Species.SLIME: (230, 250, 245),
            Species.DRAGON: (240, 180, 90),
            Species.WITCH: (102, 65, 142),
            Species.GHOST: (220, 248, 255),
            Species.MERMAID: (52, 158, 164),
            Species.KITSUNE: (250, 239, 211),
        }[self]
