#!/usr/bin/env node
// build_native.mjs — build an editable PPTX deck from _droos-slides/
// {brief,outline,design-lock}.json via assets/native (pptx-ts adapter).
// Usage: node build_native.mjs [deck_dir] [--out FILE]
// Runtime: Node >=22 (declared >=24; 22 spike-verified) or Bun — both work.
import { readFileSync, existsSync, readdirSync } from "node:fs";
import { dirname, join, resolve, basename } from "node:path";
import { fileURLToPath } from "node:url";
import { createDeck, embedFontSafe, writeDeck } from "../assets/native/engine-adapter.mjs";
import { makeCtx, buildSlide } from "../assets/native/build-template.mjs";

const SKILL = resolve(dirname(fileURLToPath(import.meta.url)), "..");
const args = process.argv.slice(2);
const outIdx = args.indexOf("--out");
const outArg = outIdx > -1 ? args[outIdx + 1] : null;
const onlyIdx = args.indexOf("--only");
const onlyArg = onlyIdx > -1 ? args[onlyIdx + 1] : null;
const valueFlags = new Set([outArg, onlyArg].filter(Boolean));
const positional = args.filter((a, i) => !a.startsWith("--") && !valueFlags.has(a) &&
  (outIdx < 0 || i !== outIdx + 1) && (onlyIdx < 0 || i !== onlyIdx + 1));
const deck = resolve(positional[0] || ".");

function load(name, required = true) {
  const p = join(deck, "_droos-slides", name);
  if (!existsSync(p)) {
    if (required) { console.error(`FAIL missing ${p}`); process.exit(1); }
    return null;
  }
  return JSON.parse(readFileSync(p, "utf8"));
}

function slugify(title, fallback = "deck") {
  const s = String(title || "").toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-+|-+$/g, "").slice(0, 60);
  return s || fallback;
}

const brief = load("brief.json");
const outline = load("outline.json");
const lock = load("design-lock.json", false) || {};
let rawTokens = lock.tokens || brief.palette?.tokens || {};
let materialFonts = null;
if (!Object.keys(rawTokens).length && lock.material?.slug &&
    /^[A-Za-z0-9_-]+$/.test(lock.material.slug)) {
  // Material path (lock v2): tokens from assets/materials/<slug>.tokens.json,
  // dial overrides applied; a lock.tokens snapshot (above) always wins.
  const mp = join(SKILL, "assets", "materials", `${lock.material.slug}.tokens.json`);
  if (existsSync(mp)) {
    const data = JSON.parse(readFileSync(mp, "utf8"));
    rawTokens = { ...(data.tokens || {}) };
    for (const [dn, opt] of Object.entries(lock.material.dials || {})) {
      const ov = data.dials?.[dn]?.[opt];
      if (ov && typeof ov === "object") Object.assign(rawTokens, ov);
    }
    const lang = brief.lang || (brief.dir === "rtl" ? "ar" : "en");
    materialFonts = data.fonts?.[lang] || null;
  }
}
if (!Object.keys(rawTokens).length) {
  console.error("FAIL no tokens: design-lock.json missing tokens (run check_contrast.py --derive first)");
  process.exit(1);
}
// tokens -> engine form (no leading #)
const tokens = {};
for (const [k, v] of Object.entries(rawTokens)) tokens[k] = String(v).replace(/^#/, "").toUpperCase();

const fonts = lock.fonts || brief.fonts || materialFonts || { display: "Cairo", body: "Tajawal" };
const dir = brief.dir || (brief.lang === "ar" ? "rtl" : "ltr");
const level = brief.animationLevel || "calm";
const title = outline.title || brief.title || "Slides";
const slides = outline.slides || [];
if (!slides.length) { console.error("FAIL outline has no slides"); process.exit(1); }

const work = join(deck, "_droos-slides");
const imagesDir = join(work, "images");
let manifest = {};
const mf = join(imagesDir, "manifest.json");
if (existsSync(mf)) {
  const data = JSON.parse(readFileSync(mf, "utf8"));
  const entries = Array.isArray(data) ? data : data.images || [];
  manifest = Object.fromEntries(entries.map((e) => [e.file, e]));
}
// fail fast on missing images (never ship placeholders)
function needImage(fname, where) {
  if (fname && !existsSync(join(imagesDir, fname))) {
    console.error(`FAIL image missing: ${join(imagesDir, fname)} (referenced by ${where}; run prepare_images.py)`);
    process.exit(1);
  }
}
for (const s of slides) {
  needImage(s.image, s.id);
  for (const b of s.blocks || []) needImage(b.image, s.id);
}

const pptx = createDeck({ title, dir });

// Font embedding: typeface string must exactly match fontFace in text.
// TTFs are discovered by family slug in assets/fonts/ttf/ so any family
// fetched with scripts/fetch_font.py embeds without code changes.
const ttfDir = join(SKILL, "assets", "fonts", "ttf");
function ttfCandidates(family) {
  const slug = String(family || "").toLowerCase().replace(/[^a-z0-9]/g, "");
  if (!slug || !existsSync(ttfDir)) return [];
  const rank = (f) => (/700|bold/i.test(f) ? 1 : 0);
  return readdirSync(ttfDir)
    .filter((f) => f.toLowerCase().endsWith(".ttf") &&
      f.toLowerCase().replace(/[^a-z0-9]/g, "").startsWith(slug))
    .sort((a, b) => rank(a) - rank(b) || a.localeCompare(b))
    .map((f) => join(ttfDir, f));
}
let embedded = [];
for (const fam of new Set([fonts.display, fonts.body])) {
  for (const p of ttfCandidates(fam)) {
    if (await embedFontSafe(pptx, p, fam)) embedded.push(`${fam}(${basename(p)})`);
  }
}
if (embedded.length) console.log(`embedded fonts: ${embedded.join(", ")}`);
else console.log("WARN no fonts embedded (no TTFs found); fontFace names only");

// --only <id,id> builds a preview subset (hero-first review: cover +
// signature slide). Page numbers in such a preview count the subset.
let buildSlides = slides;
if (onlyArg) {
  const want = new Set(String(onlyArg).split(",").map((s) => s.trim()).filter(Boolean));
  buildSlides = slides.filter((s) => want.has(s.id));
  if (!buildSlides.length) { console.error(`FAIL --only matched no slides: ${onlyArg}`); process.exit(1); }
  console.log(`preview subset (--only): ${buildSlides.map((s) => s.id).join(", ")}`);
}

const ctx = makeCtx({
  tokens, fonts, dir, level,
  brand: brief.footerBrand || outline.title || "",
  digits: brief.digits || "western",
  notesOn: !!brief.notes,
  imagesDir, manifest,
  headingSystem: lock.headingSystem || brief.headingSystem || null,
  style: lock.style || null,
  bodyVariant: lock.bodyVariant || brief.bodyVariant || "dots",
});

buildSlides.forEach((s, i) => buildSlide(pptx, ctx, s, i, buildSlides.length));

const slug = brief.slug || slugify(title);
const out = outArg ? resolve(outArg) : join(deck, `${slug}.pptx`);
await writeDeck(pptx, out);
console.log(`OK ${out} (${buildSlides.length} slides${onlyArg ? ", preview subset" : ""})`);
