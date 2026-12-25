// The simulation. A port of terminal/game.py, which stays the reference: keep
// the order of random draws and of arithmetic the same, or the two versions
// drift apart.
import { GRID_H, GRID_W } from "./grid.ts";
import { keyAction, type SideAction } from "./keys.ts";
import { minBy, pyRound } from "./pymath.ts";
import { Rng } from "./rng.ts";
import {
  type Dir, FPS, Guy, SHOP_ITEMS, type ShopItem, Side, UPGRADES, type Upgrade,
} from "./side.ts";
import { BRAILLE_DUST, BRAILLE_SPARK, CLOUD_SHAPES, STONE_GLYPHS } from "./sprites.ts";
import { Stack } from "./stack.ts";
import { C_DUST, C_SPARK } from "./theme.ts";

const GRAVITY = 0.6; // cells / tick^2
const PILE_ROWS = 4; // guys stop mining at about this average pile height
const DIAMONDS_PER_HOLE = 1; // each side, for every filled hole
const DIAMONDS_WIN_BONUS = 1; // extra for the side that placed more stones in it

// Extra guys stand a little to either side of their side's first one: mining
// spots alternate 0, +1, -1, +2, -2 (towards / away from the hole), throwing
// spots step back from the hole edge.
const SLOT_DX = [0, 1, -1, 2, -2] as const;

/** A stone in the air or rolling to rest. */
export interface Stone {
  x: number;
  y: number;
  vx: number;
  vy: number;
  t: number; // ticks flown
  readonly flight: number; // ticks the flight takes
  readonly tx: number; // column it is aimed at
  readonly stack: Stack; // what it lands in (a pile or the hole)
  readonly glyph: string;
  readonly side: Side; // whose stone it is (colour, coin credit)
  state: "fly" | "roll";
}

export interface Particle {
  x: number;
  y: number;
  readonly vx: number;
  vy: number;
  life: number;
  readonly ch: string;
  readonly color: number;
  readonly gravity: number;
}

export interface Cloud {
  x: number;
  readonly y: number;
  readonly shape: readonly [string, string];
  readonly speed: number;
}

/** How the hole just filled was won. */
export interface HoleResult {
  readonly winner: Side | null; // null for a draw
  readonly bonus: number; // coins
  readonly gems: readonly [number, number]; // diamonds, by side
}

export class Game {
  readonly W = GRID_W;
  readonly H = GRID_H;
  readonly rng: Rng;
  tickCount = 0;
  speed = 1; // debug sim-speed multiplier (display only)

  readonly groundY: number;
  readonly maxDepth: number;
  readonly maxWidth: number;
  readonly sides: readonly [Side, Side];

  // the shared hole both sides race to fill
  holesFilled = 0;
  holeW = 3;
  holeD = 2;
  hole: Stack;
  private holePending: Map<number, number>; // stones in the air, by column

  result: HoleResult | null = null;
  stones: Stone[] = [];
  particles: Particle[] = [];
  readonly clouds: Cloud[];
  phase: "play" | "celebrate" = "play";
  private timer = 0;

  /** `random` returns numbers in [0, 1), like Math.random. */
  constructor(random: () => number = Math.random) {
    this.rng = new Rng(random);
    this.groundY = this.H - 10;
    this.maxDepth = this.H - this.groundY - 3;

    // Left side is laid out from the screen edge inwards, the right side is
    // its mirror image, and the hole sits centred between them. The widest
    // hole still leaves each pile 8 columns plus a 4-column gap.
    const rockX = 2;
    const workX = rockX + Side.ROCK_W - 1 + 4;
    const pileX0 = workX + 3;
    this.maxWidth = this.W - 2 * (pileX0 + 11);
    const pileX1 = Math.floor((this.W - this.maxWidth) / 2) - 4;
    const green = new Side(0, -1, rockX, workX,
      new Stack(pileX0, pileX1, this.groundY - 1, 1));
    this.sides = [green, green.mirror(this.W, 1)];

    this.hole = this.makeHole();
    this.holePending = new Map();

    this.clouds = [0, 1, 2].map(() => ({
      x: this.rng.uniform(0, this.W),
      y: this.rng.randint(5, this.groundY - 7),
      shape: this.rng.choice(CLOUD_SHAPES),
      speed: this.rng.uniform(0.04, 0.1),
    }));

    for (const side of this.sides) this.addGuy(side); // each side starts with one guy
  }

