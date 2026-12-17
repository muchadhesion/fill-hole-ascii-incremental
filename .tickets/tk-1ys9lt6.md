---
status: closed
deps: []
links: []
type: spike
priority: 2
closed_at: "2026-12-17T22:30:01Z"
---
# Check how tk delete archives tickets and how the board treats archived ones

Context: epic Clear closed tickets from the board.
Approach: copy .tickets/ into a scratch dir and run 'tk -C <copy> delete -y <closed-id>' (archive mode) and with --force. Note where archived files go (e.g. .tickets/archive/?), whether tk board / tk list --all still show them, whether the .cache needs refreshing, and what happens to 'deps' on open tickets that point at a deleted id (tk validate / tk dep tree).
Acceptance: findings written into this ticket; decision recorded on the default (archive vs permanent) and on how to handle closed tickets that open tickets still depend on.

## Findings (tk v0.0.1, tested on a scratch copy of .tickets/)
- `tk delete -y <id>` (archive mode) only sets `status: tombstone`. The file stays,
  `tk list --all` still lists it, and **`tk board` still shows it in the Done column**.
  So archiving does not clear the board.
- `tk delete -y --force <id>` removes the file. Every ticket that still lists the id in
  `deps` then fails `tk validate` ("references missing dep"). tk does not clean those up.
- `tk board --json -l N` lists the columns (open/in_progress/blocked/done), so the result can be checked without the TUI.

## Decision
- Delete permanently (`--force`). Git history is the archive, so the script refuses to delete
  a closed ticket whose file has uncommitted changes unless `--allow-uncommitted` is passed.
- Also clear existing `tombstone` tickets.
- If a ticket that stays depends on a ticket being deleted, remove that link first with
  `tk dep remove`. The blocker is closed, so it no longer blocks anything. Skipping those
  tickets would leave them on the board.
