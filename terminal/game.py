#!/usr/bin/env python3
"""
Fill the Hole - a tiny side-on terminal incremental.

Two sides race to fill one hole. On each side of it guys break stones off a
rock (green on the left, blue on the right), pile them up, carry them to the
hole and throw them in. Every stone a side lands in the hole earns that side
1 coin (c). When the hole is full, each side earns a diamond (◆), the side
that placed more stones in it wins a coin bonus and one more diamond, and a
bigger hole appears. Coins build up in real time: each side spends its own in
its own shop on houses (each lets it have one more guy) and extra guys.
Diamonds are the meta currency: each side spends them whenever it likes in its
skills panel on power-ups. One player runs both sides for now.

Run:        python3 game.py
Headless:   python3 game.py --demo 3000     (simulate N ticks, print last frame)
Sprites:    python3 game.py --sprites       (print every guy frame, both facings)
Fast:       python3 game.py --speed 8       (start with the sim sped up, for testing)
Keys:       green (left)                 blue (right)
            z      open/close its shop   m        open/close its shop
            x      open/close skills     n        open/close skills
            1-4    buy a skill           6-9      buy a skill
            1-2    buy in its shop       6-7      buy in its shop
            w / s  move the selection    ↑/↓ i/k  move the selection
            e      confirm (or space)    Enter    confirm
            Esc closes every panel, q quits
            + / - (or ] / [) change sim speed, 0 resets to 1x (debug)
"""

import argparse
import curses
import random
import time

FPS = 5
TICK = 1.0 / FPS
# Debug sim-speed multipliers (wall-clock only; FPS stays the game's time unit)
SPEEDS = [0.5, 1, 2, 4, 8, 16, 32]
MAX_CATCHUP = 64            # most ticks simulated between two redraws
GRAVITY = 0.6  # cells / tick^2
PILE_ROWS = 4               # guys stop mining at about this average pile height

# colour slots
(C_DEFAULT, C_DIRT, C_DUST, C_UI, C_TITLE, C_GRASS, C_CLOUD, C_SPARK, C_DIM,
 C_HINT, C_WARN) = range(11)

# Side colour themes, (256-colour, 8-colour fallback). Everything a side owns
# is drawn in its theme: the rock, its stones (pile, flying, carried and in
# the hole), its guys and its shop / skills panels.
SIDE_THEMES = [
    {"name": "Green", "rock": (65, "GREEN"), "stone": (114, "GREEN"), "guy": (46, "GREEN")},
    {"name": "Blue", "rock": (67, "BLUE"), "stone": (110, "CYAN"), "guy": (45, "CYAN")},
]
_NS = len(SIDE_THEMES)
C_ROCK_S = list(range(C_WARN + 1, C_WARN + 1 + _NS))
C_STONE_S = [c + _NS for c in C_ROCK_S]
C_GUY_S = [c + _NS for c in C_STONE_S]
C_HILITE_S = [c + _NS for c in C_GUY_S]     # black on the side colour: selected row


def _keys(*items):
    """Key codes from strings (each character) and curses key constants."""
    out = set()
    for it in items:
        out.update(map(ord, it) if isinstance(it, str) else [it])
    return out


# Per-side controls. One player drives both sides for now; each side's keys
# are kept apart (and away from the global q / Esc / speed keys) so the sides
# can later go to different players. `pick` keys choose a row directly (skills
# panel: all four, shop: the first two). `label` is what the on-screen hints show.
KEYMAPS = [
    {"shop": _keys("zZ"), "skills": _keys("xX"), "up": _keys("wW"), "down": _keys("sS"),
     "confirm": _keys("eE "), "pick": [ord(c) for c in "1234"],
     "label": {"shop": "z", "skills": "x", "move": "w/s", "confirm": "e"}},
    {"shop": _keys("mM"), "skills": _keys("nN"), "up": _keys("iI", curses.KEY_UP),
     "down": _keys("kK", curses.KEY_DOWN),
     "confirm": _keys(curses.KEY_ENTER, 10, 13), "pick": [ord(c) for c in "6789"],
     "label": {"shop": "m", "skills": "n", "move": "↑/↓", "confirm": "Enter"}},
]
KEY_ESC = 27


def key_action(keymap, key):
    """(action, row) for `key` in one side's keymap, or None if it isn't one
    of that side's keys. Row is set only for "pick"."""
    for act in ("shop", "skills", "up", "down", "confirm"):
        if key in keymap[act]:
            return act, None
    if key in keymap["pick"]:
        return "pick", keymap["pick"].index(key)
    return None


def pick_hint(keymap, n):
    """'1-4'-style label for a side's first n pick keys."""
    p = [chr(k) for k in keymap["pick"][:n]]
    return p[0] if n == 1 else f"{p[0]}-{p[-1]}"


BRAILLE_DUST = "⠁⠂⠄⠈⠐⠠⡀⢀⠃⠘⠤⣀⠑⠊"
BRAILLE_SPARK = "⠁⠈⠂⠐⠄⠠⡀⢀⣿⠿⢾"
STONE_GLYPHS = "▆▇▅"

# --------------------------------------------------------------------------
# Sprites. All defined facing right; the "body" column is index 1.
# --------------------------------------------------------------------------
_MIRROR = str.maketrans("╱╲┐┌╮╭┓┏┘└╯╰▗▖▟▙▐▌▘▝╸╺", "╲╱┌┐╭╮┏┓└┘╰╯▖▗▙▟▌▐▝▘╺╸")

# Guy frames are pixel art: 4 rows x 6 px, encoded 2x2 px per cell into
# quadrant blocks, so the sprite is 3 cells wide and 2 rows high. Pixel rows:
#   0 hands / carried load   1 head   2 torso + arms   3 legs
# Overlays are extra glyphs (the pick) at (cell dx, row dy) from the sprite's
# top-left; they may sit outside the 3x2 box. Guys differ only by palette.
GUY_FRAMES = {
    "idle":    (["......", "..##..", ".####.", ".#..#."], {}),
    "walk0":   (["......", "..##..", ".####.", "#....#"], {}),
    "walk1":   (["......", "..##..", ".####.", "..##.."], {}),
    "carry0":  ([".#..#.", ".####.", "..##..", "#....#"], {}),
    "carry1":  ([".#..#.", ".####.", "..##..", "..##.."], {}),
    "raised":  (["##....", ".###..", "..##..", ".#..#."], {(-1, -1): "┏", (0, -1): "╸"}),
    "struck":  (["......", "..####", "..##..", ".#..#."], {(3, 0): "━", (4, 0): "┓", (4, 1): "┃"}),
    "crouch":  (["......", "......", "..##..", ".####."], {}),
    "windup":  (["##....", "..##..", "..##..", ".#..#."], {}),
    "release": (["......", "..##..", "..####", ".#..#."], {}),
    "cheer":   (["#....#", ".####.", "..##..", ".#..#."], {}),
}
GUY_W = 3       # cells
GUY_BODY = 1    # body column within the sprite

_QUAD = {(0, 0, 0, 0): " ", (1, 0, 0, 0): "▘", (0, 1, 0, 0): "▝", (0, 0, 1, 0): "▖",
         (0, 0, 0, 1): "▗", (1, 1, 0, 0): "▀", (0, 0, 1, 1): "▄", (1, 0, 1, 0): "▌",
         (0, 1, 0, 1): "▐", (1, 0, 0, 1): "▚", (0, 1, 1, 0): "▞", (1, 1, 1, 0): "▛",
         (1, 1, 0, 1): "▜", (1, 0, 1, 1): "▙", (0, 1, 1, 1): "▟", (1, 1, 1, 1): "█"}


