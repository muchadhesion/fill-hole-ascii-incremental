---
status: tombstone
deps: []
links: []
type: task
priority: 2
closed_at: "2026-12-17T21:56:42Z"
---
# Per-side state: skills, coins, houses, guys move into Side

Context: epic Two competing sides (green vs blue).
Approach: move hit_speed, hits_per_stone, stones_per_break, walk_speed, carry, levels, coins, houses, placed_total, placed_this_hole, guys, shop_open/shop_sel/menu_sel/picked from Game onto Side. Side.mirror() builds a fresh side with default stats. Guy gets .side (slot is per side). Game.guys becomes a property chaining side.guys. Replace self.left/self.home in the sim with g.side (update_guy, should_collect, hit_rock, walk_to, rock cracks). Stones carry .side; a stone that settles in the hole credits +1 coin/+1 placed to its side. Hole, need() and hole_pending stay shared (race). upgrade_options/apply_upgrade/house_cost/guy_cost/guy_cap/shop_options/buy take a side; hole growth moves to next_hole().
Acceptance: each side starts with one guy; in --demo both rocks are mined and both sides throw into the hole; coins/skills are tracked per side; no exceptions over 20000 ticks.
README.MD: replace the 'two sides are isolated in this iteration' Layout note and the Overview premise with: green (left) and blue (right) sides race to fill the shared hole, each with its own skills, coins, houses and guys, starting with one guy each. Acceptance: README premise/layout match the new behaviour.
