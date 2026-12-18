---
status: closed
deps: []
links: []
type: task
priority: 3
close_reason: "wontfix"
---
# tk-clear-closed depends on tk v0.0.1 behaviour and has no automated test

Overview: scripts/tk-clear-closed relies on details of tk v0.0.1: the JSON from 'tk list --all --json', 'status' values closed/tombstone, 'tk delete --force' leaving dangling deps, and archive (tombstone) still showing on the board. A tk upgrade could quietly change any of these.
Context: epic tk-1m7ysa1 (Clear closed tickets from the board), task tk-1mr7au9. It was tested by hand on a scratch clone only.
Possible approaches: a small shell test (e.g. scripts/test-tk-clear-closed) that builds a temp git repo with tk init, creates open, closed and tombstoned tickets with deps between them, runs the script, and checks 'tk validate' plus 'tk board --json' done count == 0. Or check 'tk --version' in the script and warn on an unknown version. Re-check whether a newer tk hides tombstones on the board; if it does, archiving could replace the permanent delete.
Acceptance: one command checks the script against the installed tk and fails loudly if tk's behaviour has changed.
