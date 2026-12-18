---
status: closed
deps: [tk-119oxv5]
links: []
type: task
priority: 2
closed_at: "2026-12-18T00:10:22Z"
---
# Document tk-clear-closed ID arguments in AGENTS.md and --help

Context: subset clearing feature.
Approach: update the usage text and the AGENTS.md 'Clearing the board' bullet: 'scripts/tk-clear-closed <epic-id>' clears one finished epic and its tasks; with no IDs it clears everything closed.
Acceptance: --help and AGENTS.md match the script's actual behaviour and flags.
