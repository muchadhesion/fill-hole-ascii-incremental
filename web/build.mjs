// Bundles a platform into dist/<platform>/. With --serve, also serves it,
// rebuilds when a source file is saved and reloads the page. --no-open stops
// it from opening Chrome.
import { spawn } from "node:child_process";
import { rmSync } from "node:fs";
import * as esbuild from "esbuild";

process.chdir(import.meta.dirname);
const serve = process.argv.includes("--serve");
const platform = "browser";
const outdir = `dist/${platform}`;

const options = {
  entryPoints: [
    { in: `platforms/${platform}/main.ts`, out: "main" },
    { in: `platforms/${platform}/index.html`, out: "index" },
    { in: "src/fonts/OFL.txt", out: "OFL" }, // the font's licence must ship with it
  ],
  bundle: true,
  outdir,
  // The oldest engines we ship to: Samsung Tizen 6.0 is Chromium 76, LG webOS
  // 6.0 is Chromium 79. This converts syntax only; tsconfig.json's `lib`
  // guards against newer JavaScript library functions.
  target: "chrome76",
  format: "iife",
  charset: "utf8",
  // The font is in the bundle, so it loads without a server.
  loader: { ".woff2": "binary", ".html": "copy", ".txt": "copy" },
  minify: !serve,
  sourcemap: serve ? "inline" : false,
  logLevel: "info",
};

/** Open the page in Chrome, or in the default browser if that fails. */
function openPage(url) {
  const commands = {
    darwin: [["open", "-a", "Google Chrome", url], ["open", url]],
    win32: [["cmd", "/c", "start", "chrome", url], ["cmd", "/c", "start", url]],
  }[process.platform] ?? [["google-chrome", url], ["xdg-open", url]];
  const attempt = ([command, ...rest]) => {
    if (!command) return;
    const next = () => attempt(rest);
    const child = spawn(command[0], command.slice(1), { stdio: "ignore" });
    child.on("error", next); // not installed
    child.on("exit", (code) => code && next());
  };
  attempt(commands);
}

rmSync("dist", { recursive: true, force: true });

if (serve) {
  const ctx = await esbuild.context({
    ...options,
    banner: { js: 'new EventSource("/esbuild").addEventListener("change", () => location.reload());' },
  });
  await ctx.watch();
  const { port } = await ctx.serve({ servedir: outdir, host: "127.0.0.1", port: 8000 });
  if (!process.argv.includes("--no-open")) openPage(`http://127.0.0.1:${port}/`);
} else {
  await esbuild.build(options);
}
