---
status: closed
deps: [tk-1xez6m9, tk-x42v1]
links: []
labels: [layout]
type: task
priority: 2
parent: tk-1o7urac
closed_at: "2026-12-17T13:37:04Z"
---
# Guy works the left side via the Side object

The guy stays on the left (the sides are isolated this iteration; he never crosses the hole). Read work_x, pile, throw_x() (hole.x0-2), face_rock and face_hole from sides[0] instead of the old Game fields. Keep hit_rock(side) and nearest_pile_column(side) parameterised so a later iteration can add a right-side guy. The right side is never mined. See epic §3.
