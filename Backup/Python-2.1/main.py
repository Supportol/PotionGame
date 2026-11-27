from __future__ import annotations
import sys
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
