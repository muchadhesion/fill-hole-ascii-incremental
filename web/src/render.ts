// Draws the game into a character grid. Like game.ts, this mirrors
// terminal/game.py cell for cell.
import type { Game } from "./game.ts";
import { Buffer } from "./grid.ts";
import { pickHint } from "./keys.ts";
import { pyRound } from "./pymath.ts";
import { FPS, type Guy, type GuyState, type Side } from "./side.ts";
import {
  GUY_BODY, GUY_SPRITES, HILL_H, HOUSE_ROOF, HOUSE_W, HOUSE_WALL, mirrored, ROCK_CRACKS,
  ROCK_TEMPLATE,
} from "./sprites.ts";
import {
  C_CLOUD, C_DEFAULT, C_DIM, C_DIRT, C_GRASS, C_HINT, C_SPARK, C_STONE_S, C_TITLE, C_UI,
  C_WARN,
} from "./theme.ts";

const STATUS_TEXT: Record<GuyState, string> = {
  to_rock: "walking to the rock",
  swing: "breaking stones",
  collect: "picking up stones",
  to_hole: "carrying stones",
  throw: "throwing stones",
  rest: "taking a breather",
  cheer: "celebrating!",
};

export function render(game: Game): Buffer {
  const b = new Buffer(game.W, game.H);
  const gy = game.groundY;

  for (const c of game.clouds) b.sprite(c.x, c.y, c.shape, C_CLOUD);

  // background hill with each side's houses (everything else in front)
  for (const side of game.sides) renderHouses(b, game, side);

  renderGround(b, game);
  for (const side of game.sides) renderRock(b, game, side);

  // settled stones, each in the colour of the side that broke it
  for (const stack of [game.sides[0].pile, game.sides[1].pile, game.hole]) {
    for (const x of stack.xs) {
      stack.column(x).forEach((stone, i) => {
        b.put(x, stack.baseRow - i, stone.glyph, C_STONE_S[stone.side]);
      });
    }
  }

  // guys (each side's first one drawn last, on top)
  for (const g of game.guys.reverse()) renderGuy(b, game, g);

  // flying / rolling stones
  for (const s of game.stones) {
    b.put(s.x, s.y, s.state === "fly" ? "●" : s.glyph, s.side.stoneColor, true);
  }

  for (const p of game.particles) {
    if (p.y < gy) b.put(p.x, p.y, p.ch, p.color);
  }

  renderHeader(b, game);
  renderFooter(b, game);
  for (const side of game.sides) {
    if (side.skillsOpen) renderSkills(b, game, side);
    else if (side.shopOpen) renderShop(b, game, side);
  }
  return b;
}

/** The ground with the hole carved out, and little grass tufts on top. */
function renderGround(b: Buffer, game: Game): void {
  const { hole, groundY: gy } = game;
  for (let y = gy; y < game.H - 1; y++) {
    const depth = y - gy;
    const ch = depth === 0 ? "▓" : depth < 3 ? "▒" : "░";
    for (let x = 0; x < game.W; x++) {
      if (hole.contains(x) && y < gy + hole.maxH) continue;
      b.put(x, y, ch, depth === 0 ? C_GRASS : C_DIRT);
    }
  }
  for (let x = 0; x < game.W; x += 7) {
    const clear = !hole.contains(x) && game.sides.every((side) =>
      !side.pile.contains(x) && !side.rockContains(x)
      && Math.min(Math.abs(x - side.workX), Math.abs(x - side.throwX(hole))) > 2);
    if (clear) b.put(x, gy - 1, x % 2 ? "⢀" : "⡀", C_GRASS);
  }
}

/** A side's rock, cracked by its damage (the right one is the left one's
 * mirror image). */
function renderRock(b: Buffer, game: Game, side: Side): void {
  const cracks = Math.floor(ROCK_CRACKS.length * side.rockDamage / Math.max(1, side.hitsPerStone));
  const rows = ROCK_TEMPLATE.map((r) => r.split(""));
  ROCK_CRACKS.slice(0, cracks).forEach(([cx, cy], i) => {
    rows[cy]![cx] = i % 2 ? "╳" : "░";
  });
  const lines = rows.map((r) => r.join(""));
  const flash = side.rockFlash > 0;
  b.sprite(side.rockX, game.groundY - ROCK_TEMPLATE.length,
    side.out > 0 ? mirrored(lines) : lines, flash ? C_SPARK : side.rockColor, flash);
}

