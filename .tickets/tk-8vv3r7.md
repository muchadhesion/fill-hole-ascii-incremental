---
status: tombstone
deps: []
links: []
type: task
priority: 3
closed_at: "2026-12-17T20:28:09Z"
---
# Many guys stack on the same spots and are hard to tell apart

## Overview
With many guys (5+), they stack on top of each other. Throw spots stop at `min(slot, 3)` cells from the hole edge, and mining spots are limited to 4 distinct columns (distance 3-6 from the rock), so guys 4+ share spots. They also walk in step, so their sprites draw over one another and the stones they carry merge (e.g. a 7-wide block of `▪`).

## Context
Found while testing tk-1b512iy / tk-3qluzf with the demo at 20000 ticks (7 guys). The tk-63958k plan accepted some overlap; this ticket tracks making crowds readable.

## Approach
Pick one or more:
- Stagger guys in time: a short start delay per slot, so they don't move in lockstep, or
- Spread throw spots over the pile surface (`foot_row` already handles stepping onto the pile), or
- Draw only the first N carried loads per column, or show a crowd count.

## Acceptance Criteria
- [ ] With 7 guys, each guy's sprite can be told apart most of the time (headless frame check over a few hundred ticks)
- [ ] Holes still fill to exactly their capacity; `--demo 20000` runs
