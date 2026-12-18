---
status: tombstone
deps: [tk-zu54c1, tk-qcxefr]
links: []
type: task
priority: 2
closed_at: "2026-12-17T21:56:42Z"
---
# HUD: split hole bar and per-side stats/status

Context: epic Two competing sides.
Approach: row 1 hole bar filled green then blue in proportion to stones each side placed, plus 'G n · B m'. Row 2: green stats left half, blue stats right-aligned right half (Coins · Guys n/cap · Hit · Str · Legs · Carry), abbreviated to fit. Row 4: '▸ Green: <status> │ Blue: <status>'. Footer: '[z] green shop  [m] blue shop  [q] quit …'.
Acceptance: header readable and not overflowing at 78x22 and 128x36.
README.MD: describe the HUD: hole bar split green/blue by stones placed, per-side stats row, per-side status line, footer keys. Acceptance: README mentions the split bar and per-side stats.
