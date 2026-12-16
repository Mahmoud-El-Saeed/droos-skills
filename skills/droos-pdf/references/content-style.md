# Writing the Arabic lesson content

The HTML/CSS is fixed. What varies is the Arabic writing. These rules keep every
lesson in the series consistent — whether it comes from a book, a transcript,
or both.

## Language

> **Book mode exception** (`references/book.md` wins): the original text is
> reproduced verbatim in its own register — فصحى stays فصحى and عامية stays
> عامية; only extraction/print errors are fixed. The MSA rule below applies
> to lessons and to our own added aids, never to rewritten source text.

- Explanation is **Modern Standard Arabic**, even when the transcript is
  colloquial Egyptian. No `عايز`, `دي`, `بيعمل`, etc. in the written lesson.
- Address the reader as a student: `اعلم`, `تنبّه`, `وقد بيّن الشيخ...`.
- For a book lesson: `المصنف رحمه الله` / `الشيخ رحمه الله`. For a standalone
  lecture: `الشيخ` or `المحاضر` — do not invent a book attribution.
- Be reverent but concise. Do not add rulings beyond the source. Exception:
  in explicit research mode (`references/research.md`), documented web
  sources count as "the source" — nothing may be added from model memory,
  and sacred text still comes only from fetched wording.

## Correcting the transcript

- Fix typos, grammar and spelling silently — no "corrected" annotations.
- Remove fillers and digressions that do not serve the lesson.
- Keep real examples and named incidents (e.g. حديث الأعمى، قصة عمّار في
  الإكراه، لجنة الدستور، أحداث ١٩١٤).
- Keep technical distinctions explicit: `بين الحكم على الفعل والحكم على المعين`،
  `شروط التكفير: العلم، البلوغ، العقل، الاختيار، رفع الموانع`،
  `التوسل بذاته / بجاهه / بدعائه`.
- When the transcript and the book disagree, the book wins for book text; label
  the other clearly as the teacher's own commentary.

## Book passages vs transcript-only concepts

- **Passage in the book** → one short book card (`card book`) followed by its
  own explanation (`card sharh`) inside the same `unit`.
- **Concept absent from the book** → a standalone `concept` block with its own
  TOC entry: `التعريف`، `لماذا يهمّ`، `الدليل`، `أمثلة`، `فروق وتنبيهات`،
  `ما يجب تجنّبه`، `الخلاصة`. Put `out_of_book.html` immediately before it.
  Ask the user first if it is unclear whether they want it at all.
- **Standalone lecture/article** → no book cards anywhere. Every topic is a
  section or concept. `المصدر` in the masthead says «المحاضرة» or the lecture
  title. Do not fake page numbers.

## Quran and hadith

- Quran: `﴿...﴾` followed by `<span class="ref">[سورة: آية]</span>`.
- Hadith: `«...»` inline with `q class="h"`; footnote number in
  `<sup class="fnr">(١)</sup>`, full takhrij in a `.footnotes` block.
- Never "improve" Quranic or hadith wording. If OCR is unclear, re-read the
  image; do not guess.

## Size and rhythm

- One unit = 1–3 short book paragraphs + 2–4 explanation paragraphs.
- Six book pages → roughly 12–20 units. Split any card over ~500 words.
- After every 1–3 units add a table, timeline, key-terms box or callout **when
  it clarifies something**. Do not decorate for its own sake.
- For a transcript-only lecture, 6–8 sections with a key-terms box, one
  timeline or date path, a comparison table and a quiz work well.

## Making it less tedious to study

Use these deliberately, not everywhere:

- `keyterms.html` early — anchors the vocabulary.
- `timeline.html` for "how events developed"; `dates.html` for firm dates.
- `compare.html` for two or more positions/rulings side by side.
- `bullets.html` with nested sub-points instead of dense paragraphs.
- `quiz.html` for active recall — 6–10 questions, with the answer key in a
  **separate** `.answers` block so it prints reliably (`<details>` does not).
- `out_of_book.html` to be transparent about lecture-only additions.
- `.pb` only when a major section really should start on a new page.

Motion (fade-ins, hover, reading-progress bar) is provided by `extras.css` and
is screen-only; never write custom animation into the body HTML.

## Structure conventions

- Section numbering: Arabic-Indic `١، ٢، ٣...` in `.section-num`.
- Unit numbering restarts inside each section, in `.unit-label .unum`.
- Book page labels use the **book page**, e.g. `ص ٧٧`. The PDF footer has its
  own sequential number. In standalone lessons there are no book-page labels.
- Every `id` used in `meta.json`'s `toc` must exist in the body.

## Closing material

1. A `خلاصة` table collecting the rulings / main points.
2. 6–10 review questions in `.quiz` + separate `.answers`.
3. A short du'a and `وبالله التوفيق`.
4. `.colophon` with title, range and source (filled by `build.py`).
