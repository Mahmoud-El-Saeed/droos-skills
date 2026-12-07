# Compose — writing the body

Read this (plus `references/content-style.md` for the Arabic writing rules)
when you start writing `body.html`. Start from snippets in
`<skill>/assets/snippets/`; keep their class names so the theme CSS applies.
Read only the snippet you are about to use. Unsure how a component should
look? Open `<skill>/examples/body.html` (every component in one place) —
only then, and only the component in question.

## Contents

- Body skeleton
- Length presets
- Visuals: suggest a shape before decorating
- Images (optional, licensed, credited outside the PDF)
- Standalone concepts

## Body skeleton

```html
<section class="section" id="s1">
  <div class="section-head">
    <span class="section-num">١</span>
    <div class="section-titles">
      <h2>...</h2>
      <p class="section-sub">...</p>
    </div>
    <span class="section-pages">ص ٧٧</span>   <!-- only when the source has pages -->
  </div>
  <!-- 1–3 units, or one concept, plus optional table / timeline / quiz -->
</section>
```

One short source excerpt is immediately followed by its matching cleaned
explanation — never a whole chapter of source next to a whole chapter of
commentary. Optional blocks (summary, quiz, answers, closing) are wrapped in
`<!-- @section:name -->` … `<!-- /@section:name -->` so `build.py` can strip
them at build time when the config/meta disables them.

## Length presets

| Preset | Size | Units | Quiz by default |
|---|---|---|---|
| `short` | 1–2 PDF pages | 3–5 | no |
| `standard` | a normal lesson section | ~12–20 per six source pages | if it genuinely helps |
| `long` | a long source | split into a serial of standard lessons | per part |

Split any card over ~500 words regardless of preset.

## Visuals: suggest a shape before decorating

Before writing each section ask: *would a relationship (cause, sequence,
comparison, parts) be clearer visually than as text?*

- Yes → use the nearest existing snippet (`table`, `compare`, `timeline`,
  `dates`, `diagram`, `keyterms`, `callout`, `notes`, `example`, `qa`,
  `steps`, `headings`, `matn`, `arch`).
- No existing shape fits → propose a print-safe type (mind map, flowchart,
  extended timeline) as inline HTML/SVG with no external JS, and surface it
  in the material-decisions batch when it changes the shape or cost.
- No → continue as text. Never decorate for its own sake.

## Worked examples, in-body Q&A, semantic notes

- Worked example → `example.html` (`.ex`); preferred inner pattern
  **الدليل ← القاعدة ← الحكم**, one or two lines each.
- A question arising inside the explanation → `qa.html` (`.qa`, س/ج circles);
  end-of-lesson assessment stays `quiz.html`.
- تنبيه / قاعدة / فائدة → `notes.html` (`.note` / `.note.rule` / `.note.faida`
  with `.ntag` pills); definitions → `.term` (`keyterms.html`), findings →
  `.benefit`.
- Stages/ranks in a row → `steps.html`; heading hierarchy (sec/sub/mini) →
  `headings.html`; a book passage outside a unit → `matn.html`; the arch
  highlight → `arch.html` (rarely — once or twice per lesson at most).
  Star bullets: `.starlist` (`.turq` variant); section divider: `.divider`
  with a `.star` (see `extras.css`); coloured table variant:
  `.table-wrap.terra`.
- Inline sacred text: `<span class="quran">﴿…﴾</span>` /
  `<span class="hadith">«…»</span>` — always keep the ornaments
  (content-style rules unchanged); a standalone verse block remains `.ayah`.

## Images (optional, licensed, credited outside the PDF)

Images are an option governed by the config `images_policy`
(`never` / `ask` / `always-licensed`; default `ask` — propose only when an
image genuinely helps, inside the material batch, never as an empty
per-lesson question):

- Sources: openly licensed only — Wikimedia Commons, Openverse, public
  domain — with the licence of **each** image actually checked. No
  licence-less search results, no hotlinking (the PDF must stay offline).
- Download locally to `_droos/images/`. Default cap: 3 images per lesson.
- Credits never go in the PDF. Record every image in `_droos/licenses.md`:
  local filename, source site + page URL, author, licence.
- Regeneration never adds new images without a new explicit request.

## Standalone concepts

A concept absent from every supplied source becomes
`<article class="concept">` from `assets/snippets/concept.html`, preceded by
`assets/snippets/out_of_book.html` (adapt its wording to the actual source),
with its own TOC entry — never padded into a book/source unit. Structure:
`التعريف`، `لماذا يهمّ`، `الدليل`، `أمثلة`، `فروق وتنبيهات`، `ما يجب تجنّبه`،
`الخلاصة`.
