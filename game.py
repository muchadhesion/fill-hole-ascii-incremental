#!/usr/bin/env python3
"""
Fill the Hole - a tiny side-on terminal incremental.

A guy breaks stones off a rock, piles them up, carries them to a hole and
throws them in. When the hole is full you pick a power-up and a bigger hole
appears.

Run:        python3 game.py
Headless:   python3 game.py --demo 3000     (simulate N ticks, print last frame)
Keys:       1-4 / arrows + Enter to choose a power-up, q to quit
"""

import curses
import random
import sys
import time

FPS = 5
TICK = 1.0 / FPS
GRAVITY = 0.6  # cells / tick^2

# colour slots
(C_DEFAULT, C_DIRT, C_STONE, C_ROCK, C_GUY, C_DUST, C_UI, C_TITLE,
 C_GRASS, C_HILITE, C_CLOUD, C_SPARK, C_DIM) = range(13)

BRAILLE_DUST = "⠁⠂⠄⠈⠐⠠⡀⢀⠃⠘⠤⣀⠑⠊"
BRAILLE_SPARK = "⠁⠈⠂⠐⠄⠠⡀⢀⣿⠿⢾"
STONE_GLYPHS = "▆▇▅"
EIGHTHS = " ▏▎▍▌▋▊▉█"

# --------------------------------------------------------------------------
# Sprites. All defined facing right; the "body" column is index 1.
# --------------------------------------------------------------------------
_MIRROR = str.maketrans("╱╲┐┌╮╭┓┏┘└╯╰", "╲╱┌┐╭╮┏┓└┘╰╯")

SPRITES = {
    "idle":    [" ● ", "╱█╲", "╱ ╲"],
    "walk0":   [" ● ", "╱█╲", "╱ ╲"],
    "walk1":   [" ● ", "╱█╲", " ┃ "],
    "carry0":  [" ● ", "╲█╱", "╱ ╲"],
    "carry1":  [" ● ", "╲█╱", " ┃ "],
    "raised":  [" ● ┏", " █╱ ", "╱ ╲ "],
    "struck":  [" ●   ", " █━━┓", "╱ ╲ ┃"],
    "crouch":  ["   ", " ● ", "╱█╲"],
    "windup":  ["▪● ", "╲█╲", "╱ ╲"],
    "release": [" ● ", "╱█━", "╱ ╲"],
    "cheer":   ["╲●╱", " █ ", "╱ ╲"],
}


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
    def __init__(self, x, y, vx, vy, ticks, tx, dest, glyph):
        self.x, self.y, self.vx, self.vy = x, y, vx, vy
        self.t, self.T, self.tx = 0, ticks, tx
        self.dest = dest            # "pile" or "hole"
        self.glyph = glyph
        self.state = "fly"          # fly -> roll -> (committed to a stack)


class Particle:
    def __init__(self, x, y, vx, vy, life, ch, color, gravity=0.15):
        self.x, self.y, self.vx, self.vy = x, y, vx, vy
        self.life, self.ch, self.color, self.g = life, ch, color, gravity


class Guy:
    def __init__(self, x):
        self.x = x
        self.facing = -1
        self.state = "to_rock"
        self.pose = "idle"
        self.carrying = []
        self.walk_acc = 0.0
        self.swing_acc = 0.0
        self.steps = 0
        self.crouch = 0
        self.throw_phase = 0