def quad_encode(rows):
    """Pixel rows ('#' set) -> text lines, 2x2 pixels per quadrant-block cell."""
    w = max(len(r) for r in rows)
    w += w % 2
    rows = [r.ljust(w, ".") for r in rows]
    if len(rows) % 2:
        rows.append("." * w)
    px = lambda y, x: int(rows[y][x] == "#")
    return ["".join(_QUAD[(px(y, x), px(y, x + 1), px(y + 1, x), px(y + 1, x + 1))]
                    for x in range(0, w, 2))
            for y in range(0, len(rows), 2)]


def _build_guy_sprites():
    """(frame, facing) -> (lines, overlays). Facing left flips the pixels."""
    out = {}
    for name, (rows, over) in GUY_FRAMES.items():
        out[(name, 1)] = (quad_encode(rows), dict(over))
        out[(name, -1)] = (quad_encode([r[::-1] for r in rows]),
                           {(GUY_W - 1 - dx, dy): ch.translate(_MIRROR)
                            for (dx, dy), ch in over.items()})
    return out


GUY_SPRITES = _build_guy_sprites()


def mirrored(lines):
    w = max(len(l) for l in lines)
    return [l.ljust(w)[::-1].translate(_MIRROR) for l in lines]


ROCK_TEMPLATE = [
    "  ▗▄▄▄▖  ",
    " ▟█▓▓██▙ ",
    "▐█▓▒▓▓██▌",
    "█████▓███",
]
ROCK_CRACKS = [(3, 1), (4, 2), (2, 2), (6, 3), (5, 1), (6, 2)]

# A house: roof rows in dirt colour, then the wall (the gap is the door).
HOUSE_ROOF = [" ▄█▄ ", "▟███▙"]
HOUSE_WALL = ["▐█ █▌"]
HOUSE_W = 5
HILL_H = 6                  # rows the background hill rises above the ground

CLOUD_SHAPES = [
    ["  ▗▄▄▖   ", "▗▟████▙▄▖"],
    [" ▗▄▖ ", "▟███▙"],
    ["   ▗▄▄▄▖  ", "▗▄▟█████▙▖"],
]


# --------------------------------------------------------------------------
# Screen buffer (so the simulation can be rendered with or without curses)
# --------------------------------------------------------------------------
class Buffer:
    def __init__(self, w, h):
        self.w, self.h = w, h
        self.cells = [[(" ", C_DEFAULT, False) for _ in range(w)] for _ in range(h)]

    def put(self, x, y, ch, color=C_DEFAULT, bold=False):
        x, y = int(round(x)), int(round(y))
        if 0 <= x < self.w and 0 <= y < self.h:
            self.cells[y][x] = (ch, color, bold)

    def text(self, x, y, s, color=C_DEFAULT, bold=False):
        for i, ch in enumerate(s):
            self.put(x + i, y, ch, color, bold)

    def sprite(self, x, y, lines, color=C_DEFAULT, bold=False):
        """Draw lines with spaces treated as transparent."""
        for dy, line in enumerate(lines):
            for dx, ch in enumerate(line):
                if ch != " ":
                    self.put(x + dx, y + dy, ch, color, bold)

    def lines(self):
        return ["".join(c[0] for c in row).rstrip() for row in self.cells]


# --------------------------------------------------------------------------
# Stacks of stones (the pile beside the rock, and the hole)
# --------------------------------------------------------------------------
class Stack:
    """Columns of stones. base_row is the screen row the first stone sits in;
    each stone stacks one row higher. `tol` is how steep a slope may be before
    a stone rolls off (1 = sandpile, 0 = levels out flat). Each column holds
    (glyph, side index) pairs, so every stone keeps its side's colour."""

    def __init__(self, x0, x1, base_row, max_h=None, tol=1):
        self.x0, self.x1 = x0, x1
        self.base_row = base_row
        self.max_h = max_h
        self.tol = tol
        self.cols = {x: [] for x in range(x0, x1 + 1)}

    def contains(self, x):
        return x in self.cols

    def height(self, x):
        return len(self.cols[x])

    def total(self):
        return sum(len(c) for c in self.cols.values())

    @property
    def width(self):
        return self.x1 - self.x0 + 1

    def capacity(self):
        return None if self.max_h is None else self.width * self.max_h

    def top_row(self, x):
        """Row a newly landed stone at column x would occupy."""
        return self.base_row - self.height(x)

    def add(self, x, glyph):
        self.cols[x].append(glyph)

    def pop(self, x):
        return self.cols[x].pop()

    def roll_step(self, x, rng):
        """Where a stone resting on column x rolls next, or None if stable."""
        h = self.height(x)
        if self.max_h is not None and h >= self.max_h:
            open_cols = [c for c in self.cols if self.height(c) < self.max_h]
            if not open_cols:
                return None
            t = min(open_cols, key=lambda c: abs(c - x))
            return x + (1 if t > x else -1)
        cands = [n for n in (x - 1, x + 1)
                 if self.contains(n) and self.height(n) < h - self.tol]
        if not cands:
            return None
        low = min(self.height(n) for n in cands)
        return rng.choice([n for n in cands if self.height(n) == low])


# --------------------------------------------------------------------------
# Entities
# --------------------------------------------------------------------------
class Stone:
    def __init__(self, x, y, vx, vy, ticks, tx, stack, glyph, side):
        self.x, self.y, self.vx, self.vy = x, y, vx, vy
        self.t, self.T, self.tx = 0, ticks, tx
        self.stack = stack          # the Stack it lands in (a pile or the hole)
        self.glyph = glyph
        self.side = side            # whose stone it is (colour, coin credit)
        self.state = "fly"          # fly -> roll -> (committed to a stack)


class Particle:
    def __init__(self, x, y, vx, vy, life, ch, color, gravity=0.15):
        self.x, self.y, self.vx, self.vy = x, y, vx, vy
        self.life, self.ch, self.color, self.g = life, ch, color, gravity


class Guy:
    def __init__(self, side, x, slot=0):
        self.side = side            # the side he works for (and is coloured as)
        self.x = x
        self.slot = slot            # which work/throw spot on his side he uses
        self.facing = side.face_rock
        self.state = "to_rock"
        self.pose = "idle"
        self.carrying = []
        self.walk_acc = 0.0
        self.swing_acc = 0.0
        self.steps = 0
        self.crouch = 0
        self.throw_phase = 0

    @property
    def color(self):
        return self.side.guy_color


UPGRADES = ["speed", "strength", "legs", "carry"]
DIAMONDS_PER_HOLE = 1       # each side, for every filled hole
DIAMONDS_WIN_BONUS = 1      # extra for the side that placed more stones in it
SHOP_ITEMS = ["house", "guy"]


