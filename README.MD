# Overview
A simpe experimental side-on 2d incremental game for a terminal. interactive simulation. No sound

Guy breaks rocks and fills a hole. 

time-driven simulation loop that automatically drives the guy's actions

# presentation
Single interactive scene in realtime
A simulation with a 5 FPS tick count.
Basic physics for throwing stones and stacking of stones beside a rock and stacking of stones in the hole.

## Milestone 1:
A hole is presented
A rock is nearby
A guy hits the rock, to create a stone
A guy picks up the stone and places it in the hole
No user interaction - guy is an automoton that operates independently


## Milestone 2:
When the hole is filled the player can choose from a range of power ups
- Rock hit speed


# Requirements


# Tech Stack:
Python

# Ascii presentation
Use Block and Shade characters
Single lines, double lines
Unicode braille patterns
Blocks and geometric shapes: quadrants, vertical bars, horizontal fill

# Running
Requires Python 3 (standard library only). Terminal at least 64x22, UTF-8, 256 colours recommended.

    python3 game.py             # play
    python3 game.py --demo 3000 # headless: simulate 3000 ticks and print the final frame

Keys: `1`-`4` (or ↑/↓ + Enter) to pick a power-up when a hole is filled, `q` to quit.

Power-ups: rock hit speed, strength (fewer hits per stone, then more stones per break), legs (walk speed), carry capacity.
Each filled hole is followed by a bigger one (alternately wider and deeper).
