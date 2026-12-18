---
status: open
deps: []
links: []
type: task
priority: 3
---
# Balance: diamond income vs rising skill costs

Overview: skills now cost level+1◆ while each side earns only 1◆ per filled hole (+1◆ to the winner), so upgrades come slower than the old one free pick per hole; in a 3000-tick demo green ended with 7 levels, blue with 11.
Context: from epic tk-147uwzw (task tk-fjw0ob).
Approaches: scale diamonds with hole size (e.g. 1◆ per N capacity); a gentler cost curve (e.g. 1,1,2,2,3…); compare levels-per-hole against the pre-diamond game in seeded demos.
Acceptance: seeded demos show a deliberate, documented upgrade pace; constants (DIAMONDS_PER_HOLE, DIAMONDS_WIN_BONUS, skill_cost) tuned and README updated.