class Side:
    """One competing side of the hole: a rock, the spot its guys mine from,
    the pile the broken stones land in, and everything the side owns: its
    skills (power-ups), coins, diamonds, houses, guys and its shop / skills panels.
    `out` points away from the hole: -1 is the left side, +1 the right."""

    ROCK_W = len(ROCK_TEMPLATE[0])

    def __init__(self, idx, out, rock_x, work_x, pile):
        self.idx = idx                           # index into SIDE_THEMES / KEYMAPS
        self.name = SIDE_THEMES[idx]["name"]
        self.keys = KEYMAPS[idx]
        self.rock_color, self.stone_color = C_ROCK_S[idx], C_STONE_S[idx]
        self.guy_color, self.hilite_color = C_GUY_S[idx], C_HILITE_S[idx]

        self.out = out
        self.rock_x = rock_x                     # leftmost column of the rock
        # the rock column facing the hole
        self.rock_inner = rock_x + self.ROCK_W - 1 if out < 0 else rock_x
        self.work_x = work_x                     # guy's body column when mining
        self.pile = pile
        self.rock_damage = 0
        self.rock_flash = 0
        self.face_rock = out
        self.face_hole = -out
        # rock stones land in the pile columns nearest the rock
        self.near_cols = sorted(pile.cols, key=lambda c: abs(c - self.rock_inner))[:7]

        # skills (raised by power-ups bought with diamonds)
        self.hit_speed = 0.25       # hits per tick
        self.hits_per_stone = 3
        self.stones_per_break = 1
        self.walk_speed = 1.0       # cells per tick
        self.carry = 1
        self.levels = {k: 0 for k in UPGRADES}

        # economy
        self.coins = 0              # 1 per stone this side lands in the hole
        self.diamonds = 0           # meta currency: earned per filled hole, buys skills
        self.houses = 0             # each lets the side have one more guy
        self.guys = []
        self.placed_total = 0       # stones this side has landed in any hole
        self.placed_hole = 0        # ... in the current hole

        # UI: this side's shop and skills panels (at most one open at a time)
        self.shop_open = False
        self.shop_sel = 0
        self.skills_open = False
        self.skills_sel = 0

    def throw_x(self, hole):
        """Guy's body column when throwing into `hole` from this side."""
        return hole.x0 - 2 if self.out < 0 else hole.x1 + 2

    def rock_contains(self, x):
        return self.rock_x <= x < self.rock_x + self.ROCK_W

    def mirror(self, W, idx):
        """A fresh side (default skills, no coins) laid out as this one
        reflected about the screen centre."""
        m = lambda x: W - 1 - x
        p = self.pile
        pile = Stack(m(p.x1), m(p.x0), p.base_row, max_h=p.max_h, tol=p.tol)
        return Side(idx, -self.out, m(self.rock_x) - (self.ROCK_W - 1), m(self.work_x), pile)

    # ---------------- skills --------------------------------------------
    def upgrade_options(self):
        """[(key, name, 'now→next')], compact enough for a half-screen panel."""
        if self.hits_per_stone > 1:
            strength = f"{self.hits_per_stone}→{self.hits_per_stone - 1} hits/stone"
        else:
            strength = f"{self.stones_per_break}→{self.stones_per_break + 1}/break"
        hit = self.hit_speed * FPS
        hit_next = min(2.0, self.hit_speed + 0.15) * FPS
        legs = self.walk_speed * FPS
        return [
            ("speed", "Hit speed", f"{hit:.2f}→{hit_next:.2f}/s"),
            ("strength", "Strength", strength),
            ("legs", "Legs", f"{legs:.1f}→{legs + 0.5 * FPS:.1f}/s"),
            ("carry", "Carry", f"{self.carry}→{self.carry + 1} stones"),
        ]

    def skill_maxed(self, key):
        """True if skill `key` can't go any higher (hit speed is capped)."""
        return key == "speed" and self.hit_speed >= 2.0

    def skill_cost(self, key):
        """Diamonds the next level of skill `key` costs: its level + 1."""
        return self.levels[key] + 1

    def apply_upgrade(self, key):
        self.levels[key] += 1
        if key == "speed":
            self.hit_speed = min(2.0, self.hit_speed + 0.15)
        elif key == "strength":
            if self.hits_per_stone > 1:
                self.hits_per_stone -= 1
            else:
                self.stones_per_break += 1
        elif key == "legs":
            self.walk_speed += 0.5
        elif key == "carry":
            self.carry += 1

    # ---------------- shop ----------------------------------------------
    def house_cost(self):
        return round(25 * 1.5 ** self.houses)

    def guy_cost(self):
        return round(50 * 2 ** (len(self.guys) - 1))

    def guy_cap(self):
        """The first guy needs no house; each house adds room for one more."""
        return 1 + self.houses

    def shop_options(self):
        """[(key, name, cost, available, note)]"""
        house, guy = self.house_cost(), self.guy_cost()
        if len(self.guys) >= self.guy_cap():
            guy_ok, guy_note = False, "no house"
        elif self.coins < guy:
            guy_ok, guy_note = False, "no coins"
        else:
            guy_ok, guy_note = True, f"guys {len(self.guys)}/{self.guy_cap()}"
        house_ok = self.coins >= house
        return [
            ("house", "Build a house", house, house_ok,
             f"houses {self.houses}" if house_ok else "no coins"),
            ("guy", "Buy a guy", guy, guy_ok, guy_note),
        ]


STATUS_TEXT = {
    "to_rock": "walking to the rock",
    "swing": "breaking stones",
    "collect": "picking up stones",
    "to_hole": "carrying stones",
    "throw": "throwing stones",
    "rest": "taking a breather",
    "cheer": "celebrating!",
}


