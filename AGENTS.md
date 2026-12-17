
# Planning workflow
- Plans are tracked as `tk` tickets in `./.tickets/` (run `tk --help` for usage).
- When planning a change, break it into tickets: one epic plus a task per step,
  with blockers set via `tk create -t <type> -d "<description>" --deps <ids>`.
  Each description holds the approach and acceptance criteria.
  (tk has no parent flag, so the epic depends on its tasks.)
- Then show `tk list` and `tk dep tree <epic>` and STOP. Do not change any code
  until the user has reviewed and approved the tickets.
- While implementing: `tk start <id>` before a ticket, `tk resolve <id>` when done.
