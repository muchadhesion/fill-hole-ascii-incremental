---
status: deferred
deps: []
links: []
type: bug
priority: 3
---
# rep workaround needs colours: monochrome terminals still get 'P' rails

Overview: the fix for the rep/low-byte ncurses bug (tk-ua9mfs) breaks runs with look-alike colour pairs, so it only works when the terminal has colours and at least 2x the game's pairs. A terminal with rep but no colours (or few pairs) would still show 'P' for ═ and garbage for the ground shades.
Context: from bug tk-ua9mfs.
Approaches: in that case alternate an attribute that doesn't show (e.g. A_NORMAL vs A_COLOR 0 tricks are not reliable), or draw long rails with curses.ACS_HLINE, or link Python to a newer ncurses (6.1+ only uses rep for 8-bit chars) and document it.
Acceptance: with a rep terminfo and no colours (e.g. TERM=vt220 + rep) the rails and ground render correctly, or the README documents the limitation.