/** A low background hill behind `side`, from the screen edge to the pile's
 * inner edge, with the side's houses in a row on its flat top. Drawn only once
 * the side has a house; a xN label counts houses that don't fit. Laid out for
 * the left side and mirrored for the right. */
function renderHouses(b: Buffer, game: Game, side: Side): void {
  if (!side.houses) return;
  const { groundY: gy, W } = game;
  const isLeft = side.out < 0;
  // leftmost screen column of something `w` wide at column c of the left frame
  const X = (c: number, w = 1) => (isLeft ? c : W - 1 - (c + w - 1));
  const inner = isLeft ? side.pile.x1 : W - 1 - side.pile.x0;
  const houseH = HOUSE_ROOF.length + HOUSE_WALL.length;
  // keep the house tops below the header (rows 0-4)
  const hillH = Math.max(1, Math.min(HILL_H, gy - 5 - houseH));
  const hillTop = gy - hillH;
  const slope = isLeft ? "◣" : "◢";
  const plateauEnd = inner - hillH; // last flat column (left frame)
  for (let c = 0; c <= inner; c++) {
    const top = hillTop + Math.max(0, c - plateauEnd);
    for (let y = top; y < gy; y++) {
      if (y === top) b.put(X(c), y, c > plateauEnd ? slope : "▓", C_GRASS); // grassy edge
      else b.put(X(c), y, "░", C_DIM); // faint body, so the scene reads in front
    }
  }
  const fit = Math.max(0, Math.floor((plateauEnd + 1) / (HOUSE_W + 1)));
  const shown = Math.min(side.houses, fit);
  const top = hillTop - houseH;
  for (let i = 0; i < shown; i++) {
    const x = X(1 + i * (HOUSE_W + 1), HOUSE_W);
    b.sprite(x, top, HOUSE_ROOF, C_DIRT, true);
    b.sprite(x, top + HOUSE_ROOF.length, HOUSE_WALL, side.stoneColor);
  }
  if (side.houses > shown) {
    const label = `×${side.houses}`;
    b.text(X(shown * (HOUSE_W + 1), label.length), hillTop - 2, label, C_SPARK, true);
  }
}

function renderGuy(b: Buffer, game: Game, g: Guy): void {
  const { lines, over } = GUY_SPRITES[g.facing > 0 ? "right" : "left"][g.pose];
  const left = g.x - GUY_BODY;
  const top = game.footRow(g.x) - lines.length + 1;
  b.sprite(left, top, lines, g.side.guyColor, true);
  for (const o of over) b.put(left + o.dx, top + o.dy, o.ch, g.side.rockColor, true);

  if (!/^(carry|crouch|windup|idle)/.test(g.pose)) return;
  // load sits in the row above the sprite; on windup it swings back
  const cx = g.pose === "windup" ? g.x - g.facing : g.x;
  const n = g.carrying.length;
  const perRow = 3;
  for (let i = 0; i < n; i++) {
    const row = Math.floor(i / perRow);
    const width = Math.min(perRow, n - row * perRow);
    b.put(cx - Math.floor(width / 2) + (i % perRow), top - 1 - row, "▪", g.side.stoneColor, true);
  }
}

/** Key hints, tick count and sim speed. */
function renderFooter(b: Buffer, game: Game): void {
  const y = game.H - 1;
  const keys = " [q] quit  " + game.sides.map((s) => {
    const { shop, skills } = s.keys.label;
    const name = s.name.toLowerCase();
    return `[${shop}] ${name} shop  [${skills}] ${name} skills`;
  }).join("  ") + " ";
  const foot = `tick ${game.tickCount} · ${FPS} FPS · `;
  const x = 2 + keys.length;
  hintText(b, 1, y, keys);
  b.text(x, y, foot, C_HINT);
  if (game.speed === 1) hintText(b, x + foot.length, y, "[+/-] speed");
  else b.text(x + foot.length, y, `×${game.speed} [+/-/0]`, C_SPARK, true);
}

/** Footer hint text, with each [key] label drawn bold so it stands out. */
function hintText(b: Buffer, x: number, y: number, s: string): void {
  let bold = false;
  for (let i = 0; i < s.length; i++) {
    if (s[i] === "[") bold = true;
    b.put(x + i, y, s[i]!, C_HINT, bold);
    if (s[i] === "]") bold = false;
  }
}

