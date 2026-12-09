# Intake, brief, outline, design lock — schemas and gates

Read this for every new deck before any content work. Gates G0–G10 are
defined in the plan; this file is the executable version: exact question
payloads, JSON schemas, and what each gate saves/checks.

## Question-tool rules (OpenCode `question`)

- `header` ≤ 12 chars, `label` ≤ 30 chars **including** a `(Recommended)`
  suffix. Recommended option first. Never add an "Other" option — free
  text is built in. Batch 2–4 questions per call.
- Never re-ask a decision already explicit in the user's request.
- If the client has no question tool, ask the same items in ONE numbered
  chat message and wait.

## G0 — route (only when ambiguous)

One question: build HTML slides / build native PPTX / convert existing
PPTX to HTML / fill a PPTX template / edit existing PPTX. Default mode
**gated**; **quick** only on explicit request ("بسرعة", "اختر أنت") —
quick skips G1–G4 questions but keeps G5–G9 and full verification, and
all delegated decisions are announced in the final report.

## G1 — intake batches (exact payloads)

Header/label lengths below are already within safe limits.

Batch A — source, language, output:
1. header `المصدر` / `Source`
   - `ملفاتي` — "ملفات سوف أحدّدها لك" (Recommended when files were supplied)
   - `ابحث` — "بحث ويب عن الموضوع"
   - `الاثنان` (Recommended when partial files exist) — "ملفاتي + بحث مكمّل"
   EN equivalents: `My files`, `Web research`, `Both`.
2. header `اللغة` / `Language`
   - `عربي` (Recommended for Arabic materials) — "عربي RTL"
   - `English` — "English LTR"
   - `نسختان` / `Both editions` — "عربي + إنجليزي (عرضان من مخطط واحد)"
3. header `المخرج` / `Output`
   - `PPTX` (Recommended when user will edit) — "PPTX قابل للتعديل"
   - `HTML` — "عرض HTML حي تفاعلي"
   - `PDF` — "PDF للتوزيع فقط"
   - `الاثنان` / `Both` — "HTML + PPTX"
4. header `التفصيل` / `Depth`
   - `مفصّل` / `Detailed` — "شرح أعمق لكل نقطة"
   - `مختصر` / `Concise` — "نقاط مركّزة فقط"
   - `مركّز` / `Focused` — "على نقاط أحدّدها" → then ask which points.

Batch B — size, notes, motion, images:
5. header `العدد` / `Slides` — question text proposes a number derived
   from duration/audience (~1–2 min per slide for a live talk; a lesson
   slide carries one idea): e.g. "أقترح 12 شريحة لدرس 20 دقيقة — توافق؟"
   Options: `المقترح` (Recommended, label includes the number, ≤30 chars),
   `أقل` / `Fewer`, `أكثر` / `More`.
6. header `الملاحظات` / `Notes` — whole-deck binary, no middle option:
   - `مع ملاحظات` (Recommended for teaching) — "ملاحظات مقدم لكل شريحة"
   - `بدون` / `None` — "بلا ملاحظات إطلاقاً"
7. header `الحركة` / `Motion`
   - `هادئة` / `Calm` (Recommended) — "Fade للكتل فقط"
   - `متوسطة` / `Medium` — "Fade + FlyIn للكتل"
   - `غنية` / `Rich` — "لكل عنصر على حدة"
   - `بدون` / `None` — "ثابت تماماً"
8. header `الصور` / `Images`
   - `ملفاتي` / `My files` — "من ملفاتي"
   - `بحث حر` / `Free search` (Recommended) — "صور حرة بلا مفاتيح"
   - `ولّد` / `Generate` — "صور مولّدة بالذكاء الاصطناعي"
   - `بدون` / `None` — "رسوم فقط، بلا صور فوتوغرافية"
   3D is **never** asked here. At G4 the agent judges whether the topic
   benefits (car→3D car, tree→3D tree, anatomy, space) and proposes
   concrete models inside the outline table; a topic that gains nothing
   from 3D is not asked about at all. See `references/images.md`.

Save all answers to `_droos-slides/brief.json` (schema below). Pass
condition: brief complete + consistent (duration ↔ count ↔ density;
exactly one primary `dir`).

