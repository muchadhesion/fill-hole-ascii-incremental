---
status: closed
deps: [tk-1jm75pj]
links: []
type: feature
priority: 2
closed_at: "2026-12-18T00:10:22Z"
---
# tk-clear-closed: clear one ticket and its deps (ID arguments)

Context: user wants to clear a subset of closed tickets, e.g. one finished epic, not the whole Done column.
Approach: usage 'scripts/tk-clear-closed [opts] [ID...]'. With no IDs, behaviour is unchanged (all closed and tombstoned tickets). With IDs:
- Error if an ID is unknown, or if a given ID is not closed or tombstoned.
- Walk deps recursively from each ID, using the deps field from 'tk list --all --json' (a jq walk, no per-ticket tk calls). The delete set is every closed or tombstoned ticket reached.
- Tickets in the tree that are still open or in progress are kept and listed as 'kept (not closed)'. The walk continues through them.
- Unlinking: every ticket outside the delete set, closed ones included, that depends on a deleted ticket has that link removed. Before this change only open tickets needed it.
- The uncommitted check, dry run and prompt apply only to the delete set.
Acceptance (scratch clone with the tickets committed): 'tk-clear-closed tk-vutppz' deletes the Coins epic and its 5 tasks and nothing else; tk validate passes; the board's Done column drops by 6. An unknown or open ID exits 1 with a message. Running with no IDs behaves as before.
