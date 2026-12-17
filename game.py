#!/usr/bin/env python3
"""
Fill the Hole - a tiny side-on terminal incremental.

A guy breaks stones off a rock, piles them up, carries them to a hole and
throws them in. When the hole is full you pick a power-up and a bigger hole
appears. Every stone that lands in the hole earns 1 coin (c); spend coins in
the shop on houses (each lets you have one more guy) and extra guys.

Run:        python3 game.py
Headless:   python3 game.py --demo 3000     (simulate N ticks, print last frame)
Sprites:    python3 game.py --sprites       (print every guy frame, both facings)
Fast:       python3 game.py --speed 8       (start with the sim sped up, for testing)
Keys:       1-4 / arrows + Enter to choose a power-up, q to quit
            b opens the shop: 1-2 / arrows + Enter to buy, b / Esc to close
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
(C_DEFAULT, C_DIRT, C_STONE, C_ROCK, C_DUST, C_UI, C_TITLE,
 C_GRASS, C_HILITE, C_CLOUD, C_SPARK, C_DIM) = range(12)

# Guy palettes (256-colour, 8-colour fallback): guys are palette swaps of one
# sprite set, coloured by the side they work (side i of Game.sides uses
# palette i). Each palette gets its own colour slot.
GUY_PALETTE = [(214, "YELLOW"), (45, "CYAN"), (118, "GREEN"),
               (205, "MAGENTA"), (196, "RED"), (231, "WHITE")]
C_GUYS = list(range(C_DIM + 1, C_DIM + 1 + len(GUY_PALETTE)))
C_WARN = C_GUYS[-1] + 1             # soft red: "can't buy" prices and reasons

BRAILLE_DUST = "⠁⠂⠄⠈⠐⠠⡀⢀⠃⠘⠤⣀⠑⠊"
BRAILLE_SPARK = "⠁⠈⠂⠐⠄⠠⡀⢀⣿⠿⢾"
STONE_GLYPHS = "▆▇▅"
EIGHTHS = " ▏▎▍▌▋▊▉█"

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
    a stone rolls off (1 = sandpile, 0 = levels out flat)."""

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
    def __init__(self, x, y, vx, vy, ticks, tx, stack, glyph):
        self.x, self.y, self.vx, self.vy = x, y, vx, vy
        self.t, self.T, self.tx = 0, ticks, tx
        self.stack = stack          # the Stack it lands in (a pile or the hole)
        self.glyph = glyph
        self.state = "fly"          # fly -> roll -> (committed to a stack)


class Particle:
    def __init__(self, x, y, vx, vy, life, ch, color, gravity=0.15):
        self.x, self.y, self.vx, self.vy = x, y, vx, vy
        self.life, self.ch, self.color, self.g = life, ch, color, gravity


class Guy:
    def __init__(self, x, palette=0, slot=0):
        self.x = x
        self.slot = slot            # which work/throw spot this guy uses
        self.color = C_GUYS[palette % len(C_GUYS)]
        self.facing = -1
        self.state = "to_rock"
        self.pose = "idle"
        self.carrying = []
        self.walk_acc = 0.0
        self.swing_acc = 0.0
        self.steps = 0
        self.crouch = 0
        self.throw_phase = 0


class Side:
    """One side of the hole: a rock, the spot the guy mines from, and the pile
    the broken stones land in. `out` points away from the hole: -1 is the
    left side, +1 the right."""

    ROCK_W = len(ROCK_TEMPLATE[0])

    def __init__(self, out, rock_x, work_x, pile):
        self.out = out
        self.rock_x = rock_x                     # leftmost column of the rock
        # the rock column facing the hole
        self.rock_inner = rock_x + self.ROCK_W - 1 if out < 0 else rock_x
        self.work_x = work_x                     # guy's body column when mining
        self.pile = pile
        self.rock_damage = 0
        self.rock_flash = 0
        self.houses = 0                          # bought in the shop for this side
        self.face_rock = out
        self.face_hole = -out
        # rock stones land in the pile columns nearest the rock
        self.near_cols = sorted(pile.cols, key=lambda c: abs(c - self.rock_inner))[:7]

    def throw_x(self, hole):
        """Guy's body column when throwing into `hole` from this side."""
        return hole.x0 - 2 if self.out < 0 else hole.x1 + 2

    def rock_contains(self, x):
        return self.rock_x <= x < self.rock_x + self.ROCK_W

    def mirror(self, W):
        """The same side reflected about the screen centre."""
        m = lambda x: W - 1 - x
        p = self.pile
        pile = Stack(m(p.x1), m(p.x0), p.base_row, max_h=p.max_h, tol=p.tol)
        return Side(-self.out, m(self.rock_x) - (self.ROCK_W - 1), m(self.work_x), pile)


