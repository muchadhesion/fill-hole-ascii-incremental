"""Play a script on terminal/game.py and print every frame, for parity.test.ts.

Reads {"seed": n, "ticks": n, "steps": {tick: [step, ...]}} on stdin. Prints
one line per tick: the glyph of every cell, then a character for every cell's
colour and bold. game.py itself is not edited: its random number generator is
swapped from here for one TypeScript can repeat.
"""

import curses
import json
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "terminal"))
import game  # noqa: E402


def mulberry32(a):
    """The same generator as in parity.test.ts."""
    mask = 0xFFFFFFFF

    def rand():
        nonlocal a
        a = (a + 0x6D2B79F5) & mask
        t = ((a ^ (a >> 15)) * (a | 1)) & mask
        t ^= (t + (((t ^ (t >> 7)) * (t | 61)) & mask)) & mask
        return ((t ^ (t >> 14)) & mask) / 2**32

    return rand


class SharedRandom:
    """Stands in for random.Random; must match web/src/rng.ts."""

    def __init__(self, seed):
        self.random = mulberry32(seed)

    def uniform(self, a, b):
        return a + (b - a) * self.random()

    def randint(self, a, b):
        return a + int(self.random() * (b - a + 1))

    def choice(self, items):
        return items[int(self.random() * len(items))]


KEYS = {"ArrowUp": curses.KEY_UP, "ArrowDown": curses.KEY_DOWN, "Enter": 10, "Escape": 27}


def apply(g, step):
    if "key" in step:
        g.handle_key(KEYS.get(step["key"]) or ord(step["key"]))
    elif "speed" in step:
        g.speed = step["speed"]
    else:
        for side in g.sides:
            side.coins += step["coins"]
            side.diamonds += step["diamonds"]


def main():
    script = json.load(sys.stdin)
    game.random.Random = SharedRandom
    g = game.Game(128, 36, script["seed"])
    sys.stdout.reconfigure(encoding="utf-8")
    for tick in range(1, script["ticks"] + 1):
        for step in script["steps"].get(str(tick), []):
            apply(g, step)
        g.tick()
        cells = [c for row in g.render().cells for c in row]
        print("".join(c[0] for c in cells)
              + "".join(chr(48 + 2 * color + bool(bold)) for _, color, bold in cells))


main()
