# Fill the Hole: terminal version
The original version of the game, and the reference for correct behaviour. The rules and screen are described in the [root README](../README.MD).

# Tech Stack
Python, with `curses` for the display. Everything is in `game.py`.

# Requirements
Python 3 (standard library only). Terminal at least 78x22, UTF-8, 256 colours recommended.

# Running
From this folder:

    python3 game.py             # play
    python3 game.py --demo 3000 # headless: both sides auto-play 3000 ticks; prints the final frame and per-side stats
    python3 game.py --sprites   # print every guy animation frame, facing both ways
    python3 game.py --speed 8   # debug: start with the simulation sped up 8x

# Keys

| Action                          | Green (left)     | Blue (right)       |
|---------------------------------|------------------|--------------------|
| Open / close the shop           | `z`              | `m`                |
| Open / close the skills panel   | `x`              | `n`                |
| Buy a skill (skills panel)      | `1`-`4`          | `6`-`9`            |
| Buy in the shop                 | `1`-`2`          | `6`-`7`            |
| Move the selection              | `w` / `s`        | `↑` / `↓` (or `i` / `k`) |
| Confirm the selection           | `e` (or Space)   | Enter              |

Global: `Esc` closes every panel, `q` quits.

Debug speed: `+`/`-` (or `]`/`[`) step the sim speed through ×0.5 … ×32, `0` resets to ×1. The current multiplier shows in the footer.

# Rendering
The scene is a viewport anchored top-left. Cells are ~1:2, so 16:9 is 32:9 in cells, up to 128x36.

With only 8 colours the sides fall back to green and blue/cyan.
