---
status: tombstone
deps: [tk-1b5simj, tk-1v6x4b7]
links: []
type: chore
priority: 2
closed_at: "2026-12-17T18:55:57Z"
---
# Demo auto-buy + README/docstring for coins & shop

## Approach
- `demo()`: after each tick, buy greedily (a guy if there's a free house and you can afford one, else a house) so headless runs test the shop and the guy code. Print coins, houses and guys in the summary.
- Module docstring + README: add the coin rule (1c per stone in the hole), the `b` shop key and the shop items. Change "the guy works the left side only" to "all guys work the left side".

## Acceptance Criteria
- [ ] `--demo 3000` and `--demo 20000` show houses, several coloured guys and `Coins Nc`
- [ ] Summary: coins = stones placed - amount spent
