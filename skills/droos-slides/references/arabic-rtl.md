# Arabic RTL — a layout system, not a direction attribute

Load for every Arabic build (either route). English decks mirror the
same system with logical properties — no second codebase.

## Document level

- `<html lang="ar" dir="rtl">` (HTML) / `rtlMode=true` per run +
  `pptx.rtlMode` (native). One primary direction per build; mixed-
  direction slides only by explicit per-slide exception in the outline.
- Alignment via logical sides: `text-align:start`, `inset-inline-*`,
  `margin-inline-*`. Never hardcode left/right in deck CSS; the one
  place physical direction is correct is arrow/chevron glyphs and
  timelines' reading order.
- Reading order flips: first item at the **right** (cards, timeline
  steps, agenda numbering). Keyboard: in RTL decks ArrowLeft = next,
  ArrowRight = previous (the template handles this from `dir`).

## Typography (Arabic-specific failures)

- **No `letter-spacing` on Arabic** — connected letters break apart.
  Also avoid `text-transform` (no-op-but-surprising), and never split
  words per-letter/per-char in animation: entrance motion is whole
  block, or word-level at most (shaping survives word splits, dies on
  letter splits).
- Body size ≥ English equivalent at same nominal size (+~25% at the
  1920 stage); line-height 1.6–1.9 for body (diacritics need room);
  headings 1.25–1.35.
- Ligatures and lam-alef (لا) must be eyeballed in QA renders — a
  broken لا is the fastest tell of a bad font stack. Tashkeel/diacritics
  only where the source has them; they need the taller line-height.
- Fonts: Cairo/Tajawal (modern), Amiri (classical body), Reem
  Kufi/Scheherazade (heritage headings). In native decks the same
  family must be set for latin **and** complex-script slots (the
  engine does this from one `fontFace` — keep them identical).

## Numbers, dates, bidi

- Western digits (123) default for current Egyptian curricula; check
  rendered bidi: a number at a line's edge must stay on the correct
  side, `%` placement (`68%`) must not detach from its number, and
  ranges with `-` must not flip. Eastern digits (١٢٣) only when the
  source/audience uses them — decide once in the brief, not per slide.
- Mixed runs (English term inside Arabic sentence): wrap in
  `<bdi>`/`<span dir="ltr">` (HTML) or a separate run (native) when
  punctuation placement looks wrong in QA.
- Page counters like `٢ / ٦` or `2 / 6`: pick the brief's digit system
  and use it everywhere including footers.

## Images and layout mirroring

- Mirror the **layout**, never the image: faces, logos, calligraphy,
  charts' data order stay as authored. Chart bars in RTL decks grow
  from the right (HTML: logical flex direction handles it; native:
  pptx charts keep LTR category order — acceptable, note it in QA).
- Text-on-image scrims flip side with `dir` (gradient `to left` in
  RTL example = dark where text sits). Keep text in the quiet ≥30%
  zone of the image regardless of direction.
- Charts with Arabic labels: axis/category text gets proper
  complex-script slots in pptx-ts output — verify visually once per
  deck style; in HTML the font stack needs an Arabic face before the
  generic fallback.

## QA checklist (Arabic decks)

1. لا ligature intact in headings; no isolated-letter separations.
2. Diacritics not clipped by line-height boxes or shape bounds.
3. Numbers/bidi placement correct on every slide with figures.
4. First card/step is rightmost; page number bottom-left-of-reading
   (i.e. `inset-inline-end`) consistent deck-wide.
5. No letter-spaced Arabic anywhere (grep the CSS), no per-letter
   animation (inspect `.reveal` usage).
