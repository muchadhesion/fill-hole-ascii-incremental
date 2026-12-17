---
status: closed
deps: []
links: []
labels: [layout]
type: task
priority: 2
parent: tk-1o7urac
closed_at: "2026-12-17T13:36:33Z"
---
# Side abstraction for rock/pile/work/throw spots

Add a Side class (out=-1 left, +1 right) holding rock_x, rock_inner, work_x, pile Stack, rock_damage/rock_flash, near_cols, throw_x(), face_rock/face_hole. Build the left side, mirror x positions with m(x)=W-1-x for the right. See epic tk-1o7urac §1.