  // ---------------- helpers -------------------------------------------
  get guys(): Guy[] {
    return [...this.sides[0].guys, ...this.sides[1].guys];
  }

  get totalStones(): number {
    return this.sides[0].placedTotal + this.sides[1].placedTotal;
  }

  other(side: Side): Side {
    return side.idx === 0 ? this.sides[1] : this.sides[0];
  }

  private addGuy(side: Side): void {
    side.guys.push(new Guy(side, side.throwX(this.hole), side.guys.length));
  }

  private makeHole(): Stack {
    const x0 = Math.floor((this.W - this.holeW) / 2); // centred; grows both ways
    return new Stack(x0, x0 + this.holeW - 1, this.groundY + this.holeD - 1, 0, this.holeD);
  }

  private pending(x: number): number {
    return this.holePending.get(x) ?? 0;
  }

  /** Stones flying or rolling towards `stack`. */
  private inflight(stack: Stack): number {
    return this.stones.filter((s) => s.stack === stack).length;
  }

  /** Stones still required for the hole beyond what's already on the way
   * (from either side: they race for the same stones). */
  private need(): number {
    return this.hole.capacity() - this.hole.total() - this.inflight(this.hole)
      - this.guys.reduce((n, g) => n + g.carrying.length, 0);
  }

  /** The row a guy's feet are in at column x: on a pile or on the ground. */
  footRow(x: number): number {
    for (const side of this.sides) {
      if (side.pile.contains(x)) return side.pile.topRow(x);
    }
    return this.groundY - 1;
  }

  private launch(sx: number, sy: number, tx: number, ty: number, T: number,
    stack: Stack, side: Side): void {
    this.stones.push({
      x: sx,
      y: sy,
      vx: (tx - sx) / T,
      vy: (ty - sy - GRAVITY * T * (T + 1) / 2) / T,
      t: 0,
      flight: T,
      tx,
      stack,
      glyph: this.rng.choice(STONE_GLYPHS),
      side,
      state: "fly",
    });
  }

  private dust(x: number, y: number, n: number, spread = 0.8): void {
    for (let i = 0; i < n; i++) {
      this.particles.push({
        x,
        y,
        vx: this.rng.uniform(-spread, spread),
        vy: this.rng.uniform(-0.8, -0.1),
        life: this.rng.randint(2, 4),
        ch: this.rng.choice(BRAILLE_DUST),
        color: C_DUST,
        gravity: 0.15,
      });
    }
  }

  // ---------------- holes and diamonds --------------------------------
  /** The hole is full: the side that placed more stones in it wins a bonus of
   * half its capacity in coins (none on a draw). */
  private finishHole(): void {
    const [a, b] = this.sides;
    const winner = a.placedHole === b.placedHole ? null : a.placedHole > b.placedHole ? a : b;
    const bonus = winner ? Math.floor(this.hole.capacity() / 2) : 0;
    if (winner) winner.coins += bonus;
    const gems: [number, number] = [0, 0];
    for (const side of this.sides) {
      const won = DIAMONDS_PER_HOLE + (side === winner ? DIAMONDS_WIN_BONUS : 0);
      gems[side.idx] = won;
      side.diamonds += won;
      for (let i = 0; i < won; i++) {
        this.particles.push({
          x: this.rng.uniform(this.hole.x0, this.hole.x1 + 1),
          y: this.groundY - 1,
          vx: side.out * this.rng.uniform(0.2, 0.5),
          vy: this.rng.uniform(-1.0, -0.6),
          life: this.rng.randint(6, 9),
          ch: "◆",
          color: side.guyColor,
          gravity: 0.05,
        });
      }
    }
    this.result = { winner, bonus, gems };
    this.phase = "celebrate";
    this.timer = 3 * FPS;
    for (const g of this.guys) g.state = "cheer";
  }

