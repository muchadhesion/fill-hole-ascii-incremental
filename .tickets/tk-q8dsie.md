---
status: closed
deps: [tk-1uw9e9r]
links: []
type: task
priority: 2
closed_at: "2026-12-25T19:45:09Z"
---
# Canvas renderer for the character grid

Approach: draw the grid on a 2D canvas. At 1080p use 14x28 px cells (1792x1008), leaving a margin for TVs that crop the edges. Draw block, shade, line and braille characters as shapes so they join cleanly and don't depend on TV fonts; bundle one monospace font for text. Map the game's 256-colour values to RGB. Redraw only changed cells and scale to the TV's resolution.
Acceptance: visually matches the terminal version, with no gaps between block characters and no missing glyphs; sharp at 1080p and correctly scaled at 720p and 4K.
