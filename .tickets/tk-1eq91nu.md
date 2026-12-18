---
status: open
deps: []
links: []
type: bug
priority: 3
---
# Per-side stats row is cryptic at 78 columns

Overview: at the minimum width each half only has ~37 columns, so side_stats() falls back to '17c G2/3 H3.50 S2/b L12.5 C3', which is hard to read.
Context: from epic tk-ri089p (task tk-1oiungp, HUD).
Approaches: give each side its own header row (header grows by one row, push status/panels down one); or show fewer fields on narrow screens (coins + guys only, skills in the shop/menu panels); or use icons.
Acceptance: at 78x22 each side's coins, guys and skills are readable without a legend, and nothing overflows its half.
Update (epic tk-147uwzw): the row now also shows diamonds ('17c 3◆ G2/3 …'), and a new last-resort variant drops skills ('17c 3◆ G2/3') when even the short form doesn't fit.
