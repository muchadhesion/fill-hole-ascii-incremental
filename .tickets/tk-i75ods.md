---
status: closed
deps: [tk-1mr7au9]
links: []
type: task
priority: 2
closed_at: "2026-12-17T22:30:49Z"
---
# Document the clear-closed step in AGENTS.md

Context: epic Clear closed tickets from the board.
Approach: add a line to the AGENTS.md planning workflow: after an iteration is finished (and committed), run scripts/tk-clear-closed so tk board starts the next iteration clear. Mention --dry-run and --force.
Acceptance: AGENTS.md describes when and how to run it; wording matches the script's actual flags.
