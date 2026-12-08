// HTML -> PPTX (screenshot route, HTML decks only): screenshot each slide
// at 1920x1080 with Playwright, pack full-bleed images + speaker notes with
// pptx-ts (from assets/native). Looks 100% like the HTML; slide text is not
// editable (the HTML file remains the editable source). For editable PPTX
// use build_native.mjs instead.
// Usage: node screenshot_pptx.js <deck.html> <out.pptx> [--title "..."]
const fs = require("fs");
const path = require("path");
const os = require("os");
const { pathToFileURL } = require("url");

function findPlaywright() {
  try { return require("playwright"); } catch (_) {}
  const roots = [];
  try { roots.push(require("child_process").execSync("npm root -g", { encoding: "utf8" }).trim()); } catch (_) {}
  const npxDir = path.join(os.homedir(), ".npm", "_npx");
  if (fs.existsSync(npxDir)) for (const e of fs.readdirSync(npxDir)) roots.push(path.join(npxDir, e, "node_modules"));
  for (const r of roots) { const c = path.join(r, "playwright"); if (fs.existsSync(c)) return require(c); }
  throw new Error("Playwright not found");
}

async function loadPptxTs() {
  const entry = path.join(__dirname, "..", "assets", "native", "node_modules", "pptx-ts", "dist", "node.js");
  if (!fs.existsSync(entry)) throw new Error(`pptx-ts missing at ${entry} (run: cd assets/native && npm install)`);
  const mod = await import(pathToFileURL(entry).href);
  return mod.default || mod.PptxTs;
}

(async () => {
  const input = process.argv[2] ? path.resolve(process.argv[2]) : null;
  const output = process.argv[3] ? path.resolve(process.argv[3]) : null;
  if (!input || !output) { console.error("usage: node screenshot_pptx.js <deck.html> <out.pptx> [--title \"...\"]"); process.exit(2); }
  const ti = process.argv.indexOf("--title");
  const title = ti > -1 ? process.argv[ti + 1] : path.basename(input, ".html");

  const PptxTs = await loadPptxTs();
  const { chromium } = findPlaywright();
  const shotsDir = path.join(path.dirname(input), "shots-export");
  fs.mkdirSync(shotsDir, { recursive: true });

  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1920, height: 1080 }, deviceScaleFactor: 1.5 });
  await page.goto("file://" + input, { waitUntil: "load" });
  await page.evaluate(() => { document.body.classList.add("exporting"); return document.fonts.ready; });
  await page.waitForTimeout(1200);

  const notes = await page.$$eval(".slide .notes", (els) => els.map((e) => e.textContent.trim()));
  const count = notes.length || (await page.$$eval(".slide", (e) => e.length));

  const shots = [];
  for (let i = 0; i < count; i++) {
    await page.evaluate((n) => window.__go(n), i);
    await page.waitForTimeout(2000); // let entrances + chart bars settle
    const shot = path.join(shotsDir, `slide-${String(i + 1).padStart(2, "0")}.png`);
    await page.screenshot({ path: shot });
    shots.push(shot);
  }
  await browser.close();

  const pptx = new PptxTs();
  pptx.defineLayout({ name: "WIDE", width: 13.333, height: 7.5 });
  pptx.layout = "WIDE";
  pptx.title = title;
  shots.forEach((shot, i) => {
    const s = pptx.addSlide();
    s.addImage({ path: shot, x: 0, y: 0, w: "100%", h: "100%" });
    if (notes[i]) s.addNotes(notes[i]);
  });
  const bytes = await pptx.toBytes(); // works on Node and Bun alike
  fs.writeFileSync(output, bytes);
  console.log("wrote", output);
})().catch((e) => { console.error("FAIL", e.message); process.exit(1); });
