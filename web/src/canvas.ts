// Draws the character grid on a canvas that fills the screen.
import type { Buffer, Cell } from "./grid.ts";
import { fitGrid, type Layout } from "./layout.ts";
import { BACKGROUND, STYLES } from "./palette.ts";
import { glyphShapes } from "./shapes.ts";

const FONT_ADVANCE = 0.6; // width of a JetBrains Mono character, in ems
const BASELINE = 0.78; // of the cell's height

export class CanvasRenderer {
  private readonly canvas: HTMLCanvasElement;
  private readonly ctx: CanvasRenderingContext2D;
  private readonly fontFamily: string;
  private layout: Layout;
  /** What is on screen now, row by row; empty to redraw everything. */
  private shown: Cell[] = [];

  constructor(canvas: HTMLCanvasElement, fontFamily: string) {
    const ctx = canvas.getContext("2d", { alpha: false });
    if (!ctx) throw new Error("no 2D canvas");
    this.canvas = canvas;
    this.ctx = ctx;
    this.fontFamily = fontFamily;
    this.layout = this.resize();
  }

  /** Match the canvas to the screen's real pixels. */
  private resize(): Layout {
    const w = Math.round(window.innerWidth * window.devicePixelRatio);
    const h = Math.round(window.innerHeight * window.devicePixelRatio);
    this.canvas.width = w;
    this.canvas.height = h;
    this.shown = [];
    this.ctx.fillStyle = BACKGROUND;
    this.ctx.fillRect(0, 0, w, h);
    return fitGrid(w, h);
  }

  /** Show a frame, redrawing only the cells that changed. */
  draw(frame: Buffer): void {
    if (this.canvas.width !== Math.round(window.innerWidth * window.devicePixelRatio)
      || this.canvas.height !== Math.round(window.innerHeight * window.devicePixelRatio)) {
      this.layout = this.resize();
    }
    let i = 0;
    for (let y = 0; y < frame.h; y++) {
      for (let x = 0; x < frame.w; x++, i++) {
        const cell = frame.cells[y]![x]!;
        const old = this.shown[i];
        if (old && old.ch === cell.ch && old.color === cell.color && old.bold === cell.bold) continue;
        this.shown[i] = cell;
        this.drawCell(x, y, cell);
      }
    }
  }

  private drawCell(col: number, row: number, { ch, color, bold }: Cell): void {
    const { ctx } = this;
    const { cellW: w, cellH: h } = this.layout;
    const { fg, bg } = STYLES[color]!;
    const x = this.layout.x + col * w;
    const y = this.layout.y + row * h;
    ctx.fillStyle = bg;
    ctx.fillRect(x, y, w, h);
    if (ch === " ") return;

    ctx.fillStyle = fg;
    const shapes = glyphShapes(ch, w, h);
    if (!shapes) {
      // clipped, so nothing is left behind when only this cell is redrawn
      ctx.save();
      ctx.beginPath();
      ctx.rect(x, y, w, h);
      ctx.clip();
      ctx.font = `${bold ? "bold " : ""}${w / FONT_ADVANCE}px ${this.fontFamily}`;
      ctx.fillText(ch, x, y + Math.round(h * BASELINE));
      ctx.restore();
      return;
    }
    for (const s of shapes) {
      if (s.kind === "rect") {
        ctx.globalAlpha = s.alpha;
        ctx.fillRect(x + s.x, y + s.y, s.w, s.h);
        ctx.globalAlpha = 1;
        continue;
      }
      ctx.beginPath();
      if (s.kind === "circle") ctx.arc(x + s.x, y + s.y, s.r, 0, 2 * Math.PI);
      else for (const [px, py] of s.points) ctx.lineTo(x + px, y + py);
      ctx.fill();
    }
  }
}
