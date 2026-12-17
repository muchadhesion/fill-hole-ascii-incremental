---
status: closed
deps: []
links: []
labels: [layout]
type: epic
priority: 2
closed_at: "2026-12-17T13:37:52Z"
---
# Centre the hole and mirror rock + pile on the right

# Centre the hole, mirror rock + pile on the right

## Context
Today the scene is lopsided: rock, pile and guy all sit on the left, and the hole (fixed at x=30) grows rightwards into empty ground. The user wants the hole centred, with even spacing for activities on both sides. Their choice for the right side: **a mirrored second rock and pile**. In this iteration the two sides are isolated: nothing crosses the hole, and the single guy works the left side only. The right rock and pile are drawn but idle, ready for a later iteration.

All changes are in `game.py` (single file). Update the README to describe the new layout.

## Approach

### 1. `Side` abstraction (new class in `game.py`)
Move the per-side state that is now scattered across `Game.__init__` into a `Side` object. Create two of them: `out=-1` (left) and `out=+1` (right). Build the left layout first, then mirror its x positions with `m(x) = W-1-x`:
- `rock_x`, `rock_inner` (the rock edge facing the hole; was `rock_right`), `work_x`
- `pile: Stack` (right pile = `Stack(m(left.x1), m(left.x0))`; `Stack.roll_step` is already direction-agnostic)
- `rock_damage`, `rock_flash` (move these off `Game`)
- `near_cols`: the 7 pile columns nearest the rock (rock stones land there)
- `throw_x()`: computed from the current hole: left `hole.x0-2`, right `hole.x1+2`
- `face_rock = out`, `face_hole = -out`

### 2. Layout centred on the screen
- The hole is centred: `x0 = (W - w)//2` in `new_hole()`, so it grows evenly in both directions.
- Max hole width `M = max(3, W - 2*(pile_x0 + 11))`, so each pile keeps at least about 8 columns and a gap of 4 to the widest hole (W=80 → M=24; W=64 → M=8). This replaces `max_width`. Each pile's inner edge is fixed at `(W-M)//2 - 4`, so pile columns never change as the hole grows.
- Left rock at x=2 as today; the right rock mirrors it at the right margin.

### 3. Guy works the left side only
- The guy keeps today's behaviour, but reads every position from the left `Side` object (`sides[0]`) instead of the old `Game` fields: `work_x`, `pile`, `throw_x()` (now `hole.x0-2`, so it moves as the hole grows), `face_rock`, `face_hole`.
- He never crosses the hole. The right `Side` is never mined, so its pile stays empty.
- The logic still takes a side as a parameter (`hit_rock(side)`, `nearest_pile_column(side)`), so a later iteration can give the right side its own guy.

### 4. Physics and helpers
- `Stone` carries its `stack` (a side's pile or the hole) instead of the `dest` string. `inflight()` counts by stack.
- `hit_rock(side)`: dust at `rock_inner - out`. Stones launch from `rock_inner + out` (one cell inside the rock's top) towards a random column in `side.near_cols`.
- `foot_row(x)`: check both piles.

### 5. Rendering
- Rock: apply the cracks to the template, then `mirrored()` it for the right side. Extend `_MIRROR` with `▗↔▖ ▟↔▙ ▐↔▌ ▘↔▝`.
- Draw both piles. Grass tufts avoid both rocks, both piles, and both work and throw spots.
- Header: `Pile 2·1` (left·right).

## Verification
1. `python3 game.py --demo 60 / 400 / 3000`: check the hole is centred, both rocks and piles are mirrored, and the guy stays on the left (mining, collecting, and throwing from the hole's left edge).
2. Rerun the timing script: fill time per hole for the first 4 holes. The first hole should stay in the ~60–80s range. If it's much slower because the throw spot is further away, raise the base walk speed slightly or reduce the gap.
3. Headless checks: after 3000 ticks, the guy has never been right of the hole's left edge, the right pile is still empty, and no stones ever overflow the hole (`hole.total() <= capacity`).
4. Run the real curses version in a pty (same harness as before, with `TIOCSWINSZ` 80×24, then 64×22): no traceback, and `q` exits cleanly.
