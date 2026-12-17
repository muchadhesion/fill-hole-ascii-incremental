---
status: closed
deps: [tk-1ys9lt6]
links: []
type: task
priority: 2
closed_at: "2026-12-17T22:30:44Z"
---
# Add scripts/tk-clear-closed to remove all closed tickets

Context: epic Clear closed tickets from the board.
Approach: bash script, scripts/tk-clear-closed. Gets closed ids from 'tk list --status closed --json -n 0' via jq, prints the list, asks for confirmation (skip with -y), then runs 'tk delete -y <id>' for each (archive by default; --force deletes permanently). --dry-run only prints. Closed tickets still referenced as deps by a non-closed ticket are skipped with a warning (or handled per the spike's findings), so open tickets don't get dangling deps. Works from any cwd (uses repo root / tk -C). Exits non-zero if any delete fails.
Acceptance: on a scratch copy of .tickets/, --dry-run changes nothing; a real run leaves tk list --all with only open/in_progress tickets (plus any skipped ones, which are named); tk validate passes; tk board shows an empty Closed column.
