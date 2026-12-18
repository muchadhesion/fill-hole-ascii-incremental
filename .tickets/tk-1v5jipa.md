---
status: tombstone
deps: []
links: []
type: bug
priority: 2
closed_at: "2026-12-17T19:22:19Z"
---
# Shop text hard to read (C_DIM on dark terminals)

## Overview
The text in the shop overlay is hard to read. In `render_shop`, items you can't afford and the hint line are drawn in `C_DIM`: dark grey 240, and `draw()` also adds `A_DIM` to it. On a dark terminal that is nearly invisible. At 0 coins both items are drawn this way, so most of the shop can't be read. The selected row (`C_HILITE`, black on yellow) is fine.

## Context
Reported by the user after coins + shop (tk-vutppz).

## Approach (game.py)
- New colour slot `C_WARN = C_GUYS[-1] + 1`. In `init_colors`: `203 if rich else COLOR_RED` (soft red), with no A_DIM.
- `render_shop`: draw each row in parts:
  - `▶ [n] name`: C_DEFAULT, bold when you can afford it.
  - price: C_SPARK (yellow) when affordable, C_WARN when not.
  - note: C_UI (blue) when it's OK (`houses 2`, `guys 1/3`), C_WARN when it's a reason you can't buy.
  - The selected row keeps the whole-row C_HILITE highlight.
- Hint line `1-2 or ↑/↓ + Enter · b close`: C_UI instead of C_DIM.
- Out of scope: the power-up menu, footer and header still use C_DIM.

## Acceptance Criteria
- [ ] No shop text cell uses C_DIM (checked headless via `Game.render()` cell colours, at 0 coins and with enough coins)
- [ ] Prices/notes use C_SPARK/C_UI when affordable and C_WARN when not
- [ ] With 0 coins, both rows can be read in the live game; earning 25c turns the house price yellow
- [ ] It can still be read with 8 colours (`TERM=xterm`)
- [ ] `--demo 3000` still runs
