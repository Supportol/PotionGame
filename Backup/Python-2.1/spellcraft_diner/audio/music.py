from __future__ import annotations
from typing import Final
import arcade
from ..core.assets import MUSIC_FILES


MUSIC_TARGET_VOLUME: Final[float] = 0.55
MUSIC_FADE_SPEED: Final[float] = 0.9


class MusicManager:
    """Фоновая музыка с плавными переходами, громкостью и «приглушением» на паузе."""

    def __init__(self) -> None:
        self.sounds: dict[str, arcade.Sound | None] = {}
        self.player = None
        self.current_track: str | None = None
        self.desired_track: str | None = None
        self.volume = 0.0
        self.master = 0.7
        self.duck = 1.0
        self.duck_target = 1.0

    def load_all(self) -> None:
        for name, path in MUSIC_FILES.items():
            try:
                self.sounds[name] = arcade.Sound(str(path), streaming=False) if path.exists() else None
            except Exception as exc:
                print(f"[music] Не удалось загрузить {path}: {exc}")
                self.sounds[name] = None

    def play(self, track_name: str) -> None:
        self.desired_track = track_name

    @property
    def target(self) -> float:
        return MUSIC_TARGET_VOLUME * self.master * self.duck

    def stop(self) -> None:
        self.desired_track = None
        self._stop_player()
        self.current_track = None
        self.volume = 0.0

    def _stop_player(self) -> None:
        if self.player is not None:
            try:
                arcade.stop_sound(self.player)
            except Exception:
                pass
        self.player = None

    def _apply(self) -> None:
        if self.player is not None:
            try:
                self.player.volume = self.volume
            except Exception:
                pass

    def update(self, dt: float) -> None:
        self.duck += (self.duck_target - self.duck) * min(1.0, dt * 6.0)
        if self.desired_track is None:
            return

        if self.current_track != self.desired_track:
            if self.player is not None:
                self.volume -= MUSIC_FADE_SPEED * dt
                if self.volume <= 0.0:
                    self.volume = 0.0
                    self._stop_player()
                    self.current_track = None
                    self._start_track(self.desired_track)
                else:
                    self._apply()
            else:
                self._start_track(self.desired_track)
            return

        if self.player is not None:
            target = self.target
            if self.volume < target:
                self.volume = min(target, self.volume + MUSIC_FADE_SPEED * dt)
            elif self.volume > target:
                self.volume = max(target, self.volume - 3.0 * dt)
            self._apply()

    def _start_track(self, name: str) -> None:
        sound = self.sounds.get(name)
        self.current_track = name
        self.volume = 0.0
        if sound is None:
            self.player = None
            return
        try:
            self.player = sound.play(volume=0.0, loop=True)
        except Exception as exc:
            print(f"[music] Не удалось запустить {name}: {exc}")
            self.player = None
