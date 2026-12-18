---
status: closed
deps: []
links: []
type: task
priority: 2
closed_at: "2026-12-18T01:21:37Z"
---
# Diamond economy on Side/Game

Approach: add Side.diamonds=0 and Side.skill_cost(key)=levels[key]+1; Game.buy_skill(side,key) pays diamonds and calls Side.apply_upgrade, returns bool like Game.buy. finish_hole awards 1◆ to each side, +1◆ to the winner (draw: 1 each) and stores diamonds in self.result. Remove the menu phase: celebrate timer -> next_hole() directly; delete pick_upgrade, Side.picked, menu_sel. Spawn ◆ particles in each side's colour over the hole on award.
Acceptance: the sim never waits on input; after a hole fills the next appears once the ~3s celebration ends; diamonds rise per the rule.