UPGRADES = ["speed", "strength", "legs", "carry"]
SHOP_ITEMS = ["house", "guy"]

STATUS_TEXT = {
    "to_rock": "walking back to the rock",
    "swing": "breaking stones off the rock",
    "collect": "picking up stones",
    "to_hole": "carrying stones to the hole",
    "throw": "throwing stones into the hole",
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
        left = Side(-1, rock_x, work_x,
                    Stack(pile_x0, pile_x1, self.ground_y - 1, tol=1))
        self.sides = [left, left.mirror(W)]

        # progression / stats
        self.hit_speed = 0.25       # hits per tick
        self.hits_per_stone = 3
        self.stones_per_break = 1
        self.walk_speed = 1.0       # cells per tick
        self.carry = 1
        self.levels = {k: 0 for k in UPGRADES}
        self.holes_filled = 0
        self.total_stones = 0
        self.coins = 0              # 1 per stone that settles in the hole
        self.hole_w, self.hole_d = 3, 2
        self.new_hole()

        self.guys = [Guy(self.left.throw_x(self.hole))]
        self.stones = []
        self.particles = []
        self.clouds = [
            [self.rng.uniform(0, W), self.rng.randint(5, max(5, self.ground_y - 7)),
             self.rng.choice(CLOUD_SHAPES), self.rng.uniform(0.04, 0.1)]
            for _ in range(3)
        ]

        self.phase = "play"         # play -> celebrate -> menu -> play
        self.timer = 0
        self.menu_sel = 0

        # shop: each house (kept per side) lets you have one more guy
        self.shop_open = False
        self.shop_sel = 0

    # ---------------- helpers -------------------------------------------
    @property
    def guy(self):
        """The first guy, whom the status line follows."""
        return self.guys[0]

    @property
    def houses(self):
        return sum(side.houses for side in self.sides)

    @property
    def home(self):
        """The side whose guys earned the coins, so shop purchases go there.
        Only the left side has guys and earns coins in this iteration; coins
        per side are future work."""
        return self.left

    @property
    def left(self):
        """The side the guy works (the sides are isolated in this iteration)."""
        return self.sides[0]

    def new_hole(self):
        x0 = (self.W - self.hole_w) // 2          # centred; grows both ways
        self.hole = Stack(x0, x0 + self.hole_w - 1,
                          self.ground_y + self.hole_d - 1, max_h=self.hole_d, tol=0)
        self.hole_pending = {x: 0 for x in self.hole.cols}

    def inflight(self, stack):
        """Stones flying or rolling towards `stack`."""
        return sum(1 for s in self.stones if s.stack is stack)

    def need(self):
        """Stones still required for the hole beyond what's already on the way."""
        return (self.hole.capacity() - self.hole.total() - self.inflight(self.hole)
                - sum(len(g.carrying) for g in self.guys))

    def foot_row(self, x):
        for side in self.sides:
            if side.pile.contains(x):
                return side.pile.top_row(x)
        return self.ground_y - 1

    def launch(self, sx, sy, tx, ty, T, stack):
        vx = (tx - sx) / T
        vy = (ty - sy - GRAVITY * T * (T + 1) / 2) / T
        self.stones.append(Stone(sx, sy, vx, vy, T, tx, stack,
                                 self.rng.choice(STONE_GLYPHS)))

    def dust(self, x, y, n=4, spread=0.8, color=C_DUST):
        for _ in range(n):
            self.particles.append(Particle(
                x, y, self.rng.uniform(-spread, spread), self.rng.uniform(-0.8, -0.1),
                self.rng.randint(2, 4), self.rng.choice(BRAILLE_DUST), color))

    # ---------------- upgrades ------------------------------------------
    def upgrade_options(self):
        """[(key, name, current, next)]"""
        if self.hits_per_stone > 1:
            s_now = f"{self.hits_per_stone} hits/stone"
            s_next = f"{self.hits_per_stone - 1} hits/stone"
        else:
            s_now = f"{self.stones_per_break} stone/break"
            s_next = f"{self.stones_per_break + 1} stones/break"
        return [
            ("speed", "Rock hit speed", f"{self.hit_speed * FPS:.2f} hits/s",
             f"{min(2.0, self.hit_speed + 0.15) * FPS:.2f} hits/s"),
            ("strength", "Strength", s_now, s_next),
            ("legs", "Legs", f"{self.walk_speed * FPS:.1f} cells/s",
             f"{(self.walk_speed + 0.5) * FPS:.1f} cells/s"),
            ("carry", "Carry capacity", f"{self.carry} stone{'s' if self.carry > 1 else ''}", f"{self.carry + 1} stones"),
        ]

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

        # next hole is bigger: alternate wider / deeper
        self.holes_filled += 1
        wider = self.holes_filled % 2 == 1
        if wider and self.hole_w < self.max_width:
            self.hole_w += 1
        elif self.hole_d < self.max_depth:
            self.hole_d += 1
        elif self.hole_w < self.max_width:
            self.hole_w += 1
        self.new_hole()
        for g in self.guys:
            g.state = "rest"
        self.phase = "play"

    # ---------------- shop ----------------------------------------------
    def house_cost(self):
        return round(25 * 1.5 ** self.home.houses)

    def guy_cost(self):
        return round(50 * 2 ** (len(self.guys) - 1))

    def guy_cap(self):
        """The first guy needs no house; each house adds room for one more."""
        return 1 + self.home.houses

    def shop_options(self):
        """[(key, name, cost, available, note)]"""
        house, guy = self.house_cost(), self.guy_cost()
        if len(self.guys) >= self.guy_cap():
            guy_ok, guy_note = False, "needs a free house"
        elif self.coins < guy:
            guy_ok, guy_note = False, "not enough coins"
        else:
            guy_ok, guy_note = True, f"guys {len(self.guys)}/{self.guy_cap()}"
        return [
            ("house", "Build a house", house, self.coins >= house,
             f"houses {self.home.houses}" if self.coins >= house else "not enough coins"),
            ("guy", "Buy a guy", guy, guy_ok, guy_note),
        ]

    def buy(self, key):
        """Spend coins on a shop item. Returns True if it was bought."""
        opt = next(o for o in self.shop_options() if o[0] == key)
        if not opt[3]:
            return False
        self.coins -= opt[2]
        side = self.home
        if key == "house":
            side.houses += 1
        else:
            n = len(self.guys)
            g = Guy(side.throw_x(self.hole),
                    palette=self.sides.index(side), slot=n)
            g.facing = side.face_rock
            self.guys.append(g)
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
                self.phase = "celebrate"
                self.timer = 3 * FPS
                for g in self.guys:
                    g.state = "cheer"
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
                self.phase = "menu"
                self.menu_sel = 0
                self.shop_open = False      # the power-up menu takes over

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
                    stack.add(x, s.glyph)
                    self.stones.remove(s)
                    if stack is self.hole:
                        self.total_stones += 1
                        self.coins += 1
                        self.particles.append(Particle(
                            x, self.ground_y - 1, 0, -0.5, 4, "c", C_SPARK,
                            gravity=0.05))
                else:
                    s.x, s.y = n, stack.top_row(n)

    # Extra guys stand a little to either side of the first one: mining spots
    # alternate 0, +1, -1, +2, -2 (towards / away from the hole), throwing
    # spots step back from the hole edge.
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
        g.walk_acc += self.walk_speed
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
        if side.rock_damage >= self.hits_per_stone:
            side.rock_damage = 0
            sx = side.rock_inner + side.out
            for _ in range(self.stones_per_break):
                tx = self.rng.choice(side.near_cols)
                self.launch(sx, self.ground_y - 4, tx,
                            side.pile.top_row(tx), self.rng.randint(4, 6), side.pile)
            self.dust(sx, self.ground_y - 4, n=5, spread=1.0)

    def should_collect(self, g):
        n = self.need()
        return n > 0 and self.left.pile.total() >= min(self.carry, n)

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
        side = self.left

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
            g.swing_acc += self.hit_speed
            while g.swing_acc >= 1:
                g.swing_acc -= 1
                self.hit_rock(side)
                g.pose = "struck"

        elif st == "collect":
            if not (len(g.carrying) < self.carry and self.need() > 0 and side.pile.total() > 0):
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
                self.launch(sx, sy, tx, self.hole.top_row(tx), T, self.hole)

        elif st == "rest":
            g.pose = "idle"
            if self.need() > 0:
                g.state = "collect" if self.should_collect(g) else "to_rock"

        elif st == "cheer":
            g.pose = "cheer"

    # ---------------- input ---------------------------------------------
    def handle_key(self, key):
        if self.phase == "menu":
            self.handle_menu_key(key)
        elif key in (ord("b"), ord("B")):
            self.shop_open = not self.shop_open
        elif self.shop_open:
            self.handle_shop_key(key)

    def handle_shop_key(self, key):
        n = len(SHOP_ITEMS)
        if ord("1") <= key < ord("1") + n:
            self.shop_sel = key - ord("1")
            self.buy(SHOP_ITEMS[self.shop_sel])
        elif key in (curses.KEY_UP, ord("k"), ord("w")):
            self.shop_sel = (self.shop_sel - 1) % n
        elif key in (curses.KEY_DOWN, ord("j"), ord("s")):
            self.shop_sel = (self.shop_sel + 1) % n
        elif key in (curses.KEY_ENTER, 10, 13, ord(" ")):
            self.buy(SHOP_ITEMS[self.shop_sel])
        elif key == 27:                 # Esc
            self.shop_open = False

    def handle_menu_key(self, key):
        if key in (ord("1"), ord("2"), ord("3"), ord("4")):
            self.apply_upgrade(UPGRADES[key - ord("1")])
        elif key in (curses.KEY_UP, ord("k"), ord("w")):
            self.menu_sel = (self.menu_sel - 1) % len(UPGRADES)
        elif key in (curses.KEY_DOWN, ord("j"), ord("s")):
            self.menu_sel = (self.menu_sel + 1) % len(UPGRADES)
        elif key in (curses.KEY_ENTER, 10, 13, ord(" ")):
            self.apply_upgrade(UPGRADES[self.menu_sel])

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

        # rocks (the right one is the left one's mirror image)
        rock_top = gy - len(ROCK_TEMPLATE)
        for side in self.sides:
            cracks = int(len(ROCK_CRACKS) * side.rock_damage / max(1, self.hits_per_stone))
            rock_lines = [list(r) for r in ROCK_TEMPLATE]
            for i in range(cracks):
                cx, cy = ROCK_CRACKS[i]
                rock_lines[cy][cx] = "╳" if i % 2 else "░"
            lines = ["".join(r) for r in rock_lines]
            if side.out > 0:
                lines = mirrored(lines)
            b.sprite(side.rock_x, rock_top, lines,
                     C_SPARK if side.rock_flash else C_ROCK, bold=bool(side.rock_flash))

        # settled stones
        for stack in [side.pile for side in self.sides] + [self.hole]:
            for x, col in stack.cols.items():
                for i, glyph in enumerate(col):
                    b.put(x, stack.base_row - i, glyph, C_STONE)

        # guys (the first one drawn last, on top)
        for g in reversed(self.guys):
            self.render_guy(b, g)

        # flying / rolling stones
        for s in self.stones:
            b.put(s.x, s.y, "●" if s.state == "fly" else s.glyph, C_STONE, bold=True)

        # particles
        for p in self.particles:
            if p.y < gy or not (0 <= int(round(p.x)) < self.W):
                b.put(p.x, p.y, p.ch, p.color)

        self.render_header(b)
        keys = " [q] quit  [b] shop "
        b.text(1, self.H - 1, keys, C_DIM)
        fx = 2 + len(keys)
        foot = f"tick {self.tick_count}  ·  {FPS} FPS  ·  "
        b.text(fx, self.H - 1, foot, C_DIM)
        if self.speed == 1:
            b.text(fx + len(foot), self.H - 1, "[+/-] speed", C_DIM)
        else:
            b.text(fx + len(foot), self.H - 1, f"×{self.speed:g} [+/-/0]", C_SPARK, bold=True)
        if self.phase == "menu":
            self.render_menu(b)
        elif self.shop_open:
            self.render_shop(b)
        return b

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
            b.sprite(x, top + len(HOUSE_ROOF), HOUSE_WALL, C_STONE)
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
            b.put(left + dx, top + dy, ch, C_ROCK, bold=True)
        if g.carrying and g.pose.startswith(("carry", "crouch", "windup", "idle")):
            # load sits in the row above the sprite; on windup it swings back
            cx = g.x - facing if g.pose == "windup" else g.x
            n = len(g.carrying)
            per_row = 3
            for i in range(n):
                row, colx = divmod(i, per_row)
                width = min(per_row, n - row * per_row)
                b.put(cx - width // 2 + colx, top - 1 - row, "▪", C_STONE, bold=True)

    def render_header(self, b):
        W = self.W
        b.text(0, 0, "╔" + "═" * (W - 2) + "╗", C_UI)
        b.text(3, 0, " FILL THE HOLE ", C_TITLE, bold=True)
        for y in (1, 2):
            b.put(0, y, "║", C_UI)
            b.put(W - 1, y, "║", C_UI)
        b.text(0, 3, "╚" + "═" * (W - 2) + "╝", C_UI)

        cap = self.hole.capacity()
        filled = self.hole.total()
        frac = filled / cap if cap else 0
        left = f" Hole #{self.holes_filled + 1}  {self.hole_w}×{self.hole_d}  {filled:>3}/{cap:<3} "
        b.text(1, 1, left, C_DEFAULT, bold=True)
        bar_x = 1 + len(left) + 1
        bar_w = max(10, W - bar_x - 9)
        b.put(bar_x - 1, 1, "▕", C_UI)
        units = frac * bar_w
        for i in range(bar_w):
            amt = units - i
            ch = "█" if amt >= 1 else (EIGHTHS[int(amt * 8)] if amt > 0 else "·")
            b.put(bar_x + i, 1, ch, C_STONE if amt > 0 else C_DIM)
        b.put(bar_x + bar_w, 1, "▏", C_UI)
        b.text(bar_x + bar_w + 2, 1, f"{int(frac * 100):>3}%", C_SPARK, bold=True)

        if self.hits_per_stone > 1:
            strength = f"{self.hits_per_stone} hits/stone"
        else:
            strength = f"{self.stones_per_break}/break"
        stats = (f" Coins {self.coins}c │ Guys {len(self.guys)}/{self.guy_cap()} │ "
                 f"Hit {self.hit_speed * FPS:.2f}/s │ Str {strength} │ "
                 f"Legs {self.walk_speed * FPS:.1f}/s │ Carry {self.carry} │ "
                 f"Pile {self.left.pile.total()} │ Placed {self.total_stones}")
        b.text(1, 2, stats[: W - 3], C_UI)

        status = STATUS_TEXT.get(self.guy.state, "")
        if self.phase == "menu":
            status = "hole filled - choose a power-up!"
        b.text(1, 4, f"▸ The guy is {status}" if self.phase != "menu" else f"▸ {status}", C_DIM)

    def render_menu(self, b):
        opts = self.upgrade_options()
        w = min(self.W - 4, 58)
        h = len(opts) + 6
        x0 = (self.W - w) // 2
        y0 = max(5, (self.ground_y - h) // 2 + 2)
        for y in range(y0, y0 + h):
            b.text(x0, y, " " * w)
        b.text(x0, y0, "╔" + "═" * (w - 2) + "╗", C_SPARK, bold=True)
        for y in range(y0 + 1, y0 + h - 1):
            b.put(x0, y, "║", C_SPARK, bold=True)
            b.put(x0 + w - 1, y, "║", C_SPARK, bold=True)
        b.text(x0, y0 + h - 1, "╚" + "═" * (w - 2) + "╝", C_SPARK, bold=True)
        title = f" HOLE #{self.holes_filled + 1} FILLED! "
        b.text(x0 + (w - len(title)) // 2, y0, title, C_TITLE, bold=True)
        b.text(x0 + 2, y0 + 1, "Choose a power-up:", C_DEFAULT)
        b.text(x0 + 1, y0 + 2, "─" * (w - 2), C_UI)
        for i, (key, name, now, nxt) in enumerate(opts):
            sel = i == self.menu_sel
            line = f" {'▶' if sel else ' '} [{i + 1}] {name:<15} {now:>15} → {nxt}"
            line = line[: w - 2].ljust(w - 2)
            b.text(x0 + 1, y0 + 3 + i, line, C_HILITE if sel else C_DEFAULT, bold=sel)
        b.text(x0 + 2, y0 + h - 2, "1-4 or ↑/↓ + Enter", C_DIM)

    def render_shop(self, b):
        opts = self.shop_options()
        w = min(self.W - 4, 58)
        h = len(opts) + 6
        x0 = (self.W - w) // 2
        y0 = max(5, (self.ground_y - h) // 2 + 2)
        for y in range(y0, y0 + h):
            b.text(x0, y, " " * w)
        b.text(x0, y0, "╔" + "═" * (w - 2) + "╗", C_UI, bold=True)
        for y in range(y0 + 1, y0 + h - 1):
            b.put(x0, y, "║", C_UI, bold=True)
            b.put(x0 + w - 1, y, "║", C_UI, bold=True)
        b.text(x0, y0 + h - 1, "╚" + "═" * (w - 2) + "╝", C_UI, bold=True)
        title = f" SHOP · {self.coins}c "
        b.text(x0 + (w - len(title)) // 2, y0, title, C_TITLE, bold=True)
        b.text(x0 + 2, y0 + 1, "Spend your coins:", C_DEFAULT)
        b.text(x0 + 1, y0 + 2, "─" * (w - 2), C_UI)
        for i, (key, name, cost, ok, note) in enumerate(opts):
            sel = i == self.shop_sel
            y = y0 + 3 + i
            head = f" {'▶' if sel else ' '} [{i + 1}] {name:<15} "
            price = f"{cost:>7}c"
            if sel:     # whole row highlighted
                line = f"{head}{price}   {note}"[: w - 2].ljust(w - 2)
                b.text(x0 + 1, y, line, C_HILITE, bold=True)
                continue
            # the colours say whether it can be bought; nothing is dimmed
            parts = [(head, C_DEFAULT, ok),
                     (price, C_SPARK if ok else C_WARN, True),
                     ("   " + note, C_UI if ok else C_WARN, False)]
            x = x0 + 1
            for text, color, bold in parts:
                text = text[: max(0, x0 + w - 1 - x)]
                b.text(x, y, text, color, bold=bold)
                x += len(text)
        b.text(x0 + 2, y0 + h - 2, "1-2 or ↑/↓ + Enter · b close", C_UI)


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
        C_STONE:  (252 if rich else curses.COLOR_WHITE, bg),
        C_ROCK:   (244 if rich else curses.COLOR_WHITE, bg),
        C_DUST:   (250 if rich else curses.COLOR_WHITE, bg),
        C_UI:     (39 if rich else curses.COLOR_BLUE, bg),
        C_TITLE:  (213 if rich else curses.COLOR_MAGENTA, bg),
        C_GRASS:  (71 if rich else curses.COLOR_GREEN, bg),
        C_HILITE: (curses.COLOR_BLACK, 220 if rich else curses.COLOR_YELLOW),
        C_CLOUD:  (255 if rich else curses.COLOR_WHITE, bg),
        C_SPARK:  (220 if rich else curses.COLOR_YELLOW, bg),
        C_DIM:    (240 if rich else curses.COLOR_WHITE, bg),
        C_WARN:   (203 if rich else curses.COLOR_RED, bg),
    }
    for slot, (c256, c8) in zip(C_GUYS, GUY_PALETTE):
        spec[slot] = (c256 if rich else getattr(curses, "COLOR_" + c8), bg)
    for pair, (fg, bgc) in spec.items():
        curses.init_pair(pair, fg, bgc)


def draw(stdscr, buf):
    for y, row in enumerate(buf.cells):
        for x, (ch, color, bold) in enumerate(row):
            attr = curses.color_pair(color)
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
    """Headless run: simulate, auto-pick upgrades and shop buys, print the
    final frame."""
    game = Game(*fit_16_9(MAX_W, 24), seed=1)
    spent = 0
    for _ in range(ticks):
        game.tick()
        if game.phase == "menu":
            game.apply_upgrade(UPGRADES[game.holes_filled % len(UPGRADES)])
        # buy greedily: a guy when there's room, otherwise a house
        for key in SHOP_ITEMS[::-1]:
            cost = dict((o[0], o[2]) for o in game.shop_options())[key]
            if game.buy(key):
                spent += cost
                break
    print("\n".join(game.render().lines()))
    print(f"\nholes filled: {game.holes_filled}  stones placed: {game.total_stones}  "
          f"coins: {game.coins}c (spent {spent}c)  houses: {game.houses}  guys: {len(game.guys)}")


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
