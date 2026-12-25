import { pyRound } from "./pymath.ts";
import { C_DEFAULT } from "./theme.ts";

// The character grid is the boundary between the game and the front end. Its
// size is fixed to the largest scene the terminal version draws.
export const GRID_W = 128;
export const GRID_H = 36;

// Cell size in pixels on a 1920x1080 screen. The grid comes to 1792x1008,
// which leaves a margin for TVs that crop the edges.
export const CELL_W = 14;
export const CELL_H = 28;

export interface Cell {
  readonly ch: string;
  /** A colour slot from theme.ts. */
  readonly color: number;
  readonly bold: boolean;
}

const BLANK: Cell = { ch: " ", color: C_DEFAULT, bold: false };

/** One frame: rows of cells, drawn into by the render functions. */
export class Buffer {
  readonly w: number;
  readonly h: number;
  readonly cells: Cell[][];

  constructor(w: number, h: number) {
    this.w = w;
    this.h = h;
    this.cells = Array.from({ length: h }, () => new Array<Cell>(w).fill(BLANK));
  }

  /** Draw one character; anything off the grid is ignored. */
  put(x: number, y: number, ch: string, color = C_DEFAULT, bold = false): void {
    const cx = pyRound(x);
    const cy = pyRound(y);
    if (cx >= 0 && cx < this.w && cy >= 0 && cy < this.h) {
      this.cells[cy]![cx] = { ch, color, bold };
    }
  }

  text(x: number, y: number, s: string, color = C_DEFAULT, bold = false): void {
    for (let i = 0; i < s.length; i++) this.put(x + i, y, s[i]!, color, bold);
  }

  /** Draw lines with spaces treated as transparent. */
  sprite(x: number, y: number, lines: readonly string[], color = C_DEFAULT, bold = false): void {
    lines.forEach((line, dy) => {
      for (let dx = 0; dx < line.length; dx++) {
        if (line[dx] !== " ") this.put(x + dx, y + dy, line[dx]!, color, bold);
      }
    });
  }

  lines(): string[] {
    return this.cells.map((row) => row.map((c) => c.ch).join("").trimEnd());
  }
}
