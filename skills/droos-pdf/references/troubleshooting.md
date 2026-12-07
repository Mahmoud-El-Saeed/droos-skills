# Troubleshooting

## PDF header still shows a title or date

Playwright inserts its default header when `headerTemplate` is an empty string.
`render_pdf.js` uses an invisible element instead:

```js
headerTemplate: '<span style="font-size:1px">&nbsp;</span>'
```

Themes also set `@top-center { content: none }` in `@page`. The footer keeps
only `صفحة <span class="pageNumber"></span> من <span class="totalPages"></span>`.

## Pagination gaps or missing content

- Do **not** use Paged.js. It stretches long cards and drops content here.
- Let the browser print engine paginate. `.card`, `.unit`, `.callout`,
  `.table-wrap` use `break-inside: auto` in print; `.concept` is auto too.
- `break-after: avoid` is set on `.section-head`, `.card-head`, `.unit-label`,
  `.concept-head` so headings stay with their first paragraph.
- If a page is mostly empty, relax an `avoid` rule. Do not force every section
  onto a new page; use `.pb` only for a genuine major break.

## Animation leaked into the PDF / text invisible in print

`extras.css` wraps all motion in `@media screen` and forces in `@media print`:

```css
animation: none !important; opacity: 1 !important; transform: none !important;
```

Check that you did not add a custom `<style>` block with an unconditional
animation to the body. Reading-progress `.progress` is `display:none` in print.
`prefers-reduced-motion` also turns everything off.

## Arabic text extraction is garbled

`pdftotext` breaks Arabic shaping. Verify content against the **HTML source**;
use the PDF only for page count, footer text and fonts. `verify.py` strips
invisible RTL marks (`\u200e`, `\u200f`, `\u202a`, `\u202c`) before matching the
footer.

## OCR produced nonsense

First probe: `extract_pages.py BOOK.pdf START END . --probe` prints
`TEXT_LAYER` when the PDF already has a text layer (use `--text-only` then —
no rendering, no OCR) or `SCANNED` when it does not. Only for scanned PDFs:
`pdftotext` yields nothing, so run `pdftoppm` at 300 dpi, use `--crops` for
footnotes/diacritics, and correct against the images by hand — especially
Arabic-Indic digits in hadith and footnote numbers.

## Fonts missing or wrong

- `build.py` copies all 18 woff2 files to `assets/fonts/` next to `index.html`.
  Do not link to jsdelivr; the lesson must work offline.
- `render_pdf.js` waits for `document.fonts.ready`.
- `classic` uses Amiri/Reem Kufi; `teal` uses Tajawal/Cairo/Reem Kufi;
  `emerald` uses Scheherazade New; `navy` uses Amiri/Cairo; `slate` uses
  Tajawal/Cairo. Amiri Quran is used for verses. Check with `pdffonts`.
- If a theme seems unstyled, check that `{{THEME_CSS}}` was filled — `verify.py`
  catches leftover `{{...}}` placeholders.

## `--theme` not found

Use `classic`, `teal`, `emerald`, `navy`, `slate`, or pass a path to a custom
`.css` file. Themes live in `assets/themes/`; `extras.css` is always appended.
Cover and pagination CSS come from `meta.json` via `{{OPTIONS_CSS}}`.

## TOC links go nowhere

`meta.json`'s `toc[].id` must match an `id` in `body.html` exactly (e.g. `s1`).
`verify.py` reports broken anchors. `build.py` generates the numbered badges
automatically; do not also hardcode `<ol>` items in `body.html`.

## Playwright not found

`render_pdf.js` looks in local `node_modules`, `npm root -g`, then every
`~/.npm/_npx/*/node_modules`. If none work:

```bash
npm install -g playwright
npx playwright install chromium
```

## Transcript-only lesson has empty meta fields

For standalone lessons set `"kind": "محاضرة"` and omit `pages`. `build.py` then fills
`المصدر` with the lecture name and does not invent page labels. If `topic` is
empty the first meta cell shows `—`; supply a short `topic` for a better cover.

## Skill not appearing in the available list

Local skills live in `.opencode/skills/<name>/SKILL.md`. OpenCode reloads the
list when a new session starts. The folder name and frontmatter `name:` must
both be `droos-pdf` (or whatever name you installed under — they must match).
