# Overview
A simple experimental side-on 2d incremental game for a terminal. interactive simulation. No sound

Two sides race to fill one hole. The green side (left) and the blue side (right) each have a rock, a stone pile and guys who break stones off the rock and throw them into the shared hole in the middle.
Each side has its own skills (power-ups), coins, diamonds, houses, guys, shop and skills panel, and starts with one guy.

time-driven simulation loop that automatically drives the guys' actions

# presentation
Single interactive scene in realtime
A simulation with a 5 FPS tick count.
Basic physics for throwing stones and stacking of stones beside a rock and stacking of stones in the hole.

# Planning
Milestones and tasks are tracked with `tk` in `.tickets/`:

    tk list --all     # every ticket, including closed
    tk ready          # open work with no blockers


# Requirements


# Tech Stack:
Python

# Ascii presentation
Use Block and Shade characters
Single lines, double lines
Unicode braille patterns
Blocks and geometric shapes: quadrants, vertical bars, horizontal fill

# Running
Requires Python 3 (standard library only). Terminal at least 78x22, UTF-8, 256 colours recommended.

    python3 game.py             # play
    python3 game.py --demo 3000 # headless: both sides auto-play 3000 ticks; prints the final frame and per-side stats
    python3 game.py --sprites   # print every guy animation frame, facing both ways
    python3 game.py --speed 8   # debug: start with the simulation sped up 8x

The scene is drawn as a 16:9 viewport anchored top-left (cells are ~1:2, so 32:9 in cells, up to 128x36).

Keys: one player runs both sides for now (multiplayer later), so each side has its own keys:

| Action                          | Green (left)     | Blue (right)       |
|---------------------------------|------------------|--------------------|
| Open / close the shop           | `z`              | `m`                |
| Open / close the skills panel   | `x`              | `n`                |
| Buy a skill (skills panel)      | `1`-`4`          | `6`-`9`            |
| Buy in the shop                 | `1`-`2`          | `6`-`7`            |
| Move the selection              | `w` / `s`        | `↑` / `↓` (or `i` / `k`) |
| Confirm the selection           | `e` (or Space)   | Enter              |

Global: `Esc` closes every panel, `q` quits. Each panel shows its side's keys in its bottom row, and the footer shows the shop and skills keys.

Debug speed: `+`/`-` (or `]`/`[`) step the sim speed through ×0.5 … ×32, `0` resets to ×1. The current multiplier shows in the footer.

Diamonds (◆) are the meta currency: coins build things up in real time, diamonds buy the skills (power-ups).
When the hole is full, each side earns 1◆, and the side that placed more stones in it wins it: +1◆ and a bonus of half the hole's capacity in coins (a draw pays 1◆ each and no coin bonus). The guys cheer for about 3 seconds and the next hole appears; nothing waits for input.
Skills (each side opens its own panel any time: green `x`, blue `n`; the sim keeps running): rock hit speed (capped at 10/s), strength (fewer hits per stone, then more stones per break), legs (walk speed), carry capacity. The next level of a skill costs its current level + 1◆ (1◆, 2◆, 3◆, …).
Each filled hole is followed by a bigger one (alternately wider and deeper).

Coins: each side earns its own coins, 1 per stone that side lands in the hole, shown in its stats row.
Shops (the sim keeps running; `z` opens green's, `m` opens blue's, both can be open at once, each over its own half of the screen; a side's shop and skills panel replace each other):
- Build a house: 25c, ×1.5 each per side. Each house lets that side have one more guy; houses sit on a background hill behind the side.
- Buy a guy: 50c, ×2 each per side. Needs a free house on that side (the first guy needs none).

Purchases are paid from and go to the side whose shop they were bought in.

Colours: everything a side owns is drawn in its colour. The left rock, its stones and its guys are green; the right ones are blue. Stones in the hole keep their thrower's colour, so the hole fills with a green/blue mix. 256 colours are recommended; with 8 colours the sides fall back to green and blue/cyan.

HUD: the top row shows the hole's progress as a bar split green/blue by how many stones each side has placed in it, with each side's count. Below it, each side's stats (coins, diamonds ◆, guys/cap, hit speed, strength, legs, carry) sit in its own half in its colour, shortened on narrow screens. Under the box, each side's status shows what its first guy is doing, or, while the guys cheer after a filled hole, how it did (won/lost/draw and the coins and ◆ it earned).

Layout: the hole is centred and grows evenly both ways. A rock and stone pile sit on each side as mirror images.