/** One side's stats row, as long as fits in `width`. */
function sideStats(s: Side, width: number): string {
  const guys = `${s.guys.length}/${s.guyCap()}`;
  const hit = (s.hitSpeed * FPS).toFixed(2);
  const legs = (s.walkSpeed * FPS).toFixed(1);
  const [strength, short] = s.hitsPerStone > 1
    ? [`${s.hitsPerStone} hits/stone`, `${s.hitsPerStone}h`]
    : [`${s.stonesPerBreak}/break`, `${s.stonesPerBreak}/b`];
  const c = s.coins;
  const d = s.diamonds;
  const variants = [
    `Coins ${c}c │ ${d}◆ │ Guys ${guys} │ Hit ${hit}/s │ Str ${strength} │ Legs ${legs}/s │ Carry ${s.carry}`,
    `${c}c │ ${d}◆ │ Guys ${guys} │ Hit ${hit} │ Str ${short} │ Legs ${legs} │ Carry ${s.carry}`,
    `${c}c ${d}◆ Guys ${guys} Hit ${hit} Str ${short} Legs ${legs} Carry ${s.carry}`,
    `${c}c ${d}◆ G${guys} H${hit} S${short} L${legs} C${s.carry}`,
    `${c}c ${d}◆ G${guys}`,
  ];
  return variants.find((v) => v.length <= width) ?? variants[variants.length - 1]!.slice(0, width);
}

function renderHeader(b: Buffer, game: Game): void {
  const { W, hole, sides } = game;
  b.text(0, 0, `╔${"═".repeat(W - 2)}╗`, C_UI);
  b.text(3, 0, " FILL THE HOLE ", C_TITLE, true);
  const vs = ` ${sides.map((s) => s.name.toUpperCase()).join(" vs ")} `;
  b.text(W - 3 - vs.length, 0, vs, C_TITLE, true);
  for (const y of [1, 2]) {
    b.put(0, y, "║", C_UI);
    b.put(W - 1, y, "║", C_UI);
  }
  b.text(0, 3, `╚${"═".repeat(W - 2)}╝`, C_UI);

  // row 1: hole progress, the bar split by what each side has placed
  const cap = hole.capacity();
  const filled = hole.total();
  const left = ` Hole #${game.holesFilled + 1}  ${game.holeW}×${game.holeD}  `
    + `${String(filled).padStart(3)}/${String(cap).padEnd(3)} `;
  b.text(1, 1, left, C_DEFAULT, true);
  const tail = 3 + 1 + 3 + 1 + 4; // "gg│bb  pct%"
  const barX = 1 + left.length + 1;
  const barW = Math.max(10, W - barX - tail - 3);
  b.put(barX - 1, 1, "▕", C_UI);
  let pos = 0;
  let acc = 0;
  for (const side of sides) {
    acc += side.placedHole;
    const end = pyRound(acc / cap * barW);
    for (; pos < end; pos++) b.put(barX + pos, 1, "█", side.stoneColor);
  }
  for (; pos < barW; pos++) b.put(barX + pos, 1, "·", C_DIM);
  b.put(barX + barW, 1, "▏", C_UI);
  const x = barX + barW + 2;
  b.text(x, 1, String(sides[0].placedHole).padStart(3), sides[0].guyColor, true);
  b.put(x + 3, 1, "│", C_UI);
  b.text(x + 4, 1, String(sides[1].placedHole).padEnd(3), sides[1].guyColor, true);
  b.text(x + 8, 1, `${String(Math.floor(filled / cap * 100)).padStart(3)}%`, C_SPARK, true);

  // row 2: each side's stats in its own half, in its colour
  // row 4: what each side is up to, or how it did in the hole just filled
  const half = Math.floor((W - 2) / 2) - 1;
  for (const side of sides) {
    const isLeft = side.out < 0;
    const stats = sideStats(side, half - 1);
    b.text(isLeft ? 2 : W - 2 - stats.length, 2, stats, side.guyColor);

    const status = game.phase === "celebrate"
      ? resultText(game, side)
      : STATUS_TEXT[side.guys[0]!.state];
    const text = isLeft
      ? `▸ ${side.name}: ${status}`.slice(0, half)
      : `${side.name}: ${status} ◂`.slice(-half);
    b.text(isLeft ? 1 : W - 1 - text.length, 4, text, side.guyColor);
  }
}

