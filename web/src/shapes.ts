// Block, line, braille and symbol characters as shapes. Drawing them instead
// of using a font makes neighbouring cells join without gaps and look the same
// on every TV. All straight edges are on whole pixels, so they stay sharp.

export type Shape =
  | { readonly kind: "rect"; readonly x: number; readonly y: number; readonly w: number; readonly h: number; readonly alpha: number }
  | { readonly kind: "poly"; readonly points: readonly (readonly [number, number])[] }
  | { readonly kind: "circle"; readonly x: number; readonly y: number; readonly r: number };

function rect(x0: number, y0: number, x1: number, y1: number, alpha = 1): Shape {
  return { kind: "rect", x: x0, y: y0, w: x1 - x0, h: y1 - y0, alpha };
}

function poly(...points: [number, number][]): Shape {
  return { kind: "poly", points };
}

type Draw = (w: number, h: number) => Shape[];

/** Line thickness for a cell `w` pixels wide. */
function lineWidth(w: number): number {
  return Math.max(1, Math.round(w / 8));
}

/** Quarters of the cell: 1 top left, 2 top right, 4 bottom left, 8 bottom right. */
function quads(mask: number): Draw {
  return (w, h) => {
    const mx = Math.round(w / 2);
    const my = Math.round(h / 2);
    const out: Shape[] = [];
    if (mask & 1) out.push(rect(0, 0, mx, my));
    if (mask & 2) out.push(rect(mx, 0, w, my));
    if (mask & 4) out.push(rect(0, my, mx, h));
    if (mask & 8) out.push(rect(mx, my, w, h));
    return out;
  };
}

function shade(alpha: number): Draw {
  return (w, h) => [rect(0, 0, w, h, alpha)];
}

/** The bottom `eighths`/8 of the cell. */
function lower(eighths: number): Draw {
  return (w, h) => [rect(0, h - Math.round(h * eighths / 8), w, h)];
}

type Arms = { left?: true; right?: true; up?: true; down?: true };

/** A line from the centre of the cell to each named edge. */
function line(arms: Arms, heavy = false): Draw {
  return (w, h) => {
    const t = lineWidth(w) * (heavy ? 2 : 1);
    const x = Math.floor((w - t) / 2);
    const y = Math.floor((h - t) / 2);
    const out: Shape[] = [];
    if (arms.left || arms.right) out.push(rect(arms.left ? 0 : x, y, arms.right ? w : x + t, y + t));
    if (arms.up || arms.down) out.push(rect(x, arms.up ? 0 : y, x + t, arms.down ? h : y + t));
    return out;
  };
}

/** A double line: two lines one line's width apart. */
function double(arms: Arms): Draw {
  return (w, h) => {
    const t = lineWidth(w);
    const x = Math.floor((w - 3 * t) / 2); // the left / top line of each pair
    const y = Math.floor((h - 3 * t) / 2);
    if (arms.left && arms.right) return [rect(0, y, w, y + t), rect(0, y + 2 * t, w, y + 3 * t)];
    if (arms.up && arms.down) return [rect(x, 0, x + t, h), rect(x + 2 * t, 0, x + 3 * t, h)];
    // corner: the outer pair of lines meets away from the arms, the inner pair near them
    const outX = arms.right ? x : x + 2 * t;
    const inX = arms.right ? x + 2 * t : x;
    const outY = arms.down ? y : y + 2 * t;
    const inY = arms.down ? y + 2 * t : y;
    const across = (cx: number, cy: number) =>
      arms.right ? rect(cx, cy, w, cy + t) : rect(0, cy, cx + t, cy + t);
    const along = (cx: number, cy: number) =>
      arms.down ? rect(cx, cy, cx + t, h) : rect(cx, 0, cx + t, cy + t);
    return [across(outX, outY), along(outX, outY), across(inX, inY), along(inX, inY)];
  };
}

/** A triangle pointing sideways, `size` of the cell's width across. */
function pointer(dir: -1 | 1, size: number): Draw {
  return (w, h) => {
    const half = w * size / 2;
    const cx = w / 2;
    const cy = h / 2;
    return [poly([cx - dir * half, cy - half], [cx + dir * half, cy], [cx - dir * half, cy + half])];
  };
}

