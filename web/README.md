# Fill the Hole: web version
The TypeScript version of the game, for Samsung and LG TVs from 2021 or later. It can be played in a desktop browser; the TV builds and remote control are still to come. The rules and screen are described in the [root README](../README.MD).

# Tech Stack
- TypeScript, with no runtime libraries
- esbuild bundles it for Chromium 76, the oldest engine it has to run on (Samsung Tizen 6.0 is Chromium 76, LG webOS 6.0 is Chromium 79)
- Node's built-in test runner
- JetBrains Mono for text, bundled in `src/fonts/` under the SIL Open Font License; the build copies its licence next to the page

esbuild converts newer syntax but does not add missing library functions, so the type check only allows the ES2019 library in `src/` and `platforms/`. It does not catch browser (DOM) features newer than Chromium 76.

# Requirements
Node 24 or later. Run `npm install` in this folder once.

# Commands
From this folder:

    npm run dev         # open the game in Chrome from http://127.0.0.1:8000; saving a source file reloads it
    npm run build       # write the browser version to dist/browser/, for any web server or to open from disk
    npm run typecheck   # check types in the source and the tests
    npm test            # run every test, including the parity check (needs python3)
    npm run test:parity # only the parity check

`npm run dev -- --no-open` serves the page without opening Chrome.

# Browser version
For playing and testing the TV game on a desktop. The game, drawing and grid are the same as on the TVs. Desktop Chrome is newer and faster than a TV's browser, so this doesn't show how well the game runs on a TV.

**Keys.** The [terminal version's keys](../terminal/README.md#keys) all work, including the debug speed keys. `q` shows a message where a TV would close the app.

**Remote.** Click the on-screen remote, or use the arrow keys, Enter for OK and Backspace for Back. "Last button" shows what the game was sent. The game doesn't act on the remote yet; the up, down and Enter keys still work Blue's panels, as in the terminal.

**Screen.** Switch between 720p, 1080p and 4K, and shade the outer 3.5% that a TV may crop.

**Test tools.** Change the sim speed, restart with a random seed (the same seed always starts the same game), give both sides coins and diamonds, and hide or resume the app as a TV's home menu would. The game is paused while hidden.

# Code
`src/` is a port of `terminal/game.py`, which stays the reference for correct behaviour. Only `app.ts`, `canvas.ts` and `font.ts` use the browser.

- `app.ts`: runs the game on a platform
- `platform.ts`: what the game needs from a platform: screen size, remote buttons, being hidden, and closing
- `game.ts`: the simulation and what the keys do
- `side.ts`, `stack.ts`: a side with its guys, skills and shop; a pile or hole of stones
- `render.ts`: draws the game into a grid of glyph, colour slot and bold (`grid.ts`), which is all a front end needs
- `sprites.ts`, `theme.ts`, `keys.ts`: the art, colour slots and keymaps
- `canvas.ts`: draws the grid on a canvas, using `layout.ts` (size and position), `shapes.ts` (characters drawn as shapes) and `palette.ts` (the terminal's colours as RGB)
- `rng.ts`, `pymath.ts`: random helpers over a source passed to `Game`, and Python's rounding

`platforms/` has a folder for each device, with its page, its `Platform` and anything only it needs. `src/` must not import from it, so the browser version's test tools can't end up in a TV build; a test checks this.

To keep both versions in step, a change to the simulation must draw random numbers and do its arithmetic in the same order in both. The parity check in `tests/parity/` plays the same script on both with the same random numbers for 3000 ticks, and fails at the first tick and cell that differ.

# Screen
The game draws a fixed grid of 128x36 character cells, centred on a black screen, with a margin for TVs that crop the edges. Cells are always whole pixels and twice as tall as wide, so there are no seams:

| Screen | Cell  | Grid      |
|--------|-------|-----------|
| 720p   | 9x18  | 1152x648  |
| 1080p  | 14x28 | 1792x1008 |
| 4K     | 28x56 | 3584x2016 |

Block, line, braille and symbol characters are drawn as shapes, so they don't depend on the TV's fonts. Shades (`░▒▓`) are flat tints rather than dots. A new symbol in the game needs adding to `shapes.ts`; a test fails if there is no way to draw one.

Only cells that changed since the last frame are redrawn.
