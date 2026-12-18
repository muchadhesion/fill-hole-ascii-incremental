---
status: closed
deps: []
links: []
type: bug
priority: 2
closed_at: "2026-12-18T00:09:40Z"
---
# tk-clear-closed: fix review findings (commit check can pass wrongly, delete after failed unlink, silent abort)

Context: review of commit 7696dea (epic tk-1m7ysa1). Done before the subset feature because both change the same unlink/delete code.
Approach:
1. Commit check, refusing whenever unsure: a ticket counts as committed only if 'git ls-files --error-unmatch <file>' succeeds and 'git diff --quiet HEAD -- <file>' is clean. Today a gitignored or missing file passes the check and could be deleted with no copy in git.
2. Remove all dep links first; if any 'tk dep remove' fails, stop before deleting anything.
3. Confirmation prompt: if read fails (no terminal and no -y), print 'Aborted.' and exit 1 instead of exiting silently through set -e.
Acceptance (on a scratch clone): a gitignored closed ticket is refused; a forced dep-remove failure deletes nothing; '</dev/null' without -y prints Aborted. and exits 1; the existing all-closed run still works.
