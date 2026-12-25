import { CanvasRenderer } from "./canvas.ts";
import { FONT_FAMILY, loadFont } from "./font.ts";
import { Game } from "./game.ts";
import { render } from "./render.ts";
import { FPS } from "./side.ts";

async function main(): Promise<void> {
  await loadFont();
  const renderer = new CanvasRenderer(
    document.getElementById("screen") as HTMLCanvasElement, `"${FONT_FAMILY}"`);
  const game = new Game();
  const show = () => renderer.draw(render(game));
  show();
  window.addEventListener("resize", show);
  setInterval(() => {
    game.tick();
    show();
  }, 1000 / FPS);
}

void main();
