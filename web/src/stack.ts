import { minBy } from "./pymath.ts";
import type { Rng } from "./rng.ts";
import type { SideIdx } from "./theme.ts";

/** A stone that has settled; it keeps its side's colour. */
export interface SettledStone {
  readonly glyph: string;
  readonly side: SideIdx;
}

/** Columns of stones: the pile beside a rock, or the hole. baseRow is the
 * screen row the first stone sits in; each stone stacks one row higher. `tol`
 * is how steep a slope may be before a stone rolls off (1 = sandpile, 0 =
 * levels out flat). */
export class Stack {
  readonly x0: number;
  readonly x1: number;
  readonly baseRow: number;
  readonly tol: number;
  /** Most stones per column; Infinity for a pile. */
  readonly maxH: number;
  /** The columns' x positions, left to right. */
  readonly xs: readonly number[];
  private readonly cols: SettledStone[][];

  constructor(x0: number, x1: number, baseRow: number, tol: number, maxH = Infinity) {
    this.x0 = x0;
    this.x1 = x1;
    this.baseRow = baseRow;
    this.tol = tol;
    this.maxH = maxH;
    this.xs = Array.from({ length: x1 - x0 + 1 }, (_, i) => x0 + i);
    this.cols = this.xs.map(() => []);
  }

  contains(x: number): boolean {
    return x >= this.x0 && x <= this.x1;
  }

  column(x: number): SettledStone[] {
    const col = this.cols[x - this.x0];
    if (!col) throw new Error(`no column at ${x}`);
    return col;
  }

  height(x: number): number {
    return this.column(x).length;
  }

  total(): number {
    return this.cols.reduce((n, c) => n + c.length, 0);
  }

  get width(): number {
    return this.x1 - this.x0 + 1;
  }

  capacity(): number {
    return this.width * this.maxH;
  }

  /** Row a newly landed stone at column x would occupy. */
  topRow(x: number): number {
    return this.baseRow - this.height(x);
  }

  add(x: number, stone: SettledStone): void {
    this.column(x).push(stone);
  }

  pop(x: number): SettledStone {
    const stone = this.column(x).pop();
    if (!stone) throw new Error(`no stone at ${x}`);
    return stone;
  }

  /** Where a stone resting on column x rolls next, or null if stable. */
  rollStep(x: number, rng: Rng): number | null {
    const h = this.height(x);
    if (h >= this.maxH) {
      const open = this.xs.filter((c) => this.height(c) < this.maxH);
      if (open.length === 0) return null;
      return x + (minBy(open, (c) => Math.abs(c - x)) > x ? 1 : -1);
    }
    const cands = [x - 1, x + 1].filter(
      (n) => this.contains(n) && this.height(n) < h - this.tol);
    if (cands.length === 0) return null;
    const low = Math.min(...cands.map((n) => this.height(n)));
    return rng.choice(cands.filter((n) => this.height(n) === low));
  }
}