  /** Next hole is bigger: alternately wider / deeper. */
  private nextHole(): void {
    this.holesFilled += 1;
    const wider = this.holesFilled % 2 === 1;
    if (wider && this.holeW < this.maxWidth) this.holeW += 1;
    else if (this.holeD < this.maxDepth) this.holeD += 1;
    else if (this.holeW < this.maxWidth) this.holeW += 1;
    this.hole = this.makeHole();
    this.holePending = new Map();
    for (const side of this.sides) side.placedHole = 0;
    for (const g of this.guys) g.state = "rest";
    this.phase = "play";
  }

  // ---------------- shop ----------------------------------------------
  /** Spend `side`'s coins on a shop item for that side. Returns true if it
   * was bought. */
  buy(side: Side, key: ShopItem): boolean {
    const opt = side.shopOptions().find((o) => o.key === key);
    if (!opt || !opt.available) return false;
    side.coins -= opt.cost;
    if (key === "house") side.houses += 1;
    else this.addGuy(side);
    return true;
  }

  /** Spend `side`'s diamonds on the next level of skill `key`. Returns true
   * if it was bought. */
  buySkill(side: Side, key: Upgrade): boolean {
    const cost = side.skillCost(key);
    if (side.diamonds < cost || side.skillMaxed(key)) return false;
    side.diamonds -= cost;
    side.applyUpgrade(key);
    return true;
  }

  // ---------------- simulation ----------------------------------------
  tick(): void {
    this.tickCount += 1;
    this.updateClouds();
    this.updateParticles();
    if (this.phase === "play") {
      for (const g of this.guys) this.updateGuy(g);
      this.updateStones();
      for (const side of this.sides) {
        if (side.rockFlash) side.rockFlash -= 1;
      }
      if (this.hole.total() >= this.hole.capacity() && !this.inflight(this.hole)) {
        this.finishHole();
      }
      return;
    }
    for (const g of this.guys) {
      g.pose = (this.tickCount + g.slot) % 2 ? "cheer" : "idle";
    }
    for (let i = 0; i < 3; i++) {
      this.particles.push({
        x: this.rng.uniform(this.hole.x0, this.hole.x1 + 1),
        y: this.groundY - 1,
        vx: this.rng.uniform(-0.3, 0.3),
        vy: this.rng.uniform(-1.2, -0.6),
        life: this.rng.randint(3, 6),
        ch: this.rng.choice(BRAILLE_SPARK),
        color: C_SPARK,
        gravity: 0.05,
      });
    }
    this.timer -= 1;
    if (this.timer <= 0) this.nextHole();
  }

  private updateClouds(): void {
    for (const c of this.clouds) {
      c.x -= c.speed;
      if (c.x < -c.shape[1].length) c.x = this.W + this.rng.randint(0, 10);
    }
  }

  private updateParticles(): void {
    for (const p of this.particles) {
      p.x += p.vx;
      p.y += p.vy;
      p.vy += p.gravity;
      p.life -= 1;
    }
    this.particles = this.particles.filter((p) => p.life > 0);
  }

  private updateStones(): void {
    const settled = new Set<Stone>();
    for (const s of this.stones) {
      const stack = s.stack;
      if (s.state === "fly") {
        s.t += 1;
        s.vy += GRAVITY;
        s.x += s.vx;
        s.y += s.vy;
        if (s.t >= s.flight) {
          s.x = s.tx;
          s.y = stack.topRow(s.tx);
          s.state = "roll";
          if (stack === this.hole) this.holePending.set(s.tx, this.pending(s.tx) - 1);
          this.dust(s.x, s.y, 2, 0.6);
        }
        continue;
      }
      const next = stack.rollStep(s.x, this.rng);
      if (next !== null) {
        s.x = next;
        s.y = stack.topRow(next);
        continue;
      }
      stack.add(s.x, { glyph: s.glyph, side: s.side.idx });
      settled.add(s);
      if (stack === this.hole) {
        s.side.placedTotal += 1;
        s.side.placedHole += 1;
        s.side.coins += 1;
        this.particles.push({
          x: s.x, y: this.groundY - 1, vx: 0, vy: -0.5, life: 4, ch: "c",
          color: s.side.guyColor, gravity: 0.05,
        });
      }
    }
    if (settled.size) this.stones = this.stones.filter((s) => !settled.has(s));
  }

