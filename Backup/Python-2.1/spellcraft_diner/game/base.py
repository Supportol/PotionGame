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


class WindowBaseMixin:
    def __init__(self, screen_mode_key: str = "native"):
        mode = find_screen_mode(screen_mode_key)

        start_width = mode.width if mode.width else DESIGN_WIDTH
        start_height = mode.height if mode.height else DESIGN_HEIGHT

        super().__init__(
            start_width,
            start_height,
            SCREEN_TITLE,
            resizable=True,
            center_window=not mode.fullscreen,
        )
        self.background_color = BG_COLOR

        self.mouse_x = 0.0
        self.mouse_y = 0.0
        self.mouse_down = False
        self.game_time = 0.0
        self.dt = 1.0 / 60.0
        self._rng = random.Random()

        # Камера: равномерно масштабирует мир дизайна под окно
        self.camera = arcade.Camera2D(
            viewport=arcade.LBWH(0, 0, self.width, self.height),
            position=(0.0, 0.0),
            projection=arcade.LRBT(
                -DESIGN_WIDTH / 2.0,
                DESIGN_WIDTH / 2.0,
                -DESIGN_HEIGHT / 2.0,
                DESIGN_HEIGHT / 2.0,
            ),
        )
        self.frame = make_viewport(self.width, self.height)
        self.screen_mode_key = mode.key
        self.requested_screen_mode_key = mode.key

        self.save_data = load_save()
        self.wallet = int(self.save_data.get("coins", 0))
        self.mode = mode_from_name(self.save_data.get("mode", "classic"))
        self.difficulty = difficulty_from_name(self.save_data.get("difficulty", "normal"))

        self.state = GameState.MENU
        self.state_time = 0.0
        self.shop_tab = ShopTab.UPGRADES
        self.shop_page = 0
        self.shop_filter = 0
        self.book_tab = 0
        self.book_page = 0
        self.book_filter = 0
        self.settings_return = GameState.MENU
        self.confirm_reset = False
        self.reset_confirm_left = 0.0
        self._hover_key = ""
        self._fps_acc = 0.0
        self._fps_frames = 0
        self.fps = 0.0

        # Админ-панель
        self.admin_open = False
        self.admin_god_mode = False
        self.admin_freeze_patience = False
        self.admin_no_explosion = False

        # Игровой UI
        self.client_slots = self._create_client_slots()
        self.potion_rect = Rect(1150.0, 210.0, 180.0, 190.0)
        self.ingredient_buttons = self._create_ingredient_buttons()
        self.brew_button = Button(Rect(790.0, 60.0, 170.0, 50.0), "Сварить", (116, 88, 166), action="brew")
        self.reset_button = Button(Rect(1000.0, 60.0, 200.0, 50.0), "Сбросить котёл", (150, 70, 78), action="reset")
        self.skill_rect = Rect(1190.0, 60.0, 130.0, 50.0)
        self.panel_rect = Rect(1620.0, 232.0, 520.0, 340.0)
        self.pause_button = Button(Rect(1215.0, 0.0, 110.0, 44.0), "Пауза", (74, 64, 102), font_size=14.0)

        # Эффекты
        self.floaters: list[FloatingText] = []
        self.particles = ParticleSystem()
        self.flying: list[FlyingItem] = []
        self.fade = 0.9
        self.trauma = 0.0
        self.flash = 0.0
        self.flash_color = (255, 255, 255)
        self.banner: tuple[str, tuple, float, float] | None = None
        self.disp_score = 0.0
        self.disp_wallet = float(self.wallet)
        self.score_bump = 0.0
        self.wallet_bump = 0.0
        self.carry_pos = (0.0, 0.0)
        self.carry_age = 0.0
        self.drag_active = False
        self.drag_start = (0.0, 0.0)
        self.slider_drag: str | None = None
        self.buy_flash: dict[str, float] = {}
        self._hover: dict = {}
        # Плавные значения наведения и нажатия для каждой кнопки интерфейса.
        self._button_anim: dict[str, list[float]] = {}
        self.panel_page = 0
        self.new_record = False
        self.unknown_recipe = False

        # Звук
        self.music = MusicManager()
        self.music.load_all()
        self.music.play("menu")
        self.sfx = SfxManager()
        self.sfx.build()
        self.boss_sprites, self.menu_texture = load_art()

        self._reset_run()
        self.state = GameState.MENU

        # Применяем выбранный режим экрана и окончательно пересчитываем вьюпорт
        self.apply_screen_mode(self.screen_mode_key, save=False)
        self._sync_viewport()

    def _sync_viewport(self, width: int | None = None, height: int | None = None) -> None:
        """Пересчитывает масштаб мира под текущий размер окна."""
        if width is None or height is None:
            width, height = self.get_size()
        self.frame = make_viewport(width, height)

        self.camera.viewport = arcade.LBWH(0, 0, width, height)
        self.camera.projection = arcade.LRBT(
            self.frame.left,
            self.frame.right,
            self.frame.bottom,
            self.frame.top,
        )

        # Кнопка паузы привязана к правому верхнему углу экрана
        if hasattr(self, "pause_button"):
            self.pause_button.rect = Rect(
                self.frame.right - 115.0,
                self.frame.top - 35.0,
                110.0,
                44.0,
            )

    def _to_design(self, x: float, y: float) -> tuple[float, float]:
        """Переводит координаты окна (пиксели) в координаты дизайна."""
        width, height = self.get_size()
        scale = self.frame.scale
        return (
            (x - width / 2.0) / scale + DESIGN_WIDTH / 2.0,
            (y - height / 2.0) / scale + DESIGN_HEIGHT / 2.0,
        )

    def apply_screen_mode(self, key: str, save: bool = True) -> None:
        """Переключает игру в нужный режим экрана."""
        mode = find_screen_mode(key)
        self.screen_mode_key = mode.key
        self.requested_screen_mode_key = mode.key

        if mode.fullscreen:
            screen = None
            target_mode = None
            try:
                screen = self.get_window_screen()
            except Exception:
                screen = None

            if screen is not None and mode.width:
                try:
                    for candidate in screen.get_modes():
                        if candidate.width == mode.width and candidate.height == mode.height:
                            target_mode = candidate
                            break
                except Exception:
                    target_mode = None

            if mode.width and target_mode is None:
                # Монитор не умеет такое разрешение - остаёмся на нативном
                self.screen_mode_key = "native"
                try:
                    self.set_fullscreen(True, screen=screen)
                except Exception:
                    self.set_fullscreen(True)
            else:
                try:
                    self.set_fullscreen(True, screen=screen, mode=target_mode)
                except Exception:
                    self.set_fullscreen(True)
        else:
            try:
                self.set_fullscreen(False)
            except Exception:
                pass
            try:
                self.set_size(mode.width, mode.height)
                self.center_window()
            except Exception:
                pass

        self._sync_viewport()

        if save:
            self.save_data["screen_mode"] = self.screen_mode_key
            self.save_current()

    def cycle_screen_mode(self) -> None:
        """Переключает режим экрана по кругу."""
        keys = [mode.key for mode in SCREEN_MODES]
        try:
            index = keys.index(self.requested_screen_mode_key)
        except ValueError:
            index = 0
        self.apply_screen_mode(keys[(index + 1) % len(keys)])

    @property
    def screen_mode_label(self) -> str:
        return find_screen_mode(self.screen_mode_key).label

    def upgrade_level(self, upgrade_id: str) -> int:
        return int(self.save_data["upgrades"].get(upgrade_id, 0))

    def capacity_level(self) -> int:
        return 3 + self.upgrade_level("capacity")

    def wealth_mult(self) -> float:
        return 1.0 + 0.1 * self.upgrade_level("wealth")

    def patience_bonus(self) -> float:
        return 1.2 * self.upgrade_level("patience")

    def charm_bonus(self) -> float:
        return 0.25 * self.upgrade_level("charm")

    def max_lives(self) -> int:
        if self.mode is GameMode.ZEN:
            return 99
        return self.difficulty.base_lives + self.upgrade_level("life")

    def owned_ingredient(self, ingredient_id: str) -> bool:
        return ingredient_id in self.save_data["ingredients"]

    def owned_potion(self, potion_id: str) -> bool:
        return potion_id in self.save_data["potions"]

    @property
    def collection_complete(self) -> bool:
        collection = self.save_data.get("collection", {})
        return all(int(collection.get(sp.name, 0)) > 0 for sp in Species)

    @property
    def collection_mult(self) -> float:
        return 1.05 if self.collection_complete else 1.0

    def reward_mult(self) -> float:
        return self.wealth_mult() * self.collection_mult

    @property
    def best_key(self) -> str:
        return f"{self.mode.name.lower()}_{self.difficulty.name.lower()}"

    @staticmethod
    def _create_client_slots() -> list[Rect]:
        count = 4
        card_width = 270.0
        card_height = 220.0
        gap = 20.0
        total_width = count * card_width + (count - 1) * gap
        start_x = (DESIGN_WIDTH - total_width) / 2.0 + card_width / 2.0
        center_y = 560.0
        return [
            Rect(start_x + i * (card_width + gap), center_y, card_width, card_height)
            for i in range(count)
        ]

    @staticmethod
    def _create_ingredient_buttons() -> list[IngredientButton]:
        buttons: list[IngredientButton] = []
        for idx, ing in enumerate(INGREDIENT_DEFS):
            row = idx // 5
            col = idx % 5
            x = 75.0 + col * 110.0
            y = 265.0 - row * 105.0
            buttons.append(IngredientButton(ing, Rect(x, y, 100.0, 95.0)))
        return buttons

    def setting(self, key: str):
        return self.save_data.get("settings", {}).get(key, DEFAULT_SETTINGS[key])

    def stat_add(self, key: str, value=1) -> None:
        stats = self.save_data.setdefault("stats", dict(DEFAULT_STATS))
        stats[key] = stats.get(key, 0) + value

    def _go(self, state: GameState) -> None:
        if state is not self.state:
            same_scene = {self.state, state} == {GameState.PLAYING, GameState.PAUSE}
            self.state = state
            self.state_time = 0.0
            if not same_scene:
                self.fade = max(self.fade, 0.67)
            self._hover.clear()
            self._hover_key = ""
            self.slider_drag = None
            self.confirm_reset = False

    @property
    def skill_level(self) -> int:
        return self.upgrade_level("hourglass")

    def _reset_run(self):
        self.score = 0
        self.lives = self.max_lives()
        self.clients: list[Client] = []
        self.carried_potion: PotionDef | None = None
        self.spawn_timer = 1.2
        self.elapsed = 0.0
        self._next_client_id = 0
        self.next_boss_score = 500
        self.boss_active = False
        self.combo = 0
        self.combo_timer = 0.0
        self.message = ""
        self.message_timer = 0.0
        self.floaters.clear()
        self.flying.clear()
        self.particles.clear()
        self.banner = None
        self.shields = self.upgrade_level("ward")
        self.skill_cd = 0.0
        self.skill_cd_max = 1.0
        self.freeze_timer = 0.0
        self.drag_active = False
        self.new_record = False
        self.disp_score = 0.0
        self.panel_page = 0
        self.run_stats = {"served": 0, "best_combo": 0, "coins": 0, "brewed": 0}

        self.cauldron = Cauldron(x=800.0, y=210.0, capacity=self.capacity_level())
        self._set_message("Смешайте ингредиенты, сварите зелье и отдайте клиенту!", 6.0)

    def start_game(self):
        self._reset_run()
        self._go(GameState.PLAYING)
        self.save_data["mode"] = self.mode.name.lower()
        self.save_data["difficulty"] = self.difficulty.name.lower()
        self.stat_add("games")
        self.save_current()
        self.sfx.play("click")

    def return_to_menu(self):
        if self.state in (GameState.PAUSE, GameState.PLAYING):
            self._update_best()
        self.save_current()
        self._go(GameState.MENU)

    def save_current(self):
        self.save_data["coins"] = int(self.wallet)
        save_game(self.save_data)

    def _update_best(self) -> bool:
        best = self.save_data.setdefault("best", {})
        key = self.best_key
        if self.score > int(best.get(key, 0)):
            best[key] = int(self.score)
            return True
        return False

    def _set_message(self, text: str, duration: float = 4.0):
        self.message = text
        self.message_timer = duration

    def _sync_music(self):
        if self.state in (GameState.PLAYING, GameState.PAUSE, GameState.GAME_OVER):
            self.music.play("game")
        elif self.state is GameState.SHOP:
            self.music.play("shop")
        else:
            self.music.play("menu")

    def add_trauma(self, amount: float) -> None:
        self.trauma = min(1.0, self.trauma + amount)

    def do_flash(self, color, strength: float = 0.6) -> None:
        self.flash = max(self.flash, strength)
        self.flash_color = color

    def show_banner(self, text: str, color=GOLD_COLOR, duration: float = 2.0) -> None:
        self.banner = (text, color, duration, duration)

    def _coin_target(self) -> tuple[float, float]:
        return (COIN_HUD_POS_X, self.frame.top - 35.0)

    def _poof(self, rect: Rect, color=(220, 215, 240), n: int = 14) -> None:
        self.particles.burst(rect.center_x, rect.center_y + 20.0, color, n=n, speed=(40, 200),
                             size=(8, 18), life=(0.5, 0.9), gravity=-40.0, kind="smoke", drag=1.2, grow=30.0)
        self.particles.burst(rect.center_x, rect.center_y + 20.0, (255, 255, 255), n=8, speed=(80, 260),
                             size=(2, 4), life=(0.3, 0.6), gravity=200.0, kind="star")

    def _cauldron_ambient(self, dt: float) -> None:
        c = self.cauldron
        if c.contents or c.ready_potion is not None or c.busy:
            rate = 12.0 if c.busy else 6.0
            if self._rng.random() < dt * rate:
                self.particles.bubble(c.x + self._rng.uniform(-48, 48), c.y + 50.0, c.liquid_color)
            if self._rng.random() < dt * 2.0:
                self.particles.smoke(c.x + self._rng.uniform(-30, 30), c.y + 70.0, size=12.0)
        if c.ready_potion is not None and self._rng.random() < dt * 8.0:
            pr = self.potion_rect
            self.particles.sparkle(pr.center_x + self._rng.uniform(-50, 50), pr.center_y + self._rng.uniform(-60, 60),
                                   lerp_color(c.ready_potion.color, (255, 255, 255), 0.5))
        if c.busy and self._rng.random() < dt * 40.0:
            a = self._rng.uniform(0, math.tau)
            self.particles.burst(c.x + math.cos(a) * 60.0, c.y + 50.0, lerp_color(c.liquid_color, (255, 255, 255), 0.4),
                                 n=1, speed=(30, 90), size=(2, 4), life=(0.3, 0.5), gravity=-120.0, kind="spark")

    def on_update(self, delta_time: float):
        dt = min(delta_time, 0.05)
        self.dt = dt
        self.game_time += dt
        self.state_time += dt

        self.sfx.tick(dt)
        self.sfx.volume = float(self.setting("sfx"))
        self.music.master = float(self.setting("music"))
        self.music.duck_target = 0.4 if self.state is GameState.PAUSE else 1.0
        self._sync_music()
        self.music.update(dt)
        self.particles.quality = (0.0, 0.5, 1.0)[int(self.setting("particles"))]

        self.fade = max(0.0, self.fade - dt / 0.4)
        self.trauma = max(0.0, self.trauma - dt * 1.5)
        self.flash = max(0.0, self.flash - dt * 2.2)
        self.score_bump = max(0.0, self.score_bump - dt * 3.0)
        self.wallet_bump = max(0.0, self.wallet_bump - dt * 4.0)
        if self.banner is not None:
            text, color, timer, total = self.banner
            timer -= dt
            self.banner = (text, color, timer, total) if timer > 0.0 else None
        if self.message_timer > 0.0:
            self.message_timer = max(0.0, self.message_timer - dt)
        if self.confirm_reset:
            self.reset_confirm_left = max(0.0, self.reset_confirm_left - dt)
            if self.reset_confirm_left <= 0.0:
                self.confirm_reset = False

        self._fps_acc += dt
        self._fps_frames += 1
        if self._fps_acc >= 0.5:
            self.fps = self._fps_frames / self._fps_acc
            self._fps_acc = 0.0
            self._fps_frames = 0

        self.disp_score += (self.score - self.disp_score) * min(1.0, dt * 8.0)
        if abs(self.score - self.disp_score) < 0.6:
            self.disp_score = float(self.score)
        self.disp_wallet += (self.wallet - self.disp_wallet) * min(1.0, dt * 6.0)
        if abs(self.wallet - self.disp_wallet) < 0.6:
            self.disp_wallet = float(self.wallet)

        for key in list(self.buy_flash):
            self.buy_flash[key] -= dt
            if self.buy_flash[key] <= 0.0:
                del self.buy_flash[key]
        ingredient_input = self.state is GameState.PLAYING and not self.admin_open
        for ib in self.ingredient_buttons:
            hover = ingredient_input and not self.cauldron.busy and self.owned_ingredient(ib.ing.id)
            ib.update(dt, hover and ib.rect.contains(self.mouse_x, self.mouse_y))

        if self.state is not GameState.PAUSE:
            self.particles.update(dt)
            arrived = self.particles.pop_arrived()
            if arrived:
                self.sfx.play("coin", 0.5, gap=0.06)
                self.wallet_bump = 1.0
            for item in self.flying:
                item.t += dt
            for item in [i for i in self.flying if i.done]:
                self.flying.remove(item)
                self._ingredient_landed(item)
            for floater in self.floaters:
                floater.update(dt)
            self.floaters = [f for f in self.floaters if not f.dead]

        # красивый перенос зелья к курсору
        if self.state is GameState.PLAYING and self.carried_potion is not None:
            self.carry_age += dt
            k = 1.0 - math.exp(-24.0 * dt)
            self.carry_pos = (lerp(self.carry_pos[0], self.mouse_x, k), lerp(self.carry_pos[1], self.mouse_y, k))
            if self._rng.random() < dt * 22.0:
                self.particles.sparkle(self.carry_pos[0] + self._rng.uniform(-14, 14), self.carry_pos[1] + self._rng.uniform(-20, 20),
                                       lerp_color(self.carried_potion.color, (255, 255, 255), 0.4), size=5.0, life=0.5)

        if self.state is GameState.MENU and self._rng.random() < dt * 9.0:
            mx, my = MENU_CAULDRON
            self.particles.bubble(mx + self._rng.uniform(-70, 70), my + 48.0 * MENU_CAULDRON_SCALE, (150, 120, 230))
            if self._rng.random() < 0.3:
                self.particles.sparkle(mx + self._rng.uniform(-160, 160), my + self._rng.uniform(40, 260), MAGIC_COLOR)

        if self.state is GameState.PLAYING:
            self._update_playing(dt)
