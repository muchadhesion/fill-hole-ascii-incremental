---
status: closed
deps: []
links: []
type: task
priority: 3
---
# tk-clear-closed <id>: recursive walk can reach another epic's closed tasks

Overview: with IDs, the script follows deps recursively. If a task of epic A depends on a task of epic B, clearing A also deletes that closed B task. B is then unlinked from it, but B's history is split between two clears.
Context: epic tk-1u0nyeo, feature tk-119oxv5. The two current epics (tk-vutppz, tk-ri089p) don't share deps, so it doesn't happen today. The --dry-run output lists every ticket before anything is deleted.
Possible approaches: keep it as is (dry run shows it); add --shallow to clear only the given IDs and their direct deps; or stop the walk at tickets that some other non-deleted ticket also depends on, and list them as kept.
Acceptance: decision recorded; if changed, a cross-epic dep in a scratch clone is handled as decided and listed in the dry run.
