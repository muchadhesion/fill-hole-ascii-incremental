import assert from "node:assert/strict";
import { test } from "node:test";
import { CELL_H, CELL_W, GRID_H, GRID_W } from "../src/grid.ts";

test("the grid is 16:9 and fits a 1080p screen with a margin", () => {
  const w = GRID_W * CELL_W;
  const h = GRID_H * CELL_H;
  assert.equal(w / h, 16 / 9);
  assert.ok(w < 1920 && h < 1080);
});