## brief.json schema

```json
{
  "version": 1,
  "topic": "الطاقة المتجددة",
  "title": "الطاقة المتجددة — مستقبلنا النظيف",
  "languageMode": "ar | en | dual",
  "dir": "rtl | ltr",
  "lang": "ar | en",
  "route": "html | native | both | pdf",
  "mode": "gated | quick",
  "sources": [{"kind": "file|web", "pathOrUrl": "...", "title": "..."}],
  "depth": "detailed | concise | focused",
  "slideCount": 12,
  "durationMin": 20,
  "density": "low | medium | high",
  "notes": true,
  "animationLevel": "none | calm | medium | rich",
  "imagesMode": "files | search | generate | none",
  "designFreedom": "ask | allow | locked",
  "rotation": true,
  "job": "teach | persuade | report | workshop | reference",
  "materialInventory": {"real": "what the user/files supply (numbers, photos, quotes)",
                        "pictures": "user files | library | product built | none",
                        "absent": "proofs the deck will not have (never invented)"},
  "palette": {"name": "emerald-energy", "tokens": {}},
  "fonts": {"display": "Cairo", "body": "Tajawal"},
  "createdFor": "درس علوم — الصف الأول الثانوي"
}
```

`brief.json` is the single snapshot every later check reads. There is
no series config and no inheritance between decks: each deck starts
with fresh questions (recommended defaults announced, one click to
change) and stores decisions only here, for verifying/regenerating
*this* deck.

## G3 — design lock (blocking)

