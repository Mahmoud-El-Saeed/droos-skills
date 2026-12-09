# Build, render, verify, regenerate

Commands assume working directory = deck folder; `<skill>` is the
folder containing `SKILL.md`. Scripts print short structured output —
run them, don't read them (read only on failure, and only the part the
error points at).

## Pipeline

```
python3 <skill>/scripts/preflight.py --need html|native|all
python3 <skill>/scripts/prepare_images.py ...        # if images used
python3 <skill>/scripts/check_contrast.py _droos-slides/design-lock.json
python3 <skill>/scripts/palette_preview.py --deck . --palettes palettes.json --title "..."   # G3 previews
python3 <skill>/scripts/serve_previews.py _droos-slides/previews/palettes --detach          # gallery link
python3 <skill>/scripts/fetch_font.py "Family Name"                                          # only if a font is missing
python3 <skill>/scripts/build_html.py .              # HTML route
node    <skill>/scripts/build_native.mjs .           # native route
node    <skill>/scripts/render_pdf.js <deck>.html <deck>.pdf        # optional
node    <skill>/scripts/screenshot_pptx.js <deck>.html <deck>.pptx  # optional
python3 <skill>/scripts/verify.py . [--html f] [--pptx f]
python3 <skill>/scripts/slidelint.py audit <file.pptx>          # fingerprint of any pptx (read-only)
python3 <skill>/scripts/slidelint.py check . [--pptx f]         # anti-convergence gates alone
python3 <skill>/scripts/deck_deal.py deal --prompt "…" --genre … --lang … --log <log>
python3 <skill>/scripts/deck_deal.py draw --kind … --job … --theme <slug> --log <log>
python3 <skill>/scripts/deck_rotation.py log --entry '<json>'   # at delivery, unless rotation off
```

**Hero-first preview (cover review):** before building the full deck,
build cover + signature only — `build_html.py . --only s1,sN` /
`build_native.mjs . --only s1,sN` — render, and run
`references/review-cover.md` in fresh context. Fix before the rest of
the deck exists; stamp the outcome in the lock.

One-time native setup: `cd <skill>/assets/native && npm install`
(pins `pptx-ts@5.0.0`). Fallback animation path:
`python3 <skill>/scripts/animate_inject.py in.pptx out.pptx`.

## verify.py gates (FAIL blocks delivery)

- **Content:** no placeholders (`xxx`, `{{…}}`, `TODO`, `[insert`) in
  any language; outline titles/texts present in order; `terms.json`
  spelling respected when present; notes complete on **every** slide
  when brief says on, absent everywhere when off.
- **Brief compliance:** output hex colours ⊆ design-lock tokens
  (white/black allowed); font families ⊆ lock; layouts ⊆ registered
  pool (`data-layout` / native slide XML object names); slide count
  equals approved outline; `dir`/`lang` match brief.
- **Measured visual:** no text overflow/overlap (HTML: Playwright
  bounding boxes; native: LibreOffice→PDF→images when available,
  else XML geometry via inspect-style checks), minimum margins,
  contrast PASS, no empty/duplicate slides.
- **Images:** manifest complete; slot ratios match; zero hotlinks/
  external URLs; sizes within budgets; alt present (or explicit
  decorative `alt=""`).
- **Animation:** native — transition on every slide (level ≠ none)
  and animation targets exist (no orphan effects after deletions);
  HTML — `.reveal` coverage matches the brief's level. PDF checked
  only as final static state.
- **Anti-convergence (slidelint, via verify):** shared heading-system /
  measured head-skeleton share, `points` share, kicker share, tracked-
  caps kickers, middle-dot cover meta, word budget, unsourced %-figures,
  banned display faces — see `references/slide-gates.md`. REFLEX findings
  print as WARN: fix them or record a waiver (`lock.waivers[]`) and name
  them in the delivery report. Lock v2 decks FAIL on >75% shared head.

Exit 0 + `PASS` required before the final report. `WARN` lines are
announced in the report, never hidden.

## Regeneration and fixes

- Fix at the owning layer, then rebuild only what changed:
  text → outline.json + slide & note; colour/font → design-lock
  tokens then derivatives; layout bug → snippet/component, not a
  per-deck CSS patch (deck-local `theme.css` is for tokens only).
- Insert/delete slide → renumber pages/footers/notes in one pass,
  everything keyed by `slide_id`; never hand-edit generated files.
- Keep previous deliverables; new builds are time-stamped siblings
  until the user replaces the old one.
- A deck with only `brief.json` + `outline.json` + `design-lock.json`
  in `_droos-slides/` must rebuild deterministically — if a fix can't
  be expressed in those files, it doesn't ship.

## Delivery report (chat only)

Paths, route/profile actually used, slide count, sources used,
announced defaults/delegations, what was **not** produced, and — for
native PPTX — exactly one short sentence: complex animations may be
simplified or lost when imported into Google Slides (basics usually
survive). That sentence lives in chat only, never inside deck files.
