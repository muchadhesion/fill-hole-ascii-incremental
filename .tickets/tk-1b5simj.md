---
status: tombstone
deps: [tk-1wxu18o, tk-63958k]
links: []
type: feature
priority: 2
closed_at: "2026-12-17T18:55:34Z"
---
# Shop overlay on 'b': build a house / buy a guy

## Overview
A shop where coins are spent. Item 1: **Build a house**. Each house lets you have one more guy. Item 2: **Buy a guy**: an extra guy on the left side. It needs a free house.

## Approach (game.py)
- State: `houses = 0`, `shop_open = False`, `shop_sel = 0`.
- Rising prices: `house_cost = round(25 * 1.5 ** houses)`, `guy_cost = round(50 * 2 ** (len(guys) - 1))`. Guy cap = `1 + houses`.
- `SHOP_ITEMS = ["house", "guy"]`, `shop_options()` -> `(key, name, cost, available, note)`; `buy(key)` checks coins and a free house, takes the coins, then applies. A new guy spawns at the throw spot in state `to_rock`, with the next palette and slot.
- Input: `b` toggles the shop (the sim keeps running). While the shop is open: `1`/`2` buy, ↑/↓ (k/j/w/s) + Enter/space, Esc/`b` close. The power-up menu takes priority, so the shop closes when the phase becomes `menu`.
- `render_shop(b)`: a boxed overlay like `render_menu`, but in `C_UI`. Title ` SHOP · Nc `, rows `▶ [1] Build a house   25c   houses 0`, items you can't afford in `C_DIM`, hint `1-2 or ↑/↓ + Enter · b close`.
- Stats row: add `Guys n/cap`. Footer: add `[b] shop` and move the tick/speed text along so nothing overlaps.

## Acceptance Criteria
- [ ] Buy a house, then a guy; the new guy works the left rock
- [ ] A purchase is refused when you lack coins, or have no free house for a guy
- [ ] Prices go up after each purchase
- [ ] If a hole fills while the shop is open, the power-up menu replaces it and 1-4 pick power-ups
- [ ] The shop box and footer fit at 78x22