/** How `side` did in the hole just filled, and what it earned. */
function resultText(game: Game, side: Side): string {
  if (!game.result) return "";
  const { winner, bonus, gems } = game.result;
  const score = `${side.placedHole}–${game.other(side).placedHole}`;
  const got = `+${gems[side.idx]}◆`;
  if (winner === null) return `draw ${score} ${got}`;
  if (winner === side) return `won ${score}! +${bonus}c ${got}`;
  return `lost ${score} ${got}`;
}

interface PanelRow {
  readonly name: string;
  readonly price: string;
  readonly priceOk: boolean; // it can be bought
  readonly note: string;
  readonly noteColor: number;
}

/** A framed list in `side`'s half of the screen, in its colour. */
function renderPanel(b: Buffer, game: Game, side: Side, title: string, intro: string,
  rows: readonly PanelRow[], sel: number, closeLabel: string): void {
  const half = Math.floor(game.W / 2);
  const w = Math.min(half - 2, 44);
  const h = rows.length + 6;
  const x0 = (side.out < 0 ? 0 : game.W - half) + Math.floor((half - w) / 2);
  const y0 = Math.max(5, Math.floor((game.groundY - h) / 2) + 2);
  const color = side.guyColor;

  b.text(x0, y0, `╔${"═".repeat(w - 2)}╗`, color, true);
  for (let y = y0 + 1; y < y0 + h - 1; y++) {
    b.text(x0 + 1, y, " ".repeat(w - 2));
    b.put(x0, y, "║", color, true);
    b.put(x0 + w - 1, y, "║", color, true);
  }
  b.text(x0, y0 + h - 1, `╚${"═".repeat(w - 2)}╝`, color, true);
  const heading = title.slice(0, w - 4);
  b.text(x0 + Math.floor((w - heading.length) / 2), y0, heading, color, true);
  b.text(x0 + 2, y0 + 1, intro);
  b.text(x0 + 1, y0 + 2, "─".repeat(w - 2), color);

  rows.forEach((row, i) => {
    const y = y0 + 3 + i;
    const head = `${i === sel ? "▶" : " "}[${side.keys.pick[i]}] ${row.name} `;
    if (i === sel) { // whole row highlighted
      const line = `${head}${row.price} ${row.note}`.slice(0, w - 2).padEnd(w - 2);
      b.text(x0 + 1, y, line, side.hiliteColor, true);
      return;
    }
    let x = x0 + 1;
    const part = (s: string, c: number, bold: boolean) => {
      const text = s.slice(0, Math.max(0, x0 + w - 1 - x));
      b.text(x, y, text, c, bold);
      x += text.length;
    };
    part(head, C_DEFAULT, row.priceOk);
    part(row.price, row.priceOk ? C_SPARK : C_WARN, true);
    part(` ${row.note}`, row.noteColor, false);
  });

  const { move, confirm } = side.keys.label;
  const hint = `${pickHint(side.keys, rows.length)} or ${move} + ${confirm} · ${closeLabel} close`;
  b.text(x0 + 2, y0 + h - 2, hint.slice(0, w - 4), C_UI);
}

/** `side`'s skills panel: diamonds buy the next level of a skill. */
function renderSkills(b: Buffer, game: Game, side: Side): void {
  const rows = side.upgradeOptions().map(({ key, name, change }): PanelRow => {
    const cost = side.skillCost(key);
    const maxed = side.skillMaxed(key);
    const ok = side.diamonds >= cost && !maxed;
    return {
      name: name.padEnd(9),
      price: maxed ? "max" : `${String(cost).padStart(2)}◆`,
      priceOk: ok,
      note: change,
      noteColor: ok ? C_UI : C_DIM,
    };
  });
  renderPanel(b, game, side, ` ${side.name.toUpperCase()} SKILLS · ${side.diamonds}◆ `,
    "Spend your diamonds:", rows, side.skillsSel, side.keys.label.skills);
}

/** `side`'s shop panel, with its coins and its own keys. */
function renderShop(b: Buffer, game: Game, side: Side): void {
  const rows = side.shopOptions().map((o): PanelRow => ({
    name: o.name.padEnd(13),
    price: `${String(o.cost).padStart(5)}c`,
    priceOk: o.available,
    note: o.note,
    noteColor: o.available ? C_UI : C_WARN,
  }));
  renderPanel(b, game, side, ` ${side.name.toUpperCase()} SHOP · ${side.coins}c `,
    "Spend your coins:", rows, side.shopSel, side.keys.label.shop);
}
