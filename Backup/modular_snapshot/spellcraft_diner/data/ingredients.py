from __future__ import annotations
import arcade
from dataclasses import dataclass
from typing import Final
from ..constants import *


@dataclass(frozen=True, slots=True)
class IngredientDef:
    id: str
    name: str
    short: str
    color: tuple[int, int, int]
    unlock_cost: int
    base_unlocked: bool
    rare: bool = False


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
    IngredientDef(STORM, "Грозовое перо", "Перо", (116, 156, 244), 280, False),
    IngredientDef(DEW, "Роса рассвета", "Роса", (130, 238, 211), 320, False),
    IngredientDef(VOID, "Осколок пустоты", "Пустота", (104, 72, 148), 380, False),
    IngredientDef(DUST, "Звёздная пыль", "Зв. пыль", (255, 231, 148), 0, False, rare=True),
]

INGREDIENTS = {item.id: item for item in INGREDIENT_DEFS}
INGREDIENT_HOTKEYS: Final[tuple[str, ...]] = ("1", "2", "3", "4", "5", "6", "7", "8", "9", "0", "Q", "W", "E")
INGREDIENT_KEYS: Final[tuple[int, ...]] = (
    arcade.key.KEY_1, arcade.key.KEY_2, arcade.key.KEY_3, arcade.key.KEY_4,
    arcade.key.KEY_5, arcade.key.KEY_6, arcade.key.KEY_7, arcade.key.KEY_8,
    arcade.key.KEY_9, arcade.key.KEY_0, arcade.key.Q, arcade.key.W, arcade.key.E,
)
