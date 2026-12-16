#!/usr/bin/env node
/**
 * Render an HTML lesson to A4 PDF with Playwright.
 *
 * Header: empty (an invisible span prevents Playwright's default title/date).
 * Footer: only "صفحة X من N".
 *
 * Usage:
 *   node render_pdf.js INPUT.html OUTPUT.pdf [--top 18mm] [--bottom 16mm]
 *     [--left 17mm] [--right 17mm] [--width 210mm] [--height 297mm]
 *     [--no-header-footer]
 * Defaults are the A4 lesson page; --width/--height exist for print covers
 * (trim + bleed) in book mode.
 *
 * Playwright is resolved from: local node_modules -> global root -> ~/.npm/_npx/*
 */
const fs = require('fs');
const path = require('path');

function findPlaywright() {
  try { return require('playwright'); } catch (_) {}

  const roots = [];
  try {
    roots.push(require('child_process').execSync('npm root -g', { encoding: 'utf8' }).trim());
  } catch (_) {}
  const npxDir = path.join(process.env.HOME || '', '.npm', '_npx');
  if (fs.existsSync(npxDir)) {
    for (const entry of fs.readdirSync(npxDir)) {
      roots.push(path.join(npxDir, entry, 'node_modules'));
    }
  }
  for (const root of roots) {
    const candidate = path.join(root, 'playwright');
    if (fs.existsSync(candidate)) return require(candidate);
  }
  throw new Error('Playwright not found. Install with: npm install -g playwright');
}

function arg(name, fallback) {
  const i = process.argv.indexOf(name);
  return i >= 0 && process.argv[i + 1] ? process.argv[i + 1] : fallback;
}

(async () => {
  const input = process.argv[2];
  const output = process.argv[3];
  if (!input || !output) {
    console.error('Usage: node render_pdf.js INPUT.html OUTPUT.pdf [--top 18mm] [--bottom 16mm]');
    process.exit(1);
  }
  if (!fs.existsSync(input)) throw new Error(`HTML not found: ${input}`);

  const { chromium } = findPlaywright();
  const browser = await chromium.launch();
  const page = await browser.newPage();
  await page.goto('file://' + path.resolve(input), { waitUntil: 'load' });
  await page.emulateMedia({ media: 'print' });
  await page.evaluate(() => document.fonts.ready);
  await page.waitForTimeout(1500);

  const footerTemplate =
    '<div style="font-size:8pt;font-family:Amiri,serif;color:#a88954;' +
    'width:100%;text-align:center;padding:0 10mm;direction:rtl">' +
    '<span>صفحة <span class="pageNumber"></span> من <span class="totalPages"></span></span></div>';

  const customSize = arg('--width', null) || arg('--height', null);
  await page.pdf({
    path: path.resolve(output),
    ...(customSize
      ? { width: arg('--width', '210mm'), height: arg('--height', '297mm') }
      : { format: 'A4' }),
    printBackground: true,
    displayHeaderFooter: !process.argv.includes('--no-header-footer'),
    headerTemplate: '<span style="font-size:1px">&nbsp;</span>',
    footerTemplate,
    margin: {
      top: arg('--top', '18mm'),
      bottom: arg('--bottom', '16mm'),
      left: arg('--left', '17mm'),
      right: arg('--right', '17mm'),
    },
  });
  await browser.close();
  console.log(`PDF written: ${path.resolve(output)}`);
})().catch((err) => {
  console.error(err.message);
  process.exit(1);
});
