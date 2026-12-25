// The character grid is the boundary between the game and the front end. Its
// size is fixed to the largest scene the terminal version draws.
export const GRID_W = 128;
export const GRID_H = 36;

// Cell size in pixels on a 1920x1080 screen. The grid comes to 1792x1008,
// which leaves a margin for TVs that crop the edges.
export const CELL_W = 14;
export const CELL_H = 28;
