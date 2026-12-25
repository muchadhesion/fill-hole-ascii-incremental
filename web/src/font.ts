// JetBrains Mono, Latin characters only (see fonts/OFL.txt for its licence).
import bold from "./fonts/jetbrains-mono-latin-700-normal.woff2";
import regular from "./fonts/jetbrains-mono-latin-400-normal.woff2";

export const FONT_FAMILY = "Game Mono";

export async function loadFont(): Promise<void> {
  const faces = [
    new FontFace(FONT_FAMILY, regular, { weight: "400" }),
    new FontFace(FONT_FAMILY, bold, { weight: "700" }),
  ];
  for (const face of await Promise.all(faces.map((f) => f.load()))) document.fonts.add(face);
}
