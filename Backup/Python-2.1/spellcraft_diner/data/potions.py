from __future__ import annotations
from dataclasses import dataclass
from ..constants import *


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
    P("storm_tonic", "Грозовой тоник", "Гроза", (126, 168, 246), 46, 1, (STORM, ICE)),
    P("cloud_step", "Облачный шаг", "Облако", (190, 218, 244), 44, 1, (STORM, LEAF)),
    P("dawn_balm", "Бальзам рассвета", "Рассвет", (142, 230, 178), 48, 1, (DEW, HONEY)),
    P("spirit_lantern", "Духовный фонарь", "Фонарь", (166, 224, 218), 48, 1, (DEW, MOON)),
    P("void_walk", "Поступь пустоты", "Рифт", (112, 82, 158), 52, 1, (VOID, SHADOW)),
    P("rift_tonic", "Разломный настой", "Разлом", (136, 112, 158), 50, 1, (VOID, STONE)),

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
    P("thunderbird", "Перья Грозовой Птицы", "Громоптица", (150, 176, 255), 76, 2, (STORM, FIRE, STAR)),
    P("dawn_phoenix", "Рассветный Феникс", "Заря", (255, 174, 130), 78, 2, (DEW, FIRE, BLOOD)),
    P("astral_lighthouse", "Астральный маяк", "Маяк", (172, 236, 228), 80, 2, (DEW, MOON, STAR)),
    P("void_dragon", "Дракон Бездны", "Бездна", (94, 66, 142), 82, 2, (VOID, SHADOW, BLOOD)),

    P("rainbow_chaos", "Радужный хаос", "Хаос", (220, 160, 220), 90, 3, (FIRE, ICE, LEAF, STAR)),
    P("void_crown", "Корона Пустоты", "Пустота", (90, 60, 120), 110, 3, (SHADOW, BLOOD, MOON, STAR), boss_only=True),
    P("cosmic_soup", "Космический суп", "Космос", (150, 140, 220), 100, 3, (ICE, LEAF, HONEY, STAR), boss_only=True),
    P("wish_essence", "Эссенция Желания", "Желание", (255, 222, 142), 140, 3, (DUST, STAR, HONEY)),
    P("genesis", "Первозданная Роса", "Сотворение", (180, 248, 211), 160, 3, (DUST, DEW, LEAF, STAR)),
    P("infinity_prism", "Призма Бесконечности", "Бесконечность", (222, 176, 255), 180, 3, (DUST, VOID, STORM, STAR), boss_only=True),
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

TIER_NAMES = ("Базовые", "Продвинутые", "Сложные", "Легендарные")
