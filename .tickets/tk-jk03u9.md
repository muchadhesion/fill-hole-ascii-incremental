---
status: closed
deps: []
links: []
type: bug
priority: 1
closed_at: "2026-12-18T01:30:07Z"
---
# Footer key hints too faint to read

Overview: the footer (key hints, tick, speed) is drawn in C_DIM = colour 240 plus A_DIM, which is almost invisible on a dark background.
Approach: add a C_HINT colour slot (light grey 250, white in 8 colours, no A_DIM) for the footer text, and draw the [key] labels bold so they stand out. Leave C_DIM for the background hill and the hole bar's empty dots.
Acceptance: the footer reads clearly in a 256-colour terminal; the [key] labels stand out from their descriptions; nothing else changes colour.
