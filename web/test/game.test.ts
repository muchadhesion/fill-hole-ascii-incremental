import assert from "node:assert/strict";
import { test } from "node:test";
import { Game } from "../src/game.ts";
import { GRID_H, GRID_W } from "../src/grid.ts";
import { render } from "../src/render.ts";

/** A small repeatable source of numbers in [0, 1). */
function seeded(seed: number): () => number {
  let a = seed;
  return () => {
    a = (Math.imul(a, 1664525) + 1013904223) >>> 0;
    return a / 2 ** 32;
  };
}

function run(ticks: number): Game {
  const game = new Game(seeded(1));
  for (let i = 0; i < ticks; i++) game.tick();
  return game;
}

test("renders a full frame of glyph, colour and bold", () => {
  const { cells } = render(run(100));
  assert.equal(cells.length, GRID_H);
  for (const row of cells) {
    assert.equal(row.length, GRID_W);
    for (const cell of row) {
      assert.equal(cell.ch.length, 1);
      assert.ok(cell.color >= 0 && cell.color <= 18);
      assert.equal(typeof cell.bold, "boolean");
    }
  }
});

test("the guys fill holes by themselves and both sides earn from it", () => {
  const game = run(2000);
  assert.ok(game.holesFilled >= 2);
  for (const side of game.sides) {
    assert.ok(side.coins >= side.placedTotal && side.placedTotal > 0);
    assert.ok(side.diamonds >= game.holesFilled);
  }
});

test("the same random numbers give the same frame", () => {
  assert.deepEqual(render(run(500)).cells, render(run(500)).cells);
});

test("a side's shop and skills panel replace each other; Escape closes all", () => {
  const game = new Game(seeded(1));
  const [green, blue] = game.sides;
  game.handleKey("z");
  game.handleKey("m");
  assert.ok(green.shopOpen && blue.shopOpen);
  assert.match(render(game).lines().join("\n"), /GREEN SHOP.*BLUE SHOP/);
  game.handleKey("x");
  assert.ok(green.skillsOpen && !green.shopOpen && blue.shopOpen);
  game.handleKey("Escape");
  assert.ok(!green.skillsOpen && !blue.shopOpen);
});

test("buying needs the money, and a guy needs a free house", () => {
  const game = new Game(seeded(1));
  const [green] = game.sides;
  green.coins = 80;
  game.handleKey("z");
  game.handleKey("2");
  assert.equal(green.guys.length, 1, "no house yet");
  game.handleKey("1");
  assert.deepEqual([green.houses, green.coins], [1, 55]);
  game.handleKey("s");
  game.handleKey("e");
  assert.deepEqual([green.guys.length, green.coins], [2, 5]);

  game.handleKey("x");
  game.handleKey("4");
  assert.equal(green.carry, 1, "no diamonds yet");
  green.diamonds = 3;
  game.handleKey("4");
  game.handleKey("4");
  assert.deepEqual([green.carry, green.diamonds], [3, 0]);
});