1. **Deal materials, then derive palettes.** Run
   `python3 <skill>/scripts/deck_deal.py deal --prompt "<topic + inventory>"
   --genre <g> --lang <ar|en> --log <rotation log path>` — it offers 3
   materials fitting the prompt and clearing the last 3 logged decks
   (themes + axes). If the user named a material/theme, skip the deal and
   stamp `by request`; if they said custom, use `direction-slides.md`
   instead. Get the picked material's tokens/fonts/dials with
   `deck_deal.py tokens <slug> --lang … [--dial name=value]` and derive
   the deck palette from it (contrast loop still applies). THEN derive
   **3 palettes** from the topic (`references/design-system.md`) AND
   **3 styles as directions from the draw**: run `deck_deal.py draw` per
   dealt material and turn each draw into a style entry
   (`cover`/`heading`/`body`/`divider` fingerprint fields), or — better —
   author `coverHtml`/`contentHtml` yourself for this topic/material
   (placeholders and live CSS vars/classes are documented in
   `palette_preview.py`'s docstring). Do NOT default to the legacy fixed
   trio (editorial / bold-split / soft-cards); it is deprecated. Then
   generate the palette × style matrix:
   `scripts/palette_preview.py` writes one real HTML file per
   combination (cover + content slide per style, actual lock fonts,
   tokens applied — no "preview/Option A" text on the slides) plus a
   `gallery.html` with INDEPENDENT palette and style selectors, a
   cover/content toggle, and thumbnails for every mix. Colour swaps on
   one fixed shape are not a preview — the user must see styles differ.
   Serve it and send the user the link FIRST, as a preview aid — one
   line:
   `python3 scripts/serve_previews.py _droos-slides/previews/palettes --detach`
   → prints `http://127.0.0.1:PORT/gallery.html`. For Arabic, previews
   show the actual Arabic fonts.
2. **Then ask the selection question(s)** — the question is the decision
   mechanism, always: one for the palette, one for the style (or a single
   combined question); recommended first with `(Recommended)` suffix.
   The user answers right there (having mixed-and-matched via the link
   if they wished). Picking inside the gallery is an optional shortcut
   only — never required, never blocking: if `choice.json` exists
   (`{palette, style, ...}`), pre-select that mix, but the question
   answer is final. Skipping the link entirely is fine. Delegated
   choice ("اختر أنت") is announced like any other default.
3. Save `design-lock.json` (+ `.md` human copy, first block = deck stamp):
   canvas 1920×1080 / 13.333×7.5in, tokens (chosen palette), style
   (chosen motif/layout direction — honored by both builders via the
   style→heading-system map), fonts per language, registered layout
   pool, density, motion policy, notes default. **Lock v2 adds:**
   `version: 2`, `material: {slug, dials, axes, deal:{seed,picked,reroll}}`,
   `archetype`, `fingerprint{heading,body|divider,image,reveal,cover}`,
   `headingSystem`, `bodyVariant`, `signatureSlideId`, `waivers[]`
   (`{gate,guard,reason}`), draw `seed`. Run
   `deck_deal.py draw --kind … --job … --theme <slug> --log …` before the
   lock; record swaps. Show the **Picks block** (material n/3, archetype,
   cover, signature, fingerprint, inventory real/absent, waivers) with
   the G4 outline as the one redirect window. At delivery, log the deck:
   `deck_rotation.py log --entry '<json>'` (skipped iff rotation off).
4. Lock audit: every value traces to a user choice or an announced
   default; `check_contrast.py` must pass on the tokens or the palette
   is rejected (no raw user hex — derivation only).

Tokens (all hex, no `#` in JSON): `paper, surface, ink, ink2, accent,
accentInk, accentOn, line`. Roles: `accent` = fills/large shapes only;
`accentInk` = small text on `paper` (≥4.5:1); `accentOn` = text on
`accent` fills (≥4.5:1). Conflating these is the classic contrast bug.

## G4 — per-slide outline approval (blocking)

Show one row per slide for explicit approval — silence is never
approval:

| slide_id | title | message (1 line) | blocks (word budget by density) | visual / image slot | source ref | notes purpose + minutes |

Options: approve / edit images / edit content. Edits happen on the
outline, then re-show. Save `outline.json` (machine authority) +
`outline.md` (approval face). Checks before showing: every slide has a
source (no orphans), density budget fits (overflow → split the slide,
never shrink the font), rhythm varies (no 3 consecutive identical
structures; no heading system on >60% of interior slides), the sequence
follows the job's anatomy (`references/anatomy.md`) with a named signature
slide, minutes sum ≤ 90% of duration for live decks. Per-slide
`variant: {heading, body}` overrides are shown in the table when used.

outline.json slide shape (fields actually read by the builders):

```json
{
  "version": 1,
  "title": "...",
  "slides": [{
    "id": "s1", "layout": "cover-bleed",
    "variant": {"heading": "top-clean | top-rule | centered | statement-large | compact",
                "body": "dots | numbered | ruled | cards | marginalia"},
    "kicker": "", "title": "", "subtitle": "", "message": "",
    "badge": "", "meta": [""],
    "image": "01-bleed-solar.jpg", "imageAlt": "", "imageCredit": "",
    "blocks": [],
    "sources": ["src slug or title"],
    "notes": {"purpose": "", "minutes": 2, "text": ""}
  }]
}
```

Block shapes by layout are in `references/route-html.md` (HTML) and
mirror in `references/route-native.md` (native). `notes.text` is the
full speaker note; `notes: false` in brief removes the whole field
from output (whole-deck binary).

## G5–G10 (execution order)

- **G5 assets:** every outline visual reaches a terminal state
  (exists / sourced / generated / manual). No shipped placeholders.
  Automation exhausted → ask (fix / user supplies / drop + replan).
- **G6 build:** route build from brief+outline only; early gate after
  slide 5 for decks ≥7 (classify findings: general fix / local / not
  yet exercised).
- **G7 visual verify:** render → inspect every slide → fix at the
  owning layer → re-render changed only → cross-slide consistency.
  Loop until P0 = 0 (`references/build-verify.md`).
- **G8 presenter/motion:** notes complete if enabled; animation
  targets still exist after G7; HTML presenter tested (flip/grid/
  timers/audience screen).
- **G9 delivery:** export question (HTML/PDF/PPTX), save
  `delivery.json` (paths + hashes + count + QA report), short user
  summary of what was and was not produced.
- **G10 later edits:** change at the owning layer — text → slide +
  its note; insert/delete → renumber everything first, all keyed by
  `slide_id`; global colour/font → tokens layer, then fix derivatives
  by hand. Previous versions kept, new one time-stamped.
