---
status: closed
deps: []
links: []
type: task
priority: 2
closed_at: "2026-12-25T18:25:07Z"
---
# Restructure into one repo for all platforms and split the README

Overview: one repo holds every platform; the root README describes behaviour and each platform README describes its tech.
Approach:
- git mv game.py to terminal/game.py with no code edits. It stays the terminal version and the reference for correct behaviour.
- web/ will hold the shared TypeScript game, web/platforms/tizen/, web/platforms/webos/ and web/platforms/browser/ the platform-specific parts, tests/parity/ the Python vs TypeScript check. Create each folder in the ticket that fills it.
- No monorepo tooling: there is only one JavaScript package.
- Root README.MD keeps behaviour: rules, economy, skills, shops, hole growth, HUD, layout, colours, tick rate, and actions such as 'open shop' without naming keys. It links to each platform README.
- terminal/README.md gets the Python tech stack, requirements, run commands, key table, debug speed and terminal rendering details.
Acceptance: the game, --demo and --sprites run from terminal/; --demo 3000 output is the same as before the move; every fact in the old README is in exactly one place; no tech stack or key bindings remain in the root README.
