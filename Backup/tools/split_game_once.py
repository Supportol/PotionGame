"""Одноразовый механический перенос 1.py в пакет. Сам исходник сохраняется."""
from __future__ import annotations

import ast
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SOURCE = ROOT / "Backup" / "before_split" / "1.py"
BACKUP = ROOT / "Backup" / "before_split"
BACKUP.mkdir(parents=True, exist_ok=True)
for name in ("1.py", "build.bat"):
    target = BACKUP / name
    if not target.exists():
        shutil.copy2(ROOT / name, target)

source = SOURCE.read_text(encoding="utf-8")
lines = source.splitlines(keepends=True)


def part(start: int, end: int) -> str:
    return "".join(lines[start - 1:end]).strip("\r\n") + "\n"


def write(relative: str, imports: str, start: int, end: int, replace=None) -> None:
    body = part(start, end)
    for old, new in (replace or []):
        body = body.replace(old, new)
    path = ROOT / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(imports + "\n\n" + body, encoding="utf-8")


BASE = "from __future__ import annotations\n"
CONST = BASE + "import sys\nfrom pathlib import Path\nfrom typing import Final\n"
write("spellcraft_diner/constants.py", CONST, 43, 77)
with (ROOT / "spellcraft_diner/constants.py").open("a", encoding="utf-8") as f:
    f.write("\n\n" + part(89, 124) + "\n" + part(2200, 2203))
p = ROOT / "spellcraft_diner/constants.py"
p.write_text(p.read_text(encoding="utf-8").replace(
    "BASE_DIR = Path(__file__).resolve().parent",
    "BASE_DIR = Path(__file__).resolve().parent.parent",
), encoding="utf-8")

write("spellcraft_diner/graphics/math_utils.py", BASE, 131, 168)
write("spellcraft_diner/graphics/drawing.py", BASE + "import math\nimport arcade\nfrom ..constants import *\nfrom .math_utils import *\n", 169, 262)
write("spellcraft_diner/core/viewport.py", BASE + "from dataclasses import dataclass\nfrom typing import Final\nfrom ..constants import *\n", 263, 341)
write("spellcraft_diner/data/ingredients.py", BASE + "import arcade\nfrom dataclasses import dataclass\nfrom typing import Final\nfrom ..constants import *\n", 347, 380)
write("spellcraft_diner/data/potions.py", BASE + "from dataclasses import dataclass\nfrom ..constants import *\n", 387, 487)
with (ROOT / "spellcraft_diner/data/potions.py").open("a", encoding="utf-8") as f:
    f.write("\n" + part(497, 497))
write("spellcraft_diner/data/upgrades.py", BASE + "from dataclasses import dataclass\n", 504, 523)
write("spellcraft_diner/core/enums.py", BASE + "from enum import Enum, auto\n", 526, 682)
write("spellcraft_diner/core/save.py", BASE + "import json\nfrom typing import Final\nfrom ..constants import *\nfrom ..core.enums import *\nfrom ..core.viewport import *\nfrom ..data.ingredients import *\nfrom ..data.potions import *\nfrom ..data.upgrades import *\nfrom ..graphics.math_utils import *\n", 694, 835)
asset_imports = BASE + "import sys\nfrom pathlib import Path\nfrom typing import Final\nimport arcade\nfrom ..constants import BASE_DIR\n"
write("spellcraft_diner/core/assets.py", asset_imports, 842, 894, [(
    "return Path(__file__).resolve().parent / \"assets\"",
    "return BASE_DIR / \"assets\"",
)])
write("spellcraft_diner/audio/music.py", BASE + "from typing import Final\nimport arcade\nfrom ..core.assets import MUSIC_FILES\n", 897, 989)
write("spellcraft_diner/audio/sfx.py", BASE + "import math\nimport random\nimport struct\nimport tempfile\nimport wave\nfrom pathlib import Path\nfrom typing import Final\nimport arcade\nfrom ..graphics.math_utils import clamp\n", 995, 1114)
write("spellcraft_diner/effects/particles.py", BASE + "import math\nimport random\nfrom dataclasses import dataclass\nimport arcade\nfrom ..constants import *\nfrom ..graphics.math_utils import *\nfrom ..graphics.drawing import *\n", 1121, 1285)
write("spellcraft_diner/effects/floating.py", BASE + "import math\nfrom dataclasses import dataclass\nfrom ..constants import *\nfrom ..graphics.math_utils import *\nfrom ..graphics.drawing import *\nfrom ..graphics.icons import *\n", 1286, 1338)
write("spellcraft_diner/ui/widgets.py", BASE + "from dataclasses import dataclass\nimport arcade\nfrom ..constants import *\nfrom ..data.ingredients import *\nfrom ..graphics.math_utils import *\nfrom ..graphics.drawing import *\n", 1339, 1385)
write("spellcraft_diner/graphics/icons.py", BASE + "import math\nimport arcade\nfrom ..constants import *\nfrom ..data.ingredients import *\nfrom ..data.potions import *\nfrom .math_utils import *\nfrom .drawing import *\n", 1386, 1628)
# IngredientButton переносится в widgets.py после Rect/Button.
with (ROOT / "spellcraft_diner/ui/widgets.py").open("a", encoding="utf-8") as f:
    f.write("\n" + part(1629, 1672))
