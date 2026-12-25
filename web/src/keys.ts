// Per-side controls. One player drives both sides for now; each side's keys
// are kept apart so the sides can later go to different players. Keys are
// named as in KeyboardEvent.key.
export type SideAction = "shop" | "skills" | "up" | "down" | "confirm";

export interface Keymap {
  readonly actions: Readonly<Record<SideAction, readonly string[]>>;
  /** Keys that choose a row directly (skills: all four, shop: the first two). */
  readonly pick: readonly string[];
  /** What the on-screen hints show. */
  readonly label: { readonly shop: string; readonly skills: string; readonly move: string; readonly confirm: string };
}

export const KEYMAPS: readonly [Keymap, Keymap] = [
  {
    actions: {
      shop: ["z", "Z"], skills: ["x", "X"], up: ["w", "W"], down: ["s", "S"],
      confirm: ["e", "E", " "],
    },
    pick: ["1", "2", "3", "4"],
    label: { shop: "z", skills: "x", move: "w/s", confirm: "e" },
  },
  {
    actions: {
      shop: ["m", "M"], skills: ["n", "N"], up: ["i", "I", "ArrowUp"],
      down: ["k", "K", "ArrowDown"], confirm: ["Enter"],
    },
    pick: ["6", "7", "8", "9"],
    label: { shop: "m", skills: "n", move: "↑/↓", confirm: "Enter" },
  },
];

const ACTIONS: readonly SideAction[] = ["shop", "skills", "up", "down", "confirm"];

/** What `key` does in one side's keymap: an action, a row number to pick, or
 * null if it isn't one of that side's keys. */
export function keyAction(keymap: Keymap, key: string): SideAction | number | null {
  for (const action of ACTIONS) {
    if (keymap.actions[action].includes(key)) return action;
  }
  const row = keymap.pick.indexOf(key);
  return row >= 0 ? row : null;
}

/** '1-4'-style label for a side's first n pick keys. */
export function pickHint(keymap: Keymap, n: number): string {
  return n === 1 ? keymap.pick[0]! : `${keymap.pick[0]}-${keymap.pick[n - 1]}`;
}
