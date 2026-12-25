import { GRID_H, GRID_W } from "./grid.ts";

/** Where the grid goes on a screen, in device pixels. */
export interface Layout {
  readonly cellW: number;
  readonly cellH: number;
  readonly x: number;
  readonly y: number;
}

/** Fit the grid on a screen, centred, with a margin for TVs that crop the
 * edges. Cells are always whole pixels and twice as tall as wide, so every
 * cell is the same size and there are no seams: 14x28 at 1080p, 28x56 at 4K.
 * At 720p that leaves a slightly wider margin, with cells of 9x18. */
export function fitGrid(screenW: number, screenH: number): Layout {
  // 14x28 cells on 1920x1080 is 14/15 of the screen
  const cellW = Math.max(1, Math.floor(Math.min(
    (screenW * 14) / (15 * GRID_W), (screenH * 14) / (15 * GRID_H * 2))));
  const cellH = 2 * cellW;
  return {
    cellW,
    cellH,
    x: Math.floor((screenW - GRID_W * cellW) / 2),
    y: Math.floor((screenH - GRID_H * cellH) / 2),
  };
}
