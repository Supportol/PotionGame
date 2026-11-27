from __future__ import annotations
import sys
from functools import lru_cache
from pathlib import Path
from typing import Final
import arcade
from ..constants import BASE_DIR
from .enums import Species


def _find_asset_dir() -> Path:
    """Папка assets: рядом с exe (можно менять без пересборки) или внутри exe."""
    if not getattr(sys, "frozen", False):
        return BASE_DIR / "assets"
    exe_dir = Path(sys.executable).resolve().parent
    external = exe_dir / "assets"
    if external.is_dir():
        return external
    return Path(getattr(sys, "_MEIPASS", exe_dir)) / "assets"


ASSET_DIR: Final[Path] = _find_asset_dir()
MUSIC_DIR: Final[Path] = ASSET_DIR / "music"
BOSS_DIR: Final[Path] = ASSET_DIR / "boss"
MENU_BG_DIR: Final[Path] = ASSET_DIR / "menu"
IMAGE_EXTS: Final[tuple[str, ...]] = (".png", ".jpg", ".jpeg", ".webp")
CLIENT_PORTRAITS = {
    Species.GOBLIN: "goblin_merchant",
    Species.FAIRY: "starlight_fairy",
    Species.GOLEM: "moss_golem",
    Species.WITCH: "celestial_witch",
    Species.SLIME: "mint_slime",
    Species.KITSUNE: "ember_kitsune",
}
POTION_ILLUSTRATIONS = {
    "fire": "phoenix_fire",
    "ice": "glacier_heart",
    "heal": "verdant_life",
    "moon_glow": "moonlight",
    "cosmic_soup": "void_cosmos",
    "wish_essence": "prismatic_wish",
}


def _music_path(name: str) -> Path:
    primary = MUSIC_DIR / f"{name}.mp3"
    if primary.exists():
        return primary
    return ASSET_DIR.parent / f"{name}.mp3"   # запасной вариант: mp3 рядом с игрой


MUSIC_FILES: Final[dict[str, Path]] = {name: _music_path(name) for name in ("menu", "shop", "game")}


def _list_images(folder: Path) -> list[Path]:
    if not folder.is_dir():
        return []
    files = [p for p in folder.iterdir() if p.is_file() and p.suffix.lower() in IMAGE_EXTS]
    return sorted(files, key=lambda p: p.name.lower())


@lru_cache(maxsize=16)
def _preview_texture(group: str, name: str) -> arcade.Texture | None:
    relative = Path("preview_v2") / group / f"{name}.png"
    roots = [ASSET_DIR]
    if getattr(sys, "frozen", False):
        bundled = Path(sys._MEIPASS) / "assets"
        if bundled != ASSET_DIR:
            roots.append(bundled)
    for root in roots:
        path = root / relative
        if path.is_file():
            try:
                return arcade.load_texture(path)
            except Exception as exc:
                print(f"[art] Не удалось загрузить {name}: {exc}")
    return None


def load_client_portrait(species: Species) -> arcade.Texture | None:
    name = CLIENT_PORTRAITS.get(species)
    return _preview_texture("clients", name) if name else None


def load_potion_art(potion_id: str) -> arcade.Texture | None:
    name = POTION_ILLUSTRATIONS.get(potion_id)
    return _preview_texture("potions", name) if name else None


def load_art():
    """Загружает боссов (имя = имя файла) и фон главного меню."""
    bosses = []
    for path in _list_images(BOSS_DIR):
        try:
            name = path.stem.replace("_", " ").replace("-", " ").strip() or path.stem
            name = name[0].upper() + name[1:]
            bosses.append((name, arcade.load_texture(str(path))))
        except Exception as exc:
            print(f"[art] Не удалось загрузить босса {path.name}: {exc}")
    menu_tex = None
    for path in _list_images(MENU_BG_DIR):
        try:
            menu_tex = arcade.load_texture(str(path))
            break
        except Exception as exc:
            print(f"[art] Не удалось загрузить фон меню {path.name}: {exc}")
    return bosses, menu_tex or _preview_texture("menus", "main_tavern")
