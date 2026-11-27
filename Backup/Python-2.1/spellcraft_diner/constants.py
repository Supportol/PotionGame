from __future__ import annotations
import sys
from pathlib import Path
from typing import Final


DESIGN_WIDTH: Final[int] = 1920
DESIGN_HEIGHT: Final[int] = 1080
SCREEN_TITLE: Final[str] = "Spellcraft Diner Deluxe"
GAME_VERSION: Final[str] = "2.1"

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


if getattr(sys, "frozen", False):
    BASE_DIR = Path(sys.executable).resolve().parent
else:
    BASE_DIR = Path(__file__).resolve().parent.parent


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
STORM = "storm"
DEW = "dew"
VOID = "void"
DUST = "stardust"

MENU_CAULDRON = (1620.0, 285.0)
MENU_CAULDRON_SCALE = 1.45
COIN_HUD_POS_X = 700.0
RECIPES_PER_PAGE = 6
