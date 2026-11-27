from __future__ import annotations
import math
import random
import struct
import tempfile
import wave
from pathlib import Path
from typing import Final
import arcade
from ..graphics.math_utils import clamp


SAMPLE_RATE: Final[int] = 22050

# слой: (старт, длительность, f0, f1, форма, громкость, атака)
_NOTE = {"C5": 523.25, "D5": 587.33, "E5": 659.25, "G5": 783.99, "A5": 880.0,
         "B5": 987.77, "C6": 1046.5, "E6": 1318.5, "G6": 1568.0, "A4": 440.0,
         "E4": 329.6, "C4": 261.6, "G4": 392.0}


def _arp(notes, step=0.07, dur=0.16, shape="tri", vol=0.5):
    return [(i * step, dur, _NOTE[n], _NOTE[n], shape, vol, 0.004) for i, n in enumerate(notes)]


SFX_DEFS: Final[dict[str, tuple[float, list]]] = {
    "click": (0.09, [(0.0, 0.07, 700, 950, "tri", 0.5, 0.003)]),
    "tick": (0.05, [(0.0, 0.04, 1200, 1200, "sine", 0.25, 0.002)]),
    "pop": (0.14, [(0.0, 0.11, 380, 780, "sine", 0.7, 0.003)]),
    "splash": (0.19, [(0.0, 0.14, 470, 140, "sine", 0.55, 0.003),
                      (0.02, 0.17, 0, 0, "noise", 0.16, 0.009)]),
    "whoosh": (0.2, [(0.0, 0.18, 0, 0, "noise", 0.25, 0.04)]),
    "brew": (0.6, [(0.0, 0.5, 150, 420, "tri", 0.35, 0.05), (0.0, 0.5, 0, 0, "noise", 0.12, 0.1)]),
    "ready": (0.5, _arp(["C5", "E5", "G5", "C6"], 0.07, 0.2)),
    "boom": (0.7, [(0.0, 0.65, 0, 0, "rumble", 1.0, 0.002), (0.0, 0.5, 140, 38, "sine", 0.9, 0.002)]),
    "coin": (0.3, [(0.0, 0.06, 988, 988, "square", 0.3, 0.002), (0.06, 0.2, 1319, 1319, "square", 0.3, 0.002)]),
    "serve": (0.6, _arp(["G5", "B5", "D5", "G6"], 0.06, 0.22)[:3] + [(0.18, 0.3, _NOTE["G6"], _NOTE["G6"], "tri", 0.5, 0.004)]),
    "lose": (0.55, [(0.0, 0.4, 420, 130, "saw", 0.45, 0.004), (0.0, 0.4, 210, 65, "square", 0.3, 0.004)]),
    "combo": (0.4, _arp(["E5", "G5", "C6"], 0.06, 0.16, "square", 0.3)),
    "boss": (1.0, [(0.0, 0.9, 98, 82, "saw", 0.5, 0.05), (0.0, 0.9, 147, 123, "square", 0.25, 0.05), (0.45, 0.4, 0, 0, "rumble", 0.5, 0.01)]),
    "gold": (0.6, _arp(["E5", "A5", "C6", "E6"], 0.07, 0.25, "sine", 0.4)),
    "gameover": (1.1, _arp(["G4", "E4", "C4"], 0.28, 0.5, "tri", 0.55)),
    "buy": (0.6, [(0.0, 0.06, 988, 988, "square", 0.25, 0.002)] + _arp(["C6", "E6", "G6"], 0.05, 0.2, "sine", 0.35)),
    "error": (0.3, [(0.0, 0.1, 160, 160, "square", 0.35, 0.003), (0.14, 0.12, 130, 130, "square", 0.35, 0.003)]),
    "hourglass": (0.9, [(0.0, 0.8, 260, 1000, "sine", 0.4, 0.05), (0.0, 0.7, 0, 0, "noise", 0.1, 0.2)]),
    "shield": (0.5, [(0.0, 0.4, 900, 300, "tri", 0.5, 0.003), (0.0, 0.3, 0, 0, "noise", 0.2, 0.003)]),
}


def _render_sound(total: float, layers: list) -> bytes:
    n = max(1, int(total * SAMPLE_RATE))
    buf = [0.0] * n
    rng = random.Random(11)
    for t0, dur, f0, f1, shape, vol, attack in layers:
        start = int(t0 * SAMPLE_RATE)
        count = max(1, int(dur * SAMPLE_RATE))
        phase = 0.0
        low = 0.0
        att = max(1.0, attack * SAMPLE_RATE)
        for i in range(count):
            idx = start + i
            if idx >= n:
                break
            p = i / count
            phase += (f0 + (f1 - f0) * p) / SAMPLE_RATE
            ph = phase % 1.0
            if shape == "sine":
                s = math.sin(ph * math.tau)
            elif shape == "square":
                s = 0.6 if ph < 0.5 else -0.6
            elif shape == "tri":
                s = 4.0 * abs(ph - 0.5) - 1.0
            elif shape == "saw":
                s = (2.0 * ph - 1.0) * 0.7
            elif shape == "rumble":
                low += (rng.uniform(-1, 1) - low) * 0.07
                s = low * 3.0
            else:
                low += (rng.uniform(-1, 1) - low) * 0.45
                s = low * 1.6
            env = min(1.0, i / att) * (1.0 - p) ** 2
            buf[idx] += s * vol * env
    peak = max(1e-6, max(abs(v) for v in buf))
    gain = 0.85 / peak if peak > 0.85 else 1.0
    return b"".join(struct.pack("<h", int(clamp(v * gain, -1.0, 1.0) * 32767)) for v in buf)


class SfxManager:
    def __init__(self) -> None:
        self.sounds: dict[str, arcade.Sound] = {}
        self.volume = 0.8
        self.clock = 0.0
        self._last: dict[str, float] = {}
        self._tmp = None

    def build(self) -> None:
        try:
            self._tmp = tempfile.TemporaryDirectory(prefix="sdd_sfx_")
            root = Path(self._tmp.name)
        except Exception:
            return
        for name, (total, layers) in SFX_DEFS.items():
            try:
                path = root / f"{name}.wav"
                with wave.open(str(path), "wb") as wf:
                    wf.setnchannels(1)
                    wf.setsampwidth(2)
                    wf.setframerate(SAMPLE_RATE)
                    wf.writeframes(_render_sound(total, layers))
                self.sounds[name] = arcade.Sound(str(path), streaming=False)
            except Exception as exc:
                print(f"[sfx] {name}: {exc}")

    def tick(self, dt: float) -> None:
        self.clock += dt

    def play(self, name: str, volume: float = 1.0, speed: float = 1.0, gap: float = 0.03) -> None:
        sound = self.sounds.get(name)
        vol = self.volume * volume
        if sound is None or vol <= 0.01:
            return
        if self.clock - self._last.get(name, -9.0) < gap:
            return
        self._last[name] = self.clock
        try:
            sound.play(volume=clamp(vol, 0.0, 1.0), speed=speed)
        except Exception:
            pass

    def close(self) -> None:
        try:
            if self._tmp is not None:
                self._tmp.cleanup()
        except Exception:
            pass
