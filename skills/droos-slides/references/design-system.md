# Design system — palettes, fonts, motif, rhythm

## Palettes are derived from the topic, never fixed

No external palette API exists for this; derivation is local math:

1. **Seed:** identity/logo dominant colour (sample the image), a
   domain seed (table below), or a preset theme in `assets/themes/`.
2. **Harmony:** monochromatic or split-complementary from the seed
   (split-complementary is the slides default), 60-30-10 distribution.
3. **Tokens (required set):** `paper, surface, ink, ink2, accent,
   accentInk, accentOn, line`. Three accent roles are separate tokens
   (Guizang's key lesson): `accent` fills/shapes, `accentInk` small
   text on paper, `accentOn` text sitting on accent fills.
4. **Contrast repair loop:** lighten/darken `accentInk` (keep hue)
   until ≥4.5:1 on `paper`; `ink` ≥7:1 on `paper`; `accentOn` ≥4.5:1
   on `accent` (≥3:1 only for large bold). Unrepairable → fall back to
   a preset. `scripts/check_contrast.py` implements check + repair +
   derivation (`--derive`, `--fix`).

Domain seeds (hypotheses to offer, never impose — and never propose a seed
whose axes match a material logged in the last 3 decks; `deck_deal.py deal`
enforces this):
- Law/justice: burgundy `#6E1F2E` + gold rules `#B08A3C` + ivory.
- Islamic/heritage: emerald `#0E6B4F` + gold + sand.
- Environment: forest green. Medicine: teal/navy.
- Finance/tech: navy + one sharp accent (never red/green alone for
  status).
- Arabic education: warm paper + deep teal. Amber is a **fill** with
  dark text on it — never amber text on white.

At G3 the agent shows candidates as a **palette × style matrix** in a
flip-through gallery: `scripts/palette_preview.py` renders one real
HTML file per combination (3 palettes × 3 styles = 9 previews; cover +
content slide per style — in the palette's actual fonts and colours).
**Styles are directions from the draw, not fixed skeletons:** each style
entry carries fingerprint fields (`cover`, `heading`, `body`, `divider`)
dealt by `deck_deal.py draw` per material, or the agent's own authored
`coverHtml`/`contentHtml` for this topic. The legacy fixed trio
(editorial / bold-split / soft-cards) is deprecated — rendering it by
default is exactly the convergence this system exists to break. When a
combo is picked, copy its `heading`→`headingSystem`, `body`→
`bodyVariant`, `cover`→cover posture (outline cover layout) into the lock. `gallery.html` gets independent palette and style selectors,
a cover/content toggle, and thumbnails for every mix;
`scripts/serve_previews.py --detach` serves it at one localhost link,
sent **before** the selection question(s) as a preview aid. The
question remains the decision (the gallery's optional choose button
only pre-records the mix into `choice.json`); skipping the link is
fine. Coolors / Realtime Colors links are human-review aids only,
never inputs.

## Materials (themes are materials, not colour swaps)

The catalog is `assets/materials/` (12 at launch): each material is an
`index.json` entry (axes: paper band × display class × accent band,
genre, posture, keywords, languages, pictured archetype/cover) +
`<slug>.tokens.json` (extended tokens, font pairs per language, dials,
photo treatment) + `<slug>.md` (type voice, surfaces, Range, controls,
motion, voice, do-nots — ≤8KB, validated by `scripts/materials.py check`).
A material never decides slide order or content; the dealt archetype
(`references/archetypes.md`) and anatomy do. Changing material changes
surfaces/type/controls — not just hue. `scripts/deck_deal.py deal` offers
3 materials fitting the prompt, cleared against the rotation log's last
3 decks; `draw` deals archetype + 6-axis fingerprint + signature +
compositions to leave out. Legacy `assets/themes/*.css` (variables-only:
`burgundy-law`, `emerald-energy`, `navy-tech`, `warm-education`) remain as
seed presets; `viewport-base.css` is the one shared HTML base. A deck's
invented palette lives in the deck folder (`_droos-slides/theme.css`),
never silently in the skill's assets; promotion into the catalog needs
explicit user approval (`designFreedom`: ask/allow/locked governs
invention; a user saying "custom" switches to `direction-slides.md`).

## Fonts

Local woff2 subsets ship in `assets/fonts/`: the droos-pdf Arabic set
(Cairo, Tajawal, Amiri, Reem Kufi, Scheherazade New, Aref Ruqaa; OFL
texts included) plus famous English families (Inter, Roboto, Open Sans,
Montserrat, Poppins, Lato, Playfair Display — latin woff2 + TTFs).
**Missing a better font? Fetch it, don't substitute silently:**
`python3 scripts/fetch_font.py "IBM Plex Sans Arabic" --weights 400,600,700`
downloads woff2 subsets (arabic+latin) and TTFs into the right folders;
both builders discover families by slug, so no code change is needed.
- Arabic display + body pairs: Cairo/Tajawal modern; Amiri body +
  Reem Kufi/Scheherazade headings for classical/heritage.
- English: Inter/Roboto/Open Sans/Lato/Montserrat/Poppins may serve as
  **body**, never as display (SG-FONT). Display faces shipped: Playfair
  Display (serif), Fraunces (soft serif), Archivo (grotesk, incl. heavy
  poster weights). Arabic display additions: IBM Plex Sans Arabic,
  Almarai. For native PPTX embed their TTFs when available, else
  metric-safe names.
- Arabic body minimum size at 1920 stage is larger than English at
  the same nominal pt (Arabic needs ~25% more); contrast target for
  Arabic body text is 7:1. No letter-spacing on Arabic, ever.
- Native embedding: `assets/fonts/ttf/` holds TTFs for `embedFont`.
  The embedded `typeface` string must exactly match the `fontFace`
  used in text or PowerPoint silently refuses to bind — the adapter
  enforces this by construction.

## Motif and rhythm

- One motif per deck, registered in the design lock. Coloured bars
  under headings are banned unless the motif *is* that rule, decided
  at lock time — not improvised per slide.
- **Heading systems** (fingerprint heading axis): `top-clean`,
  `top-rule` (legacy kicker+rule), `centered`, `statement-large`,
  `compact` — set per deck in the lock (`headingSystem`), overridable
  per slide (`variant.heading` in the outline). Kicker text carrying no
  fact is an eyebrow: banned (SG-KICKER). Legacy G3 style ids map:
  editorial→top-clean, bold-split→statement-large, soft-cards→centered
  (`style` in the lock is honored by both builders).
- **Body variants** for `points`: `dots` (legacy), `numbered`, `ruled`,
  `cards`, `marginalia` (lock `bodyVariant`, per-slide `variant.body`).
- Locked layout pool (`data-layout` / native component names); new
  structures only via `designFreedom: allow` (or custom mode) and recorded
  `experimental` in the lock.
- Variety rules: never 3 consecutive slides with identical structure;
  no heading system on >60% of interior slides (SG-HEADREP, linted);
  fingerprint ≤3/6 axes shared with any of the last 3 logged decks
  (SG-FINGERPRINT, rotation log).
- Density budgets (words/slide, filled at G4): low ≈ title + ≤40 words
  + 1 visual; medium ≈ ≤90 words + visual; high ≈ ≤160 words, tables
  welcome. Overflow → split the slide, never shrink type.
