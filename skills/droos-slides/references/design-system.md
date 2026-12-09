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

Domain seeds (hypotheses to offer, never impose):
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
content slide per style skeleton — editorial / bold-split / soft-cards
or the agent's named variants — in the palette's actual fonts and
colours). `gallery.html` gets independent palette and style selectors,
a cover/content toggle, and thumbnails for every mix;
`scripts/serve_previews.py --detach` serves it at one localhost link,
sent **before** the selection question(s) as a preview aid. The
question remains the decision (the gallery's optional choose button
only pre-records the mix into `choice.json`); skipping the link is
fine. Coolors / Realtime Colors links are human-review aids only,
never inputs.

## Themes (HTML variables-only)

`assets/themes/*.css` hold CSS variables only; `viewport-base.css` is
the one shared base. Shipped: `burgundy-law`, `emerald-energy`,
`navy-tech`, `warm-education`. A deck's invented palette lives in the
deck folder (`_droos-slides/theme.css`), never silently in the skill's
assets; promotion into `assets/themes/` needs explicit user approval
(`designFreedom`: ask/allow/locked governs invention).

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
- English: Inter/Roboto/Open Sans/Lato for body, Montserrat/Poppins for
  display, Playfair Display for serif headings (all shipped); for native
  PPTX embed their TTFs when available, else metric-safe names.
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
- Locked layout pool (`data-layout` / native component names); new
  structures only via `designFreedom: allow` and recorded
  `experimental` in the lock.
- Variety rule: never 3 consecutive slides with identical structure.
- Density budgets (words/slide, filled at G4): low ≈ title + ≤40 words
  + 1 visual; medium ≈ ≤90 words + visual; high ≈ ≤160 words, tables
  welcome. Overflow → split the slide, never shrink type.
