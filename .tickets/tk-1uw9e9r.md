---
status: closed
deps: [tk-1bcpci3]
links: []
type: task
priority: 2
closed_at: "2026-12-25T19:04:21Z"
---
# Port the simulation and grid rendering to TypeScript

Approach: port Stack, Side, Guy, Stone, Particle, Game, Buffer and the render functions from terminal/game.py with no browser dependencies. Keep the character grid as the boundary between game and front end. Fixed 128x36 grid (the current maximum). Match Python's half-to-even round() and first-wins min/max ties. Take the random source as a parameter so tests can control it.
Acceptance: the simulation runs headless and renders a full frame as a grid of glyph, colour and bold; type check passes.
