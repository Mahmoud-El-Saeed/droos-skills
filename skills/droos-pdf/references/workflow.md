# Workflow — full procedure

Read this at the start of every run. Commands assume you are in the folder where
the lesson should be written. `<skill>` means the folder that contains this
`SKILL.md` — typically `.opencode/skills/droos-pdf/` in the project, or the
global skills directory if installed with `-g`. Commands below use `<skill>/scripts/…`.

## 0. Decide the mode — and ask once

| Mode | Input | Path |
|---|---|---|
| A | PDF + page range + transcript | extract → correct → build |
| B | page text file + transcript | skip extraction → build |
| C | transcript tied to a named book | book cards from supplied text, no OCR |
| D | standalone transcript, no book | no book cards at all |
| E | "الدرس اللي بعده" | detect next folder/range, confirm |

If the user only gave a transcript, ask **once**:
> هل الكلام ده ليه كتاب ولا لا؟ ولو في كلام مش في الكتاب، أحطه في مبحث مستقل؟

If they say "لا كتاب" → mode D, no further source questions.
If this is a new lesson, this step is **blocking**: before extracting,
correcting, writing the body, writing `meta.json`, or building anything, ask
**one short batch**, then **stop and wait for the user's answers** and record
them in `meta.json` (never build a block you may later be told to delete).
**Never choose a theme, cover, sections, or colophon yourself, and never
silently fall back to a default** — no answer yet means wait, not consent.

> أنهي ثيم: classic / teal / emerald / navy / slate؟
> وأنهي غلاف وفهرس: split / band / minimal / frame / ولا حاجة؟
> وعايز خلاصة؟ أسئلة؟ مفتاح إجابات؟ خاتمة (ذكر/دعاء)؟
> والسطر الأخير مختصر ولا كامل؟

Only if the user *explicitly* replies that they do not care / tells you to
choose may you use `classic` + `split`. Never ask for a PDF-only
regeneration; keep the existing `meta.json` choices.
See SKILL.md → "Lesson options in meta.json" for `cover`, `pagination`,
`sections` and `skip_toc`.

## 1. Mode A — extract pages from the PDF

```bash
python3 <skill>/scripts/extract_pages.py BOOK.pdf START END . --dpi 300 --crops
```

Outputs `page-START.png ...`, `crops/`, `draft_ocr.txt`.

- The header number printed on the image is the **book page** — use it in book
  cards and the text file. PDF page index and book page number can differ.
- Read every image; use `crops/` for footnotes and diacritics.
- Correct the OCR draft by hand: Quranic text + `[سورة: آية]`, hadith wording,
  narrator names, Arabic-Indic digits in footnote numbers.
- Save to `نص_الصفحات_<START>_إلى_<END>.txt` with a header line per page.

## 2. Modes B / C / D — supplied text

Copy or read the given text directly. Still read it against the transcript and
fix obvious errors. In mode D there is no `نص_الصفحات...` file — skip it in
verification.

## 3. Read and clean the transcript

Read the whole file. Map each block to its book page or topic.

- A recap of earlier material → short `مدخل` section, not new content.
- Rewrite colloquial Egyptian into clean MSA. Remove filler and tangents; keep
  examples, named incidents, rulings and technical distinctions.
- Apply the out-of-book rule:
  - explains a passage present in the book → normal unit explanation;
  - a concept absent from the book → `<article class="concept">` from
    `assets/snippets/concept.html`, preceded by `out_of_book.html`, with its
    own TOC entry;
  - unsure whether the user wants it → ask once before including.

## 4. Write the body fragment

Start from snippets in `<skill>/assets/snippets/`. Keep the class names. For a
worked example that uses **every** component, open `<skill>/examples/classic/
index.html` or `<skill>/examples/teal/index.html` (source: `examples/body.html`).

```html
<section class="section" id="s1">
  <div class="section-head">
    <span class="section-num">١</span>
    <div class="section-titles">
      <h2>...</h2>
      <p class="section-sub">...</p>
    </div>
    <span class="section-pages">ص ٧٧</span>   <!-- omit in mode D -->
  </div>
  <!-- 1–3 units, or one concept, plus optional table / timeline / quiz -->
</section>
```

Aim for 12–20 small units for six book pages. Add a `خلاصة`, `quiz` with a
separate answer key, and a closing du'a. Write this to `body.html`.

## 5. Write `meta.json` then build

```json
{
  "title": "عنوان الدرس",
  "book_title": "فضل الغني الحميد",
  "kind": "كتاب",
  "kicker": "الدرس الثالث عشر",
  "pages": {"start": "٧٧", "end": "٨٢"},
  "topic": "...",
  "source": "تفريغ ٧٥–٨٢",
  "toc": [
    {"id": "s1", "title": "...", "desc": "...", "page": "ص ٧٧"}
  ]
}
```

For mode D use `"kind": "محاضرة"`, `"book_title": "نشأة الدولة القطرية"`,
and omit `pages`.

```bash
python3 <skill>/scripts/build.py meta.json body.html index.html --theme classic
# or --theme teal
```

`build.py` injects `theme.css + extras.css`, fills every placeholder, generates
the TOC from `meta.toc`, and copies all 18 woff2 files into `assets/fonts/`.

## 6. Generate the PDF

```bash
node <skill>/scripts/render_pdf.js index.html index.pdf
```

Playwright prints with `media: print`, an empty header and a footer containing
only `صفحة X من N`. Motion from `extras.css` is screen-only and never appears.

## 7. Verify

```bash
python3 <skill>/scripts/verify.py index.html index.pdf \
  [نص_الصفحات_<START>_إلى_<END>.txt] \
  --phrases "شروط التكفير" "خلاصة الدرس" --min-pages 8
```

The txt argument is optional in mode D. Checks: files, no leftover
placeholders, no external CDN URLs, local fonts, TOC anchors resolve, PDF page
count, footer pattern, no browser-default header, embedded fonts, no
`https://` in the HTML. Fix any FAIL, regenerate, verify again.

## 8. Report

State the files created, PDF page count, theme used, and page/topic range.
Keep it short.
