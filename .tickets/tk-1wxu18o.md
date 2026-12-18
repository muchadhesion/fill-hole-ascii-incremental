---
status: tombstone
deps: []
links: []
type: task
priority: 2
closed_at: "2026-12-17T18:51:50Z"
---
# Coins: earn 1c per stone in hole, show in stats row

## Overview
Add a coin currency. Every stone that settles in the hole earns 1 coin, written with a `c` suffix (`42c`).

## Approach (game.py)
- `Game.__init__` (progression block): `self.coins = 0`.
- `update_stones`, where a stone commits to the hole next to `self.total_stones += 1`: `self.coins += 1`, and spawn a small rising `Particle` with glyph `"c"`, colour `C_SPARK`, low gravity and life ~4 at the landing cell.
- `render_header` stats row (row 2): put `Coins {coins}c` FIRST so the `[: W - 3]` slice never cuts it off. Change `Pile a·b` to `Pile n` (the right pile is always 0).

## Acceptance Criteria
- [ ] Coins go up by exactly 1 for each stone that settles in the hole (not when it's thrown)
- [ ] A `c` spark rises from the hole for each coin
- [ ] At 78x22 the stats row starts with `Coins Nc`
