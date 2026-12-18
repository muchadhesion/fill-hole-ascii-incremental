---
status: closed
deps: [tk-fjw0ob]
links: []
type: task
priority: 2
closed_at: "2026-12-18T01:22:01Z"
---
# Skills panel and key per side

Approach: add 'skills' action to KEYMAPS (green x, blue n) with labels; key_action checks it. Side.skills_open/skills_sel; one panel per side (opening skills closes the shop and vice versa); Esc closes both. handle_side_key: skills-open branch reuses pick keys 1-4/6-9, up/down, confirm -> buy_skill. render_menu -> render_skills modelled on render_shop: title 'GREEN SKILLS · 3◆', rows '[key] name now→next cost◆', affordable C_SPARK else C_WARN. Panels stay open and sim keeps running through celebrate.
Acceptance: either side opens its skills panel any time and buys with its own keys; no buy without enough ◆; both sides' panels can be open at once.
