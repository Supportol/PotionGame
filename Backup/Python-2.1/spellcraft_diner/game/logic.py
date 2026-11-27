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


class GameplayMixin:
    def _update_playing(self, dt: float):
        self.elapsed += dt
        self.stat_add("play_time", dt)

        event = self.cauldron.update(dt)
        if event == "ready":
            self._on_brew_ready()
        elif event == "boom":
            self._on_brew_boom()
        self._cauldron_ambient(dt)

        self.skill_cd = max(0.0, self.skill_cd - dt)
        if self.freeze_timer > 0.0:
            self.freeze_timer = max(0.0, self.freeze_timer - dt)
            if self._rng.random() < dt * 16.0:
                x = self._rng.uniform(self.frame.left, self.frame.right)
                self.particles.burst(x, self.frame.top, ICE_COLOR, n=1, speed=(10, 40), size=(2, 4),
                                     life=(1.2, 2.0), gravity=60.0, kind="snow", spread=0.5, direction=-math.pi / 2)

        if self.combo > 0:
            self.combo_timer -= dt
            if self.combo_timer <= 0.0:
                self.combo = 0
                self.combo_timer = 0.0

        self._update_spawning(dt)
        self._maybe_spawn_boss()

        frozen = self.admin_freeze_patience or self.freeze_timer > 0.0
        for client in list(self.clients):
            targeted = self.carried_potion is not None and not self.admin_open and client.rect.contains(self.mouse_x, self.mouse_y)
            client.update(dt, frozen, targeted)
            if client.golden and client.served_potion is None and self._rng.random() < dt * 10.0:
                r = client.rect
                self.particles.sparkle(r.center_x + self._rng.uniform(-r.width / 2, r.width / 2),
                                       r.center_y + self._rng.uniform(-r.height / 2, r.height / 2), GOLD_COLOR)
            if client.leaving:
                self._poof(client.rect, client.served_potion.color if client.served_potion else (220, 215, 240), 10)
                self.clients.remove(client)
                if client.boss:
                    self.boss_active = False
            elif client.expired:
                self._client_expired(client)
                if self.state is not GameState.PLAYING:
                    break

    def _client_expired(self, client: Client):
        if client in self.clients:
            self.clients.remove(client)
        if client.boss:
            self.boss_active = False
        self.combo = 0
        self.combo_timer = 0.0
        self._poof(client.rect, (230, 110, 110), 14)
        self._lose_life(
            "Босс ушёл, не дождавшись зелья!" if client.boss else "Клиент ушёл, не дождавшись зелья!",
            count=2 if client.boss else 1,
        )

    def _update_spawning(self, delta_time: float):
        self.spawn_timer -= delta_time
        if self.spawn_timer > 0.0:
            return

        if len(self.clients) >= len(self.client_slots):
            self.spawn_timer = 0.4
            return

        self._spawn_client(False)

        base_interval = max(2.0, 5.2 - self.elapsed * 0.035)
        interval = (
            base_interval
            * self.mode.spawn_mult
            * self.difficulty.spawn_mult
            + self.charm_bonus()
            + self._rng.uniform(-0.4, 0.8)
        )
        self.spawn_timer = max(1.0, interval)

    def _maybe_spawn_boss(self):
        if (
            self.score >= self.next_boss_score
            and not self.boss_active
            and len(self.clients) < len(self.client_slots)
        ):
            self._spawn_client(True)
            self.next_boss_score += 600

    def _boss_orders(self) -> list:
        count = self._rng.randint(3, 5)
        orders: list = []
        tries = 0
        while len(orders) < count:
            tries += 1
            potion = self._choose_desired_potion(True)
            if tries < 30 and potion.id in {o.id for o in orders}:
                continue
            orders.append(potion)
        return orders

    def _pick_boss_sprite(self):
        if not self.boss_sprites:
            return None, "Дракон"
        name, tex = self._rng.choice(self.boss_sprites)
        return tex, name

    def _spawn_client(self, boss: bool):
        occupied = {client.slot_index for client in self.clients}
        free_indices = [i for i in range(len(self.client_slots)) if i not in occupied]
        if not free_indices:
            return

        slot_index = self._rng.choice(free_indices)
        orders = self._boss_orders() if boss else []
        desired_potion = orders[0] if boss else self._choose_desired_potion(boss)

        golden = (
            not boss
            and self.score >= 120
            and not any(c.golden for c in self.clients)
            and self._rng.random() < 0.07
        )

        if boss:
            species = Species.DRAGON
        else:
            species = self._rng.choice([
                Species.GOBLIN,
                Species.FAIRY,
                Species.GOLEM,
                Species.MUSHROOM,
                Species.SLIME,
                Species.WITCH,
                Species.GHOST,
                Species.MERMAID,
                Species.KITSUNE,
            ])

        if boss:
            patience = sum(self._roll_patience(p, True) for p in orders) * 0.7
        else:
            patience = self._roll_patience(desired_potion, boss)
        if golden:
            patience = max(5.0, patience * 0.75)

        sprite, sprite_name = self._pick_boss_sprite() if boss else (load_client_portrait(species), "")
        client = Client(
            uid=self._next_client_id,
            species=species,
            desired_potion=desired_potion,
            rect=self.client_slots[slot_index],
            slot_index=slot_index,
            max_patience=patience,
            patience=patience,
            boss=boss,
            golden=golden,
            bob_seed=self._rng.uniform(0.0, math.tau),
            thanks=self._rng.choice(THANKS),
            queue=list(orders),
            orders_all=list(orders),
            total=len(orders) if boss else 1,
            sprite=sprite,
            sprite_name=sprite_name,
        )

        self.clients.append(client)
        self._next_client_id += 1
        self._poof(client.rect, (200, 190, 240), 6)

        if boss:
            self.boss_active = True
            self._set_message("Босс прибыл! Ему нужно особое зелье!", 5.0)
            self.show_banner("БОСС!", (230, 110, 150), 2.2)
            self.sfx.play("boss")
            self.add_trauma(0.55)
            self.do_flash((190, 60, 120), 0.35)
        elif golden:
            self._set_message("Золотой клиент! Награда x3, но он торопится!", 5.0)
            self.show_banner("ЗОЛОТОЙ КЛИЕНТ!", GOLD_COLOR, 1.8)
            self.sfx.play("gold")
            self.stat_add("golden")

    def _add_ingredient(self, index: int) -> None:
        if not (0 <= index < len(self.ingredient_buttons)):
            return
        ib = self.ingredient_buttons[index]
        c = self.cauldron
        if not self.owned_ingredient(ib.ing.id):
            if ib.ing.rare:
                self._set_message("Звёздная пыль иногда появляется после заказа. Босс оставляет её всегда!", 4.5)
            else:
                self._set_message(f"«{ib.ing.name}» закрыт. Откройте его в магазине.", 3.0)
            self.sfx.play("error")
            return
        if c.busy:
            return
        if c.ready_potion is not None:
            self._set_message("Сначала заберите готовое зелье.", 3.0)
            self.sfx.play("error")
            return
        if c.add(ib.ing.id):
            ib.press = 1.0
            self.flying.append(FlyingItem(ib.ing.id, ib.rect.center_x, ib.rect.center_y + 12.0, c.x, c.y + 51.0))
            self.sfx.play("pop", 0.48, speed=1.1 + 0.10 * len(c.contents))
        else:
            self._set_message("Котёл полон! Варите или сбросьте.", 2.5)
            self.sfx.play("error")

    def _ingredient_landed(self, item: FlyingItem) -> None:
        x, y = item.x1, item.y1
        color = INGREDIENTS[item.kind].color
        light = lerp_color(color, (255, 241, 214), 0.35)
        self.cauldron.splash_ingredient(color)
        self.particles.burst(x, y, color, n=10, speed=(90, 225), size=(2, 5), life=(0.24, 0.43),
                             gravity=650.0, kind="bubble", spread=math.pi * 0.80, direction=math.pi / 2)
        self.particles.burst(x, y, light, n=5, speed=(70, 165), size=(2, 4), life=(0.22, 0.42),
                             gravity=430.0, kind="spark", spread=math.pi * 0.78, direction=math.pi / 2)
        self.particles.ring(x, y, light, 0.28, 10.0, 155.0, aspect=0.28)
        self.sfx.play("splash", 0.60, speed=1.0 + len(self.cauldron.contents) * 0.06, gap=0.045)

    def _clear_cauldron(self) -> None:
        c = self.cauldron
        if c.busy:
            return
        if c.contents or c.ready_potion is not None:
            self.particles.burst(c.x, c.y + 50.0, c.liquid_color, n=14, speed=(60, 200), size=(3, 6),
                                 life=(0.3, 0.7), gravity=500.0, spread=math.pi, direction=math.pi / 2)
            self.sfx.play("whoosh", 0.6)
        c.clear()
        self.flying.clear()

    def _brew(self):
        c = self.cauldron
        if c.busy:
            return
        if c.ready_potion is not None:
            self._set_message("Сначала заберите готовое зелье.", 3.0)
            self.sfx.play("error")
            return
        if len(c.contents) < 2:
            self._set_message("Нужно минимум 2 ингредиента.", 3.0)
            self.sfx.play("error")
            return

        key = tuple(sorted(c.contents))
        potion_id = RECIPE_TO_POTION_ID.get(key)
        potion = POTION_BY_ID.get(potion_id) if potion_id else None
        self.unknown_recipe = False
        if potion is not None and not self.owned_potion(potion.id):
            potion = None
            self.unknown_recipe = True   # рецепт существует, но не куплен
        if potion is None and self.admin_no_explosion:
            potion = self._rng.choice(POTION_DEFS)
            self._set_message("[ADMIN] Неверный рецепт → случайное зелье.", 3.0)

        c.start_brew(potion)
        self.particles.ring(c.x, c.y + 51.0, GOLD_COLOR, 0.38, 15.0, 165.0, aspect=0.30)
        self.sfx.play("brew")
        self.stat_add("brewed")
        self.run_stats["brewed"] += 1

    def _on_brew_ready(self):
        c = self.cauldron
        potion = c.ready_potion
        if potion is None:
            return
        self.sfx.play("ready")
        self.particles.burst(c.x, c.y + 50.0, potion.color, n=24, speed=(100, 340), size=(3, 7),
                             life=(0.5, 1.0), gravity=300.0)
        self.particles.burst(c.x, c.y + 60.0, (255, 245, 200), n=10, speed=(60, 200), size=(5, 9),
                             life=(0.5, 0.9), gravity=-30.0, kind="star")
        self.particles.ring(c.x, c.y + 50.0, potion.color, 0.6, 20.0, 380.0)
        self.particles.ring(self.potion_rect.center_x, self.potion_rect.center_y - 18.0,
                            potion.color, 0.46, 12.0, 115.0, aspect=0.68)
        self.particles.burst(c.x, c.y + 55.0, lerp_color(potion.color, (255, 255, 255), 0.4),
                             n=7, speed=(45, 130), size=(7, 12), life=(0.7, 1.2),
                             gravity=-40.0, kind="rune", drag=0.8)
        self._set_message(f"Готово: {potion.name}. Заберите зелье справа!", 4.0)

    def _on_brew_boom(self):
        c = self.cauldron
        self.sfx.play("boom")
        self.add_trauma(0.5)
        self.do_flash((255, 150, 72), 0.25)
        self.stat_add("exploded")
        self.particles.burst(c.x, c.y + 50.0, (255, 170, 60), n=34, speed=(160, 520), size=(3, 7),
                             life=(0.4, 0.9), gravity=500.0, kind="spark")
        self.particles.burst(c.x, c.y + 50.0, (90, 85, 100), n=14, speed=(40, 180), size=(14, 28),
                             life=(0.8, 1.4), gravity=-60.0, kind="smoke", grow=40.0)
        self.particles.ring(c.x, c.y + 50.0, (255, 200, 100), 0.5, 20.0, 700.0)
        self.particles.ring(c.x, c.y + 50.0, (255, 125, 81), 0.65, 26.0, 460.0, aspect=0.43)
        if self.unknown_recipe:
            self._set_message("Рецепт не изучен! Купите его в магазине. Ингредиенты потеряны.", 4.5)
        else:
            self._set_message("Бабах! Такого рецепта нет. Ингредиенты потеряны.", 4.0)

    def _take_potion(self, x: float, y: float):
        potion = self.cauldron.take_potion()
        if potion is None:
            return
        self.carried_potion = potion
        self.carry_age = 0.0
        self.carry_pos = (self.potion_rect.center_x, self.potion_rect.center_y - 8.0)
        self.drag_active = True
        self.drag_start = (x, y)
        self.sfx.play("whoosh", 0.7)
        self._set_message("Перетащите зелье к клиенту (или кликните по нему).", 4.0)

    def _return_potion(self):
        if self.carried_potion is not None:
            if self.cauldron.ready_potion is None and not self.cauldron.busy:
                self.cauldron.ready_potion = self.carried_potion
            self.carried_potion = None
            self.sfx.play("click", 0.6)

    def _use_skill(self):
        if self.state is not GameState.PLAYING:
            return
        lvl = self.skill_level
        if lvl <= 0:
            self._set_message("Умение закрыто: купите «Песочные часы» в магазине.", 3.5)
            self.sfx.play("error")
            return
        if self.skill_cd > 0.0 or self.freeze_timer > 0.0:
            self.sfx.play("error", 0.6)
            return
        self.freeze_timer = 4.0 + 1.5 * lvl
        self.skill_cd_max = float(max(10, 45 - 6 * lvl))
        self.skill_cd = self.skill_cd_max
        self.sfx.play("hourglass")
        self.do_flash(ICE_COLOR, 0.4)
        self.show_banner("Время остановлено!", ICE_COLOR, 1.6)
        for r in self.client_slots:
            self.particles.ring(r.center_x, r.center_y, ICE_COLOR, 0.7, 20.0, 260.0)

    def _record_client(self, client: Client) -> None:
        collection = self.save_data.setdefault("collection", {})
        key = client.species.name
        is_new = int(collection.get(key, 0)) <= 0
        collection[key] = int(collection.get(key, 0)) + 1
        if is_new:
            self.floaters.append(FloatingText(client.rect.center_x, client.rect.top + 46.0,
                                              "Новый гость в альбоме!", MAGIC_COLOR, 1.8, 1.8, 18.0))
            self.particles.ring(client.rect.center_x, client.rect.center_y, MAGIC_COLOR, 0.8, 30.0, 300.0)

    def _maybe_find_stardust(self, client: Client) -> None:
        """Редкий ингредиент из TODO: находка после заказа, гарантированно за босса."""
        if self.owned_ingredient(DUST):
            return
        if not client.boss and self._rng.random() >= 0.08:
            return
        self.save_data["ingredients"].append(DUST)
        self.show_banner("ЗВЁЗДНАЯ ПЫЛЬ!", (255, 231, 148), 2.4)
        self._set_message("Редкая находка: звёздная пыль! Новые рецепты ждут в магазине.", 6.0)
        self.sfx.play("gold")
        self.do_flash((255, 231, 148), 0.35)
        self.particles.burst(client.rect.center_x, client.rect.center_y, (255, 231, 148),
                             n=34, speed=(80, 360), size=(4, 9), life=(0.8, 1.5),
                             gravity=-30.0, kind="star")

    def _serve_client(self, client: Client):
        given = self.carried_potion
        if given is None or client.served_potion is not None:
            return
        r = client.rect

        if given.id == client.desired_potion.id and client.boss and len(client.queue) > 1:
            self._serve_boss_part(client, given)
            return
        if given.id == client.desired_potion.id:
            self.combo += 1
            self.combo_timer = 7.0
            ratio = client.patience_ratio

            base_reward = client.desired_potion.price
            if client.boss:
                base_reward += 120 + 80 * client.total
            if client.golden:
                base_reward *= 3

            combo_mult = 1.0 + min(max(self.combo - 1, 0), 10) * 0.05
            speed_mult = 1.0 + 0.25 * max(0.0, (ratio - 0.5) / 0.5)   # чаевые за скорость
            reward = int(
                base_reward
                * self.reward_mult()
                * self.mode.score_mult
                * self.difficulty.score_mult
                * combo_mult
                * speed_mult
            )

            self.score += reward
            self.wallet += reward
            self.save_data["coins"] = int(self.wallet)
            self.score_bump = 1.0
            self.stat_add("served")
            self.stat_add("coins_earned", reward)
            if client.boss:
                self.stat_add("bosses")
            self.run_stats["served"] += 1
            self._record_client(client)
            self.run_stats["coins"] += reward
            self.run_stats["best_combo"] = max(self.run_stats["best_combo"], self.combo)
            if self.combo > int(self.save_data["stats"].get("best_combo", 0)):
                self.save_data["stats"]["best_combo"] = self.combo

            client.served_potion = given
            client.leave_timer = 1.4
            client.target_highlight = 0.0

            color = given.color
            self.particles.burst(r.center_x, r.center_y + 30.0, color, n=26, speed=(120, 420), size=(4, 8),
                                 life=(0.6, 1.2), gravity=520.0, kind="confetti")
            self.particles.burst(r.center_x, r.center_y + 30.0, (255, 255, 255), n=6, speed=(60, 220), size=(5, 9),
                                 life=(0.5, 0.9), gravity=-20.0, kind="star")
            self.particles.burst(r.center_x, r.center_y + 40.0, (255, 120, 150), n=4, speed=(30, 120), size=(5, 8),
                                 life=(0.8, 1.2), gravity=-120.0, kind="heart")
            self.particles.ring(r.center_x, r.center_y + 30.0, color, 0.5, 30.0, 380.0)
            self.particles.burst(r.center_x, r.center_y + 24.0, color, n=4, speed=(15, 54), size=(24, 36),
                                 life=(0.35, 0.55), gravity=-18.0, kind="glow", grow=32.0)
            for _ in range(min(12, 3 + reward // 25)):
                self.particles.coin(r.center_x, r.center_y + 30.0, self._coin_target())

            self.floaters.append(FloatingText(r.center_x, r.top + 14.0, f"+{reward}", GOLD_COLOR, 1.5, 1.5, 30.0))
            if ratio > 0.75:
                self.floaters.append(FloatingText(r.center_x - 70.0, r.top - 8.0, "Быстро!", ICE_COLOR, 1.2, 1.2, 18.0))
            if self.combo > 1:
                self.floaters.append(FloatingText(r.center_x + 70.0, r.top - 8.0, f"Комбо x{self.combo}", GOOD_COLOR, 1.2, 1.2, 18.0))
            self.sfx.play("serve")
            if self.combo >= 5 and self.combo % 5 == 0:
                self.show_banner(f"КОМБО x{self.combo}!", GOOD_COLOR, 1.5)
                self.sfx.play("combo")
                self.do_flash(GOOD_COLOR, 0.25)
            if client.boss:
                self.add_trauma(0.3)
                self.show_banner("БОСС ПОБЕЖДЁН!", GOLD_COLOR, 1.8)
            self._set_message(f"{client.desired_potion.name} принято!", 3.0)
            self._maybe_find_stardust(client)
        else:
            self.clients.remove(client)
            if client.boss:
                self.boss_active = False
            self.combo = 0
            self.combo_timer = 0.0
            self._poof(r, (230, 110, 110), 14)
            self._lose_life(
                f"Не тот рецепт: нужно было {client.desired_potion.name.lower()}.",
                count=2 if client.boss else 1,
            )

        self.carried_potion = None
        self.drag_active = False

    def _serve_boss_part(self, client: Client, given: PotionDef):
        client.queue.pop(0)
        client.desired_potion = client.queue[0]
        client.patience = min(client.max_patience, client.patience + client.max_patience * 0.15)
        reward = int(given.price * self.reward_mult() * self.mode.score_mult * self.difficulty.score_mult)
        self.score += reward
        self.wallet += reward
        self.save_data["coins"] = int(self.wallet)
        self.score_bump = 1.0
        r = client.rect
        self.particles.burst(r.center_x, r.center_y + 30.0, given.color, n=16, speed=(100, 300), size=(3, 7),
                             life=(0.5, 1.0), gravity=400.0)
        for _ in range(3):
            self.particles.coin(r.center_x, r.center_y + 30.0, self._coin_target())
        done = client.total - len(client.queue)
        self.floaters.append(FloatingText(r.center_x, r.top + 14.0, f"{done}/{client.total}", GOOD_COLOR, 1.4, 1.4, 26.0))
        self.floaters.append(FloatingText(r.center_x, r.top - 14.0, f"+{reward}", GOLD_COLOR, 1.2, 1.2, 20.0))
        self.sfx.play("pop")
        self._set_message(f"{client.sprite_name or 'Босс'}: принято! Осталось: {len(client.queue)}", 3.0)
        self.carried_potion = None
        self.drag_active = False

    def _lose_life(self, reason: str, count: int = 1):
        if self.admin_god_mode:
            self._set_message(f"[ADMIN] {reason}", 3.0)
            return

        if self.mode is GameMode.ZEN:
            self._set_message(reason, 4.0)
            self.sfx.play("error")
            return

        if self.shields > 0:
            self.shields -= 1
            self.sfx.play("shield")
            self.do_flash((120, 190, 255), 0.35)
            self.particles.burst(150.0, self.frame.top - 35.0, (140, 200, 255), n=16, speed=(80, 260),
                                 size=(3, 6), life=(0.4, 0.8), gravity=300.0)
            self._set_message(f"Оберег спас вас от ошибки! {reason}", 5.0)
            self.floaters.append(FloatingText(self.frame.center_x, self.frame.top - 110.0, "Оберег!", (140, 200, 255), 1.3, 1.3, 26.0))
            return

        self.lives -= count
        self._set_message(reason, 5.0)
        self.sfx.play("lose")
        self.add_trauma(0.5)
        self.do_flash(BAD_COLOR, 0.5)
        self.floaters.append(
            FloatingText(self.frame.center_x, self.frame.top - 110.0, f"-{count} жизнь", BAD_COLOR, 1.3, 1.3, 28.0)
        )
        hx = 45.0 + max(0, self.lives) * 38.0
        self.particles.burst(hx, self.frame.top - 35.0, BAD_COLOR, n=14, speed=(60, 220), size=(3, 6),
                             life=(0.4, 0.9), gravity=400.0)

        if self.lives <= 0:
            self._game_over()

    def _game_over(self):
        self.lives = 0
        self.carried_potion = None
        self.drag_active = False
        self.new_record = self._update_best()
        self.save_current()
        self._go(GameState.GAME_OVER)
        self.sfx.play("gameover")
        self.add_trauma(0.7)

    def _choose_desired_potion(self, boss: bool) -> PotionDef:
        owned_potions = self.save_data["potions"]
        owned_ingredients = self.save_data["ingredients"]
        capacity = self.capacity_level()

        available: list[PotionDef] = []

        for potion in POTION_DEFS:
            if potion.id not in owned_potions:
                continue
            if any(ing not in owned_ingredients for ing in potion.ingredients):
                continue
            if len(potion.recipe) > capacity:
                continue
            if potion.boss_only and not boss:
                continue
            if boss and potion.tier == 0:
                continue
            available.append(potion)

        if not available:
            return POTION_BY_ID["fire"]

        if boss:
            advanced = [p for p in available if p.tier >= 2]
            if advanced:
                available = advanced

        weights: list[float] = []
        for potion in available:
            weight = [1.0, 2.4, 5.5, 10.0][min(potion.tier, 3)]
            if len(potion.ingredients) >= 3:
                weight *= 1.5
            if len(potion.ingredients) >= 4:
                weight *= 2.0
            weights.append(weight)

        return self._rng.choices(available, weights=weights, k=1)[0]

    def _roll_patience(self, potion: PotionDef, boss: bool) -> float:
        if boss:
            base = 32.0 + potion.tier * 3.0
        else:
            base = [16.0, 19.0, 23.0, 28.0][min(potion.tier, 3)]

        base += self.patience_bonus()
        base *= self.difficulty.patience_mult * self.mode.patience_mult

        penalty = (self.score // 200) * 0.6
        value = base - penalty

        return max(5.0, value)
