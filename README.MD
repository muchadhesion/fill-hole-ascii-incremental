# Overview
A simpe experimental side-on 2d incremental game for a terminal. interactive simulation. No sound

Guy breaks rocks and fills a hole. 

time-driven simulation loop that automatically drives the guy's actions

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
    python3 game.py --demo 3000 # headless: simulate 3000 ticks and print the final frame
    python3 game.py --sprites   # print every guy animation frame, facing both ways
    python3 game.py --speed 8   # debug: start with the simulation sped up 8x

The scene is drawn as a 16:9 viewport anchored top-left (cells are ~1:2, so 32:9 in cells, up to 128x36).

Keys: `1`-`4` (or ↑/↓ + Enter) to pick a power-up when a hole is filled, `q` to quit.

Debug speed: `+`/`-` (or `]`/`[`) step the sim speed through ×0.5 … ×32, `0` resets to ×1. The current multiplier shows in the footer.

Power-ups: rock hit speed, strength (fewer hits per stone, then more stones per break), legs (walk speed), carry capacity.
Each filled hole is followed by a bigger one (alternately wider and deeper).

Layout: the hole is centred and grows evenly both ways. A rock and stone pile sit on each side as mirror images.
The two sides are isolated in this iteration: the guy works the left side only, and the right rock and pile are idle.
