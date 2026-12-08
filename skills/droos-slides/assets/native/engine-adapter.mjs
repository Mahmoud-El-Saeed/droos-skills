// engine-adapter.mjs — the ONLY file that knows the PPTX engine's name.
// Deck code (build-template.mjs) talks to this thin API; swapping the
// engine (pptx-ts today, official PptxGenJS+injector fallback tomorrow)
// touches this file alone.
//
// Primary engine: pptx-ts@5.0.0 (pinned in package.json). Verified by
// spike 2026-12-08 on Node 22 and Bun 1.3: transition + fadeIn/flyIn/wipe
// + Arabic chart + rtlMode + embedFont. Bun quirk: writeFile throws on
// Bun/Deno/edge -> here we use toBytes() + manual write when Bun is seen.
import PptxTs, { ChartType } from "pptx-ts";
import { writeFileSync } from "node:fs";

export { ChartType };
export const SHAPE = { rect: "rect", roundRect: "roundRect", ellipse: "ellipse" };
export const W = 13.333, H = 7.5;

export function createDeck({ title = "", dir = "ltr" } = {}) {
  const pptx = new PptxTs();
  pptx.defineLayout({ name: "WIDE", width: W, height: H });
  pptx.layout = "WIDE";
  if (title) pptx.title = title;
  if (dir === "rtl") pptx.rtlMode = true;
  return pptx;
}

/** Embed a TTF face. typeface MUST exactly match the fontFace used in
 *  text, or PowerPoint silently refuses to bind the embedded font. */
export async function embedFontSafe(pptx, path, typeface) {
  try {
    await pptx.embedFont({ path, typeface });
    return true;
  } catch (e) {
    console.warn(`WARN embedFont failed (${typeface} <- ${path}): ${e.message}`);
    return false;
  }
}

export function setTransition(slide, level) {
  if (level && level !== "none") slide.transition = { type: "fade", durationMs: 600 };
}

/** Level mapping: none -> nothing; calm -> fadeIn only; medium/rich -> as authored. */
export function animate(slide, objectName, preset, trigger, durationMs = 600, level = "medium") {
  if (!level || level === "none" || !objectName) return;
  if (level === "calm" && preset !== "fadeIn") preset = "fadeIn";
  slide.addAnimation({ preset, objectName, trigger, durationMs });
}

export async function writeDeck(pptx, outPath) {
  const isBun = typeof globalThis.Bun !== "undefined";
  if (isBun) {
    const bytes = await pptx.toBytes();
    writeFileSync(outPath, bytes);
  } else {
    await pptx.writeFile({ fileName: outPath });
  }
}
