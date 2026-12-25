import { KEYMAPS, type Keymap } from "./keys.ts";
import { pyRound } from "./pymath.ts";
import { type Pose, ROCK_TEMPLATE } from "./sprites.ts";
import { type SettledStone, Stack } from "./stack.ts";
import { C_GUY_S, C_HILITE_S, C_ROCK_S, C_STONE_S, SIDE_NAMES, type SideIdx } from "./theme.ts";

export const FPS = 5;

/** -1 or +1: a direction along the ground. */
export type Dir = -1 | 1;

export type GuyState =
  | "to_rock" | "swing" | "collect" | "to_hole" | "throw" | "rest" | "cheer";

export class Guy {
  readonly side: Side; // the side he works for (and is coloured as)
  readonly slot: number; // which work/throw spot on his side he uses
  x: number;
  facing: Dir;
  state: GuyState = "to_rock";
  pose: Pose = "idle";
  carrying: SettledStone[] = [];
  walkAcc = 0;
  swingAcc = 0;
  steps = 0;
  crouch = 0;
  throwPhase = 0;

  constructor(side: Side, x: number, slot: number) {
    this.side = side;
    this.x = x;
    this.slot = slot;
    this.facing = side.faceRock;
  }
}

export const UPGRADES = ["speed", "strength", "legs", "carry"] as const;
export type Upgrade = (typeof UPGRADES)[number];
export const SHOP_ITEMS = ["house", "guy"] as const;
export type ShopItem = (typeof SHOP_ITEMS)[number];

export interface UpgradeOption {
  readonly key: Upgrade;
  readonly name: string;
  /** 'now→next', compact enough for a half-screen panel. */
  readonly change: string;
}

export interface ShopOption {
  readonly key: ShopItem;
  readonly name: string;
  readonly cost: number;
  readonly available: boolean;
  readonly note: string;
}

const MAX_HIT_SPEED = 2.0; // hits per tick

/** One competing side of the hole: a rock, the spot its guys mine from, the
 * pile the broken stones land in, and everything the side owns: its skills
 * (power-ups), coins, diamonds, houses, guys and its shop / skills panels. */
export class Side {
  static readonly ROCK_W = ROCK_TEMPLATE[0].length;

  readonly idx: SideIdx;
  readonly name: string;
  readonly keys: Keymap;
  readonly rockColor: number;
  readonly stoneColor: number;
  readonly guyColor: number;
  readonly hiliteColor: number;

  /** Points away from the hole: -1 is the left side, +1 the right. */
  readonly out: Dir;
  readonly rockX: number; // leftmost column of the rock
  readonly rockInner: number; // the rock column facing the hole
  readonly workX: number; // guy's body column when mining
  readonly pile: Stack;
  readonly nearCols: readonly number[]; // rock stones land in these pile columns
  readonly faceRock: Dir;
  readonly faceHole: Dir;
  rockDamage = 0;
  rockFlash = 0;

  // skills (raised by power-ups bought with diamonds)
  hitSpeed = 0.25; // hits per tick
  hitsPerStone = 3;
  stonesPerBreak = 1;
  walkSpeed = 1.0; // cells per tick
  carry = 1;
  readonly levels: Record<Upgrade, number> = { speed: 0, strength: 0, legs: 0, carry: 0 };

  // economy
  coins = 0; // 1 per stone this side lands in the hole
  diamonds = 0; // meta currency: earned per filled hole, buys skills
  houses = 0; // each lets the side have one more guy
  readonly guys: Guy[] = [];
  placedTotal = 0; // stones this side has landed in any hole
  placedHole = 0; // ... in the current hole

  // UI: this side's shop and skills panels (at most one open at a time)
  shopOpen = false;
  shopSel = 0;
  skillsOpen = false;
  skillsSel = 0;

  constructor(idx: SideIdx, out: Dir, rockX: number, workX: number, pile: Stack) {
    this.idx = idx;
    this.name = SIDE_NAMES[idx];
    this.keys = KEYMAPS[idx];
    this.rockColor = C_ROCK_S[idx];
    this.stoneColor = C_STONE_S[idx];
    this.guyColor = C_GUY_S[idx];
    this.hiliteColor = C_HILITE_S[idx];
    this.out = out;
    this.rockX = rockX;
    this.rockInner = out < 0 ? rockX + Side.ROCK_W - 1 : rockX;
    this.workX = workX;
    this.pile = pile;
    this.faceRock = out;
    this.faceHole = out < 0 ? 1 : -1;
    this.nearCols = [...pile.xs]
      .sort((a, b) => Math.abs(a - this.rockInner) - Math.abs(b - this.rockInner))
      .slice(0, 7);
  }