  /** Guy g's body column when mining `side`'s rock. */
  private workSpot(side: Side, g: Guy): number {
    const x = side.workX - side.out * SLOT_DX[g.slot % SLOT_DX.length]!;
    // keep the guy between the rock (pick in reach) and the pile
    const d = Math.max(3, Math.min(6, (x - side.rockInner) * -side.out));
    return side.rockInner - side.out * d;
  }

  /** Guy g's body column when throwing into the hole from `side`. */
  private throwSpot(side: Side, g: Guy): number {
    return side.throwX(this.hole) + side.out * Math.min(g.slot, 3);
  }

  /** Walk g towards column `target`. Returns true once he is there. */
  private walkTo(g: Guy, target: number, carrying: boolean): boolean {
    const dir: Dir = target > g.x ? 1 : -1;
    if (g.x !== target) g.facing = dir;
    g.walkAcc += g.side.walkSpeed;
    while (g.walkAcc >= 1 && g.x !== target) {
      g.x += dir;
      g.walkAcc -= 1;
      g.steps += 1;
    }
    const odd = g.steps % 2 === 1;
    g.pose = carrying ? (odd ? "carry1" : "carry0") : odd ? "walk1" : "walk0";
    if (g.x !== target) return false;
    g.walkAcc = 0;
    return true;
  }

  private hitRock(side: Side): void {
    side.rockDamage += 1;
    side.rockFlash = 1;
    this.dust(side.rockInner - side.out, this.groundY - 2, 4);
    if (side.rockDamage < side.hitsPerStone) return;
    side.rockDamage = 0;
    const sx = side.rockInner + side.out;
    for (let i = 0; i < side.stonesPerBreak; i++) {
      const tx = this.rng.choice(side.nearCols);
      this.launch(sx, this.groundY - 4, tx, side.pile.topRow(tx), this.rng.randint(4, 6),
        side.pile, side);
    }
    this.dust(sx, this.groundY - 4, 5, 1.0);
  }

  private shouldCollect(g: Guy): boolean {
    const n = this.need();
    return n > 0 && g.side.pile.total() >= Math.min(g.side.carry, n);
  }

  /** The pile column with stones nearest to g; of two, the right-hand one. */
  private nearestPileColumn(g: Guy): number {
    const pile = g.side.pile;
    const cols = pile.xs.filter((c) => pile.height(c) > 0).reverse();
    return minBy(cols, (c) => Math.abs(c - g.x));
  }

  /** The hole column with the fewest stones in it or on their way to it;
   * equals are settled by a random draw per column. */
  private aimColumn(): number {
    let best = this.hole.x0;
    let bestLoad = Infinity;
    let bestDraw = Infinity;
    for (const c of this.hole.xs) {
      const load = this.hole.height(c) + this.pending(c);
      const draw = this.rng.random();
      if (load < bestLoad || (load === bestLoad && draw < bestDraw)) {
        best = c;
        bestLoad = load;
        bestDraw = draw;
      }
    }
    return best;
  }

