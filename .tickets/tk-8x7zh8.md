---
status: closed
deps: [tk-1uw9e9r]
links: []
type: task
priority: 2
closed_at: "2026-12-25T19:36:21Z"
---
# Parity check: TypeScript against the Python game

Approach: a test in tests/parity/ gives both versions the same random number generator, replaces Python's from the test script without editing game.py, and runs the same scripted purchases and panel actions. Compare glyph, colour and bold for every cell on every tick.
Acceptance: no differences over 3000 ticks, covering several filled holes, houses, extra guys, skills and both panels on each side; one command runs it; a failure reports the tick and cell.
