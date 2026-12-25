// Bundles src/ into dist/. With --serve, also serves dist/ and rebuilds on
// every page load.
import { cpSync, mkdirSync, rmSync } from "node:fs";
import * as esbuild from "esbuild";

process.chdir(import.meta.dirname);
const serve = process.argv.includes("--serve");

const options = {
  entryPoints: ["src/main.ts"],
  bundle: true,
  outdir: "dist",
  // The oldest engines we ship to: Samsung Tizen 6.0 is Chromium 76, LG webOS
  // 6.0 is Chromium 79. This converts syntax only; tsconfig.json's `lib`
  // guards against newer JavaScript library functions.
  target: "chrome76",
  format: "iife",
  charset: "utf8",
  loader: { ".woff2": "binary" }, // in the bundle, so it loads without a server
  minify: !serve,
  sourcemap: serve ? "inline" : false,
  logLevel: "info",
};

rmSync("dist", { recursive: true, force: true });
mkdirSync("dist");
cpSync("src/index.html", "dist/index.html");
cpSync("src/fonts/OFL.txt", "dist/OFL.txt"); // the font's licence must ship with it

if (serve) {
  const ctx = await esbuild.context(options);
  await ctx.serve({ servedir: "dist", host: "127.0.0.1", port: 8000 });
} else {
  await esbuild.build(options);
}