UPGRADES = ["speed", "strength", "legs", "carry"]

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

        # layout
        self.ground_y = max(14, H - 10)
        self.max_depth = max(2, H - self.ground_y - 3)
        self.rock_x = 2
        self.rock_right = self.rock_x + len(ROCK_TEMPLATE[0]) - 1
        self.work_x = self.rock_right + 4        # guy's body column when mining
        self.hole_x0 = 30
        self.throw_x = self.hole_x0 - 2          # guy's body column when throwing
        self.max_width = max(3, W - self.hole_x0 - 3)
        self.pile = Stack(self.work_x + 3, self.hole_x0 - 4, self.ground_y - 1, tol=1)

        # progression / stats
        self.hit_speed = 0.25       # hits per tick
        self.hits_per_stone = 3
        self.stones_per_break = 1
        self.walk_speed = 1.0       # cells per tick
        self.carry = 1
        self.levels = {k: 0 for k in UPGRADES}
        self.holes_filled = 0
        self.total_stones = 0
        self.hole_w, self.hole_d = 3, 2
        self.new_hole()

        self.rock_damage = 0
        self.rock_flash = 0
        self.guy = Guy(self.throw_x)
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

    # ---------------- helpers -------------------------------------------
    def new_hole(self):
        self.hole = Stack(self.hole_x0, self.hole_x0 + self.hole_w - 1,
                          self.ground_y + self.hole_d - 1, max_h=self.hole_d, tol=0)
        self.hole_pending = {x: 0 for x in self.hole.cols}

    def inflight(self, dest):
        return sum(1 for s in self.stones if s.dest == dest)

    def need(self):
        """Stones still required for the hole beyond what's already on the way."""
        return (self.hole.capacity() - self.hole.total() - self.inflight("hole")
                - len(self.guy.carrying))

    def foot_row(self, x):
        return self.pile.top_row(x) if self.pile.contains(x) else self.ground_y - 1

    def launch(self, sx, sy, tx, ty, T, dest):
        vx = (tx - sx) / T
        vy = (ty - sy - GRAVITY * T * (T + 1) / 2) / T
        self.stones.append(Stone(sx, sy, vx, vy, T, tx, dest,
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
        self.guy.state = "rest"
        self.phase = "play"

    # ---------------- simulation ----------------------------------------
    def tick(self):
        self.tick_count += 1
        self.update_clouds()
        self.update_particles()
        if self.phase == "play":
            self.update_guy()
            self.update_stones()
            if self.rock_flash:
                self.rock_flash -= 1
            if self.hole.total() >= self.hole.capacity() and not self.inflight("hole"):
                self.phase = "celebrate"
                self.timer = 3 * FPS
                self.guy.state = "cheer"
        elif self.phase == "celebrate":
            self.guy.pose = "cheer" if self.tick_count % 2 else "idle"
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
            stack = self.pile if s.dest == "pile" else self.hole
            if s.state == "fly":
                s.t += 1
                s.vy += GRAVITY
                s.x += s.vx
                s.y += s.vy
                if s.t >= s.T:
                    s.x, s.y = s.tx, stack.top_row(s.tx)
                    s.state = "roll"
                    if s.dest == "hole":
                        self.hole_pending[s.tx] -= 1
                    self.dust(s.x, s.y, n=2, spread=0.6)
            else:
                x = int(s.x)
                n = stack.roll_step(x, self.rng)
                if n is None:
                    stack.add(x, s.glyph)
                    self.stones.remove(s)
                    if s.dest == "hole":
                        self.total_stones += 1
                else:
                    s.x, s.y = n, stack.top_row(n)

    def walk_to(self, target, carrying=False):
        g = self.guy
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

    def hit_rock(self):
        self.rock_damage += 1
        self.rock_flash = 1
        self.dust(self.rock_right + 1, self.ground_y - 2, n=4)
        if self.rock_damage >= self.hits_per_stone:
            self.rock_damage = 0
            for _ in range(self.stones_per_break):
                tx = self.rng.randint(self.pile.x0, min(self.pile.x1, self.pile.x0 + 6))
                self.launch(self.rock_right - 1, self.ground_y - 4, tx,
                            self.pile.top_row(tx), self.rng.randint(4, 6), "pile")
            self.dust(self.rock_right - 1, self.ground_y - 4, n=5, spread=1.0)

    def should_collect(self):
        n = self.need()
        return n > 0 and self.pile.total() >= min(self.carry, n)

    def nearest_pile_column(self):
        g = self.guy
        cols = [c for c in self.pile.cols if self.pile.height(c) > 0]
        if not cols:
            return None
        return min(cols, key=lambda c: (abs(c - g.x), -c))

    def next_after_throw(self):
        g = self.guy
        if self.need() <= 0:
            g.state = "rest"
        elif self.should_collect():
            g.state = "collect"
        else:
            g.state = "to_rock"

    def update_guy(self):
        g = self.guy
        st = g.state

        if st == "to_rock":
            if self.walk_to(self.work_x, carrying=bool(g.carrying)):
                g.state = "swing"
                g.facing = -1
                g.pose = "idle"

        elif st == "swing":
            g.facing = -1
            if self.should_collect():
                g.state = "collect"
                return
            if self.need() <= 0:
                g.state = "rest"
                return
            g.pose = "raised"
            g.swing_acc += self.hit_speed
            while g.swing_acc >= 1:
                g.swing_acc -= 1
                self.hit_rock()
                g.pose = "struck"

        elif st == "collect":
            if not (len(g.carrying) < self.carry and self.need() > 0 and self.pile.total() > 0):
                g.crouch = 0
                g.state = "to_hole" if g.carrying else "to_rock"
                return
            target = self.nearest_pile_column()
            if g.x != target:
                self.walk_to(target, carrying=bool(g.carrying))
            elif g.crouch < 1:
                g.crouch += 1
                g.pose = "crouch"
            else:
                g.carrying.append(self.pile.pop(target))
                g.crouch = 0
                g.pose = "carry0"

        elif st == "to_hole":
            if self.walk_to(self.throw_x, carrying=True):
                g.state = "throw"
                g.facing = 1
                g.throw_phase = 0

        elif st == "throw":
            g.facing = 1
            if not g.carrying:
                g.pose = "idle"
                self.next_after_throw()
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
                sx, sy = g.x + 2, self.foot_row(g.x) - 1
                T = max(3, round(abs(tx - sx) / 1.5))
                self.launch(sx, sy, tx, self.hole.top_row(tx), T, "hole")

        elif st == "rest":
            g.pose = "idle"
            if self.need() > 0:
                g.state = "collect" if self.should_collect() else "to_rock"

        elif st == "cheer":
            g.pose = "cheer"

    # ---------------- input ---------------------------------------------
    def handle_key(self, key):
        if self.phase != "menu":
            return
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
            if not self.hole.contains(x) and not self.pile.contains(x) \
                    and not (self.rock_x <= x <= self.rock_right) \
                    and min(abs(x - self.work_x), abs(x - self.throw_x)) > 2:
                b.put(x, gy - 1, "⢀" if x % 2 else "⡀", C_GRASS)

        # rock
        cracks = int(len(ROCK_CRACKS) * self.rock_damage / max(1, self.hits_per_stone))
        rock_lines = [list(r) for r in ROCK_TEMPLATE]
        for i in range(cracks):
            cx, cy = ROCK_CRACKS[i]
            rock_lines[cy][cx] = "╳" if i % 2 else "░"
        rock_top = gy - len(ROCK_TEMPLATE)
        b.sprite(self.rock_x, rock_top, ["".join(r) for r in rock_lines],
                 C_SPARK if self.rock_flash else C_ROCK, bold=bool(self.rock_flash))

        # settled stones
        for stack in (self.pile, self.hole):
            for x, col in stack.cols.items():
                for i, glyph in enumerate(col):
                    b.put(x, stack.base_row - i, glyph, C_STONE)

        # guy
        g = self.guy
        lines = SPRITES.get(g.pose, SPRITES["idle"])
        body = 1
        if g.facing < 0:
            lines = mirrored(lines)
            body = len(lines[0]) - 2
        foot = self.foot_row(g.x)
        b.sprite(g.x - body, foot - len(lines) + 1, lines, C_GUY, bold=True)
        if g.carrying and g.pose.startswith(("carry", "crouch", "windup", "idle")):
            n = len(g.carrying)
            per_row = 3
            for i in range(n):
                row, colx = divmod(i, per_row)
                width = min(per_row, n - row * per_row)
                b.put(g.x - width // 2 + colx, foot - 3 - row, "▪", C_STONE, bold=True)

        # flying / rolling stones
        for s in self.stones:
            b.put(s.x, s.y, "●" if s.state == "fly" else s.glyph, C_STONE, bold=True)

        # particles
        for p in self.particles:
            if p.y < gy or not (0 <= int(round(p.x)) < self.W):
                b.put(p.x, p.y, p.ch, p.color)

        self.render_header(b)
        b.text(1, self.H - 1, " [q] quit ", C_DIM)
        b.text(12, self.H - 1, f"tick {self.tick_count}  ·  {FPS} FPS", C_DIM)
        if self.phase == "menu":
            self.render_menu(b)
        return b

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
        stats = (f" Hit {self.hit_speed * FPS:.2f}/s │ Str {strength} │ "
                 f"Legs {self.walk_speed * FPS:.1f}/s │ Carry {self.carry} │ "
                 f"Pile {self.pile.total()} │ Placed {self.total_stones}")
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


# --------------------------------------------------------------------------
# curses front-end
# --------------------------------------------------------------------------
MIN_W, MIN_H = 64, 22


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
        C_GUY:    (214 if rich else curses.COLOR_CYAN, bg),
        C_DUST:   (250 if rich else curses.COLOR_WHITE, bg),
        C_UI:     (39 if rich else curses.COLOR_BLUE, bg),
        C_TITLE:  (213 if rich else curses.COLOR_MAGENTA, bg),
        C_GRASS:  (71 if rich else curses.COLOR_GREEN, bg),
        C_HILITE: (curses.COLOR_BLACK, 220 if rich else curses.COLOR_YELLOW),
        C_CLOUD:  (255 if rich else curses.COLOR_WHITE, bg),
        C_SPARK:  (220 if rich else curses.COLOR_YELLOW, bg),
        C_DIM:    (240 if rich else curses.COLOR_WHITE, bg),
    }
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


def run(stdscr):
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

    game = Game(min(W, 100), H)
    next_tick = time.monotonic()
    while True:
        key = stdscr.getch()
        while key != -1:
            if key in (ord("q"), ord("Q")):
                return
            game.handle_key(key)
            key = stdscr.getch()

        now = time.monotonic()
        if now >= next_tick:
            game.tick()
            next_tick += TICK
            if now - next_tick > 1:     # fell far behind (e.g. suspended)
                next_tick = now + TICK
            stdscr.erase()
            draw(stdscr, game.render())
            stdscr.refresh()
        time.sleep(0.01)


def demo(ticks):
    """Headless run: simulate, auto-pick upgrades, print the final frame."""
    game = Game(80, 24, seed=1)
    for _ in range(ticks):
        game.tick()
        if game.phase == "menu":
            game.apply_upgrade(UPGRADES[game.holes_filled % len(UPGRADES)])
    print("\n".join(game.render().lines()))
    print(f"\nholes filled: {game.holes_filled}  stones placed: {game.total_stones}")


if __name__ == "__main__":
    if len(sys.argv) > 2 and sys.argv[1] == "--demo":
        demo(int(sys.argv[2]))
    else:
        try:
            curses.wrapper(run)
        except KeyboardInterrupt:
            pass
