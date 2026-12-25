/** Random helpers over one source of numbers in [0, 1). Every helper draws
 * exactly once, so a test can give another version of the game the same
 * sequence. */
export class Rng {
  readonly random: () => number;

  constructor(random: () => number) {
    this.random = random;
  }

  uniform(a: number, b: number): number {
    return a + (b - a) * this.random();
  }

  /** Whole number from a to b, both included. */
  randint(a: number, b: number): number {
    return a + Math.floor(this.random() * (b - a + 1));
  }

  choice<T>(items: ArrayLike<T>): T {
    return items[Math.floor(this.random() * items.length)]!;
  }
}
