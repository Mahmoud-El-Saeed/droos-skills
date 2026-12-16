# Ingest — sources → clean blocks

Read this for any new input. Goal: one clean, provenance-tagged text per
source before anything is written. A page range is an **optional filter**,
never a prerequisite — an authored article with only a title is a complete
input, and "no book" needs no apology or special mode.

## Contents

- Decide what you actually have
- Book PDF (probe first)
- Page images
- Text, article, notes (incl. Markdown)
- Transcript cleaning
- Mixed sources and provenance
- Content that is not in a supplied source
- Series continuation («الدرس اللي بعده»)

## Decide what you actually have

Infer from the files/request first; ask **once, batched** only on genuine
ambiguity («في مصادر تانية؟», book-attached or standalone?, which folder is
the series?). Do not interrogate a user whose request already answers it
(«محاضرة ومفيش كتاب» → no book questions, ever).

## Book PDF (probe first)

```bash
python3 <skill>/scripts/extract_pages.py BOOK.pdf START END . --probe
```

- `TEXT_LAYER_CLEAN` → `python3 <skill>/scripts/extract_pages.py BOOK.pdf START END . --text-only`
  writes `draft_text.txt` page by page. No images, no OCR.
- `TEXT_LAYER_GARBLED` → the Arabic encoding is broken (wrong codepoints,
  reversed shaping): treat exactly like `SCANNED` below (render + OCR +
  visual correction). Length alone never proves a usable text layer.
  `--force-text` / `--force-ocr` override the probe verdict when you have
  inspected the pages yourself.
- `SCANNED` → default path:
  `python3 <skill>/scripts/extract_pages.py BOOK.pdf START END . --dpi 300 --crops`
  renders pages + crops + `draft_ocr.txt`. OCR is a draft only: read the
  images and correct it. Save the corrected text as
  `نص_الصفحات_<start>_إلى_<end>.txt` with one header line per page
  (e.g. `===== ٨٣ =====`; only when a page range was actually used —
  otherwise the work folder's source text file is enough).
- The **book page** is the printed number on the image, not the PDF index.
  Correct carefully: Quran verses + `[سورة: آية]`, hadith wording, narrator
  names, hadith/footnote numbers (Arabic-Indic digits). Re-read the image
  closely only where it matters (sacred text, numbers, footnotes, anything
  unclear) — never guess unclear wording.
- No range given? Probe the whole document; find chapters from bookmarks/TOC
  text when available and propose one range in the ask batch, or start at
  the beginning of the supplied material.
- Whole book / collection (`references/book.md`): probe the whole document,
  take chapter structure from the original TOC only, and run production in
  batches recorded in `_droos/book_manifest.json` (one corrected text +
  one body fragment per batch; batches are workflow chunking, never output
  divisions — the output structure stays 1:1 with the original). A client
  pilot sample is cover + TOC + a few opening pages only, never the book.

## Page images

A numbered image folder (no PDF) is a valid source: order by filename,
read each image, correct as above, and save the page text the same way.

## Text, article, notes (incl. Markdown)

Copy or read the supplied text directly; still fix obvious errors against
any paired transcript. Markdown headings become section boundaries; Markdown
tables/lists become the matching snippets at compose time. An article the
user authored needs only a title — no source label beyond the article
itself, `kind: "مادة"`, no invented page labels.

## Transcript cleaning

Read the whole transcript once; map each block to a source passage or topic.

- A recap of earlier material → short `مدخل`, not new content.
- Rewrite colloquial Egyptian into clean MSA. Remove filler/tangents; keep
  examples, named incidents, rulings and technical distinctions.
- When transcript and book disagree, the book wins for book text; label the
  other clearly as the teacher's own commentary.

## Mixed sources and provenance

When ≥2 sources must be aligned (e.g. book + transcript), keep a gated
intermediate `map.json` in `_droos/`: one row per block —
`block_id, source_label, page/topic (optional), kind (book/sharh/concept)`.
A script-free sanity check: every block mapped once, pages in order. With a
single source, skip the map and write the body directly — an extra pass
costs more than it saves. Every block carries `provenance`
(`book`/`transcript`/`user`/`web`/`model`); `page` is optional everywhere.

## Content that is not in a supplied source

Do **not** silently drop it, and do not silently merge it either:

- Explains a passage that *is* supplied → explanation right after that unit.
- A distinct concept none of the sources mention → standalone
  `<article class="concept">` (see `references/compose.md`) with its own TOC
  entry, preceded by the `out_of_book` notice adapted to the actual source.
- Unsure whether the user wants it at all → ask once:
  «الجزء ده مش في المصادر؛ أحطه في الدرس ولا لا؟»

## Series continuation

«الدرس اللي بعده»: inspect sibling lesson folders, read the latest one's
`meta.json` and the series `.droos.json` in the parent, propose the next
range/topic, and confirm that one point (batched with any real ambiguity).
Style decisions are inherited from the confirmed series config — not re-asked.
