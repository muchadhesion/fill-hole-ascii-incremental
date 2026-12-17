---
status: closed
deps: [tk-usa7qk, tk-1mjllj8, tk-vyp0s3]
links: []
labels: [layout]
type: task
priority: 2
parent: tk-1o7urac
closed_at: "2026-12-17T13:37:52Z"
---
# Test the centred two-sided layout

Demo runs (60/400/3000): centred hole, mirrored rocks and piles, guy stays on the left side. Timing: first hole ~60-80s. Guy never goes right of the hole's left edge; right pile stays empty; hole never overflows. Real curses run in a pty at 80x24 and 64x22: no traceback, q quits. See epic Verification.
