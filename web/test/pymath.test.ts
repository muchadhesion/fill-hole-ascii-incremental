import assert from "node:assert/strict";
import { test } from "node:test";
import { minBy, pyRound } from "../src/pymath.ts";

test("pyRound sends halves to the even neighbour, like Python", () => {
  const cases = [[0.5, 0], [1.5, 2], [2.5, 2], [37.5, 38], [-1.5, -2], [-2.5, -2], [2.4, 2], [2.6, 3], [-0.6, -1]];
  for (const [value, want] of cases) assert.equal(pyRound(value!), want, `pyRound(${value})`);
});

test("minBy returns the first of equal items", () => {
  assert.equal(minBy(["bb", "a", "c"], (s) => s.length), "a");
});
