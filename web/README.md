# Fill the Hole: web version
The TypeScript version of the game, for Samsung and LG TVs from 2021 or later. So far it only shows an empty grid. The rules and screen are described in the [root README](../README.MD).

# Tech Stack
- TypeScript, with no runtime libraries
- esbuild bundles it for Chromium 76, the oldest engine it has to run on (Samsung Tizen 6.0 is Chromium 76, LG webOS 6.0 is Chromium 79)
- Node's built-in test runner

esbuild converts newer syntax but does not add missing library functions, so the type check only allows the ES2019 library in `src/`. It does not catch browser (DOM) features newer than Chromium 76.

# Requirements
Node 24 or later. Run `npm install` in this folder once.

# Commands
From this folder:

    npm run dev         # serve at http://127.0.0.1:8000; reload the page to see changes
    npm run build       # write the finished page to dist/
    npm run typecheck   # check types in src/ and test/
    npm test            # run the tests in test/

# Screen
The game draws a fixed grid of 128x36 character cells. At 1080p a cell is 14x28 pixels, so the grid is 1792x1008 and leaves a margin for TVs that crop the edges.
