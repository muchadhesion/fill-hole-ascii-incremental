# Overview
Fill the Hole: a simple experimental side-on 2d incremental game drawn in text characters. interactive simulation. No sound

Two sides race to fill one hole. The green side (left) and the blue side (right) each have a rock, a stone pile and guys who break stones off the rock and throw them into the shared hole in the middle.
Each side has its own skills (power-ups), coins, diamonds, houses, guys, shop and skills panel, and starts with one guy.
One player runs both sides for now (multiplayer later), so each side has its own controls.

time-driven simulation loop that automatically drives the guys' actions

This file describes how the game behaves on every platform. How each version is built, run and controlled is in its own README.

# Platforms
- [Terminal](terminal/README.md): the original version, and the reference for correct behaviour
- [Web](web/README.md): the version for Samsung and LG TVs, in progress

# presentation
Single interactive scene in realtime, shown at 16:9
A simulation with a 5 FPS tick count.
Basic physics for throwing stones and stacking of stones beside a rock and stacking of stones in the hole.

# Ascii presentation
Use Block and Shade characters
Single lines, double lines
Unicode braille patterns
Blocks and geometric shapes: quadrants, vertical bars, horizontal fill

# Rules
Nothing waits for input: the sim keeps running while panels are open and between holes.

Coins: each side earns its own coins, 1 per stone that side lands in the hole, shown in its stats row.

Diamonds (◆) are the meta currency: coins build things up in real time, diamonds buy the skills (power-ups).

When the hole is full, each side earns 1◆, and the side that placed more stones in it wins it: +1◆ and a bonus of half the hole's capacity in coins (a draw pays 1◆ each and no coin bonus). The guys cheer for about 3 seconds and the next hole appears.
Each filled hole is followed by a bigger one (alternately wider and deeper).

Skills (each side opens its own panel any time): rock hit speed (capped at 10/s), strength (fewer hits per stone, then more stones per break), legs (walk speed), carry capacity. The next level of a skill costs its current level + 1◆ (1◆, 2◆, 3◆, …).

Shops (each side opens its own, and both can be open at once):
- Build a house: 25c, ×1.5 each per side. Each house lets that side have one more guy; houses sit on a background hill behind the side.
- Buy a guy: 50c, ×2 each per side. Needs a free house on that side (the first guy needs none).

Purchases are paid from and go to the side whose shop they were bought in.

# Screen
Layout: the hole is centred and grows evenly both ways. A rock and stone pile sit on each side as mirror images.

Panels: each side's shop and skills panel open over its own half of the screen and replace each other. A player can open or close either one, move the selection, confirm it, and close every panel at once. Each panel shows its side's controls in its bottom row, and the footer shows how to open the shop and skills.

Colours: everything a side owns is drawn in its colour. The left rock, its stones and its guys are green; the right ones are blue. Stones in the hole keep their thrower's colour, so the hole fills with a green/blue mix.

HUD: the top row shows the hole's progress as a bar split green/blue by how many stones each side has placed in it, with each side's count. Below it, each side's stats (coins, diamonds ◆, guys/cap, hit speed, strength, legs, carry) sit in its own half in its colour, shortened on narrow screens. Under the box, each side's status shows what its first guy is doing, or, while the guys cheer after a filled hole, how it did (won/lost/draw and the coins and ◆ it earned).

# Planning
Paused work, such as the TV version, is in [ROADMAP.md](ROADMAP.md). Current milestones and tasks are tracked with `tk` in `.tickets/`:

    tk list --all     # every ticket, including closed
    tk ready          # open work with no blockers
