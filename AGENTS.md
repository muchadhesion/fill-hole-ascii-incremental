
# Planning workflow
- Plans are tracked as `tk` tickets in `./.tickets/` (run `tk --help` for usage).
- When planning a change, break it into tickets: one epic plus a task per step,
  with blockers set via `tk create -t <type> -d "<description>" --deps <ids>`.
  Each description holds the approach and acceptance criteria.
  (tk has no parent flag, so the epic depends on its tasks.)
- Then show `tk list` and `tk dep tree <epic>` and STOP. Do not change any code
  until the user has reviewed and approved the tickets.

# Implementation workflow
Once the tickets are approved, work through them strictly one at a time, with
one atomic commit per ticket:
1. Start from a clean working tree (if it isn't, stop and ask). Pick an
   unblocked ticket (`tk ready`) and run `tk start <id>`.
2. Implement that ticket only. File unrelated problems as new tickets
   instead of fixing them here.
3. Verify it: run the relevant tests and build where they exist, and check each
   acceptance criterion. If something fails or can't be checked (e.g. it needs
   a real TV), leave the ticket open, don't commit, and stop and report.
4. File every known issue, limitation or follow-up you are leaving behind as
   its own `tk` ticket (type `bug` or `task`, usually priority 3), with an
   overview, context (which ticket or epic it came from), possible approaches
   and acceptance criteria.
5. Run `tk resolve <id>`, then commit the code, the resolved ticket and any new
   tickets together. Use a plain imperative subject that makes sense without
   the ticket, and add a `Ticket: <id>` trailer. Do not push.
6. Stop and report: what changed, how it was verified, the commit hash, new
   ticket ids and the next ready ticket. Wait for the user's go-ahead before
   starting it, unless they have approved several tickets in advance.

Resolve an epic in the same commit as its last task. Commit approved planning
tickets on their own before implementation starts.

# Clearing the board
- Once an epic's tickets are resolved and committed,
  `scripts/tk-clear-closed` permanently deletes every closed ticket so
  `tk board` starts the next iteration empty. `scripts/tk-clear-closed <id>...`
  clears only those tickets and the closed tickets they depend on, recursively
  (pass a finished epic to clear it and its tasks; open ones are kept).
  Git history is the archive: it refuses tickets with uncommitted changes
  (`--allow-uncommitted` overrides), and removes links from tickets that stay
  to the deleted ones. Use `--dry-run` to preview and `-y` to skip the prompt.
  Only run it when the user asks; file the follow-up tickets above first,
  so they survive the clear.
