---
status: closed
deps: [tk-fjw0ob]
links: []
type: task
priority: 2
closed_at: "2026-12-18T01:22:34Z"
---
# Demo auto-play spends diamonds

Approach: demo() replaces the pick_upgrade auto-pick: each side buys the cheapest affordable skill, ties broken by its order (UPGRADES, reversed for blue). Print diamonds and diamonds spent per side.
Acceptance: python3 game.py --demo 3000 runs and shows non-zero levels and diamond counts.
