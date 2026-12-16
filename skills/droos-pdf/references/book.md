# Book mode — whole-book faithful restyle (+ collection)

Read this for `output_mode: "book"` or `"collection"`: a complete book
re-typeset in our style, or several books assembled into one volume.
It overrides lesson rules where stated here; everything else (themes,
offline fonts, sacred-text care, build/render/verify) is shared.

## Contents

- The two layers (non-negotiable)
- Original structure 1:1
- Pagination: no wasted gaps
- Ingest & manifest (batches are workflow, not structure)
- Footnotes, highlights, poetry
- Front matter, TOC two-pass, variants
- Pilot sample scope
- Separate CMYK print cover
- Collection specifics
- Verification (--book)

## The two layers (non-negotiable)

1. **Original layer — verbatim.** The book's own text, in its own order
   and register: فصحى stays فصحى, عامية stays عامية. Allowed fixes only:
   OCR/extraction errors, obvious print typos, همزة/مسافة normalization,
   paragraph and heading breaks. **No paraphrase, no dialect→MSA rewrite,
   no deletion, no reordering, no new book/sharh explanation cards.**
   Sacred wording (Quran/hadith), numbers and footnotes are always
   re-read on the page image — never guessed (`ingest.md`).
2. **Aid layer — ours, minimal, removable.** Visual aids that genuinely
   clarify a relationship text alone shows slowly: tables, comparisons,
   timelines, `mindmap`/`diagram`, key terms, short تنبيه/قاعدة notes.
   Rules, in priority order:
   - **Brevity first.** Most passages get nothing. One aid per subsection
     maximum at the default `aids_level: "light"` (cap: 3 per major
     section); aids carry labels/short phrases, never explanation
     paragraphs. No summary, quiz or added examples by default — those
     sections stay off unless the client/config asks.
   - Every aid is wrapped `<!-- @aid:name --> … <!-- /@aid -->` and
     starts with `<span class="aid-tag">إيضاح من المحرّر</span>`, so it
     (a) never masquerades as original text and (b) can be stripped
     wholesale (`build.py --no-aids` or `aids_level: "off"`) to produce
     the pure original.
   - Aids never create headings that look like the book's own, never
     enter its numbering, and never nest inside another aid.

## Original structure 1:1

The source's own TOC/headings are the only structure: same order, same
wording, same original numbering (e.g. أولًا/ثانيًا as printed), same
nesting. Do not invent parts/chapters, do not rename, do not add a
parallel numbering (if the original is numbered, no medallion numbers).
Production batches (manifest chapters) are invisible workflow chunking,
never output divisions. Data not in the original (author/publisher/
edition for the title page, book order in a collection) comes only from
the client — never invent it; ask once in the intake batch if missing.

## Pagination: no wasted gaps

Book mode inverts the lesson defaults (`build.py` `pagination`):
`topic_start_page: false`, `keep_units_together: false`. Text flows
continuously across pages; a major section follows the previous one on
the same page. Forced breaks only at: generated title page, TOC end,
and each book's part-title page in a collection. Small blocks stay
together (standalone `.ayah`, `.verse`, short notes); tables may split
between rows (`tr` stays intact). `orphans/widows: 2` and heading
`break-after: avoid` prevent orphan lines/headings. A page must never
end with a large empty remainder while the next block starts a fresh
page — `verify.py --check-fill` enforces this.

## Ingest & manifest

- Probe the whole document first (`extract_pages.py --probe`): verdicts
  are `TEXT_LAYER_CLEAN`, `TEXT_LAYER_GARBLED`, `SCANNED`. Garbled
  (broken Arabic encoding) takes the render+OCR path even though a text
  layer exists; `--force-ocr/--force-text` override. See `ingest.md`.
- No range given ≠ whole book in one pass: propose chapter batches in
  the ask gate, then correct per batch. Save corrected text per batch
  (`نص_الكتاب_<...>.txt`, page headers = printed page numbers).
- `_droos/book_manifest.json` is mandatory and is the coverage record:

```json
{"mode": "book",
 "books": [{"id": "b1", "title": "...", "author": "...",
   "fragments": ["chapter-01.html"],
   "chapters": [{"id": "s-intro", "source_pages": "١-٤",
                 "phrases": ["عبارة حرفية عيّنية من أول الفصل"]}]}]}
```

- Write one fragment per batch (`chapter-NN.html`), then
  `scripts/assemble_book.py _droos/book_manifest.json _droos/body.html`
  (fails on missing/duplicate fragments or unbalanced `@aid` markers).
  Single-book manifests may use top-level `fragments` instead of `books`.

## Footnotes, highlights, poetry

- Footnotes: `<sup class="fnr">(١)</sup>` in text + `footnotes.html`
  block at the end of the major section containing them (no Paged.js;
  true page-bottom footnotes are not available in this engine — say so
  in the report, do not fake them). Keep footnote text exact; renumber
  continuously within the section, restarting per book in a collection.
- Author's own yellow highlights → `<span class="mark">…</span>`
  (`.mark` in `extras.css`). Red Quran/hadith in the source →
  `.quran`/`.hadith` inline or `.ayah` standalone, always with refs.
