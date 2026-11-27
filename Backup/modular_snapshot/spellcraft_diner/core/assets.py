from __future__ import annotations
import sys
from pathlib import Path
from typing import Final
import arcade
from ..constants import BASE_DIR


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
    images = _list_images(MENU_BG_DIR)
    if images:
        try:
            menu_tex = arcade.load_texture(str(images[0]))
        except Exception as exc:
            print(f"[art] Не удалось загрузить фон меню: {exc}")
    return bosses, menu_tex
