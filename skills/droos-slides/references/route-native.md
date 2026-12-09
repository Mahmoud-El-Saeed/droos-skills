# Native route — engine, adapter, components, choreography

## Engine (primary + permanent fallback)

- **Primary:** `pptx-ts@5.0.0` — exact pin in
  `assets/native/package.json` (never the `next` prerelease channel).
  Verified by spike (2026-12-08): transition + fadeIn/flyIn/wipe +
  Arabic chart + RTL + Cairo `embedFont` on Node 22 and Bun 1.3 with
  identical XML. Declared `engines.node>=24` is conservative — preflight
  prefers Bun or Node ≥24 and **warns, never blocks**, below that.
- Bun quirk: `writeFile` throws on Bun/Deno/edge — the adapter uses
  `toBytes()` + manual write there, detected at runtime.
- **Fallback:** official PptxGenJS 4.0.1 output + `scripts/
  animate_inject.py` (OOXML transition/fade injector, footer zone
  excluded, defaults 650ms/220ms stagger). Same choreography rules.

All deck code talks only to `assets/native/engine-adapter.mjs`
(`defineDeck / slide / text / shape / image / chart / table / notes /
transition / animate / embedFont / model3d / write`). Swapping engines
touches that one file. Install deps once:
`cd <skill>/assets/native && npm install` (exact pin; node_modules is
gitignored build state).

## Build

`node <skill>/scripts/build_native.mjs <deck-dir>` reads
`_droos-slides/{brief,outline,design-lock}.json` and writes
`<deck-dir>/<slug>.pptx`. Components live in
`assets/native/build-template.mjs`: `coverBleed, coverSplit, head,
agenda, section, points, statCards, imageCards, chartSlide, timeline,
compare, quote, flow, summaryClose, thanks` — the agent fills content
and picks components; it never hand-places coordinates per deck beyond
what the outline's layout implies (theme first, layout before slides,
tokens only for colour, notes exactly once per slide when enabled).

**Heading systems + body variants (builder-read):** lock
`headingSystem` (`top-clean|top-rule|centered|statement-large|compact`),
legacy `style` (editorial→top-clean, bold-split→statement-large,
soft-cards→centered), lock `bodyVariant` and per-slide
`variant{heading,body}`. `top-rule` (kicker + accent pill rule) is the
legacy system only — chosen explicitly, never automatic. `points`
variants: `dots` (legacy), `numbered`, `ruled`, `cards`, `marginalia`.
Material locks (v2): when `design-lock.tokens` is absent, tokens/fonts
come from `assets/materials/<slug>.tokens.json` with lock dials applied.
Cover+signature preview builds: `build_native.mjs <deck> --only s1,s4`.

Geometry: 13.333×7.5in. RTL decks mirror x via `fromRight(offset,w)`
and set `rtlMode=true` per text run; font names must match embedded
typefaces exactly. Arabic tables use `addTable(..., {rtl:true})` —
the `pptx-ts/html` tableToSlides path is LTR-only in practice (its
`rtl` flag is not forwarded), so HTML-table paging is for English
long tables only. Charts are native with embedded workbook (Edit Data
works); no trendlines exist — fake one with a combo line series.
Beyond the 8 animation presets there are none: no Morph authoring, no
motion paths, no per-word builds, no media autoplay (audio/video play
on click).

## Choreography (presenter-paced — learned from real playback)

- Slide transition: `fade` 600ms.
- Header/cover text: `withPrevious` (arrives with the slide).
- Each content block: its own `onClick` group — shape `fadeIn`
  onClick, its texts `withPrevious` same moment (chart: `wipe`).
- Closing points: `afterPrevious` cascade.
- Footer/page numbers/hairlines: **never animated**.
- Durations 500–700ms (chart wipe up to 900ms). Level `none` → no
  animations (transitions only if level ≠ none... `none` means
  neither); `calm` → fade blocks only; `medium` → + flyIn/wipe;
  `rich` → per-element groups. Object names are mandatory on animated
  shapes (`objectName`) — animations bind by name.

## Fonts and equations

- Embed when TTFs exist (`assets/fonts/ttf/`): `embedFont({path,
  typeface})`, max 4 faces per typeface, whole-face (file size = sum).
  `typeface` ≡ `fontFace` string or PowerPoint silently won't bind.
  No TTF → named font + ~10% slack rule, noted in the QA report.
- Text-fit measurement does not model Arabic shaping: for Arabic add
  safety margin and rely on visual QA (LibreOffice render), never on
  measured numbers alone.
- Equations: `latexToOmml`/`mathmlToOmml` from `pptx-ts/math` (peers
  `temml` + `mathml2omml`, build-time only in Node; output ships as
  OMML strings). Latin variables are the default path. Arabic-letter
  variables convert but PowerPoint math fonts may lack Arabic glyphs —
  visual check per deck, fallback = equation image.
- 3D: `addModel3d` needs one `.glb` + preview image + calibrated
  `meterPerModelUnit`; see `references/images.md`.

## Reading back / QA hooks

`slide.animations` lists effects, `slide.flattenAnimations()` makes a
static copy, `pptx-ts/inspect` indexes boxes/text/colours (inches) —
`scripts/verify.py` uses the XML directly; these APIs are for
deep-dives when verification disagrees with playback.
