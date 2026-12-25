// Sprites. All defined facing right; the "body" column is index 1.
// Every glyph is a single UTF-16 unit, so strings can be indexed directly.

export const BRAILLE_DUST = "⠁⠂⠄⠈⠐⠠⡀⢀⠃⠘⠤⣀⠑⠊";
export const BRAILLE_SPARK = "⠁⠈⠂⠐⠄⠠⡀⢀⣿⠿⢾";
export const STONE_GLYPHS = "▆▇▅";

const MIRROR_FROM = "╱╲┐┌╮╭┓┏┘└╯╰▗▖▟▙▐▌▘▝╸╺";
const MIRROR_TO = "╲╱┌┐╭╮┏┓└┘╰╯▖▗▙▟▌▐▝▘╺╸";

function mirrorGlyph(ch: string): string {
  const i = MIRROR_FROM.indexOf(ch);
  return i < 0 ? ch : MIRROR_TO[i]!;
}

function reverse(s: string): string {
  return s.split("").reverse().join("");
}

export function mirrored(lines: readonly string[]): string[] {
  const w = Math.max(...lines.map((l) => l.length));
  return lines.map((l) => reverse(l.padEnd(w)).split("").map(mirrorGlyph).join(""));
}

/** An extra glyph (the pick) at a cell offset from the sprite's top-left; it
 * may sit outside the sprite. */
interface Overlay {
  readonly dx: number;
  readonly dy: number;
  readonly ch: string;
}

// Guy frames are pixel art: 4 rows x 6 px, encoded 2x2 px per cell into
// quadrant blocks, so the sprite is 3 cells wide and 2 rows high. Pixel rows:
//   0 hands / carried load   1 head   2 torso + arms   3 legs
// Guys differ only by palette.
const GUY_FRAMES = {
  idle: { rows: ["......", "..##..", ".####.", ".#..#."], over: [] },
  walk0: { rows: ["......", "..##..", ".####.", "#....#"], over: [] },
  walk1: { rows: ["......", "..##..", ".####.", "..##.."], over: [] },
  carry0: { rows: [".#..#.", ".####.", "..##..", "#....#"], over: [] },
  carry1: { rows: [".#..#.", ".####.", "..##..", "..##.."], over: [] },
  raised: {
    rows: ["##....", ".###..", "..##..", ".#..#."],
    over: [{ dx: -1, dy: -1, ch: "┏" }, { dx: 0, dy: -1, ch: "╸" }],
  },
  struck: {
    rows: ["......", "..####", "..##..", ".#..#."],
    over: [{ dx: 3, dy: 0, ch: "━" }, { dx: 4, dy: 0, ch: "┓" }, { dx: 4, dy: 1, ch: "┃" }],
  },
  crouch: { rows: ["......", "......", "..##..", ".####."], over: [] },
  windup: { rows: ["##....", "..##..", "..##..", ".#..#."], over: [] },
  release: { rows: ["......", "..##..", "..####", ".#..#."], over: [] },
  cheer: { rows: ["#....#", ".####.", "..##..", ".#..#."], over: [] },
} as const;

export type Pose = keyof typeof GUY_FRAMES;

const GUY_W = 3; // cells
export const GUY_BODY = 1; // body column within the sprite

// Indexed by the set pixels: 1 top left, 2 top right, 4 bottom left, 8 bottom right.
const QUAD = " ▘▝▀▖▌▞▛▗▚▐▜▄▙▟█";

/** Pixel rows ('#' set) -> text lines, 2x2 pixels per quadrant-block cell. */
function quadEncode(rows: readonly string[]): string[] {
  const px = (y: number, x: number) => (rows[y]![x] === "#" ? 1 : 0);
  const out: string[] = [];
  for (let y = 0; y < rows.length; y += 2) {
    let line = "";
    for (let x = 0; x < rows[y]!.length; x += 2) {
      line += QUAD[px(y, x) + 2 * px(y, x + 1) + 4 * px(y + 1, x) + 8 * px(y + 1, x + 1)];
    }
    out.push(line);
  }
  return out;
}

export interface GuySprite {
  readonly lines: readonly string[];
  readonly over: readonly Overlay[];
}

function buildGuySprites(left: boolean): Record<Pose, GuySprite> {
  const out = {} as Record<Pose, GuySprite>;
  for (const pose of Object.keys(GUY_FRAMES) as Pose[]) {
    const rows: readonly string[] = GUY_FRAMES[pose].rows;
    const over: readonly Overlay[] = GUY_FRAMES[pose].over;
    out[pose] = left
      ? {
          lines: quadEncode(rows.map(reverse)),
          over: over.map((o) => ({ dx: GUY_W - 1 - o.dx, dy: o.dy, ch: mirrorGlyph(o.ch) })),
        }
      : { lines: quadEncode(rows), over };
  }
  return out;
}

export const GUY_SPRITES = { right: buildGuySprites(false), left: buildGuySprites(true) };

export const ROCK_TEMPLATE = [
  "  ▗▄▄▄▖  ",
  " ▟█▓▓██▙ ",
  "▐█▓▒▓▓██▌",
  "█████▓███",
] as const;
export const ROCK_CRACKS = [[3, 1], [4, 2], [2, 2], [6, 3], [5, 1], [6, 2]] as const;

// A house: roof rows in dirt colour, then the wall (the gap is the door).
export const HOUSE_ROOF = [" ▄█▄ ", "▟███▙"] as const;
export const HOUSE_WALL = ["▐█ █▌"] as const;
export const HOUSE_W = 5;
export const HILL_H = 6; // rows the background hill rises above the ground

export const CLOUD_SHAPES: readonly (readonly [string, string])[] = [
  ["  ▗▄▄▖   ", "▗▟████▙▄▖"],
  [" ▗▄▖ ", "▟███▙"],
  ["   ▗▄▄▄▖  ", "▗▄▟█████▙▖"],
];
