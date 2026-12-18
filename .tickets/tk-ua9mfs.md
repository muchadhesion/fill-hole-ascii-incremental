---
status: closed
deps: []
links: []
type: bug
priority: 1
closed_at: "2026-12-18T11:29:07Z"
---
# Box rails show 'P' instead of ═ in terminals with the rep capability

Overview: in some terminals the top rail of the header box and the shop/skills panels shows 'P' instead of the double line ═.
Cause: Python's curses here links macOS's system ncurses (6.0.20150808). When the terminfo has 'rep' (repeat char, e.g. xterm-ghostty, kitty, newer xterm-256color) ncurses compresses runs of the same cell as <char> ESC[<n>b but emits the char with %c, i.e. only its low byte: U+2550 '═' -> 0x50 'P'. Reproduced with a test terminfo (xterm-256color + rep): output 'P\x1b[63b'. Newer ncurses only uses rep for 8-bit chars.
Approach: when the terminal has rep, register an alias colour pair for every pair (same fg/bg) and, in draw(), give every few cells of a run of identical non-ASCII cells the alias pair, so ncurses never sees a long run and never uses rep; it looks the same on screen.
Acceptance: with the rep terminfo the pty output has no ESC[<n>b after a non-ASCII char and the rails are ═; with plain xterm-256color output is unchanged.
