from __future__ import annotations
from dataclasses import dataclass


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