p = ROOT / "spellcraft_diner/ui/widgets.py"
p.write_text(p.read_text(encoding="utf-8").replace(
    "from ..graphics.drawing import *",
    "from ..graphics.drawing import *\nfrom ..graphics.icons import draw_ingredient_icon",
), encoding="utf-8")
write("spellcraft_diner/entities/client.py", BASE + "import math\nimport random\nfrom dataclasses import dataclass\nimport arcade\nfrom ..constants import *\nfrom ..core.enums import *\nfrom ..core.assets import *\nfrom ..data.potions import *\nfrom ..graphics.math_utils import *\nfrom ..graphics.drawing import *\nfrom ..graphics.icons import *\n", 1674, 2008)
write("spellcraft_diner/graphics/cauldron.py", BASE + "import math\nimport arcade\nfrom ..constants import *\nfrom .math_utils import *\nfrom .drawing import *\n", 2010, 2075)
write("spellcraft_diner/entities/cauldron.py", BASE + "import math\nimport random\nfrom dataclasses import dataclass, field\nfrom ..constants import *\nfrom ..data.potions import *\nfrom ..data.ingredients import *\nfrom ..graphics.math_utils import *\nfrom ..graphics.cauldron import *\n", 2076, 2199)

COMMON = BASE + """import math
import random
import arcade
from {0}constants import *
from {0}core.enums import *
from {0}core.viewport import *
from {0}core.save import *
from {0}core.assets import *
from {0}data.ingredients import *
from {0}data.potions import *
from {0}data.upgrades import *
from {0}audio.music import *
from {0}audio.sfx import *
from {0}effects.particles import *
from {0}effects.floating import *
from {0}entities.client import *
from {0}entities.cauldron import *
from {0}graphics.math_utils import *
from {0}graphics.drawing import *
from {0}graphics.icons import *
from {0}graphics.cauldron import *
from {0}ui.widgets import *
"""

tree = ast.parse(source)
window_node = next(n for n in tree.body if isinstance(n, ast.ClassDef) and n.name == "GameWindow")
methods = [n for n in window_node.body if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))]
by_name = {n.name: n for n in methods}


def method_chunk(first: str, last: str) -> str:
    start = next(i for i, n in enumerate(methods) if n.name == first)
    end = next(i for i, n in enumerate(methods) if n.name == last)
    assert start <= end
    return "\n".join(part(n.lineno, n.end_lineno) for n in methods[start:end + 1])


