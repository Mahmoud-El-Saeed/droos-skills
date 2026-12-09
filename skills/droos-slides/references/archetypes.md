# Archetypes — deck-scale shapes (vocabulary, not a menu)

An archetype is a complete fingerprint for a whole deck: heading system,
body composition, divider language, image treatment, reveal pattern, cover
posture. Design the deck from its job/anatomy/material first, then name the
archetype you designed — or take the dealt one from `deck_deal.py draw`.
Reaching for a familiar archetype first is how twelve shapes collapse into
the same three.

The machine-readable table (fingerprint defaults, fit-by-kind, compositions
to leave out, closing move per archetype) lives in
`scripts/deck_deal.py` (`ARCHETYPES`) and wins on disagreement.

| Archetype | Home ground | Fingerprint sketch |
|---|---|---|
| museum-exhibit | objects, places, photo-led topics | top-clean · statement · negative-space · matted · fade · bleed |
| editorial-lecture | arguments, essays-as-decks, documents | top-clean · ruled · hairline · margin-aligned · per-click · split |
| workbench | software, systems, product tours | compact · ruled · hairline · diagram-led · wipe · split |
| manifesto | positions, campaigns, belief decks | statement-large · statement · bleed-block · none · fade · poster |
| lesson-notebook | school lessons, worked explanations | top-clean · marginalia · hairline · margin-aligned · per-click · split |
| atlas | catalogues, maps, classifications, indexes | compact · ruled · double-rule · diagram-led · fade · index |
| stat-led-briefing | data-first reports, picture-in-numbers | statement-large · statement · negative-space · none · per-click · stat-led |
| comparison-tribunal | A-vs-B, before/after, options | centered · cards · bleed-block · none · cascade · split |
| chronicle | timelines, histories, processes over time | top-clean · ruled · hairline · margin-aligned · per-click · index |
| interview | FAQs, Q&A decks, conversations | statement-large · ruled · negative-space · none · per-click · quote-led |
| gallery | portfolios, lookbooks, image-led decks | top-clean · statement · negative-space · bleed · fade · bleed |
| dashboard-report | status reports, KPI decks | compact · cards · hairline · diagram-led · wipe · stat-led |

Rules: shape must differ from the last three logged decks on the
fingerprint ruler (≤3 of 6 axes shared — SG-FINGERPRINT). One prompt in one
material, dealt twice, makes two different decks because the draw differs.
When nothing here fits, say so, describe the fingerprint, and give the
shape a short name in the lock (`archetype: "season page"` + explicit
fingerprint) — an unnamed custom shape still gets logged.
