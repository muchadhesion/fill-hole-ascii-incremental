// What the game needs from the device it runs on. Each folder in platforms/
// provides one of these.

/** A button on a TV remote. Many Samsung remotes have no colour buttons. */
export type RemoteAction = "up" | "down" | "left" | "right" | "ok" | "back" | "green" | "blue";

export interface ScreenSize {
  readonly w: number;
  readonly h: number;
}

export interface Platform {
  /** The screen's size in real pixels; asked again before every frame. */
  screenSize(): ScreenSize;
  /** Call `listener` for every press of a remote button. */
  onRemote(listener: (action: RemoteAction) => void): void;
  /** Call `listener` when the app is hidden or shown again. */
  onVisibility(listener: (visible: boolean) => void): void;
  /** Close the app. */
  exit(): void;
}
