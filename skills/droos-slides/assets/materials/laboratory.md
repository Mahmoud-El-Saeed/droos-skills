---
name: Laboratory (مختبر)
slug: laboratory
genre: technical
paper: light L94 hue205
display: grotesk-sans Archivo / AR IBM Plex Sans Arabic
accent: chromatic-blue hue205
posture: restrained
keywords: lab, experiment, measurement, data, instrument, protocol, engineering, system, specification
material: cool instrument paper, blue-black ink, one measurement-blue signal, orange reserved for warnings, tabular figures
pictured: workbench, split cover
languages: ar, en
---

# Laboratory

cool instrument paper, blue-black ink, one measurement-blue signal, orange reserved for warnings, tabular figures. A material, not a plan: it never decides slide order or content — the deck's archetype and anatomy do. Take palette balance, type voice, surfaces and the Range below; leave layout to the draw.

## Tokens

Machine tokens live beside this file (`laboratory.tokens.json`); builders read them from the design lock. Key roles: `paper/paper2` grounds, `surface` panels, `ink/ink2` text, `accent/accentInk/accentOn` the three accent jobs, `line` hairlines, `accent2` the reserved second signal.

Dials (state the chosen option in the design lock; two decks in this material differ on their dials):

- **signal**: `default`, `teal` (default `blue`)

## Type

- **Display:** Archivo (EN) / IBM Plex Sans Arabic (AR), one weight, one colour per head.
- **Body:** IBM Plex Sans Arabic (EN) / Almarai (AR), sentence case labels a step smaller — never tracked capitals, never an eyebrow kicker carrying no fact.
- Arabic: no letter-spacing ever; body contrast target 7:1 on paper.

## Surfaces

Ruled rows and spec tables; panels are white surface with hairline border; figures tabular everywhere.

## Range (builds this material makes without a photograph)

- A spec sheet: two-column ruled rows, values right-aligned
- A measured diagram: labels with leader lines, no decoration
- A results table: header in ink2, zebra by paper2 only

## Controls

Data tables and charts carry the slide; accent reserved for the measured series, orange only for the flagged value.

## Motion

Chart wipe on click; rows fade per click; numbers never count up (presenter paces them). Reveal pattern is declared in the deck fingerprint; footers never animate.

## Voice

Exact, instrument-flat: units always attached to figures.

## Photo treatment

neutral product shots on paper2; screenshots framed by hairline, never device frames. Every used photo is credited (slide credit when the licence requires, always `_droos-slides/licenses.md`).

## Do-nots

- No rounded soft cards
- No accent fills behind whole rows
- No unlabelled axes or unit-less figures
