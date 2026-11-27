from __future__ import annotations
import json
from typing import Final
from ..constants import *
from ..core.enums import *
from ..core.viewport import *
from ..data.ingredients import *
from ..data.potions import *
from ..data.upgrades import *
from ..graphics.math_utils import *


DEFAULT_SETTINGS: Final[dict] = {
    "music": 0.7,
    "sfx": 0.8,
    "shake": True,
    "particles": 2,   # 0 — выкл, 1 — мало, 2 — много
    "hints": False,   # подсказки рецептов на карточках клиентов
    "show_fps": False,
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
        "version": 3,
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
        "collection": {},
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
                    for key in ("shake", "hints", "show_fps"):
                        if isinstance(s.get(key), bool):
                            data["settings"][key] = s[key]
                    if _is_number(s.get("particles")):
                        data["settings"]["particles"] = int(clamp(int(s["particles"]), 0, 2))

                if isinstance(raw.get("stats"), dict):
                    for key, default in DEFAULT_STATS.items():
                        val = raw["stats"].get(key)
                        if _is_number(val):
                            data["stats"][key] = float(val) if isinstance(default, float) else int(val)

                if isinstance(raw.get("collection"), dict):
                    data["collection"] = {
                        key: max(0, int(value))
                        for key, value in raw["collection"].items()
                        if isinstance(key, str) and key in Species.__members__ and _is_number(value)
                    }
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
