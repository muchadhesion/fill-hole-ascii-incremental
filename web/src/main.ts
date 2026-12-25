import { CELL_H, CELL_W, GRID_H, GRID_W } from "./grid.ts";

/** Draw the empty grid: a faint outline around every cell. */
function drawBlankGrid(canvas: HTMLCanvasElement): void {
  canvas.width = GRID_W * CELL_W;
  canvas.height = GRID_H * CELL_H;
  const ctx = canvas.getContext("2d");
  if (!ctx) throw new Error("no 2D canvas");
  ctx.strokeStyle = "#333";
  for (let y = 0; y < GRID_H; y++) {
    for (let x = 0; x < GRID_W; x++) {
      ctx.strokeRect(x * CELL_W + 0.5, y * CELL_H + 0.5, CELL_W - 1, CELL_H - 1);
    }
  }
}

drawBlankGrid(document.getElementById("screen") as HTMLCanvasElement);
