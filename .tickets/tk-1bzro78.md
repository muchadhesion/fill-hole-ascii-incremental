---
status: tombstone
deps: [tk-zu54c1]
links: []
type: task
priority: 2
closed_at: "2026-12-17T21:56:42Z"
---
# Per-side keymaps (green z/1-4/w/s/e, blue m/6-9/arrows/Enter)

Context: epic Two competing sides. Single player drives both sides now; multiplayer later, so input goes through a per-side keymap.
Approach: KEYMAPS list (one per side) mapping keys to actions: shop toggle (green z, blue m), direct pick (green 1-4 menu / 1-2 shop; blue 6-9 menu / 6-7 shop), up (w | Up/i), down (s | Down/k), confirm (e/space | Enter). handle_key looks up the side owning the key and calls handle_side_key(side, action). Esc closes both shops. q and speed keys + - 0 [ ] stay global. Remove b and j/k aliases.
Acceptance: each side's keys only affect that side; no key belongs to both sides or clashes with global keys.
README.MD: rewrite the Keys section as a per-side table (green: z shop, 1-4/1-2 pick, w/s move, e/space confirm; blue: m shop, 6-9/6-7 pick, ↑/↓ or i/k, Enter), global keys (q quit, Esc closes shops, + - 0 [ ] speed); drop b and j/k. Acceptance: README keys match KEYMAPS exactly.
