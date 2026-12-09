# HTML route — template, layouts, presenter, exports

Build inputs: `_droos-slides/brief.json` + `outline.json` +
`design-lock.json` (+ optional deck `theme.css`). Command:
`python3 <skill>/scripts/build_html.py <deck-dir>` writes
`<deck-dir>/<slug>.html` and copies prepared images to
`<deck-dir>/assets/images/`. Fonts are embedded as base64 woff2
(data URIs) for the faces the lock selects — the deck is one offline
file plus its local images; never CDN, never hotlinks.

## Structure (fixed, already in assets)

- `assets/template.html` — the shell: 1920×1080 stage scaled to fit
  (no reflow), progress bar, counter, keyboard/touch/wheel nav,
  print CSS (one slide per page, final static state), presenter mode.
  **Never regenerate per deck.**
- `assets/viewport-base.css` — all layout/motion CSS, RTL-aware via
  logical properties (`inset-inline-start`, `text-align:start`…).
- `assets/themes/*.css` — variables only (`--paper`, `--surface`,
  `--ink`, `--ink2`, `--accent`, `--accent-ink`, `--accent-on`,
  `--line`, `--font-display`, `--font-body`).
- `assets/snippets/<layout>.html` — locked slide structures with
  `{{token}}` placeholders filled by the builder from the outline.

Preflight before writing slides: confirm every class the snippets use
exists in the base CSS (the builder fails loudly otherwise — a class
invented mid-deck is a bug, not creativity).

## Locked layouts (`data-layout` values)

`cover-bleed`, `cover-split`, `agenda`, `section`, `points`, `stats-3`,
`image-cards`, `chart`, `timeline`, `compare`, `quote`, `flow`,
`summary-close`, `thanks`.

Outline block shapes per layout:

| layout | fields/blocks |
|---|---|
| cover-bleed | `badge`, `title` (may contain spans), `subtitle`, `meta[]`, `image`+`imageAlt` |
| cover-split | `title`, `subtitle`, `image` side, bullets in `blocks[type=text]` |
| agenda | `title`, `blocks[]` = `{type:item, title, text}` numbered |
| section | `kicker`, big `title`, `subtitle` |
| points | `kicker`, `title`, `blocks[]` = `{type:bullets, items:[…]}` or `{type:text}`; optional side `image` |
| stats-3 | `blocks[]` = `{type:stat, value, unit, label, text}` ×2–3 + `message` note-line |
| image-cards | `blocks[]` = `{type:card, image, imageAlt, title, text}` ×2–4 |
| chart | `blocks[]` = `{type:chart, unit, series:[{name,color?,values:[]}], categories:[]}` + side panel from `message` |
| timeline | `blocks[]` = `{type:step, title, text}` ×3–5 |
| compare | `blocks[]` = `{type:compare, a:{title,items:[]}, b:{title,items:[]}}` |
| quote | `blocks[]` = `{type:quote, text, cite}` |
| flow | `blocks[]` = `{type:step, title, text}` ×3–5 connected (diagram) |
| summary-close | `title`, bullets `blocks`, `thanks` line, optional side image |
| thanks | centred `title` + `subtitle` |

Variety rule: no 3 consecutive identical `data-layout` values.

**Variants (read by the builder):** lock `headingSystem` /
`bodyVariant`, legacy `style` (editorial→top-clean, bold-split→
statement-large, soft-cards→centered), and per-slide
`variant{heading, body}` in the outline. The builder stamps
`data-head`/`data-body` on each section and `head-<system>` on the head
block; `viewport-base.css` carries the five heading systems and five
points body variants (`dots|numbered|ruled|cards|marginalia`). Empty
kickers render nothing. Preview builds for the cover review:
`build_html.py <deck> --only s1,s4` (cover + signature slide; page
numbers count the subset). Custom-mode experimental layouts: register in
`design-lock.experimentalLayouts` and ship the snippet at
`_droos-slides/body/<name>.html` (see `direction-slides.md`).

## Motion

CSS only by default: `.reveal` entrance stagger (`.d1`…`.d5` delays),
chart bars animate via `data-w`, timeline line grows. A local motion
library is optional; CDN is banned. `prefers-reduced-motion` collapses
transitions; print forces the final state (`opacity:1`, bars at full
width via the render script). Animation level from the brief maps to
reveal coverage: none → no `.reveal`; calm → blocks only; medium →
blocks + chart/timeline; rich → per-element stagger. Headers/footers
are never below the fold logic — footers stay static always.
Arabic motion: word/line level only — splitting connected letters
breaks shaping.

## Presenter mode (key `P`)

Toggles an overlay: current slide notes (from `<aside class="notes">`,
keyed by slide order — the builder writes notes in the same pass as
slides, by `slide_id`), next-slide preview, deck timer + per-slide
rehearsal timer, low-power static mode. Test manually at G8 (flip,
grid, timers).

## Exports

- **PDF:** `node <skill>/scripts/render_pdf.js <deck.html> <out.pdf>`
  (Playwright/Chromium, print media, bars forced to final width).
- **Screenshot PPTX:** `node <skill>/scripts/screenshot_pptx.js
  <deck.html> <out.pptx>` — full-bleed slide images + notes; looks
  identical, text not editable (HTML remains the source). This is the
  HTML route only; editable PPTX is the native route's job.