- Poetry → `verse.html` (`.verse` sadr/ajuz), wording untouched.

## Front matter, TOC two-pass, variants

- `build.py` generates the title page from meta (`title`, optional
  `subtitle`, `author`, `publisher`, `edition` — only what is real).
  The body itself must not re-print a title page.
- TOC entries mirror the original TOC (titles/order), with `level: 2`
  for subordinate entries. Page numbers are resolved **after** the first
  render, never hand-guessed:

```bash
python3 <skill>/scripts/build.py _droos/meta.json _droos/body.html _droos/<title>.html
node <skill>/scripts/render_pdf.js _droos/<title>.html <root>/<title>.pdf
python3 <skill>/scripts/resolve_toc.py <root>/<title>.pdf _droos/meta.json _droos/meta.resolved.json
python3 <skill>/scripts/build.py _droos/meta.resolved.json _droos/body.html _droos/<title>.html
node <skill>/scripts/render_pdf.js _droos/<title>.html <root>/<title>.pdf
# repeat resolve+build+render until resolve reports no page changes
```

- Deliver two variants from the same body: print PDF (default) and
  screen PDF (`screen_decor: true` meta copy, `-screen` suffix, TOC
  links clickable). HTML lives in `_droos/` as usual.

## Pilot sample scope

When the client wants a sample first, produce **only**: front cover,
the TOC (original titles/order; page numbers are the pilot PDF's own
and must be marked provisional), and a few simple opening pages in
original order — never the whole book, never a full chapter dump.
Pilot acceptance: structure/order matches the original, zero invented
headings/data, aids within cap, sampled pages pass fill check, CMYK
front cover checks out (below). Verify a pilot with
`--allow-missing-toc` (full TOC may list sections not yet produced);
full production must never use it. Full-book acceptance (per-page phrases,
complete TOC resolution, fill report across the whole book) applies
only after the client approves production.

## Separate CMYK print cover

The in-book title page is RGB/screen. The print cover is a separate
deliverable produced with `scripts/make_cover.py`:

```bash
python3 <skill>/scripts/make_cover.py --meta _droos/meta.json --html _droos/cover.html
node <skill>/scripts/render_pdf.js _droos/cover.html _droos/cover-rgb.pdf \
  --width 216mm --height 303mm --top 0mm --bottom 0mm --left 0mm --right 0mm --no-header-footer
python3 <skill>/scripts/make_cover.py --convert _droos/cover-rgb.pdf <root>/<title>-cover-cmyk.pdf
python3 <skill>/scripts/make_cover.py --check <root>/<title>-cover-cmyk.pdf
# preflight: python3 <skill>/scripts/preflight.py --need book  (requires gs)
```

Default geometry: A4 trim 210×297mm + 3mm bleed → 216×303mm artwork.
Gold/olive RGB colors will shift in CMYK; the RGB render is the screen
preview — tell the client. The full wrap (back + spine + front) needs
the final page count (spine width), so it is produced at full-production
time; a pilot ships the front cover only. Back-cover copy comes only
from the original/client — never invent a blurb.

## Collection specifics

- Book order = client order in the manifest; each book's internals stay
  1:1 original. `assemble_book.py` inserts a `part-title.html` page
  before each book (the only extra forced breaks besides title/TOC).
- One continuous footer pagination across the volume; TOC resolved over
  the whole volume; footnote numbering restarts per book; each book's
  references stay at that book's end (merging bibliographies is an
  editorial task, never automatic).

## Verification (--book)

`verify.py … --book` adds: garble-free body, footnote ref/def pairing.
Plus as applicable: `--manifest book_manifest.json` (chapter ids +
sampled verbatim phrases), `--meta meta.resolved.json` (TOC pages match
actual heading pages), `--aids-max <cap>`, `--check-fill` (page-fill
report; exceptions: title page, TOC pages, page-terminating short
part-title pages, last page). Pass `--min-pages/--max-pages` from the
actual book size, not lesson presets.

### Render: book_pdf.py (folio + screen decor layers)

Render book-mode PDFs with `scripts/book_pdf.py INPUT.html OUTPUT.pdf
--variant print|screen` instead of `render_pdf.js`:

- The footer is a decorative folio: the page number only (Arabic-Indic) in
  a ring (`decor_pdf.py --folio`), not "صفحة X من N". The title page is
  unnumbered by default (`--allow-title-folio` to number it).
- `--variant screen` underlays a real background decor layer
  (`decor_pdf.py --apply`): ivory paper, large zellige lattice, double
  margin frame and corner rosettes. It is a PDF underlay behind the text,
  full-bleed in the margins, never over the words. In HTML/CSS it must
  stay a `@media screen` background only — never a print background or a
  `::before` border over content.
- Small print uses Amiri; book-mode headings/foliage use Aref Ruqaa because
  the bundled Reem Kufi woff2 breaks up inside PDF at small sizes.
- The decor/folio palette follows the active theme (`build.py` embeds
  `<meta name="droos-theme">`; `book_pdf.py`/`decor_pdf.py --theme` cover
  classic, teal, emerald, navy, slate). Never hard-code one theme's colors.

The build falls back to the plain Chrome footer if pikepdf/reportlab are
missing.
