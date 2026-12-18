---
status: tombstone
deps: [tk-1b5simj]
links: []
type: task
priority: 2
closed_at: "2026-12-17T18:55:48Z"
---
# Draw houses in the scene

## Overview
Show each house you have built in the scene.

## Approach (game.py)
- A small 5x3 house sprite (block/line chars) in `C_DIRT`/`C_ROCK`.
- Houses sit on the ground at the far right and line up inward from the right edge. Draw them just after the ground, so the idle right rock/pile and particles draw over them.
- Draw as many as fit before the right pile; if there are more, add a `×N` label.

## Acceptance Criteria
- [ ] Houses show up as you buy them, and don't cover the hole, the left side or the UI
- [ ] More houses than fit show a `×N` count
