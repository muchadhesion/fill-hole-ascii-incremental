---
status: tombstone
deps: []
links: []
type: bug
priority: 2
closed_at: "2026-12-17T19:22:00Z"
---
# Guys on the same side should share a colour

## Overview
Guys on the same side should all be the same colour. At the moment `Game.buy("guy")` gives every new guy the next palette (`Guy(..., palette=n, slot=n)`), so the guys working the left side show up yellow, cyan, green, magenta and so on.

## Context
Reported by the user after coins + shop (tk-vutppz). Colour should show which side a guy belongs to, not which guy it is.

## Approach (game.py)
- The palette comes from the guy's side: guys on side `i` of `self.sides` use palette `i`. Every guy works the left side for now, so all of them use palette 0 (yellow). The right side would get palette 1 (cyan) once it is used.
- In `buy()`: `Guy(self.left.throw_x(self.hole), palette=self.sides.index(self.left), slot=n)`. Keep `slot=n`, so guys still stand apart.
- Update the `GUY_PALETTE` comment so it says palettes are per side.
- Draw order doesn't change (the first guy is drawn on top).

## Acceptance Criteria
- [ ] After buying several guys, they are all the same colour (`g.color` is equal for every guy on the left side)
- [ ] Guys still use their own work/throw spots
- [ ] `--demo 20000` runs, and every guy in the frame is the same colour
