// What each colour slot looks like. The numbers are the terminal version's
// 256-colour values.
import { SLOT_COUNT } from "./theme.ts";

export const BACKGROUND = "#000000";

export interface Style {
  readonly fg: string;
  readonly bg: string;
}

const CUBE = [0, 95, 135, 175, 215, 255] as const;

/** One of the standard terminal colours 16-255 as '#rrggbb'. */
export function xterm(n: number): string {
  const c = n - 16;
  const rgb = n >= 232
    ? [0, 1, 2].map(() => 8 + 10 * (n - 232))
    : [Math.floor(c / 36), Math.floor(c / 6) % 6, c % 6].map((i) => CUBE[i]!);
  return "#" + rgb.map((v) => v.toString(16).padStart(2, "0")).join("");
}

// In the order of the slots in theme.ts. Terminals choose their own default
// text colour; 252 is a light grey.
const FOREGROUNDS = [
  252, 130, 250, 39, 213, 71, 255, 220, 240, 250, 203, // default ... warn
  65, 67, // rock
  114, 110, // stone
  46, 45, // guy
];
const HIGHLIGHTS = [46, 45]; // selected row: black on the guy colour

export const STYLES: readonly Style[] = [
  ...FOREGROUNDS.map((n) => ({ fg: xterm(n), bg: BACKGROUND })),
  ...HIGHLIGHTS.map((n) => ({ fg: "#000000", bg: xterm(n) })),
];

if (STYLES.length !== SLOT_COUNT) throw new Error("a colour slot has no style");
