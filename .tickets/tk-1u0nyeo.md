---
status: closed
deps: [tk-1jm75pj, tk-119oxv5, tk-1nrwxho]
links: []
type: epic
priority: 2
closed_at: "2026-12-18T00:10:22Z"
---
# Clear a subset of closed tickets (ticket + its deps)

Goal: scripts/tk-clear-closed takes ticket IDs and clears each one plus its closed deps, so one finished epic can be removed from the board while others stay. Also fixes the review findings from commit 7696dea.
Acceptance: all child tickets resolved; the no-ID behaviour is unchanged.
