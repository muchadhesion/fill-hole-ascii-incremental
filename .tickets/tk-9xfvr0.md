---
status: closed
deps: []
links: []
type: bug
priority: 1
closed_at: "2026-12-18T01:32:12Z"
---
# Footer says 'skills' twice without naming the side

Overview: the full footer reads '[z] green shop  [x] skills  [m] blue shop  [n] skills', so it is unclear which skills key belongs to which side.
Approach: name the side in each skills hint ('[x] green skills', '[n] blue skills') in the full variant; the short variant 'shop [z]/[m]  skills [x]/[n]' stays.
Acceptance: the full footer names each side for both its shop and skills keys; it still falls back to the short variant when it doesn't fit.