  /** Guy's body column when throwing into `hole` from this side. */
  throwX(hole: Stack): number {
    return this.out < 0 ? hole.x0 - 2 : hole.x1 + 2;
  }

  rockContains(x: number): boolean {
    return x >= this.rockX && x < this.rockX + Side.ROCK_W;
  }

  /** A fresh side laid out as this one reflected about the screen centre. */
  mirror(w: number, idx: SideIdx): Side {
    const m = (x: number) => w - 1 - x;
    const p = this.pile;
    const pile = new Stack(m(p.x1), m(p.x0), p.baseRow, p.tol, p.maxH);
    return new Side(idx, this.out < 0 ? 1 : -1, m(this.rockX) - (Side.ROCK_W - 1),
      m(this.workX), pile);
  }

  // ---------------- skills --------------------------------------------
  upgradeOptions(): UpgradeOption[] {
    const strength = this.hitsPerStone > 1
      ? `${this.hitsPerStone}→${this.hitsPerStone - 1} hits/stone`
      : `${this.stonesPerBreak}→${this.stonesPerBreak + 1}/break`;
    const hit = this.hitSpeed * FPS;
    const hitNext = Math.min(MAX_HIT_SPEED, this.hitSpeed + 0.15) * FPS;
    const legs = this.walkSpeed * FPS;
    return [
      { key: "speed", name: "Hit speed", change: `${hit.toFixed(2)}→${hitNext.toFixed(2)}/s` },
      { key: "strength", name: "Strength", change: strength },
      { key: "legs", name: "Legs", change: `${legs.toFixed(1)}→${(legs + 0.5 * FPS).toFixed(1)}/s` },
      { key: "carry", name: "Carry", change: `${this.carry}→${this.carry + 1} stones` },
    ];
  }

  /** True if skill `key` can't go any higher (hit speed is capped). */
  skillMaxed(key: Upgrade): boolean {
    return key === "speed" && this.hitSpeed >= MAX_HIT_SPEED;
  }

  /** Diamonds the next level of skill `key` costs: its level + 1. */
  skillCost(key: Upgrade): number {
    return this.levels[key] + 1;
  }

  applyUpgrade(key: Upgrade): void {
    this.levels[key] += 1;
    if (key === "speed") this.hitSpeed = Math.min(MAX_HIT_SPEED, this.hitSpeed + 0.15);
    else if (key === "legs") this.walkSpeed += 0.5;
    else if (key === "carry") this.carry += 1;
    else if (this.hitsPerStone > 1) this.hitsPerStone -= 1;
    else this.stonesPerBreak += 1;
  }

  // ---------------- shop ----------------------------------------------
  houseCost(): number {
    // multiplied out because engines' pow() can differ in the last digit
    let cost = 25;
    for (let i = 0; i < this.houses; i++) cost *= 1.5;
    return pyRound(cost);
  }

  guyCost(): number {
    let cost = 50;
    for (let i = 1; i < this.guys.length; i++) cost *= 2;
    return cost;
  }

  /** The first guy needs no house; each house adds room for one more. */
  guyCap(): number {
    return 1 + this.houses;
  }

  shopOptions(): ShopOption[] {
    const house = this.houseCost();
    const guy = this.guyCost();
    let guyOk = false;
    let guyNote: string;
    if (this.guys.length >= this.guyCap()) guyNote = "no house";
    else if (this.coins < guy) guyNote = "no coins";
    else {
      guyOk = true;
      guyNote = `guys ${this.guys.length}/${this.guyCap()}`;
    }
    const houseOk = this.coins >= house;
    return [
      {
        key: "house", name: "Build a house", cost: house, available: houseOk,
        note: houseOk ? `houses ${this.houses}` : "no coins",
      },
      { key: "guy", name: "Buy a guy", cost: guy, available: guyOk, note: guyNote },
    ];
  }
}
