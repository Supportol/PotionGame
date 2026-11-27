from __future__ import annotations
import math
import random
import arcade
from ..constants import *
from ..core.enums import *
from ..core.viewport import *
from ..core.save import *
from ..core.assets import *
from ..data.ingredients import *
from ..data.potions import *
from ..data.upgrades import *
from ..audio.music import *
from ..audio.sfx import *
from ..effects.particles import *
from ..effects.floating import *
from ..entities.client import *
from ..entities.cauldron import *
from ..graphics.math_utils import *
from ..graphics.drawing import *
from ..graphics.icons import *
from ..graphics.cauldron import *
from ..ui.widgets import *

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
    """Главное окно: отдельные части находятся в модулях game и screens."""

    MODE_SUBS = {
        GameMode.CLASSIC: "Смена · боссы · рекорд",
        GameMode.RUSH: "Быстрые гости · ×1.25 очков",
        GameMode.ZEN: "Без поражения · спокойная игра",
    }
    DIFF_SUBS = {
        Difficulty.EASY: "4 жизни · больше терпения",
        Difficulty.NORMAL: "3 жизни · стандартные правила",
        Difficulty.HARD: "2 жизни · ×1.35 очков",
    }
    SETTINGS_ROW_H = 48.0
    SETTINGS_SLIDER_W = 240.0
