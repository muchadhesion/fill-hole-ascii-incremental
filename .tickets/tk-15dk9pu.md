---
status: open
deps: []
links: []
type: task
priority: 3
---
# Catch browser features newer than Chromium 76 before TV testing

Overview: the web type check rejects JavaScript library functions newer than ES2019, but TypeScript's DOM types are always the latest. Code using a browser feature newer than Chromium 76 (e.g. canvas roundRect, or newer CSS in index.html) passes every check and works in desktop Chrome, then fails on a TV.
Context: left over from tk-1bcpci3 (epic tk-45wx94). tk-jhh0kp would find such problems, but only late and on real TVs.
Approaches: lint src/ with eslint-plugin-compat set to Chrome 76; or run the build in an old Chromium (76 or 79) as a smoke test; or keep a short hand-written list of allowed browser features.
Acceptance: a deliberate use of a browser feature newer than Chromium 76 in web/src/ fails one of the documented commands, and web/README.md no longer lists this as a gap.
