import type { Platform, RemoteAction, ScreenSize } from "../../src/platform.ts";

/** A TV simulated in a desktop browser. The page's controls drive it. */
export class BrowserPlatform implements Platform {
  /** The simulated TV's resolution. */
  size: ScreenSize = { w: 1920, h: 1080 };
  private simulatedHidden = false;
  private readonly remoteListeners: ((action: RemoteAction) => void)[] = [];
  private readonly visibilityListeners: ((visible: boolean) => void)[] = [];
  private readonly onExit: () => void;

  constructor(onExit: () => void) {
    this.onExit = onExit;
    document.addEventListener("visibilitychange", () => this.reportVisibility());
  }

  screenSize(): ScreenSize {
    return this.size;
  }

  onRemote(listener: (action: RemoteAction) => void): void {
    this.remoteListeners.push(listener);
  }

  onVisibility(listener: (visible: boolean) => void): void {
    this.visibilityListeners.push(listener);
  }

  exit(): void {
    this.onExit();
  }

  /** Press a button on the simulated remote. */
  press(action: RemoteAction): void {
    for (const listener of this.remoteListeners) listener(action);
  }

  /** Act as if the TV hid the app, for example by opening its home menu. */
  setHidden(hidden: boolean): void {
    this.simulatedHidden = hidden;
    this.reportVisibility();
  }

  private reportVisibility(): void {
    const visible = !document.hidden && !this.simulatedHidden;
    for (const listener of this.visibilityListeners) listener(visible);
  }
}
