// Render a droos-slides HTML deck to a print-ready landscape PDF
// (one slide per page, final static state). Playwright resolution mirrors
// droos-pdf: local -> global -> ~/.npm/_npx cache.
// Usage: node render_pdf.js <deck.html> <out.pdf>
const fs = require("fs");
const path = require("path");
const os = require("os");

function findPlaywright() {
  try { return require("playwright"); } catch (_) {}
  const roots = [];
  try { roots.push(require("child_process").execSync("npm root -g", { encoding: "utf8" }).trim()); } catch (_) {}
  const npxDir = path.join(os.homedir(), ".npm", "_npx");
  if (fs.existsSync(npxDir)) {
    for (const e of fs.readdirSync(npxDir)) roots.push(path.join(npxDir, e, "node_modules"));
  }
  for (const r of roots) {
    const c = path.join(r, "playwright");
    if (fs.existsSync(c)) return require(c);
  }
  throw new Error("Playwright not found. Run: npm install -g playwright && playwright install chromium");
}

(async () => {
  const input = process.argv[2] ? path.resolve(process.argv[2]) : null;
  const output = process.argv[3] ? path.resolve(process.argv[3]) : null;
  if (!input || !output) { console.error("usage: node render_pdf.js <deck.html> <out.pdf>"); process.exit(2); }
  const { chromium } = findPlaywright();
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1920, height: 1080 } });
  await page.goto("file://" + input, { waitUntil: "load" });
  await page.evaluate(() => document.fonts.ready);
  await page.waitForTimeout(800);
  await page.emulateMedia({ media: "print" });
  // Force every slide + animated bars into final state for print.
  await page.evaluate(() => {
    document.querySelectorAll(".fill").forEach((f) => { f.style.width = f.dataset.w || "0"; });
  });
  await page.waitForTimeout(600);
  await page.pdf({ path: output, printBackground: true, preferCSSPageSize: true });
  await browser.close();
  console.log("wrote", output);
})().catch((e) => { console.error("FAIL", e.message); process.exit(1); });
