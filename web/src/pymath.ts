// Helpers that behave like Python's, so the port matches terminal/game.py.

/** Python's round(): halves go to the even neighbour. */
export function pyRound(v: number): number {
  const lo = Math.floor(v);
  const diff = v - lo;
  if (diff !== 0.5) return diff < 0.5 ? lo : lo + 1;
  return lo % 2 === 0 ? lo : lo + 1;
}

/** Python's min(items, key=...): the first of equal items wins. */
export function minBy<T>(items: readonly T[], key: (item: T) => number): T {
  if (items.length === 0) throw new Error("minBy of an empty list");
  let best = items[0]!;
  let bestKey = key(best);
  for (let i = 1; i < items.length; i++) {
    const k = key(items[i]!);
    if (k < bestKey) {
      best = items[i]!;
      bestKey = k;
    }
  }
  return best;
}
