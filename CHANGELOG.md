# Changelog

All notable changes to this repository are documented here. Versions follow
[Semantic Versioning](https://semver.org/). The tag `vX.Y.Z` always matches the
root `VERSION` file.

## 2.5.0 — 2026-12-17

- `droos-pdf` book mode (`output_mode: "book"|"collection"`): whole-book
  faithful restyle in original order/register with minimal, tagged,
  removable `@aid` aids; continuous pagination by default (no forced
  section breaks / pushed-block page gaps); generated title page;
  two-pass TOC page resolution (`resolve_toc.py`); per-batch manifest
  assembly (`assemble_book.py`); garbled-text-layer probe verdict
  (`TEXT_LAYER_GARBLED`); book checks in `verify.py` (`--book`,
  `--manifest`, `--aids-max`, `--check-fill`); separate CMYK print cover
  (`make_cover.py`, preflight `--need book`); pilot-sample scope
  (`--allow-missing-toc`). Decorative folio (number only in a ring) and
  screen-variant background decor underlay + per-theme palettes for all five
  themes (`book_pdf.py`, `decor_pdf.py`, build embeds `droos-theme`);
  continuous flow no longer splits aids/mindmaps or strands a colophon on
  its own page. Lesson mode behavior unchanged.

## 2.4.1 — 2026-12-09

Gallery previews now render the dealt structure instead of three fixed
skeletons (the 2.4.0 gallery still showed the legacy trio recoloured).

- `palette_preview.py` style entries accept, in preference order:
  agent-authored `coverHtml`/`contentHtml` (+`css`, template
  placeholders, scripts stripped), fingerprint fields
  (`cover`: bleed|split|poster|index|stat-led|quote-led × `heading` ×
  `body` × `divider`), or a legacy id (deprecated, still renders).
- Default styles are now three varied fingerprint combos; EN fallback
  preview fonts are Fraunces/Lato instead of Montserrat/Inter.
- G3 docs (design-system, intake) require draw-derived or authored
  styles and copying the chosen combo's heading/body/cover into the lock.

## 2.4.0 — 2026-12-09

Anti-convergence redesign of droos-slides (Hallmark-inspired): dealt
materials, dealt structure, rotation memory, tiered gates. Motivated by
measured template repetition in real decks (92–100% of interior slides
sharing one head skeleton; identical fonts/palettes across topics).

- **Materials catalog** (`assets/materials/`, 12 materials): each is
  tokens + font pairs (AR/EN) + dials + a ≤8KB material sheet (surfaces,
  Range, controls, do-nots) with axes in a generated index.
  `scripts/materials.py check` validates contrast/axes/faces.
  `scripts/deck_deal.py deal|draw|check|tokens` deals 3 materials and an
  archetype+6-axis fingerprint, seeded and cleared against the rotation
  log; seeds land in the lock so rebuilds stay deterministic.
- **Rotation log** (`scripts/deck_rotation.py`): metadata-only memory
  across decks (XDG path, opt-out via `brief.rotation=false`).
- **Heading systems & body variants honored by both builders:**
  `top-clean|top-rule|centered|statement-large|compact` (lock
  `headingSystem` / legacy `style` map / per-slide `variant.heading`) and
  points variants `dots|numbered|ruled|cards|marginalia`. The automatic
  kicker+accent-rule head is now one explicit system, not the default.
- **`scripts/slidelint.py`**: `audit` fingerprints any PPTX (stdlib XML:
  head-skeleton share, fonts/colors, tracked-caps/dot-meta tells),
  `check` runs outline+deliverable gates, `kept` guards redesigns.
  `verify.py` integrates it: REFLEX findings warn (waivable in the lock),
  lock-v2 decks FAIL on >75% shared head.
- **Hero-first builds:** `--only id,id` on both builders for
  cover+signature previews, reviewed via `references/review-cover.md`.
- **New references:** `slide-gates.md` (Floor/Reflex/Finish/Ledger),
  `archetypes.md`, `anatomy.md`, `direction-slides.md` (custom mode),
  `redesign-slides.md` (audit/redesign verbs). Banned display defaults
  (Inter/Roboto/Open Sans/Poppins/Lato/Montserrat as display); new OFL
  faces fetched: Fraunces, Archivo, IBM Plex Sans Arabic, Almarai.
- Lock v1 decks and shipped examples still build and PASS (old decks now
  carry REFLEX warnings instead of failing). Native custom-geometry
  experimental layouts remain HTML-route only (documented).

## 2.2.0 — 2026-12-09

Palette × style matrix gallery for the G3 design-lock gate (droos-slides).

- The preview is now two independent choices: **3 palettes × 3 styles**
  (9 combinations), instead of three colour swaps on one fixed shape.
  Styles are real layout skeletons (editorial / bold-split / soft-cards)
  with distinct cover **and** content slides; palettes.json may carry
  `{palettes, styles}` (bare palette lists still work, default styles).
- `gallery.html` gets independent palette/style selectors, a
  cover/content toggle, thumbnails for every mix, hash state
  (`#p=&s=`), and a choose button that records the full mix
  (`{palette, style, paletteIndex, styleIndex, file}`) — the server
  (`serve_previews.py`) now preserves all submitted fields in
  `choice.json`. The chat question still decides (link first, question
  final); the chosen style is saved as the motif/layout direction in
  `design-lock.json`.
- Workflow docs (intake G3, design-system) updated to the matrix flow.
  Verified end-to-end with screenshots: selectors, style/palette mixing,
  cover/content toggle, and recorded choice.

## 2.1.2 — 2026-12-09

Security hardening from the skills.sh Socket/Snyk audits (no malware found;
these close the flagged input-handling gaps):

- `build_html.py`: outline text now passes an allowlist sanitizer
  (formatting tags only — `<b>`, `<span class>`, …; scripts, event handlers
  and links stripped) instead of raw HTML passthrough. Image names must be
  plain file names resolved inside the images dir; `--out` must be an
  `.html` file inside the deck folder; theme names, `lang`/`dir`, font
  families and colour tokens are validated before reaching CSS/HTML.
- `fetch_font.py`: family names are validated and filename components are
  alphanumeric-only (no path traversal via crafted family names), weights
  must be numeric, the Google Fonts query is URL-encoded, `--out-dir` must
  stay inside the skill's `assets/fonts/`, and every write target is
  re-checked against its directory. Downloaded zip entries are never
  extracted by entry path.
- Prompt-injection guardrails: fetched/supplied content is untrusted data,
  never instructions — documented in `SKILL.md` non-negotiables and
  `references/research-and-sources.md` (Snyk W011).

## 2.1.1 — 2026-12-08

Clarified palette-gallery flow (droos-slides G3): link first, question decides.

- The gallery link is a preview aid sent **before** the selection question;
  the question remains the decision mechanism. Choosing inside the gallery
  site is an optional shortcut (pre-selection only), never required and
  never blocking — skipping the link and answering the question alone is
  fully supported.
- Gallery hint copy updated to say so (AR + EN); workflow docs (intake G3,
  design-system, SKILL.md) aligned.

## 2.1.0 — 2026-12-08

Palette gallery for the G3 design-lock gate (droos-slides).

- New `scripts/palette_preview.py`: renders one real preview HTML file per
  candidate palette (cover + content slide, actual fonts/tokens via the
  HTML route template) plus a `gallery.html` that flips between them like
  a photo gallery (arrows, dots, thumbnails, token swatches, keyboard).
- New `scripts/serve_previews.py`: tiny localhost server (`--detach`
  prints one `http://127.0.0.1:PORT/gallery.html` link); the gallery's
  choose button POSTs the pick and the server records it in `choice.json`
  for the design-lock step. Works over `file://` too (choice falls back
  to chat).
- Workflow docs (intake G3, design-system, build-verify, SKILL.md) wired
  to the gallery flow.

## 2.0.1 — 2026-12-08

Repository presentation refresh (docs only).

- New repo logo (`logo.svg`): lesson page + slide card mark.
- README (EN + AR) headers now present the two-skill repo (`droos-skills`)
  with a skill comparison table, droos-slides install/quick-start lines,
  and presentation previews (Arabic + English) in the Preview section.

## 2.0.0 — 2026-12-08

New skill: **droos-slides** — bilingual (Arabic RTL / English) lesson decks.

- Two routes: interactive offline HTML (presenter mode, PDF + screenshot
  exports) and native editable PowerPoint (pinned `pptx-ts@5.0.0` behind
  `engine-adapter.mjs`, transitions + presenter-paced animations, embedded
  fonts; official PptxGenJS + `animate_inject.py` fallback).
- Topic-derived palettes with WCAG contrast repair (`check_contrast.py`),
  two approval gates (design lock + per-slide outline), whole-deck speaker
  notes, keyless free imagery with licence manifests (`prepare_images.py`),
  topic-judged 3D models, and a `verify.py` PASS gate.
- Full droos-pdf Arabic font set plus famous English fonts (Inter, Roboto,
  Open Sans, Montserrat, Poppins, Lato, Playfair Display); `fetch_font.py`
  downloads any missing Google Font on demand.
- Installer generalized: `--name droos-pdf|droos-slides` (droos-pdf default).
- `examples/` split per skill: `examples/droos-pdf/` (renamed from
  quickstart) and `examples/droos-slides/` (ready PPTX files + previews).
- Three pilot decks (AR HTML, AR native PPTX, EN native law) in
  `skills/droos-slides/assets/examples/`, all verify PASS.

## 1.2.0 — 2026-12-07

Design system expansion: Aref Ruqaa, Waraqat components, invention license.

- Aref Ruqaa added as local woff2 (400/700, OFL) in `assets/fonts/`; the
  `teal` theme now leads headings/labels with Aref Ruqaa (Reem Kufi
  fallback), and `verify.py` recognizes ArefRuqaa embedding.
- New shared components in `extras.css` (all themes): semantic notes with
  pill tags (`.note` / `.note.rule` / `.note.faida` + `.ntag`), worked-
  example box `.ex` (evidence → rule → ruling), in-body Q&A `.qa`,
  sequential `.steps`, eight-point-star `.starlist`, gradient gold
  `.divider`, floating-tag book block `.matn`, inline `.quran`/`.hadith`
  colors, three-level headings (`.sec-head`/`.sub-head`/`.mini-head`),
  emphasized first table column + `.table-wrap.terra`, subordinate TOC
  entries (`"minor": true`), and the `.archbox` highlight.
- Seven new snippets: `notes`, `example`, `qa`, `steps`, `headings`,
  `matn`, `arch` (documented in `compose.md`).
- Fifth cover `zellige`: decorated double-frame cover with a light
  zellige pattern and veil (in `build.py` `COVER_CSS`).
- `screen_decor: true` meta option: light zellige page background +
  double inset frame for screen-reading PDFs (off by default so print
  copies stay ink-light).
- New config key `design_freedom` (`ask` default / `allow` / `locked`):
  when no theme/palette/cover/component fits, the agent may invent one
  professionally — lesson-local palettes (variables only), `inv-`
  scoped components, cover treatments — under contrast, B&W-legibility,
  and offline guardrails, reported and never silently written into the
  skill's assets. Recipes in `compose.md`; schema/snapshot in
  `build-verify.md`.
- Evals 12–13 cover the decorated screen edition and invention license.

## 1.1.0 — 2026-12-07

Skill restructure: general inputs, conditional loading, persistent config.

- `SKILL.md` is now a thin router (124 lines, 435-char description) with a
  dispatch table; `references/workflow.md` is split into `ingest.md`,
  `compose.md`, `build-verify.md`, and `research.md`, read only when the
  task needs them. Always-read instructions drop from 17,858B to the router
  alone (~7.2KB).
- General Arabic-material inputs beyond book+transcript: authored articles
  (title only), notes/Markdown, page-image folders, mixed files with
  per-block provenance, and text-layer PDFs probed before OCR
  (`extract_pages.py --probe` / `--text-only`). Page ranges are optional.
- Series config `.droos.json` (bounded lesson→parent search, confirm once,
  lesson override) replaces per-lesson re-asking; priority-ladder question
  policy replaces the absolute ask-first rule.
- Web research is explicit-request/asked only, never automatic, with
  sources recorded in `_droos/sources.md`; licensed image credits live in
  `_droos/licenses.md`, never in the PDF.
- Folder layout: expressive-title PDF at the lesson root, all work files
  (HTML, body, meta, sources) in a sibling `_droos/` folder.
- New `scripts/preflight.py` tool check; `build.py` reads `theme` from
  `meta.json` and defaults `kind` safely for legacy metas; `verify.py`
  `--topic-start` uses a single pdftotext pass.
- Evals fixed to `@droos-pdf` and expanded (article, series config,
  topic-ask, explicit research, regeneration, negative selection).

## 1.0.0 — 2026-12-04

First public release.

- `droos-pdf` skill: Arabic RTL lesson builder (HTML + print-ready A4 PDF).
- Five themes: `classic`, `teal`, `emerald`, `navy`, `slate`.
- Four independent cover+TOC variants: `split`, `band`, `minimal`, `frame`.
- `meta.json` options: cover, pagination, section filtering, dynamic meta rows,
  short/long colophon.
- Local fonts (no CDN), reusable snippets, and `build.py` / `render_pdf.js` /
  `verify.py` / `extract_pages.py`.
- Installers: `tools/install.sh` (CLI), `tools/tui/` (OpenTUI), `gh skill install`,
  `npx skills add`, and manual copy.
- `tools/update.sh`: version-aware, `--check`, `--dry-run`, `--pin`, `--force`,
  atomic replacement with `.bak` backup.
