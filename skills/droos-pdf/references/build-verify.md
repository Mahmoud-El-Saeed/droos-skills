# Build & verify — config, layout, commands

Read this for `.droos.json` creation, `meta.json`, building, rendering,
verifying, and any regeneration (PDF-only, theme/cover/section change).

## Contents

- Lesson config (`.droos.json`)
- Folder layout
- `meta.json` — the single schema
- Build, render, verify
- Regeneration

## Lesson config (`.droos.json`)

A small JSON file holding the durable decisions for a lesson series, so they
are asked once — not per lesson. Search order (bounded, never walk further):
folder named in the request → current lesson folder → **parent folder**
(series root, e.g. `الفقه الميسر/`). A lesson-folder config overrides the
parent. Found only in the parent → confirm use once (see SKILL.md); on
confirmation, copy it **verbatim** into the lesson folder as that folder's
`.droos.json` so later runs in this folder stay silent (each new sibling
lesson folder still confirms once, at its first run). Declining the parent
config → create the new config in the **lesson folder only**. None found
anywhere → propose creating one in the parent (series) folder, filled from
the material-decisions batch, and copy it into the lesson folder the same
way. The skill never silently edits the parent file.

```json
{
  "version": 1,
  "theme": "classic",
  "cover": "split",
  "sections": {"summary": true, "quiz": false, "answers": false, "closing": true},
  "length_profile": "standard",
  "colophon_style": "short",
  "kind": "مادة",
  "images_policy": "ask",
  "research_policy": "explicit-only",
  "design_freedom": "ask",
  "keep_html_in_root": false
}
```

`research_policy`: `explicit-only` (default — research only on explicit
request or after asking) or `ask-first`. Prompt-explicit choices always win
for that lesson; update the config only when the user says to make a choice
the new default. Each lesson's `meta.json` snapshots the effective choices
(fallback if the PDF travels alone).

`design_freedom`: `ask` (default), `allow`, or `locked` — governs invention
when no existing theme/palette/cover/component fits the lesson (full rules
and recipes in compose.md, "When nothing fits: invent it professionally").
`ask` = invent only small internal styling; anything changing the palette,
cover, or component inventory is asked in the material batch first.
`allow` = invent proactively (new palette/component/cover treatment,
professional quality) and report what was invented. `locked` = existing
themes/components only, never invent. Invented artifacts live in the lesson
or series folder — **never silently in the skill's own assets**:

- palette → a new CSS file in the lesson/series folder (derive from the
  nearest theme, override variables only); point meta `"theme"` at its
  filename (`build.py` resolves it next to `meta.json`, then in
  `assets/themes/`);
- component → scoped `<style>` at the top of `body.html` with `inv-`
  prefixed classes, so regeneration keeps it;
- cover treatment → lesson-local theme file or `inv-` style block.

Promote any of these into the skill's themes/snippets only on explicit
approval. The effective value is snapshotted into each lesson's
`meta.json` as `"design_freedom"`.

## Book / collection mode

Selected per lesson in `meta.json` (`"output_mode": "book"|"collection"`,
or `"length_profile": "book"`); full rules in `references/book.md`.
Config may carry the durable defaults: `"aids_level": "light"|"standard"|"off"`
(`off` strips `@aid` blocks at build). Book meta adds optional real-world
fields — only ever values from the original/client, never invented:
`"author"`, `"publisher"`, `"edition"`, `"subtitle"`, `"title_kicker"`.
Defaults that flip in book mode (overridable via `pagination`):
`topic_start_page: false`, `keep_units_together: false`, and sections
`summary/quiz/answers: false`. TOC items accept `"level": 2`; their
`"page"` values are filled by the second pass (`scripts/resolve_toc.py`),
not by hand. Deliverables: print PDF at the lesson root + `-screen` PDF
(`screen_decor: true` meta copy) + separate CMYK cover via
`scripts/make_cover.py` (preflight `--need book`). Verify with `--book`
plus `--manifest/--meta/--aids-max/--check-fill` as applicable.

## Folder layout

```
<series>/
├── .droos.json                      ← series config (parent level)
└── <lesson folder>/
    ├── .droos.json                  ← optional per-lesson override
    ├── <expressive-title>.pdf      ← THE deliverable, at the lesson root
    └── _droos/                      ← everything else (skill-created)
        ├── <expressive-title>.html (+ assets/fonts/ beside it)
        ├── body.html · meta.json · config snapshot
        ├── source text / blocks.json / map.json (when used)
        ├── images/ · licenses.md · sources.md
```