/** An arrow pointing right, turned a quarter `turns` times clockwise. */
function arrow(turns: 0 | 1 | 3): Draw {
  return (w, h) => {
    const r = w * 0.4;
    const t = lineWidth(w) / 2;
    const head = w * 0.3;
    const points: [number, number][] = [
      [-r, -t], [r - head, -t], [r - head, -head], [r, 0], [r - head, head], [r - head, t], [-r, t],
    ];
    const cx = w / 2;
    const cy = h / 2;
    return [poly(...points.map(([x, y]): [number, number] =>
      turns === 0 ? [cx + x, cy + y] : turns === 1 ? [cx - y, cy + x] : [cx + y, cy - x]))];
  };
}

/** A diagonal line across the whole cell. */
function diagonal(rising: boolean): Draw {
  return (w, h) => {
    const t = lineWidth(w) / 2;
    return rising
      ? [poly([0, h], [0, h - 2 * t], [w - t, 0], [w, 0], [w, 2 * t], [t, h])]
      : [poly([0, 0], [t, 0], [w, h - 2 * t], [w, h], [w - t, h], [0, 2 * t])];
  };
}

// Braille dots in the order of their bits: column, row.
const DOTS = [[0, 0], [0, 1], [0, 2], [1, 0], [1, 1], [1, 2], [0, 3], [1, 3]] as const;

function braille(bits: number): Draw {
  return (w, h) => {
    const d = Math.max(1, Math.round(w / 5));
    return DOTS.filter((_, i) => bits & (1 << i)).map(([col, row]) => {
      const x = Math.round(w * (1 + 2 * col) / 4 - d / 2);
      const y = Math.round(h * (1 + 2 * row) / 8 - d / 2);
      return rect(x, y, x + d, y + d);
    });
  };
}

const GLYPHS: Readonly<Record<string, Draw>> = {
  "█": shade(1), "▓": shade(0.75), "▒": shade(0.5), "░": shade(0.25),
  "▅": lower(5), "▆": lower(6), "▇": lower(7),
  "▘": quads(1), "▝": quads(2), "▀": quads(3), "▖": quads(4), "▌": quads(5), "▞": quads(6),
  "▛": quads(7), "▗": quads(8), "▚": quads(9), "▐": quads(10), "▜": quads(11), "▄": quads(12),
  "▙": quads(13), "▟": quads(14),
  "▏": (w, h) => [rect(0, 0, lineWidth(w), h)],
  "▕": (w, h) => [rect(w - lineWidth(w), 0, w, h)],

  "─": line({ left: true, right: true }), "│": line({ up: true, down: true }),
  "━": line({ left: true, right: true }, true), "┃": line({ up: true, down: true }, true),
  "┏": line({ right: true, down: true }, true), "┓": line({ left: true, down: true }, true),
  "╸": line({ left: true }, true), "╺": line({ right: true }, true),
  "═": double({ left: true, right: true }), "║": double({ up: true, down: true }),
  "╔": double({ right: true, down: true }), "╗": double({ left: true, down: true }),
  "╚": double({ right: true, up: true }), "╝": double({ left: true, up: true }),
  "╳": (w, h) => [...diagonal(true)(w, h), ...diagonal(false)(w, h)],

  "◣": (w, h) => [poly([0, 0], [w, h], [0, h])],
  "◢": (w, h) => [poly([w, 0], [w, h], [0, h])],
  "▶": pointer(1, 0.85), "▸": pointer(1, 0.6), "◂": pointer(-1, 0.6),
  "→": arrow(0), "↓": arrow(1), "↑": arrow(3),
  "●": (w, h) => [{ kind: "circle", x: w / 2, y: h / 2, r: w * 0.4 }],
  "◆": (w, h) => {
    const r = w * 0.45;
    return [poly([w / 2, h / 2 - r], [w / 2 + r, h / 2], [w / 2, h / 2 + r], [w / 2 - r, h / 2])];
  },
  "▪": (w, h) => {
    const d = Math.round(w * 0.55);
    const x = Math.floor((w - d) / 2);
    const y = Math.floor((h - d) / 2);
    return [rect(x, y, x + d, y + d)];
  },
};

/** The shapes that draw `ch` in a cell of w x h pixels, or null if it is text
 * for the font to draw. */
export function glyphShapes(ch: string, w: number, h: number): Shape[] | null {
  const code = ch.charCodeAt(0);
  if (code >= 0x2800 && code <= 0x28ff) return braille(code - 0x2800)(w, h);
  return GLYPHS[ch]?.(w, h) ?? null;
}