def mixin(relative: str, class_name: str, first: str, last: str) -> None:
    path = ROOT / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(COMMON.format("...") + f"\n\nclass {class_name}:\n" + method_chunk(first, last), encoding="utf-8")
    globals()["USED"] = globals().get("USED", set()) | {n.name for n in methods[
        next(i for i, n in enumerate(methods) if n.name == first):
        next(i for i, n in enumerate(methods) if n.name == last) + 1
    ]}


mixin("spellcraft_diner/game/base.py", "WindowBaseMixin", "__init__", "on_update")
mixin("spellcraft_diner/game/logic.py", "GameplayMixin", "_update_playing", "_roll_patience")
mixin("spellcraft_diner/game/layout.py", "LayoutMixin", "_shop_tab_buttons", "_playing_buttons")
mixin("spellcraft_diner/game/input.py", "InputMixin", "on_mouse_motion", "on_close")
mixin("spellcraft_diner/screens/admin.py", "AdminMixin", "_admin_panel_rect", "_draw_admin_panel")
mixin("spellcraft_diner/screens/common.py", "CommonDrawingMixin", "on_resize", "_draw_vignette")
mixin("spellcraft_diner/screens/menu.py", "MenuDrawingMixin", "_draw_menu", "_draw_section_label")
mixin("spellcraft_diner/screens/shop_book.py", "ShopBookDrawingMixin", "_draw_shop", "_fmt_time")
mixin("spellcraft_diner/screens/playing.py", "PlayingDrawingMixin", "_draw_settings", "on_draw")
assert USED == set(by_name), f"Пропущены методы: {set(by_name) - USED}; лишние: {USED - set(by_name)}"

window_imports = COMMON.format("..") + """
from .base import WindowBaseMixin
from .logic import GameplayMixin
from .layout import LayoutMixin
from .input import InputMixin
from ..screens.admin import AdminMixin
from ..screens.common import CommonDrawingMixin
from ..screens.menu import MenuDrawingMixin
from ..screens.shop_book import ShopBookDrawingMixin
from ..screens.playing import PlayingDrawingMixin


class GameWindow(
    WindowBaseMixin,
    GameplayMixin,
    LayoutMixin,
    InputMixin,
    AdminMixin,
    CommonDrawingMixin,
    MenuDrawingMixin,
    ShopBookDrawingMixin,
    PlayingDrawingMixin,
    arcade.Window,
):
    \"\"\"Главное окно: отдельные части находятся в модулях game и screens.\"\"\"
"""
(ROOT / "spellcraft_diner/game/window.py").write_text(window_imports, encoding="utf-8")

for package in ("spellcraft_diner", "spellcraft_diner/data", "spellcraft_diner/core",
                "spellcraft_diner/audio", "spellcraft_diner/graphics", "spellcraft_diner/effects",
                "spellcraft_diner/entities", "spellcraft_diner/ui", "spellcraft_diner/game",
                "spellcraft_diner/screens"):
    (ROOT / package / "__init__.py").write_text("", encoding="utf-8")

(ROOT / "main.py").write_text(BASE + """import sys
import arcade
from spellcraft_diner.core.save import load_save
from spellcraft_diner.core.viewport import find_screen_mode
from spellcraft_diner.game.window import GameWindow


def main():
    argv = sys.argv[1:]
    screen_mode = "window_fullhd" if "--windowed" in argv else str(load_save().get("screen_mode", "native"))
    game = GameWindow(find_screen_mode(screen_mode).key)
    arcade.run()


if __name__ == "__main__":
    main()
""", encoding="utf-8")
SOURCE.write_text('"""Совместимая точка входа. Основной код находится в spellcraft_diner/."""\nfrom main import main\n\n\nif __name__ == "__main__":\n    main()\n', encoding="utf-8")
build = ROOT / "build.bat"
build.write_text(build.read_text(encoding="utf-8").replace("set \"SCRIPT=1.py\"", "set \"SCRIPT=main.py\""), encoding="utf-8")
print(f"Готово: {len(list((ROOT / 'spellcraft_diner').rglob('*.py')))} файлов пакета; методов перенесено: {len(USED)}")
