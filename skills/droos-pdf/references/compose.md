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
commentary. (**Book mode:** no explanation layer at all — the original
flows verbatim in its own structure, with only minimal tagged `@aid`
blocks; see `references/book.md`.) Optional blocks (summary, quiz, answers, closing) are wrapped in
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
- No existing shape fits → invent one if `design_freedom` allows it (next
  section); under `ask` the invention goes into the material-decisions
  batch when it changes the shape or cost.
- No → continue as text. Never decorate for its own sake.

## When nothing fits: invent it professionally (`design_freedom`)

Governed by the config `design_freedom` (`ask` default / `allow` / `locked`;
see build-verify.md). "Nothing fits" means the relationship, mood, or
component the lesson needs has no theme, palette, cover, or snippet — not
merely that you would enjoy designing. When invention is allowed:

- **New palette** — copy the nearest theme CSS into the lesson/series
  folder under a descriptive name, override only the variables
  (`--bg --paper --ink --olive --clay --gold --line …`), keep the class
  contract and spacing rhythm untouched. Point `meta.json` `"theme"` at
  the filename. Keep ≤6 hues plus tints; give each hue one semantic job
  (structure / emphasis / ornament), as the existing themes do.
- **New component** — body HTML plus a scoped `<style>` block at the top of
  `body.html`, classes prefixed `inv-`. Reuse the system's motifs (pills,
  star/diamond markers, inline-start rules, soft paper tints) so it looks
  native, not pasted in. Print-safe: no JS, no external assets or fonts,
  `break-inside: avoid` on cards, px sizes with a matching `@media print`
  pt scale like `extras.css`.
- **New cover treatment** — restyle the masthead (elements/classes
  unchanged) via the lesson-local theme file or an `inv-` style block,
  following the `COVER_CSS` pattern in build.py.

Quality bar (non-negotiable): body-text contrast ≥ 4.5:1 and headings
≥ 3:1 on their background; meaning never carried by color alone (labels
and ornaments carry it too — check B&W legibility); sacred-text rules
(content-style.md) unchanged; no `https://` assets (offline rule).

Always: name what you invented and why in the final report, and where it
lives (palette file path / `inv-` classes). Offer promotion into the
skill's themes/snippets — only on approval, never silently edit skill
assets during a lesson run. Under `ask`, palette/cover/inventory-changing
inventions go into the material-decisions batch first; small internal
styling fixes (a spacing tweak, a tiny marker) may proceed and are
reported. Under `locked`, never invent — use the nearest existing option
and say so.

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
