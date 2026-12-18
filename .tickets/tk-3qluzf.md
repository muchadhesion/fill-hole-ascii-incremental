---
status: tombstone
deps: []
links: []
type: bug
priority: 2
closed_at: "2026-12-17T19:24:01Z"
---
# Shop purchases (houses) should appear on the side that earned the coins

## Overview
Houses, and anything else bought in the shop, should appear on the same side as the guys who earned the coins. At the moment `render_houses` draws them on the idle RIGHT side, while every guy works the LEFT side.

## Context
Reported by the user after coins + shop (tk-vutppz). It's related to tk-1b512iy (colour per side): the general rule is that shop purchases belong to a side. The left ground has no free space (rock, mining spot, then the pile up to the hole), so the user chose a background hill.

## Approach (game.py)
- **Purchases belong to a side**: move the house count onto `Side` (`side.houses`), and keep `Game.houses` as a sum property for the stats and demo. `buy()` applies to the buying side, which is `self.left` for now, since all coins are earned there. Guy cap = 1 + that side's houses. New guys spawn on that side (they already do). Coins stay one global balance for now (only the left side earns them). Note in the code that per-side coins are future work.
- **Background hill on the buying side**: in `render`, after the clouds and before the ground, draw a low hill behind the left side. It runs from the screen edge to about the left pile's inner edge, and its top is a few rows above the ground, made of smooth block/eighth-height chars (e.g. `▁▂▃▄▅▆▇█`) in a background colour (`C_GRASS`, not bold). Houses (the existing `HOUSE_ROOF`/`HOUSE_WALL` sprites) sit on the hill top, in a row from the outer edge inward. The rock, the pile, stones, guys and particles all draw in front. Only draw the hill once that side has a house, so the scene doesn't change before the first purchase.
- Keep the hill and houses below the header (row 4 is the status line). At 78x22, `ground_y` is 14, so the house tops must be at row 5 or lower. Work the height out from `ground_y`, and if it doesn't fit, use a lower hill.
- Overflow: when more houses than fit, a `×N` label above the last house (as now).
- Remove the right-side placement from `render_houses`. Make it take a side and use `side.out`, so it mirrors correctly if the right side is ever used.

## Acceptance Criteria
- [ ] Bought houses appear on the LEFT side, on a background hill; the right side stays empty
- [ ] The hill only shows once that side has a house
- [ ] The rock, pile, guys, stones and particles all draw over the hill and houses
- [ ] Nothing overlaps the header at 78x22 or at 128x36; `×N` appears when houses overflow
- [ ] Guy cap and stats still work (`Guys n/cap`); `--demo 20000` runs
