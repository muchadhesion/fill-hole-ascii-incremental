// esbuild's "binary" loader (see build.mjs) puts the file in the bundle.
declare module "*.woff2" {
  const data: Uint8Array<ArrayBuffer>;
  export default data;
}
