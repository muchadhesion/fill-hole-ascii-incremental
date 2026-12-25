// Colour slots. The numbers match terminal/game.py; the front end decides what
// each slot looks like.
export const C_DEFAULT = 0;
export const C_DIRT = 1;
export const C_DUST = 2;
export const C_UI = 3;
export const C_TITLE = 4;
export const C_GRASS = 5;
export const C_CLOUD = 6;
export const C_SPARK = 7;
export const C_DIM = 8;
export const C_HINT = 9;
export const C_WARN = 10;

// Everything a side owns is drawn in its colours, indexed by side: the rock,
// its stones (pile, flying, carried and in the hole), its guys and its panels.
export const SIDE_NAMES = ["Green", "Blue"] as const;
export const C_ROCK_S = [11, 12] as const;
export const C_STONE_S = [13, 14] as const;
export const C_GUY_S = [15, 16] as const;
export const C_HILITE_S = [17, 18] as const; // black on the side colour: selected row

export const SLOT_COUNT = 19;

export type SideIdx = 0 | 1;
