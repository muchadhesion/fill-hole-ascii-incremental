---
status: open
deps: []
links: []
type: task
priority: 3
---
# Check side colours by eye in a real 256- and 8-colour terminal

Overview: the green/blue themes (rock 65/67, stone 114/110, guy 46/45, black-on-guy-colour selected rows) were only checked headless and by a pty smoke run; nobody has looked at them on screen.
Context: from epic tk-ri089p (task tk-qcxefr).
Approaches: run python3 game.py in a 256-colour terminal and with TERM=xterm (8 colours); compare rock vs stone vs guy vs grass (C_GRASS 71 is also green). In 8 colours the green rock and green stones are both COLOR_GREEN, so they may blur together; consider A_DIM on the rock, or a different fallback.
Acceptance: each side's rock, stones and guys are distinguishable from each other and from the grass in both modes; any colour value changes recorded in SIDE_THEMES.

Update (bug tk-jk03u9): also check the footer hint colour C_HINT (250, bold [keys]) is readable in both modes.
