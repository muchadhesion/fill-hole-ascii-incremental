import type { RemoteAction } from "../../src/platform.ts";

const REMOTE_KEYS: Readonly<Record<string, RemoteAction>> = {
  ArrowUp: "up", ArrowDown: "down", ArrowLeft: "left", ArrowRight: "right",
  Enter: "ok", Backspace: "back",
};

/** The remote button a key stands for (named as in KeyboardEvent.key). */
export function remoteForKey(key: string): RemoteAction | null {
  return REMOTE_KEYS[key] ?? null;
}

// Debug sim speeds, as in the terminal version.
export const SPEEDS = [0.5, 1, 2, 4, 8, 16, 32] as const;

/** The sim speed after pressing `key`, or null if it isn't a speed key. */
export function speedForKey(key: string, speed: number): number | null {
  const i = SPEEDS.findIndex((s) => s === speed);
  if (["+", "=", "]"].includes(key)) return SPEEDS[Math.min(SPEEDS.length - 1, i + 1)]!;
  if (["-", "_", "["].includes(key)) return SPEEDS[Math.max(0, i - 1)]!;
  return key === "0" ? 1 : null;
}
