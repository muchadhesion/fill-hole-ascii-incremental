---
status: tombstone
deps: [tk-zu54c1]
links: []
type: task
priority: 2
closed_at: "2026-12-17T21:56:42Z"
---
# Side colour themes: green rock/stones/guys left, blue right

Context: epic Two competing sides.
Approach: SIDE_THEMES [green, blue] with 256/8-colour values for rock, stone, guy (suggested green rock 65 / stone 114 / guy 46, blue rock 67 / stone 110 / guy 45; 8-colour GREEN and BLUE/CYAN). Per-side colour slots C_ROCK_S, C_STONE_S, C_GUY_S replace GUY_PALETTE/C_GUYS in init_colors(). Stack columns store (glyph, side_idx) so the hole renders a green/blue mix. Pile, flying stones, carried stones and pick overlay use side colours; rock flash stays C_SPARK. All guys on a side share its guy colour (keeps tk-1b512iy fixed).
Acceptance: left rock/stones/guys green-tinted, right blue-tinted, hole shows each stone in its thrower's colour; works with 8 colours.
README.MD: add a Colours note: left rock, stones and guys are green-tinted, right side blue-tinted; stones in the hole keep their thrower's colour; 256 colours recommended, 8-colour fallback. Acceptance: README describes the side themes.