  private updateGuy(g: Guy): void {
    const side = g.side;
    switch (g.state) {
      case "to_rock":
        if (this.walkTo(g, this.workSpot(side, g), g.carrying.length > 0)) {
          g.state = "swing";
          g.facing = side.faceRock;
          g.pose = "idle";
        }
        return;

      case "swing": {
        g.facing = side.faceRock;
        if (this.shouldCollect(g)) {
          g.state = "collect";
          return;
        }
        // stop mining once the pile (plus stones still flying to it) covers
        // what the hole needs, or is as big as fits on screen: with several
        // guys on one rock it would otherwise grow without bound
        const target = Math.min(this.need(), side.pile.width * PILE_ROWS);
        if (side.pile.total() + this.inflight(side.pile) >= target) {
          g.state = "rest";
          return;
        }
        g.pose = "raised";
        g.swingAcc += side.hitSpeed;
        while (g.swingAcc >= 1) {
          g.swingAcc -= 1;
          this.hitRock(side);
          g.pose = "struck";
        }
        return;
      }

      case "collect": {
        if (g.carrying.length >= side.carry || this.need() <= 0 || side.pile.total() === 0) {
          g.crouch = 0;
          g.state = g.carrying.length ? "to_hole" : "to_rock";
          return;
        }
        const target = this.nearestPileColumn(g);
        if (g.x !== target) {
          this.walkTo(g, target, g.carrying.length > 0);
        } else if (g.crouch < 1) {
          g.crouch += 1;
          g.pose = "crouch";
        } else {
          g.carrying.push(side.pile.pop(target));
          g.crouch = 0;
          g.pose = "carry0";
        }
        return;
      }

      case "to_hole":
        if (this.walkTo(g, this.throwSpot(side, g), true)) {
          g.state = "throw";
          g.facing = side.faceHole;
          g.throwPhase = 0;
        }
        return;

      case "throw": {
        g.facing = side.faceHole;
        if (!g.carrying.length) {
          g.pose = "idle";
          if (this.need() <= 0) g.state = "rest";
          else g.state = this.shouldCollect(g) ? "collect" : "to_rock";
        } else if (g.throwPhase === 0) {
          g.pose = "windup";
          g.throwPhase = 1;
        } else {
          g.pose = "release";
          g.throwPhase = 0;
          g.carrying.pop();
          const tx = this.aimColumn();
          this.holePending.set(tx, this.pending(tx) + 1);
          const sx = g.x + 2 * g.facing;
          const sy = this.footRow(g.x) - 1;
          const T = Math.max(3, pyRound(Math.abs(tx - sx) / 1.5));
          this.launch(sx, sy, tx, this.hole.topRow(tx), T, this.hole, side);
        }
        return;
      }

      case "rest":
        g.pose = "idle";
        if (this.need() > 0) g.state = this.shouldCollect(g) ? "collect" : "to_rock";
        return;

      case "cheer":
        g.pose = "cheer";
        return;
    }
  }

  // ---------------- input ---------------------------------------------
  closePanels(): void {
    for (const side of this.sides) side.shopOpen = side.skillsOpen = false;
  }

  /** Escape closes every panel; any other key goes to the side whose keymap
   * holds it. */
  handleKey(key: string): void {
    if (key === "Escape") {
      this.closePanels();
      return;
    }
    for (const side of this.sides) {
      const action = keyAction(side.keys, key);
      if (action !== null) {
        this.handleSideAction(side, action);
        return;
      }
    }
  }

  /** Open / close a side's shop or skills panel (one at a time; the sim never
   * stops), or move / buy in whichever is open. A number picks and buys that
   * row. */
  handleSideAction(side: Side, action: SideAction | number): void {
    if (action === "shop") {
      side.shopOpen = !side.shopOpen;
      side.skillsOpen = false;
    } else if (action === "skills") {
      side.skillsOpen = !side.skillsOpen;
      side.shopOpen = false;
    } else if (side.skillsOpen) {
      side.skillsSel = this.useList(UPGRADES, side.skillsSel, action,
        (key) => this.buySkill(side, key));
    } else if (side.shopOpen) {
      side.shopSel = this.useList(SHOP_ITEMS, side.shopSel, action,
        (key) => this.buy(side, key));
    }
  }

  /** Apply an action to an open panel's list. Returns the new selection. */
  private useList<T>(items: readonly T[], sel: number,
    action: "up" | "down" | "confirm" | number, buy: (item: T) => void): number {
    const n = items.length;
    if (action === "up") return (sel + n - 1) % n;
    if (action === "down") return (sel + 1) % n;
    const row = action === "confirm" ? sel : action;
    const item = items[row];
    if (item === undefined) return sel;
    buy(item);
    return row;
  }
}