# --------------------------------------------------------------------------
# Game
# --------------------------------------------------------------------------
class Game:
    def __init__(self, W, H, seed=None):
        self.W, self.H = W, H
        self.rng = random.Random(seed)
        self.tick_count = 0
        self.speed = 1              # debug sim-speed multiplier (display only)

        # layout
        self.ground_y = max(14, H - 10)
        self.max_depth = max(2, H - self.ground_y - 3)
        # Left side is laid out from the screen edge inwards, the right side is
        # its mirror image, and the hole sits centred between them. The widest
        # hole still leaves each pile 8 columns plus a 4-column gap.
        rock_x = 2
        work_x = rock_x + Side.ROCK_W - 1 + 4
        pile_x0 = work_x + 3
        self.max_width = max(3, W - 2 * (pile_x0 + 11))
        pile_x1 = (W - self.max_width) // 2 - 4
        green = Side(0, -1, rock_x, work_x,
                     Stack(pile_x0, pile_x1, self.ground_y - 1, tol=1))
        self.sides = [green, green.mirror(W, 1)]

        # the shared hole both sides race to fill
        self.holes_filled = 0
        self.hole_w, self.hole_d = 3, 2
        self.new_hole()
        self.result = None          # (winner or None for a draw, coin bonus, {side idx: ◆})

        self.stones = []
        self.particles = []
        self.clouds = [
            [self.rng.uniform(0, W), self.rng.randint(5, max(5, self.ground_y - 7)),
             self.rng.choice(CLOUD_SHAPES), self.rng.uniform(0.04, 0.1)]
            for _ in range(3)
        ]

        self.phase = "play"         # play -> celebrate -> play
        self.timer = 0

        for side in self.sides:     # each side starts with one guy
            self.add_guy(side)

    # ---------------- helpers -------------------------------------------
    @property
    def guys(self):
        return [g for side in self.sides for g in side.guys]

    @property
    def total_stones(self):
        return sum(side.placed_total for side in self.sides)

    def other(self, side):
        return self.sides[1 - side.idx]

    def add_guy(self, side):
        side.guys.append(Guy(side, side.throw_x(self.hole), slot=len(side.guys)))

    def new_hole(self):
        x0 = (self.W - self.hole_w) // 2          # centred; grows both ways
        self.hole = Stack(x0, x0 + self.hole_w - 1,
                          self.ground_y + self.hole_d - 1, max_h=self.hole_d, tol=0)
        self.hole_pending = {x: 0 for x in self.hole.cols}

    def inflight(self, stack):
        """Stones flying or rolling towards `stack`."""
        return sum(1 for s in self.stones if s.stack is stack)

    def need(self):
        """Stones still required for the hole beyond what's already on the way
        (from either side: they race for the same stones)."""
        return (self.hole.capacity() - self.hole.total() - self.inflight(self.hole)
                - sum(len(g.carrying) for g in self.guys))

    def foot_row(self, x):
        for side in self.sides:
            if side.pile.contains(x):
                return side.pile.top_row(x)
        return self.ground_y - 1

    def launch(self, sx, sy, tx, ty, T, stack, side):
        vx = (tx - sx) / T
        vy = (ty - sy - GRAVITY * T * (T + 1) / 2) / T
        self.stones.append(Stone(sx, sy, vx, vy, T, tx, stack,
                                 self.rng.choice(STONE_GLYPHS), side))

    def dust(self, x, y, n=4, spread=0.8, color=C_DUST):
        for _ in range(n):
            self.particles.append(Particle(
                x, y, self.rng.uniform(-spread, spread), self.rng.uniform(-0.8, -0.1),
                self.rng.randint(2, 4), self.rng.choice(BRAILLE_DUST), color))

    # ---------------- holes and diamonds --------------------------------
    def finish_hole(self):
        """The hole is full: the side that placed more stones in it wins a
        bonus of half its capacity in coins (none on a draw)."""
        best = max(side.placed_hole for side in self.sides)
        top = [side for side in self.sides if side.placed_hole == best]
        winner = top[0] if len(top) == 1 else None
        bonus = self.hole.capacity() // 2 if winner else 0
        if winner:
            winner.coins += bonus
        gems = {}
        for side in self.sides:
            gems[side.idx] = DIAMONDS_PER_HOLE + (DIAMONDS_WIN_BONUS if side is winner else 0)
            side.diamonds += gems[side.idx]
            for _ in range(gems[side.idx]):
                self.particles.append(Particle(
                    self.rng.uniform(self.hole.x0, self.hole.x1 + 1), self.ground_y - 1,
                    side.out * self.rng.uniform(0.2, 0.5), self.rng.uniform(-1.0, -0.6),
                    self.rng.randint(6, 9), "◆", side.guy_color, gravity=0.05))
        self.result = (winner, bonus, gems)
        self.phase = "celebrate"
        self.timer = 3 * FPS
        for g in self.guys:
            g.state = "cheer"

    def next_hole(self):
        """Next hole is bigger: alternately wider / deeper."""
        self.holes_filled += 1
        wider = self.holes_filled % 2 == 1
        if wider and self.hole_w < self.max_width:
            self.hole_w += 1
        elif self.hole_d < self.max_depth:
            self.hole_d += 1
        elif self.hole_w < self.max_width:
            self.hole_w += 1
        self.new_hole()
        for side in self.sides:
            side.placed_hole = 0
        for g in self.guys:
            g.state = "rest"
        self.phase = "play"

    # ---------------- shop ----------------------------------------------
    def buy(self, side, key):
        """Spend `side`'s coins on a shop item for that side. Returns True if
        it was bought."""
        opt = next(o for o in side.shop_options() if o[0] == key)
        if not opt[3]:
            return False
        side.coins -= opt[2]
        if key == "house":
            side.houses += 1
        else:
            self.add_guy(side)
        return True

    def buy_skill(self, side, key):
        """Spend `side`'s diamonds on the next level of skill `key`. Returns
        True if it was bought."""
        cost = side.skill_cost(key)
        if side.diamonds < cost or side.skill_maxed(key):
            return False
        side.diamonds -= cost
        side.apply_upgrade(key)
        return True

    # ---------------- simulation ----------------------------------------
    def tick(self):
        self.tick_count += 1
        self.update_clouds()
        self.update_particles()
        if self.phase == "play":
            for g in self.guys:
                self.update_guy(g)
            self.update_stones()
            for side in self.sides:
                if side.rock_flash:
                    side.rock_flash -= 1
            if self.hole.total() >= self.hole.capacity() and not self.inflight(self.hole):
                self.finish_hole()
        elif self.phase == "celebrate":
            for g in self.guys:
                g.pose = "cheer" if (self.tick_count + g.slot) % 2 else "idle"
            for _ in range(3):
                x = self.rng.uniform(self.hole.x0, self.hole.x1 + 1)
                self.particles.append(Particle(
                    x, self.ground_y - 1, self.rng.uniform(-0.3, 0.3),
                    self.rng.uniform(-1.2, -0.6), self.rng.randint(3, 6),
                    self.rng.choice(BRAILLE_SPARK), C_SPARK, gravity=0.05))
            self.timer -= 1
            if self.timer <= 0:
                self.next_hole()

    def update_clouds(self):
        for c in self.clouds:
            c[0] -= c[3]
            if c[0] < -len(c[2][1]):
                c[0] = self.W + self.rng.randint(0, 10)

    def update_particles(self):
        alive = []
        for p in self.particles:
            p.x += p.vx
            p.y += p.vy
            p.vy += p.g
            p.life -= 1
            if p.life > 0:
                alive.append(p)
        self.particles = alive

    def update_stones(self):
        for s in list(self.stones):
            stack = s.stack
            if s.state == "fly":
                s.t += 1
                s.vy += GRAVITY
                s.x += s.vx
                s.y += s.vy
                if s.t >= s.T:
                    s.x, s.y = s.tx, stack.top_row(s.tx)
                    s.state = "roll"
                    if stack is self.hole:
                        self.hole_pending[s.tx] -= 1
                    self.dust(s.x, s.y, n=2, spread=0.6)
            else:
                x = int(s.x)
                n = stack.roll_step(x, self.rng)
                if n is None:
                    stack.add(x, (s.glyph, s.side.idx))
                    self.stones.remove(s)
                    if stack is self.hole:
                        s.side.placed_total += 1
                        s.side.placed_hole += 1
                        s.side.coins += 1
                        self.particles.append(Particle(
                            x, self.ground_y - 1, 0, -0.5, 4, "c", s.side.guy_color,
                            gravity=0.05))
                else:
                    s.x, s.y = n, stack.top_row(n)

    # Extra guys stand a little to either side of their side's first one:
    # mining spots alternate 0, +1, -1, +2, -2 (towards / away from the hole),
    # throwing spots step back from the hole edge.
    SLOT_DX = [0, 1, -1, 2, -2]

    def work_spot(self, side, g):
        """Guy g's body column when mining `side`'s rock."""
        x = side.work_x - side.out * self.SLOT_DX[g.slot % len(self.SLOT_DX)]
        # keep the guy between the rock (pick in reach) and the pile
        d = max(3, min(6, (x - side.rock_inner) * -side.out))
        return side.rock_inner - side.out * d

    def throw_spot(self, side, g):
        """Guy g's body column when throwing into the hole from `side`."""
        return side.throw_x(self.hole) + side.out * min(g.slot, 3)

    def walk_to(self, g, target, carrying=False):
        if g.x != target:
            g.facing = 1 if target > g.x else -1
        g.walk_acc += g.side.walk_speed
        while g.walk_acc >= 1 and g.x != target:
            g.x += 1 if target > g.x else -1
            g.walk_acc -= 1
            g.steps += 1
        prefix = "carry" if carrying else "walk"
        g.pose = f"{prefix}{g.steps % 2}"
        if g.x == target:
            g.walk_acc = 0.0
            return True
        return False

    def hit_rock(self, side):
        side.rock_damage += 1
        side.rock_flash = 1
        self.dust(side.rock_inner - side.out, self.ground_y - 2, n=4)
        if side.rock_damage >= side.hits_per_stone:
            side.rock_damage = 0
            sx = side.rock_inner + side.out
            for _ in range(side.stones_per_break):
                tx = self.rng.choice(side.near_cols)
                self.launch(sx, self.ground_y - 4, tx, side.pile.top_row(tx),
                            self.rng.randint(4, 6), side.pile, side)
            self.dust(sx, self.ground_y - 4, n=5, spread=1.0)

    def should_collect(self, g):
        n = self.need()
        return n > 0 and g.side.pile.total() >= min(g.side.carry, n)

    def nearest_pile_column(self, g, side):
        cols = [c for c in side.pile.cols if side.pile.height(c) > 0]
        if not cols:
            return None
        return min(cols, key=lambda c: (abs(c - g.x), -c))

    def next_after_throw(self, g):
        if self.need() <= 0:
            g.state = "rest"
        elif self.should_collect(g):
            g.state = "collect"
        else:
            g.state = "to_rock"

    def update_guy(self, g):
        st = g.state
        side = g.side

        if st == "to_rock":
            if self.walk_to(g, self.work_spot(side, g), carrying=bool(g.carrying)):
                g.state = "swing"
                g.facing = side.face_rock
                g.pose = "idle"

        elif st == "swing":
            g.facing = side.face_rock
            if self.should_collect(g):
                g.state = "collect"
                return
            # stop mining once the pile (plus stones still flying to it) covers
            # what the hole needs, or is as big as fits on screen: with several
            # guys on one rock it would otherwise grow without bound
            target = min(self.need(), side.pile.width * PILE_ROWS)
            if side.pile.total() + self.inflight(side.pile) >= target:
                g.state = "rest"
                return
            g.pose = "raised"
            g.swing_acc += side.hit_speed
            while g.swing_acc >= 1:
                g.swing_acc -= 1
                self.hit_rock(side)
                g.pose = "struck"

        elif st == "collect":
            if not (len(g.carrying) < side.carry and self.need() > 0 and side.pile.total() > 0):
                g.crouch = 0
                g.state = "to_hole" if g.carrying else "to_rock"
                return
            target = self.nearest_pile_column(g, side)
            if g.x != target:
                self.walk_to(g, target, carrying=bool(g.carrying))
            elif g.crouch < 1:
                g.crouch += 1
                g.pose = "crouch"
            else:
                g.carrying.append(side.pile.pop(target))
                g.crouch = 0
                g.pose = "carry0"

        elif st == "to_hole":
            if self.walk_to(g, self.throw_spot(side, g), carrying=True):
                g.state = "throw"
                g.facing = side.face_hole
                g.throw_phase = 0

        elif st == "throw":
            g.facing = side.face_hole
            if not g.carrying:
                g.pose = "idle"
                self.next_after_throw(g)
            elif g.throw_phase == 0:
                g.pose = "windup"
                g.throw_phase = 1
            else:
                g.pose = "release"
                g.throw_phase = 0
                g.carrying.pop()
                tx = min(self.hole.cols, key=lambda c: (
                    self.hole.height(c) + self.hole_pending[c], self.rng.random()))
                self.hole_pending[tx] += 1
                sx, sy = g.x + 2 * g.facing, self.foot_row(g.x) - 1
                T = max(3, round(abs(tx - sx) / 1.5))
                self.launch(sx, sy, tx, self.hole.top_row(tx), T, self.hole, side)

        elif st == "rest":
            g.pose = "idle"
            if self.need() > 0:
                g.state = "collect" if self.should_collect(g) else "to_rock"

        elif st == "cheer":
            g.pose = "cheer"

    # ---------------- input ---------------------------------------------
    def handle_key(self, key):
        """Global keys first, then the key goes to the side whose keymap
        holds it."""
        if key == KEY_ESC:
            for side in self.sides:
                side.shop_open = side.skills_open = False
            return
        for side in self.sides:
            action = key_action(side.keys, key)
            if action:
                self.handle_side_key(side, *action)
                return

    def handle_side_key(self, side, action, row=None):
        """A side's key: open / close its shop or skills panel (one at a time;
        the sim never stops), or move / buy in whichever is open."""
        if action == "shop":
            side.shop_open = not side.shop_open
            side.skills_open = False
            return
        if action == "skills":
            side.skills_open = not side.skills_open
            side.shop_open = False
            return
        if side.skills_open:
            items, sel_attr, buy = UPGRADES, "skills_sel", self.buy_skill
        elif side.shop_open:
            items, sel_attr, buy = SHOP_ITEMS, "shop_sel", self.buy
        else:
            return
        n = len(items)
        sel = getattr(side, sel_attr)
        if action == "pick" and row < n:
            setattr(side, sel_attr, row)
            buy(side, items[row])
        elif action == "up":
            setattr(side, sel_attr, (sel - 1) % n)
        elif action == "down":
            setattr(side, sel_attr, (sel + 1) % n)
        elif action == "confirm":
            buy(side, items[sel])

    # ---------------- rendering -----------------------------------------
    def render(self):
        b = Buffer(self.W, self.H)
        gy = self.ground_y

        # clouds
        for cx, cy, shape, _ in self.clouds:
            b.sprite(cx, cy, shape, C_CLOUD)

        # background hill with each side's houses (everything else in front)
        for side in self.sides:
            self.render_houses(b, side)

        # ground with hole carved out
        for y in range(gy, self.H - 1):
            depth = y - gy
            ch = "▓" if depth == 0 else ("▒" if depth < 3 else "░")
            col = C_GRASS if depth == 0 else C_DIRT
            for x in range(self.W):
                if self.hole.contains(x) and y < gy + self.hole.max_h:
                    continue
                b.put(x, y, ch, col)
        # little grass tufts
        for x in range(0, self.W, 7):
            clear = not self.hole.contains(x) and all(
                not side.pile.contains(x) and not side.rock_contains(x)
                and min(abs(x - side.work_x), abs(x - side.throw_x(self.hole))) > 2
                for side in self.sides)
            if clear:
                b.put(x, gy - 1, "⢀" if x % 2 else "⡀", C_GRASS)

        # rocks, tinted per side (the right one is the left one's mirror image)
        rock_top = gy - len(ROCK_TEMPLATE)
        for side in self.sides:
            cracks = int(len(ROCK_CRACKS) * side.rock_damage / max(1, side.hits_per_stone))
            rock_lines = [list(r) for r in ROCK_TEMPLATE]
            for i in range(cracks):
                cx, cy = ROCK_CRACKS[i]
                rock_lines[cy][cx] = "╳" if i % 2 else "░"
            lines = ["".join(r) for r in rock_lines]
            if side.out > 0:
                lines = mirrored(lines)
            b.sprite(side.rock_x, rock_top, lines,
                     C_SPARK if side.rock_flash else side.rock_color,
                     bold=bool(side.rock_flash))

        # settled stones, each in the colour of the side that broke it
        for stack in [side.pile for side in self.sides] + [self.hole]:
            for x, col in stack.cols.items():
                for i, (glyph, idx) in enumerate(col):
                    b.put(x, stack.base_row - i, glyph, C_STONE_S[idx])

        # guys (each side's first one drawn last, on top)
        for g in reversed(self.guys):
            self.render_guy(b, g)

        # flying / rolling stones
        for s in self.stones:
            b.put(s.x, s.y, "●" if s.state == "fly" else s.glyph, s.side.stone_color,
                  bold=True)

        # particles
        for p in self.particles:
            if p.y < gy or not (0 <= int(round(p.x)) < self.W):
                b.put(p.x, p.y, p.ch, p.color)

        self.render_header(b)
        self.render_footer(b)
        for side in self.sides:
            if side.skills_open:
                self.render_skills(b, side)
            elif side.shop_open:
                self.render_shop(b, side)
        return b

    def render_footer(self, b):
        """Key hints, tick count and sim speed: the longest variant that fits."""
        y = self.H - 1
        lab = [s.keys["label"] for s in self.sides]
        keys_variants = [
            " [q] quit  " + "  ".join(
                f"[{l['shop']}] {s.name.lower()} shop  [{l['skills']}] {s.name.lower()} skills"
                for s, l in zip(self.sides, lab)) + " ",
            " [q] quit  shop " + "/".join(f"[{l['shop']}]" for l in lab)
            + "  skills " + "/".join(f"[{l['skills']}]" for l in lab) + " ",
        ]
        speed = "[+/-] speed" if self.speed == 1 else f"×{self.speed:g} [+/-/0]"
        foots = [f"tick {self.tick_count} · {FPS} FPS · ", ""]
        keys, foot = next(((k, f) for f in foots for k in keys_variants
                           if 2 + len(k) + len(f) + len(speed) <= self.W),
                          (keys_variants[-1], ""))
        self.hint_text(b, 1, y, keys)
        fx = 2 + len(keys)
        b.text(fx, y, foot, C_HINT)
        if self.speed == 1:
            self.hint_text(b, fx + len(foot), y, speed)
        else:
            b.text(fx + len(foot), y, speed, C_SPARK, bold=True)

    @staticmethod
    def hint_text(b, x, y, s):
        """Footer hint text, with each [key] label drawn bold so it stands out."""
        bold = False
        for i, ch in enumerate(s):
            if ch == "[":
                bold = True
            b.put(x + i, y, ch, C_HINT, bold)
            if ch == "]":
                bold = False

    def render_houses(self, b, side):
        """A low background hill behind `side`, from the screen edge to the
        pile's inner edge, with the side's houses in a row on its flat top.
        Drawn only once the side has a house; a xN label counts houses that
        don't fit. Laid out for the left side and mirrored for the right."""
        if not side.houses:
            return
        gy, W = self.ground_y, self.W
        X = (lambda c: c) if side.out < 0 else (lambda c: W - 1 - c)
        inner = side.pile.x1 if side.out < 0 else W - 1 - side.pile.x0
        house_h = len(HOUSE_ROOF) + len(HOUSE_WALL)
        # keep the house tops below the header (rows 0-4)
        hill_h = max(1, min(HILL_H, gy - 5 - house_h))
        hill_top = gy - hill_h
        slope = "◣" if side.out < 0 else "◢"
        plateau_end = inner - hill_h          # last flat column (left frame)
        for c in range(inner + 1):
            top = hill_top + max(0, c - plateau_end)
            for y in range(top, gy):
                if y == top:            # grassy edge
                    b.put(X(c), y, slope if c > plateau_end else "▓", C_GRASS)
                else:                   # faint body, so the scene reads in front
                    b.put(X(c), y, "░", C_DIM)
        fit = max(0, (plateau_end - 1 + 2) // (HOUSE_W + 1))
        shown = min(side.houses, fit)
        top = hill_top - house_h
        for i in range(shown):
            c = 1 + i * (HOUSE_W + 1)           # leftmost column, left frame
            x = X(c) if side.out < 0 else X(c + HOUSE_W - 1)
            b.sprite(x, top, HOUSE_ROOF, C_DIRT, bold=True)
            b.sprite(x, top + len(HOUSE_ROOF), HOUSE_WALL, side.stone_color)
        if side.houses > shown:
            label = f"×{side.houses}"
            c = 1 + shown * (HOUSE_W + 1) - 1   # just past the last house
            x = X(c) if side.out < 0 else X(c + len(label) - 1)
            b.text(x, hill_top - 2, label, C_SPARK, bold=True)

    def render_guy(self, b, g):
        facing = 1 if g.facing > 0 else -1
        lines, overlays = GUY_SPRITES.get((g.pose, facing), GUY_SPRITES[("idle", facing)])
        foot = self.foot_row(g.x)
        left, top = g.x - GUY_BODY, foot - len(lines) + 1
        b.sprite(left, top, lines, g.color, bold=True)
        for (dx, dy), ch in overlays.items():
            b.put(left + dx, top + dy, ch, g.side.rock_color, bold=True)
        if g.carrying and g.pose.startswith(("carry", "crouch", "windup", "idle")):
            # load sits in the row above the sprite; on windup it swings back
            cx = g.x - facing if g.pose == "windup" else g.x
            n = len(g.carrying)
            per_row = 3
            for i in range(n):
                row, colx = divmod(i, per_row)
                width = min(per_row, n - row * per_row)
                b.put(cx - width // 2 + colx, top - 1 - row, "▪", g.side.stone_color,
                      bold=True)

    def side_stats(self, side, width):
        """One side's stats row, as long as fits in `width`."""
        s = side
        n, cap = len(s.guys), s.guy_cap()
        hit, legs = s.hit_speed * FPS, s.walk_speed * FPS
        if s.hits_per_stone > 1:
            strength, short = f"{s.hits_per_stone} hits/stone", f"{s.hits_per_stone}h"
        else:
            strength, short = f"{s.stones_per_break}/break", f"{s.stones_per_break}/b"
        d = s.diamonds
        variants = [
            f"Coins {s.coins}c │ {d}◆ │ Guys {n}/{cap} │ Hit {hit:.2f}/s │ Str {strength} │ "
            f"Legs {legs:.1f}/s │ Carry {s.carry}",
            f"{s.coins}c │ {d}◆ │ Guys {n}/{cap} │ Hit {hit:.2f} │ Str {short} │ "
            f"Legs {legs:.1f} │ Carry {s.carry}",
            f"{s.coins}c {d}◆ Guys {n}/{cap} Hit {hit:.2f} Str {short} "
            f"Legs {legs:.1f} Carry {s.carry}",
            f"{s.coins}c {d}◆ G{n}/{cap} H{hit:.2f} S{short} L{legs:.1f} C{s.carry}",
            f"{s.coins}c {d}◆ G{n}/{cap}",
        ]
        return next((v for v in variants if len(v) <= width), variants[-1][:width])

    def render_header(self, b):
        W = self.W
        b.text(0, 0, "╔" + "═" * (W - 2) + "╗", C_UI)
        b.text(3, 0, " FILL THE HOLE ", C_TITLE, bold=True)
        vs = " " + " vs ".join(s.name.upper() for s in self.sides) + " "
        b.text(W - 3 - len(vs), 0, vs, C_TITLE, bold=True)
        for y in (1, 2):
            b.put(0, y, "║", C_UI)
            b.put(W - 1, y, "║", C_UI)
        b.text(0, 3, "╚" + "═" * (W - 2) + "╝", C_UI)

        # row 1: hole progress, the bar split by what each side has placed
        cap = self.hole.capacity()
        filled = self.hole.total()
        left = f" Hole #{self.holes_filled + 1}  {self.hole_w}×{self.hole_d}  {filled:>3}/{cap:<3} "
        b.text(1, 1, left, C_DEFAULT, bold=True)
        counts = [s.placed_hole for s in self.sides]
        tail = 3 + 1 + 3 + 1 + 4             # "gg│bb  pct%"
        bar_x = 1 + len(left) + 1
        bar_w = max(10, W - bar_x - tail - 3)
        b.put(bar_x - 1, 1, "▕", C_UI)
        pos = acc = 0
        for side, c in zip(self.sides, counts):
            acc += c
            end = round(acc / cap * bar_w) if cap else 0
            for i in range(pos, end):
                b.put(bar_x + i, 1, "█", side.stone_color)
            pos = end
        for i in range(pos, bar_w):
            b.put(bar_x + i, 1, "·", C_DIM)
        b.put(bar_x + bar_w, 1, "▏", C_UI)
        x = bar_x + bar_w + 2
        b.text(x, 1, f"{counts[0]:>3}", self.sides[0].guy_color, bold=True)
        b.put(x + 3, 1, "│", C_UI)
        b.text(x + 4, 1, f"{counts[1]:<3}", self.sides[1].guy_color, bold=True)
        frac = filled / cap if cap else 0
        b.text(x + 8, 1, f"{int(frac * 100):>3}%", C_SPARK, bold=True)

        # row 2: each side's stats in its own half, in its colour
        half = (W - 2) // 2 - 1
        for side in self.sides:
            text = self.side_stats(side, half - 1)
            x = 2 if side.out < 0 else W - 2 - len(text)
            b.text(x, 2, text, side.guy_color)

        # row 4: what each side is up to, or how it did in the hole just filled
        for side in self.sides:
            if self.phase == "celebrate":
                status = self.result_text(side)
            else:
                status = STATUS_TEXT.get(side.guys[0].state, "")
            if side.out < 0:
                text = f"▸ {side.name}: {status}"[:half]
                x = 1
            else:
                text = f"{side.name}: {status} ◂"[-half:]
                x = W - 1 - len(text)
            b.text(x, 4, text, side.guy_color)

    def result_text(self, side):
        """How `side` did in the hole just filled, and what it earned."""
        winner, bonus, gems = self.result
        mine, theirs = side.placed_hole, self.other(side).placed_hole
        got = f"+{gems[side.idx]}◆"
        if winner is None:
            return f"draw {mine}–{theirs} {got}"
        if winner is side:
            return f"won {mine}–{theirs}! +{bonus}c {got}"
        return f"lost {mine}–{theirs} {got}"

    def panel(self, b, side, h, title):
        """Clear and frame a panel in `side`'s half of the screen, in its
        colour. Returns (x0, y0, w)."""
        half = self.W // 2
        w = min(half - 2, 44)
        lo = 0 if side.out < 0 else self.W - half
        x0 = lo + (half - w) // 2
        y0 = max(5, (self.ground_y - h) // 2 + 2)
        col = side.guy_color
        for y in range(y0, y0 + h):
            b.text(x0, y, " " * w)
        b.text(x0, y0, "╔" + "═" * (w - 2) + "╗", col, bold=True)
        for y in range(y0 + 1, y0 + h - 1):
            b.put(x0, y, "║", col, bold=True)
            b.put(x0 + w - 1, y, "║", col, bold=True)
        b.text(x0, y0 + h - 1, "╚" + "═" * (w - 2) + "╝", col, bold=True)
        title = title[: w - 4]
        b.text(x0 + (w - len(title)) // 2, y0, title, col, bold=True)
        return x0, y0, w

    def render_skills(self, b, side):
        """`side`'s skills panel: diamonds buy the next level of a skill."""
        opts = side.upgrade_options()
        h = len(opts) + 6
        x0, y0, w = self.panel(b, side, h, f" {side.name.upper()} SKILLS · {side.diamonds}◆ ")
        b.text(x0 + 2, y0 + 1, "Spend your diamonds:", C_DEFAULT)
        b.text(x0 + 1, y0 + 2, "─" * (w - 2), side.guy_color)
        km = side.keys
        for i, (key, name, change) in enumerate(opts):
            sel = i == side.skills_sel
            cost = side.skill_cost(key)
            maxed = side.skill_maxed(key)
            ok = side.diamonds >= cost and not maxed
            y = y0 + 3 + i
            head = f"{'▶' if sel else ' '}[{chr(km['pick'][i])}] {name:<9} "
            price = "max" if maxed else f"{cost:>2}◆"
            price = price.rjust(3)
            if sel:     # whole row highlighted
                line = f"{head}{price} {change}"[: w - 2].ljust(w - 2)
                b.text(x0 + 1, y, line, side.hilite_color, bold=True)
                continue
            parts = [(head, C_DEFAULT, ok),
                     (price, C_SPARK if ok else C_WARN, True),
                     (" " + change, C_UI if ok else C_DIM, False)]
            x = x0 + 1
            for text, color, bold in parts:
                text = text[: max(0, x0 + w - 1 - x)]
                b.text(x, y, text, color, bold=bold)
                x += len(text)
        lab = km["label"]
        hint = (f"{pick_hint(km, len(opts))} or {lab['move']} + {lab['confirm']}"
                f" · {lab['skills']} close")
        b.text(x0 + 2, y0 + h - 2, hint[: w - 4], C_UI)

    def render_shop(self, b, side):
        """`side`'s shop panel, with its coins and its own keys."""
        opts = side.shop_options()
        h = len(opts) + 6
        x0, y0, w = self.panel(b, side, h, f" {side.name.upper()} SHOP · {side.coins}c ")
        b.text(x0 + 2, y0 + 1, "Spend your coins:", C_DEFAULT)
        b.text(x0 + 1, y0 + 2, "─" * (w - 2), side.guy_color)
        km = side.keys
        for i, (key, name, cost, ok, note) in enumerate(opts):
            sel = i == side.shop_sel
            y = y0 + 3 + i
            head = f"{'▶' if sel else ' '}[{chr(km['pick'][i])}] {name:<13} "
            price = f"{cost:>5}c"
            if sel:     # whole row highlighted
                line = f"{head}{price} {note}"[: w - 2].ljust(w - 2)
                b.text(x0 + 1, y, line, side.hilite_color, bold=True)
                continue
            # the colours say whether it can be bought; nothing is dimmed
            parts = [(head, C_DEFAULT, ok),
                     (price, C_SPARK if ok else C_WARN, True),
                     (" " + note, C_UI if ok else C_WARN, False)]
            x = x0 + 1
            for text, color, bold in parts:
                text = text[: max(0, x0 + w - 1 - x)]
                b.text(x, y, text, color, bold=bold)
                x += len(text)
        lab = km["label"]
        hint = (f"{pick_hint(km, len(opts))} or {lab['move']} + {lab['confirm']}"
                f" · {lab['shop']} close")
        b.text(x0 + 2, y0 + h - 2, hint[: w - 4], C_UI)


# --------------------------------------------------------------------------
# curses front-end
# --------------------------------------------------------------------------
# The scene is always 16:9 on screen. Terminal cells are about twice as tall
# as they are wide, so 16:9 in pixels is 32:9 in cells.
ASPECT = 16 / 9
CELL_ASPECT = 2.0                  # cell height / cell width
MAX_W = 128


def fit_16_9(term_w, term_h):
    """Largest 16:9 (on-screen) viewport, in cells, that fits the terminal."""
    ratio = ASPECT * CELL_ASPECT
    w = min(term_w, MAX_W)
    h = min(term_h, round(w / ratio))
    if round(h * ratio) > w:
        h -= 1
    return round(h * ratio), h


MIN_H = 22
MIN_W = round(MIN_H * ASPECT * CELL_ASPECT)   # 78


def init_colors():
    curses.start_color()
    try:
        curses.use_default_colors()
        bg = -1
    except curses.error:
        bg = curses.COLOR_BLACK
    rich = curses.COLORS >= 256
    spec = {
        C_DIRT:   (130 if rich else curses.COLOR_YELLOW, bg),
        C_DUST:   (250 if rich else curses.COLOR_WHITE, bg),
        C_UI:     (39 if rich else curses.COLOR_BLUE, bg),
        C_TITLE:  (213 if rich else curses.COLOR_MAGENTA, bg),
        C_GRASS:  (71 if rich else curses.COLOR_GREEN, bg),
        C_CLOUD:  (255 if rich else curses.COLOR_WHITE, bg),
        C_SPARK:  (220 if rich else curses.COLOR_YELLOW, bg),
        C_DIM:    (240 if rich else curses.COLOR_WHITE, bg),
        C_HINT:   (250 if rich else curses.COLOR_WHITE, bg),
        C_WARN:   (203 if rich else curses.COLOR_RED, bg),
    }
    pick = lambda c: c[0] if rich else getattr(curses, "COLOR_" + c[1])
    for i, theme in enumerate(SIDE_THEMES):
        spec[C_ROCK_S[i]] = (pick(theme["rock"]), bg)
        spec[C_STONE_S[i]] = (pick(theme["stone"]), bg)
        spec[C_GUY_S[i]] = (pick(theme["guy"]), bg)
        spec[C_HILITE_S[i]] = (curses.COLOR_BLACK, pick(theme["guy"]))
    for pair, (fg, bgc) in spec.items():
        curses.init_pair(pair, fg, bgc)

    # Work around old ncurses (macOS's system one, 6.0) on terminals whose
    # terminfo has `rep` (repeat a character): it compresses a run of
    # identical cells as <char> ESC[<n>b but sends only the char's low byte,
    # so a rail of '═' (U+2550) shows as 'P'. Every pair gets a look-alike
    # alias, and draw() uses it to break up runs of non-ASCII cells so
    # ncurses never sees one long enough to repeat.
    global PAIR_ALIAS
    PAIR_ALIAS = 0
    if curses.tigetstr("rep") and curses.COLOR_PAIRS >= 2 * N_PAIRS:
        spec[C_DEFAULT] = (-1 if bg == -1 else curses.COLOR_WHITE, bg)
        for pair, (fg, bgc) in spec.items():
            curses.init_pair(pair + N_PAIRS, fg, bgc)
        PAIR_ALIAS = N_PAIRS


N_PAIRS = C_HILITE_S[-1] + 1       # colour pairs the game uses (0 = default)
PAIR_ALIAS = 0                     # offset of the look-alike pairs; 0 = off
REP_RUN = 3                        # most identical non-ASCII cells in a row


def draw(stdscr, buf):
    for y, row in enumerate(buf.cells):
        prev, run = None, 0
        for x, cell in enumerate(row):
            ch, color, bold = cell
            run = run + 1 if cell == prev and not ch.isascii() else 0
            prev = cell
            pair = color + PAIR_ALIAS if PAIR_ALIAS and run % (REP_RUN + 1) == REP_RUN else color
            attr = curses.color_pair(pair)
            if bold:
                attr |= curses.A_BOLD
            if color == C_DIM:
                attr |= curses.A_DIM
            try:
                stdscr.addstr(y, x, ch, attr)
            except curses.error:
                pass  # writing the bottom-right cell raises; harmless


def run(stdscr, speed=1):
    curses.curs_set(0)
    stdscr.nodelay(True)
    stdscr.keypad(True)
    if curses.has_colors():
        init_colors()

    H, W = stdscr.getmaxyx()
    while H < MIN_H or W < MIN_W:
        stdscr.erase()
        msg = f"Terminal too small ({W}x{H}); need {MIN_W}x{MIN_H}. q to quit."
        stdscr.addstr(0, 0, msg[: max(0, W - 1)])
        stdscr.refresh()
        if stdscr.getch() in (ord("q"), ord("Q")):
            return
        time.sleep(0.2)
        H, W = stdscr.getmaxyx()

    gw, gh = fit_16_9(W, H)
    game = Game(gw, gh)
    speed_i = min(range(len(SPEEDS)), key=lambda i: abs(SPEEDS[i] - speed))
    game.speed = SPEEDS[speed_i]
    next_tick = time.monotonic()
    while True:
        key = stdscr.getch()
        while key != -1:
            if key in (ord("q"), ord("Q")):
                return
            new_i = speed_i
            if key in (ord("+"), ord("="), ord("]")):
                new_i = min(len(SPEEDS) - 1, speed_i + 1)
            elif key in (ord("-"), ord("_"), ord("[")):
                new_i = max(0, speed_i - 1)
            elif key == ord("0"):
                new_i = SPEEDS.index(1)
            else:
                game.handle_key(key)
            if new_i != speed_i:
                speed_i = new_i
                game.speed = SPEEDS[speed_i]
                next_tick = time.monotonic()    # apply the new rate at once
            key = stdscr.getch()

        now = time.monotonic()
        if now >= next_tick:
            step = TICK / SPEEDS[speed_i]
            n = 0
            while now >= next_tick and n < MAX_CATCHUP:
                game.tick()
                next_tick += step
                n += 1
            if now - next_tick > 1:     # fell far behind (e.g. suspended)
                next_tick = now + step
            stdscr.erase()
            draw(stdscr, game.render())
            stdscr.refresh()
        time.sleep(0.01)


def show_sprites():
    """Print every guy frame, facing right then left, for reviewing art."""
    names = list(GUY_FRAMES)
    colw, pad = 9, 2
    for facing, label in ((1, "facing right"), (-1, "facing left")):
        print(label)
        print("".join(n[:colw - 1].ljust(colw) for n in names))
        grids = []
        for n in names:
            lines, over = GUY_SPRITES[(n, facing)]
            # 1 row above the sprite and `pad` columns either side for overlays
            canvas = [[" "] * colw for _ in range(4)]
            for dy, line in enumerate(lines):
                for dx, ch in enumerate(line):
                    canvas[1 + dy][pad + dx] = ch
            for (dx, dy), ch in over.items():
                if 0 <= 1 + dy < 4 and 0 <= pad + dx < colw:
                    canvas[1 + dy][pad + dx] = ch
            grids.append(canvas)
        for r in range(4):
            print("".join("".join(g[r]) for g in grids).rstrip())
        print()


def demo(ticks):
    """Headless run: simulate with each side auto-buying skills with its
    diamonds (cheapest first, ties in a different order per side) and shop
    items with its coins, then print the final frame."""
    game = Game(*fit_16_9(MAX_W, 24), seed=1)
    orders = [UPGRADES, UPGRADES[::-1]]
    spent = [0] * len(game.sides)
    spent_d = [0] * len(game.sides)
    for _ in range(ticks):
        game.tick()
        for side, order in zip(game.sides, orders):
            while True:
                opts = [k for k in order if not side.skill_maxed(k)]
                key = min(opts, key=lambda k: (side.skill_cost(k), order.index(k)))
                cost = side.skill_cost(key)
                if not game.buy_skill(side, key):
                    break
                spent_d[side.idx] += cost
        # each side buys greedily: a guy when there's room, otherwise a house
        for side in game.sides:
            for key in SHOP_ITEMS[::-1]:
                cost = dict((o[0], o[2]) for o in side.shop_options())[key]
                if game.buy(side, key):
                    spent[side.idx] += cost
                    break
    print("\n".join(game.render().lines()))
    print(f"\nholes filled: {game.holes_filled}  stones placed: {game.total_stones}")
    for side in game.sides:
        print(f"{side.name:<6} placed {side.placed_total}  coins {side.coins}c "
              f"(spent {spent[side.idx]}c)  diamonds {side.diamonds}◆ "
              f"(spent {spent_d[side.idx]}◆)  houses {side.houses}  guys {len(side.guys)}  "
              f"levels {side.levels}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Fill the Hole - terminal incremental")
    ap.add_argument("--sprites", action="store_true",
                    help="print every guy animation frame, both facings")
    ap.add_argument("--demo", type=int, metavar="TICKS",
                    help="headless: simulate TICKS ticks and print the final frame")
    ap.add_argument("--speed", type=float, default=1, metavar="X",
                    help=f"debug: start with sim speed X (snaps to {'/'.join(f'{s:g}' for s in SPEEDS)})")
    args = ap.parse_args()
    if args.sprites:
        show_sprites()
    elif args.demo is not None:
        demo(args.demo)
    else:
        try:
            curses.wrapper(run, args.speed)
        except KeyboardInterrupt:
            pass
