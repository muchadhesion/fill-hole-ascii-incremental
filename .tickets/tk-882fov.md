---
status: tombstone
deps: []
links: []
type: task
priority: 3
closed_at: "2026-12-17T20:28:09Z"
---
# Shop overlay hides the scene while the sim keeps running

## Overview
The shop overlay (`render_shop`) uses the same size and position as the power-up menu: about 58 wide by 8 tall, centred. The sim keeps running while it's open, but the box hides the rock, the pile and the guys, so you can't watch the action while you shop.

## Context
Found while building coins + shop (tk-vutppz). This is fine for the power-up menu, because the sim is paused then, but not for the shop.

## Approach
Pick one:
- Make it a compact panel (about 3-4 rows) in the sky area, just under the header, or
- Anchor it in a corner (top-right, above the idle right side), or
- Drop the blank line and the separator to make the box smaller.

## Acceptance Criteria
- [ ] With the shop open, the left rock, the pile, the guys and the hole can all be seen
- [ ] The shop still fits at 78x22 and stays readable
