import { CanvasRenderer } from "./canvas.ts";
import { FONT_FAMILY, loadFont } from "./font.ts";
import { Game } from "./game.ts";
import type { Platform } from "./platform.ts";
import { render } from "./render.ts";
import { FPS } from "./side.ts";

/** Runs the game on a platform: ticks it, draws it, and stops while hidden. */
export class App {
  game = new Game();
  private readonly platform: Platform;
  private readonly renderer: CanvasRenderer;
  private visible = true;
  private timer: number | undefined;

  private constructor(canvas: HTMLCanvasElement, platform: Platform) {
    this.platform = platform;
    this.renderer = new CanvasRenderer(canvas, `"${FONT_FAMILY}"`);
    platform.onVisibility((visible) => {
      this.visible = visible;
      this.schedule();
    });
    window.addEventListener("resize", () => this.show());
    this.schedule();
    this.show();
  }

  static async start(canvas: HTMLCanvasElement, platform: Platform): Promise<App> {
    await loadFont();
    return new App(canvas, platform);
  }

  /** Draw the game as it is now. */
  show(): void {
    this.renderer.setSize(this.platform.screenSize());
    this.renderer.draw(render(this.game));
  }

  /** Start again from an empty hole. */
  restart(random?: () => number): void {
    const { speed } = this.game;
    this.game = new Game(random);
    this.game.speed = speed;
    this.show();
  }

  /** Debug: run the simulation `speed` times as fast. */
  setSpeed(speed: number): void {
    this.game.speed = speed;
    this.schedule();
    this.show();
  }

  private schedule(): void {
    window.clearInterval(this.timer);
    if (!this.visible) return;
    this.timer = window.setInterval(() => {
      this.game.tick();
      this.show();
    }, 1000 / FPS / this.game.speed);
  }
}