`<expressive-title>` is the lesson title slug: keep Arabic, strip path
characters (`/ \ : * ? " < > |`), trim to ~60 chars. `build.py` copies fonts
next to the HTML it writes, so writing the HTML into `_droos/` keeps the
root clean with no extra work. `keep_html_in_root: true` additionally copies
the finished HTML (with `assets/fonts/`) to the root.

## `meta.json` — the single schema

```json
{
  "title": "عنوان الدرس",
  "theme": "classic",
  "cover": "split",
  "screen_decor": false,
  "design_freedom": "ask",
  "kind": "مادة",
  "kicker": "الدرس الثالث عشر",
  "book_title": "فضل الغني الحميد",
  "pages": {"start": "٧٧", "end": "٨٢"},
  "topic": "التوحيد وأقسام الشرك",
  "source": "تفريغ ٧٥–٨٢",
  "length_profile": "standard",
  "sections": {"quiz": false, "answers": false, "review": false},
  "pagination": {"topic_start_page": true, "keep_units_together": true},
  "skip_toc": ["s3"],
  "meta": [{"label": "الموضوع", "value": "..."}],
  "toc": [{"id": "s1", "title": "...", "desc": "...", "page": "ص ٧٧"}],
  "colophon": "..."
}
```

- Only `title` is required. `theme` is read by `build.py` when `--theme` is
  not passed. **Always write `kind` explicitly** (`كتاب` / `محاضرة` / `مادة`)
  — never rely on a default. Omit `book_title` and `pages` for
  article/lecture/research lessons; omit `pages` unless the source has them.
- `pages` also accepts a plain string (`"٧٧ — ٨٢"`).
- `pagination.topic_start_page` — every TOC topic starts a fresh page;
  `keep_units_together` — units/cards/tables never split across pages.
- `sections` — `false` removes the block at build time (markers:
  `<!-- @section:name -->` … `<!-- /@section:name -->`).
- `skip_toc` — drop TOC entries whose sections are off. `meta` rows are
  generated from `topic`/`pages`/`source` when omitted (no blank padding).
- `cover: "zellige"` — decorated double-frame cover with a light zellige
  pattern (implemented in `COVER_CSS`, build.py); pairs with `screen_decor`.
- `screen_decor: true` — screen-reading edition: light zellige page
  background + double inset page frame on every page, in the active theme's
  colors (the theme's `--paper/--gold/--olive` are injected by `build.py`).
  **Off by default** so print copies stay ink-light; set it per lesson in
  `meta.json` (or config).
- toc item `"level": 2` — sub-entry: same alignment/colors as other rows
  (no invented visual hierarchy; book mode only).
- Book-mode PDFs adopt the decorative system for every theme: render with
  `scripts/book_pdf.py` (folio: Arabic-Indic number alone in a ring, title
  page unnumbered; `--variant screen` adds the real background decor
  underlay via `decor_pdf.py` using the theme palette).

## Build, render, verify

```bash
python3 <skill>/scripts/build.py _droos/meta.json _droos/body.html _droos/<title>.html
# theme: --theme <name> overrides meta.json "theme"; default classic.
node <skill>/scripts/render_pdf.js _droos/<title>.html "<lesson-root>/<title>.pdf"
# book mode: python3 <skill>/scripts/book_pdf.py _droos/<title>.html "<lesson-root>/<title>.pdf" --variant print|screen
python3 <skill>/scripts/verify.py _droos/<title>.html "<lesson-root>/<title>.pdf" \
  [_droos/source.txt] --phrases "شروط التكفير" "خلاصة الدرس" --min-pages <preset>
```

- `build.py` injects theme + `extras.css`, fills every `{{PLACEHOLDER}}`,
  generates TOC/meta rows/cover+pagination CSS, strips disabled sections,
  and copies the 18 woff2 fonts next to the HTML. Offline and deterministic.
- `--min-pages` comes from the length preset: `short`=1, `standard`=8,
  `long`=8 per part. Pass it explicitly; don't trust the script default.
- `verify.py` checks files, placeholders, external URLs, local fonts, TOC
  anchors, PDF page count, footer-only pattern, embedded fonts, print motion
  rules. Check the txt argument is optional for source-less lessons. Fix any
  FAIL, regenerate, verify again. Add `--strict-quotes` only when repetition
  is always a mistake for that lesson; `--topic-start` reports topics not
  near a page top.

## Regeneration

PDF-only refresh, theme/cover/section change, or config tweak: edit
`meta.json` (and/or the config), rebuild + render + verify. **Zero source
reads, zero questions** — `body.html` in `_droos/` plus meta are sufficient.
Never add images or researched content during regeneration without a new
explicit request.
