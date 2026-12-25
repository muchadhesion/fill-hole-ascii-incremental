// Runs the game in a desktop browser, with a simulated remote and test tools.
// None of this is in the TV builds.
import { App } from "../../src/app.ts";
import type { RemoteAction } from "../../src/platform.ts";
import { remoteForKey, speedForKey, SPEEDS } from "./keyboard.ts";
import { BrowserPlatform } from "./platform.ts";
import { seededRandom } from "./seeded.ts";

function el<T extends HTMLElement>(id: string): T {
  const found = document.getElementById(id);
  if (!found) throw new Error(`no #${id} in the page`);
  return found as T;
}

async function main(): Promise<void> {
  const platform = new BrowserPlatform(() => {
    el("exited").hidden = false;
    platform.setHidden(true);
  });
  const app = await App.start(el<HTMLCanvasElement>("screen"), platform);

  // ---------------- remote ----------------
  let presses = 0;
  platform.onRemote((action) => {
    presses += 1;
    el("last-remote").textContent = `${action} (#${presses})`;
  });
  document.querySelectorAll<HTMLElement>("[data-remote]").forEach((button) => {
    button.addEventListener("click", () => platform.press(button.dataset.remote as RemoteAction));
  });

  // ---------------- screen ----------------
  const resolution = el<HTMLSelectElement>("resolution");
  resolution.addEventListener("change", () => {
    const h = Number(resolution.value);
    platform.size = { w: (h * 16) / 9, h };
    app.show();
  });
  const crop = el<HTMLInputElement>("crop");
  crop.addEventListener("change", () => {
    el("crop-overlay").hidden = !crop.checked;
  });

  // ---------------- test tools ----------------
  const speed = el<HTMLSelectElement>("speed");
  for (const s of SPEEDS) speed.add(new Option(`×${s}`, String(s), s === 1, s === 1));
  const setSpeed = (s: number) => {
    speed.value = String(s);
    app.setSpeed(s);
  };
  speed.addEventListener("change", () => setSpeed(Number(speed.value)));

  const seed = el<HTMLInputElement>("seed");
  const restart = () => app.restart(seed.value === "" ? undefined : seededRandom(Number(seed.value)));
  el("restart").addEventListener("click", restart);

  el("coins").addEventListener("click", () => {
    for (const side of app.game.sides) side.coins += 100;
    app.show();
  });
  el("diamonds").addEventListener("click", () => {
    for (const side of app.game.sides) side.diamonds += 5;
    app.show();
  });

  const hide = el("hide");
  let appHidden = false;
  const setHidden = (hidden: boolean) => {
    appHidden = hidden;
    platform.setHidden(hidden);
    el("hidden").hidden = !hidden;
    hide.textContent = hidden ? "Resume app" : "Hide app";
  };
  hide.addEventListener("click", () => setHidden(!appHidden));

  el("reopen").addEventListener("click", () => {
    el("exited").hidden = true;
    setHidden(false);
    restart();
  });

  // Keep the keyboard on the game: buttons never take focus, and lists give
  // it back once used.
  document.querySelectorAll("button").forEach((button) => {
    button.addEventListener("mousedown", (e) => e.preventDefault());
  });
  document.querySelectorAll<HTMLElement>("select, input[type=checkbox]").forEach((control) => {
    control.addEventListener("change", () => control.blur());
  });

  // ---------------- keyboard ----------------
  // A key can be a remote button and one of the terminal version's keys.
  document.addEventListener("keydown", (e) => {
    if (e.ctrlKey || e.metaKey || e.altKey || !el("exited").hidden) return;
    if (e.target instanceof HTMLInputElement || e.target instanceof HTMLSelectElement) {
      if (e.key === "Enter" && e.target === seed) {
        seed.blur();
        restart();
      }
      return;
    }
    // Leave Tab and the function keys to the browser.
    if (e.key.length === 1 || remoteForKey(e.key)) e.preventDefault();
    const remote = remoteForKey(e.key);
    if (remote) platform.press(remote);
    const newSpeed = speedForKey(e.key, app.game.speed);
    if (newSpeed !== null) setSpeed(newSpeed);
    else if (e.key === "q" || e.key === "Q") platform.exit();
    else {
      app.game.handleKey(e.key);
      app.show();
    }
  });
}

void main();
