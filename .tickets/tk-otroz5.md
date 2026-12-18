---
status: tombstone
deps: [tk-zu54c1, tk-1bzro78]
links: []
type: feature
priority: 2
closed_at: "2026-12-17T21:56:42Z"
---
# Per-side shops on z (green) and m (blue)

Context: epic Two competing sides.
Approach: z/m toggle each side's shop; both may be open at once, each panel over its own half, side-coloured. Purchases are paid from and go to that side; costs scale by that side's own houses/guys; new guys spawn on that side with that side's colour. Opening the power-up menu closes both shops.
Acceptance: buying in the green shop never touches blue coins/houses/guys and vice versa; panels fit at 78 cols.
README.MD: update Coins/Shop: coins are earned per side (1 per stone that side lands in the hole); z opens green's shop, m blue's; both can be open; purchases, costs and houses are per side. Remove the 'left side for now' wording. Acceptance: README shop section matches.
On-screen key hints: each shop panel shows its side's keys in its bottom row (green: '1-2 or w/s + e · z close'; blue: '6-7 or ↑/↓ + Enter · m close'), taken from KEYMAPS so they can't drift. While a shop is closed, the footer shows '[z] green shop  [m] blue shop'. Acceptance: with either or both shops open, each panel's hint names exactly that side's keys and fits the panel at 78 cols; footer hints match KEYMAPS.
