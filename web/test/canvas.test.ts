import assert from "node:assert/strict";
import { test } from "node:test";
import { Game } from "../src/game.ts";
import { GRID_H, GRID_W } from "../src/grid.ts";
import { fitGrid } from "../src/layout.ts";
import { STYLES, xterm } from "../src/palette.ts";
import { render } from "../src/render.ts";
import { glyphShapes } from "../src/shapes.ts";
import { C_GUY_S, C_HILITE_S, C_SPARK } from "../src/theme.ts";

// Cell widths at 720p, 1080p and 4K, and an odd one.
const WIDTHS = [9, 14, 28, 11];

test("the grid fits each TV resolution with a margin", () => {
  assert.deepEqual(fitGrid(1920, 1080), { cellW: 14, cellH: 28, x: 64, y: 36 });
  assert.deepEqual(fitGrid(3840, 2160), { cellW: 28, cellH: 56, x: 128, y: 72 });
  assert.deepEqual(fitGrid(1280, 720), { cellW: 9, cellH: 18, x: 64, y: 36 });
  const { cellW, cellH } = fitGrid(1000, 3000);
  assert.ok(GRID_W * cellW <= 1000 && GRID_H * cellH <= 3000);
});

/** The pixels a glyph's rectangles cover, as "x,y". */
function pixels(ch: string, w: number): Set<string> {
  const out = new Set<string>();
  for (const s of glyphShapes(ch, w, 2 * w) ?? []) {
    assert.equal(s.kind, "rect", ch);
    if (s.kind !== "rect") continue;
    for (const v of [s.x, s.y, s.w, s.h]) assert.ok(Number.isInteger(v), `${ch} is on whole pixels`);
    assert.ok(s.x >= 0 && s.y >= 0 && s.x + s.w <= w && s.y + s.h <= 2 * w, `${ch} stays in its cell`);
    for (let y = s.y; y < s.y + s.h; y++) for (let x = s.x; x < s.x + s.w; x++) out.add(`${x},${y}`);
  }
  return out;
}

test("blocks fill their part of the cell exactly", () => {
  for (const w of WIDTHS) {
    const full = pixels("█", w).size;
    assert.equal(full, 2 * w * w);
    for (const [a, b] of ["▀▄", "▌▐", "▘▟", "▝▙", "▖▜", "▗▛", "▚▞"].map((s) => s.split(""))) {
      const pa = pixels(a!, w);
      const pb = pixels(b!, w);
      assert.equal(pa.size + pb.size, full, `${a} and ${b}`);
      assert.equal(new Set([...pa, ...pb]).size, full, `${a} and ${b}`);
    }
  }
});

test("lines meet the lines in the next cell", () => {
  for (const w of WIDTHS) {
    // which rows are drawn at the left / right edge, which columns at the top / bottom
    const edge = (ch: string, side: "left" | "right" | "top" | "bottom") =>
      [...pixels(ch, w)].map((p) => p.split(",").map(Number) as [number, number])
        .filter(([x, y]) => (side === "left" ? x === 0 : side === "right" ? x === w - 1
          : side === "top" ? y === 0 : y === 2 * w - 1))
        .map(([x, y]) => (side === "left" || side === "right" ? y : x)).sort((a, b) => a - b);
    for (const pair of ["╔═", "══", "═╗", "╚═", "═╝", "──", "┏╸", "━┓"]) {
      const want = edge(pair[0]!, "right");
      assert.ok(want.length > 0);
      assert.deepEqual(edge(pair[1]!, "left"), want, `${pair} at ${w}`);
    }
    for (const pair of ["╔║", "║║", "║╚", "╗║", "║╝", "││", "┓┃"]) {
      const want = edge(pair[0]!, "bottom");
      assert.ok(want.length > 0);
      assert.deepEqual(edge(pair[1]!, "top"), want, `${pair} at ${w}`);
    }
  }
});

test("everything the game draws is a shape or in the bundled font", () => {
  let a = 1;
  const game = new Game(() => {
    a = (Math.imul(a, 1664525) + 1013904223) >>> 0;
    return a / 2 ** 32;
  });
  for (let t = 0; t < 6000; t++) {
    if (t % 100 === 0) {
      for (const side of game.sides) {
        side.coins += 300;
        side.diamonds += 4;
      }
      for (const key of t % 200 ? "zm1627" : "xn12346789") game.handleKey(key);
    }
    game.tick();
    for (const { ch } of render(game).cells.flat()) {
      assert.ok(/[ -~·×–]/.test(ch) || glyphShapes(ch, 14, 28)?.length, `no way to draw '${ch}'`);
    }
  }
});

test("colours are the terminal's", () => {
  assert.equal(xterm(130), "#af5f00");
  assert.equal(xterm(240), "#585858");
  assert.equal(STYLES[C_SPARK]!.fg, "#ffd700");
  assert.equal(STYLES[C_GUY_S[0]]!.fg, "#00ff00");
  assert.deepEqual(STYLES[C_HILITE_S[1]], { fg: "#000000", bg: "#00d7ff" });
});
