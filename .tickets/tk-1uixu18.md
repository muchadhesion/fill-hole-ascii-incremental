---
status: open
deps: []
links: []
type: task
priority: 3
---
# Balance: hole-winner bonus may snowball

Overview: the side that places more stones in a hole gets capacity//2 coins. Coins buy guys, more guys place more stones, so the leading side may pull further ahead.
Context: from epic tk-ri089p (task tk-6sjwv9). In a 3000-tick demo blue ended with 210 placed vs green 130.
Approaches: run several seeded demos and track the placed gap over time; if it widens, try a flat bonus, a catch-up bonus for the loser, or a bonus that shrinks as the lead grows.
Acceptance: over seeded demos with the same strategy for both sides, neither side's lead grows without bound; chosen rule documented in README.
Update (epic tk-147uwzw): the hole winner now also gets +1◆, so it buys skills faster too; the 3000-tick demo ended green 94 vs blue 212 placed. Include diamonds in the balance check.
