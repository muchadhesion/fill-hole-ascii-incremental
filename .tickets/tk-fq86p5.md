---
status: tombstone
deps: []
links: []
type: bug
priority: 3
closed_at: "2026-12-17T20:28:09Z"
---
# Clouds show through the houses on the background hill

## Overview
Clouds drift through the row of houses on the background hill. Clouds are drawn first and houses on top, but the transparent cells in the house sprites (the door, around the roof) let cloud glyphs show through. At small sizes (78x22) the clouds spawn in rows 5..ground_y-7, the same rows as the houses, so the house row often turns into a jumble (e.g. `▟███▙▄▟███▙×11▄▄▖▙`).

## Context
Found while fixing tk-3qluzf (houses on the earning side, background hill).

## Approach
Pick one:
- Skip cloud cells that fall inside the hill/house box (mask clouds out of that box when drawing), or
- Draw solid house backs: fill the house box with spaces before drawing the sprite, so clouds don't show through, or
- Spawn and keep clouds above the house tops on that side.

## Acceptance Criteria
- [ ] At 78x22 with 3+ houses, no cloud glyph appears inside or between the houses over a full cloud pass
- [ ] Clouds still drift across the rest of the sky
