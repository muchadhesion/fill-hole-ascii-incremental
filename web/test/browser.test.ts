import assert from "node:assert/strict";
import { readdirSync, readFileSync } from "node:fs";
import { test } from "node:test";
import { remoteForKey, speedForKey } from "../platforms/browser/keyboard.ts";
import { seededRandom } from "../platforms/browser/seeded.ts";

test("keyboard keys stand for remote buttons", () => {
  const keys = ["ArrowUp", "ArrowDown", "ArrowLeft", "ArrowRight", "Enter", "Backspace", "z", "Escape"];
  assert.deepEqual(keys.map(remoteForKey), ["up", "down", "left", "right", "ok", "back", null, null]);
});

test("speed keys step through the speeds and stop at the ends", () => {
  assert.equal(speedForKey("+", 1), 2);
  assert.equal(speedForKey("]", 32), 32);
  assert.equal(speedForKey("-", 1), 0.5);
  assert.equal(speedForKey("[", 0.5), 0.5);
  assert.equal(speedForKey("0", 8), 1);
  assert.equal(speedForKey("z", 8), null);
});

test("a seed always gives the same numbers, from 0 up to 1", () => {
  const draw = (seed: number) => Array.from({ length: 1000 }, seededRandom(seed));
  assert.deepEqual(draw(7), draw(7));
  assert.notDeepEqual(draw(7), draw(8));
  assert.ok(draw(7).every((n) => n >= 0 && n < 1));
});

test("shared code never imports a platform, so test tools stay out of TV builds", () => {
  const src = new URL("../src/", import.meta.url);
  for (const file of readdirSync(src).filter((f) => f.endsWith(".ts"))) {
    assert.doesNotMatch(readFileSync(new URL(file, src), "utf8"), /from\s+"[^"]*platforms\//, file);
  }
});
