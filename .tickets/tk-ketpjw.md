---
status: tombstone
deps: []
links: []
type: bug
priority: 3
closed_at: "2026-12-17T20:28:09Z"
---
# Stats row in header is cut off on narrow screens

## Overview
Row 2 of the header (the stats line) is longer than the screen and gets cut off at `stats[: W - 3]`. In the 84-wide demo frame, `Pile n │ Placed n` ends up cut short or missing. The line was already too long; adding `Coins` and `Guys` made it worse.

## Context
Found while building coins + shop (tk-vutppz). Coins and Guys are at the front, so they always show; the stats at the end are the ones lost.

## Approach
Pick one:
- Shorten the labels/values (e.g. `Str 2h/st`, drop the `/s` units, `Pile` -> `P`), or
- Split the stats over two rows (rows 2 and 3, moving the header box down one row and the status line to row 5), or
- Drop stats that matter less (Placed is the same as coins + spent).

## Acceptance Criteria
- [ ] At 78x22 and at the demo size (84x24), every stat in the header is fully visible
- [ ] Nothing in the scene overlaps the header
