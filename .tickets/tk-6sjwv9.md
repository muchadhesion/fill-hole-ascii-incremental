---
status: tombstone
deps: [tk-zu54c1, tk-1bzro78]
links: []
type: feature
priority: 2
closed_at: "2026-12-17T21:56:42Z"
---
# Per-side power-up menu with hole winner + bonus

Context: epic Two competing sides.
Approach: on fill, phase=menu shows two panels (one per half, side-coloured). Each side picks independently with its own keys; a picked side shows 'waiting for the other side…'. When both have picked, next_hole() grows the hole and play resumes. Title shows result, e.g. 'GREEN WINS HOLE #n (12-9) +Xc'; winner (more stones placed this hole) gets capacity//2 coins; tie = DRAW, no bonus. Rows shortened to fit half-width at 78 cols (e.g. '▶[1] Hit speed 1.25→2.00/s').
Acceptance: both sides must pick before the next hole; upgrades apply only to the picking side; winner/bonus correct; panels fit at 78x22.
README.MD: update Power-ups: each side picks its own power-up when the hole fills (green 1-4, blue 6-9); next hole starts after both picked; side with more stones placed wins the hole and gets capacity//2 coins (tie: no bonus). Acceptance: README power-up section matches.
On-screen key hints: each power-up panel shows its side's keys in its bottom row (green: '1-4 or w/s + e'; blue: '6-9 or ↑/↓ + Enter'), built from KEYMAPS so they can't drift. Once a side has picked, its hint row is replaced by 'waiting for the other side…'. Acceptance: each panel's hint names exactly that side's keys and fits the half-width panel at 78 cols.
