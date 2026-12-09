---
name: Museum (متحف)
slug: museum
genre: editorial
paper: light L96 hue40
display: roman-serif Fraunces / AR Almarai
accent: chromatic-gold hue42
posture: restrained
keywords: museum, exhibition, object, artefact, gallery, photo, photograph, place, visit, collection
material: gallery white, warm black ink, one ochre signal, deep green-grey second signal, images matted like prints
pictured: museum-exhibit, bleed cover
languages: ar, en
---

# Museum

gallery white, warm black ink, one ochre signal, deep green-grey second signal, images matted like prints. A material, not a plan: it never decides slide order or content — the deck's archetype and anatomy do. Take palette balance, type voice, surfaces and the Range below; leave layout to the draw.

## Tokens

Machine tokens live beside this file (`museum.tokens.json`); builders read them from the design lock. Key roles: `paper/paper2` grounds, `surface` panels, `ink/ink2` text, `accent/accentInk/accentOn` the three accent jobs, `line` hairlines, `accent2` the reserved second signal.

Dials (state the chosen option in the design lock; two decks in this material differ on their dials):

- **matting**: `default`, `flush` (default `print`)

## Type

- **Display:** Fraunces (EN) / Almarai (AR), one weight, one colour per head.
- **Body:** Lato (EN) / IBM Plex Sans Arabic (AR), sentence case labels a step smaller — never tracked capitals, never an eyebrow kicker carrying no fact.
- Arabic: no letter-spacing ever; body contrast target 7:1 on paper.

## Surfaces

Images sit on paper with a mat; text blocks are unboxed; section changes are whitespace, not panels.

## Range (builds this material makes without a photograph)

- An exhibit wall: one large image, caption beneath, one line of interpretation
- An object label: name, date, origin in three ruled rows
- A photo essay: image, then short text, alternating sides

## Controls

One image per slide max on photo-led slides; captions in ink2 sentence case with credit inline.

## Motion

Images settle with a slow fade; text blocks reveal per click; nothing moves on the cover after arrival. Reveal pattern is declared in the deck fingerprint; footers never animate.

## Voice

Quiet and concrete: what it is, where, when. Facts over adjectives.

## Photo treatment

natural, full saturation; white mat border 24px equivalent; never cropped faces. Every used photo is credited (slide credit when the licence requires, always `_droos-slides/licenses.md`).

## Do-nots

- No image grids of equal tiles
- No text over busy photograph areas
- No decorative frames beyond the mat
