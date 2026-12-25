// Plays the same script on terminal/game.py and on the TypeScript port, with
// the same random numbers, and compares every cell of every frame.
import assert from "node:assert/strict";
import { spawn } from "node:child_process";
import { once } from "node:events";
import { createInterface } from "node:readline";
import { text } from "node:stream/consumers";
import { describe, test } from "node:test";
import { fileURLToPath } from "node:url";
import { Game } from "../../web/src/game.ts";
import { type Cell, GRID_H, GRID_W } from "../../web/src/grid.ts";
import { render } from "../../web/src/render.ts";

const TICKS = 3000;
const CELLS = GRID_W * GRID_H;

type Step =
  | { key: string }
  | { speed: number }
  | { coins: number; diamonds: number }; // given to both sides

type Steps = Record<number, Step[]>;

/** The same generator as in terminal_frames.py. */
function mulberry32(a: number): () => number {
  return () => {
    a = (a + 0x6d2b79f5) | 0;
    let t = Math.imul(a ^ (a >>> 15), a | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 2 ** 32;
  };
}

/** Every 100 ticks each side opens its shop, tries to buy both items, then
 * does the same for all its skills, by row key and by moving the selection.
 * In between, random keys. `grant` is what both sides are given each time. */
function makeSteps(seed: number, grant: { coins: number; diamonds: number }): Steps {
  const steps: Steps = {};
  const press = (tick: number, ...keys: string[]) =>
    (steps[tick] ??= []).push(...keys.map((key) => ({ key })));
  const rand = mulberry32(seed + 1000);
  const keys = [..."zxwse 1234mnik6789", "ArrowUp", "ArrowDown", "Enter", "Escape"];
  for (let t = 1; t <= TICKS; t += 100) {
    steps[t] = [grant];
    press(t, "Escape", "z", "m");
    press(t + 5, "1", "6");
    press(t + 10, "2", "7");
    press(t + 15, "s", "e", "ArrowDown", "Enter");
    press(t + 20, "x", "n");
    press(t + 25, "1", "2", "3", "4", "6", "7", "8", "9");
    press(t + 30, "w", "e", "ArrowUp", "Enter");
    for (let i = t + 35; i < t + 100; i++) {
      if (rand() < 0.3) press(i, keys[Math.floor(rand() * keys.length)]!);
    }
  }
  steps[1501]!.push({ speed: 0.5 });
  steps[1601]!.push({ speed: 8 });
  return steps;
}

function apply(game: Game, step: Step): void {
  if ("key" in step) game.handleKey(step.key);
  else if ("speed" in step) game.speed = step.speed;
  else {
    for (const side of game.sides) {
      side.coins += step.coins;
      side.diamonds += step.diamonds;
    }
  }
}

function describeCell({ ch, color, bold }: Cell): string {
  return `'${ch}' colour ${color}${bold ? " bold" : ""}`;
}

/** Fail with the first cell that differs from the terminal version's frame. */
function compareFrame(tick: number, line: string, cells: readonly Cell[]): void {
  assert.equal(line.length, 2 * CELLS, `tick ${tick}: unexpected frame size from game.py`);
  cells.forEach((got, i) => {
    const style = line.charCodeAt(CELLS + i) - 48;
    const want = { ch: line[i]!, color: style >> 1, bold: (style & 1) === 1 };
    if (got.ch === want.ch && got.color === want.color && got.bold === want.bold) return;
    assert.fail(`tick ${tick}, column ${i % GRID_W}, row ${Math.floor(i / GRID_W)}: `
      + `game.py drew ${describeCell(want)}, TypeScript drew ${describeCell(got)}`);
  });
}

/** Play both versions side by side. Returns the game and the panels seen. */
async function play(seed: number, steps: Steps): Promise<{ game: Game; panels: Set<string> }> {
  const py = spawn("python3", [fileURLToPath(new URL("terminal_frames.py", import.meta.url))]);
  const closed = once(py, "close");
  const errors = text(py.stderr);
  py.stdin.on("error", () => {}); // it quit early; reported below
  py.stdin.end(JSON.stringify({ seed, ticks: TICKS, steps }));

  const game = new Game(mulberry32(seed));
  const panels = new Set<string>();
  let tick = 0;
  try {
    for await (const line of createInterface({ input: py.stdout })) {
      tick += 1;
      for (const step of steps[tick] ?? []) apply(game, step);
      game.tick();
      compareFrame(tick, line, render(game).cells.flat());
      for (const side of game.sides) {
        if (side.shopOpen) panels.add(`${side.name} shop`);
        if (side.skillsOpen) panels.add(`${side.name} skills`);
      }
    }
  } finally {
    py.kill();
  }
  await closed;
  assert.equal(tick, TICKS, `game.py stopped after ${tick} ticks:\n${await errors}`);
  return { game, panels };
}

const RUNS = [
  { name: "earning everything", seed: 1, grant: { coins: 0, diamonds: 0 } },
  { name: "with some help", seed: 2, grant: { coins: 100, diamonds: 2 } },
  { name: "rich", seed: 3, grant: { coins: 20000, diamonds: 50 } },
];

describe(`the port matches game.py for ${TICKS} ticks`, { concurrency: true }, () => {
  for (const { name, seed, grant } of RUNS) {
    test(name, async () => {
      const { game, panels } = await play(seed, makeSteps(seed, grant));

      // make sure the script really reached what it is meant to cover
      assert.equal(panels.size, 4, "both panels on each side");
      assert.ok(game.holesFilled >= 3, `only ${game.holesFilled} holes filled`);
      if (grant.coins === 0) return; // too poor to buy everything in the time
      for (const side of game.sides) {
        assert.ok(side.houses >= 1, `${side.name} has no house`);
        assert.ok(side.guys.length >= 2, `${side.name} has no extra guy`);
        for (const [skill, level] of Object.entries(side.levels)) {
          assert.ok(level >= 1, `${side.name} never raised ${skill}`);
        }
      }
      if (name === "rich") {
        assert.ok(game.sides.every((side) => side.skillMaxed("speed")), "hit speed at its cap");
      }
    });
  }
});
