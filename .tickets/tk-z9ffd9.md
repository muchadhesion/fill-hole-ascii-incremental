---
status: open
deps: []
links: []
type: task
priority: 3
---
# Check ◆ renders single-width in real terminals

Overview: the diamond glyph ◆ (U+25C6) is East Asian Width 'ambiguous'; terminals set to treat ambiguous as wide (some CJK locales, some iTerm settings) would draw it double-width and shift the stats row, skills panel and footer.
Context: from epic tk-147uwzw (tasks tk-1tkas0d, tk-1fdyorc); only checked headless and in a pty.
Approaches: look at it in Terminal.app/iTerm/others; if any draw it wide, fall back to an ASCII-safe glyph (e.g. '♦' is also ambiguous; consider 'd' or '◇' with a flag) or detect the locale.
Acceptance: stats row, skills panel and footer line up in the terminals we support, or a fallback glyph is used.
