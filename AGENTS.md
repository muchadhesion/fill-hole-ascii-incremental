
# Planning workflow
- Plans are tracked as `tk` tickets in `./.tickets/` (run `tk --help` for usage).
- When planning a change, break it into tickets: one epic plus a task per step,
  with blockers set via `tk create -t <type> -d "<description>" --deps <ids>`.
  Each description holds the approach and acceptance criteria.
  (tk has no parent flag, so the epic depends on its tasks.)
- Then show `tk list` and `tk dep tree <epic>` and STOP. Do not change any code
  until the user has reviewed and approved the tickets.
- While implementing: `tk start <id>` before a ticket, `tk resolve <id>` when done.
- At the end of each iteration, file every known issue, limitation or
  follow-up you are leaving behind (anything you would list as "worth noting"
  in your summary) as its own `tk` ticket (type `bug` or `task`, usually
  priority 3). Give each one overview, context (which ticket or epic it came
  from), possible approaches and acceptance criteria. List the new ticket ids
  in your summary, so nothing is left only in the chat.
- Clearing the board: once an iteration's work and tickets are committed,
  `scripts/tk-clear-closed` permanently deletes every closed ticket so
  `tk board` starts the next iteration empty. `scripts/tk-clear-closed <id>...`
  clears only those tickets and the closed tickets they depend on, recursively
  (pass a finished epic to clear it and its tasks; open ones are kept).
  Git history is the archive: it refuses tickets with uncommitted changes
  (`--allow-uncommitted` overrides), and removes links from tickets that stay
  to the deleted ones. Use `--dry-run` to preview and `-y` to skip the prompt.
  Only run it when the user asks; file the follow-up tickets above first,
  so they survive the clear.
