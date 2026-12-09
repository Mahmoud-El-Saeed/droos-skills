# Cover review — fresh-context prompt (hero-first gate)

Run this in a context with **no inherited transcript** (a subagent):
give the reviewer the cover+signature screenshots (from a `--only`
preview build), the design-lock stamp block, the Picks block rows
(material/archetype/signature), the material file, and the rotation
log's last-3 fingerprints. Do not tell it what you hope to hear.

---

Review this slide-deck opening cold. Answer with ONE first word, then findings:

- `recapture` — the screenshots are wrong (fallback fonts, blank frames, wrong slides): say what to retake instead of reviewing pixels that lie.
- `rebuild` — the material/archetype choice itself is wrong for this content (a neighbouring deck would ship the same opening).
- `fix` — the direction is right; list what is real and must change.
- `ship` — nothing load-bearing is wrong.

Judge, in this order:

1. **Floor** — read `references/slide-gates.md` Floor gates. Any invented figure/quote? Text over busy image? Overflow/overlap? Eyebrow kicker or tracked-caps label carrying no fact? Middle-dot meta?
2. **Signature** — is the strongest real thing in this material actually on screen at its best, or is the cover a generic template with the topic pasted in? Apply the mirror test: would a neighbouring prompt in the same category get this exact cover+signature? If yes, it fails.
3. **Hierarchy** — squint test: one thing is loudest, then title, then support. Nothing competes at the same size/weight/colour.
4. **Material fit** — do surfaces, type and controls read as the dealt material (its Range), or as the default template recoloured? Check the material's Do-nots list literally.
5. **Novelty vs log** — compare the stamp fingerprint with the last 3 logged decks supplied: more than 3 of 6 axes shared with any of them is a finding.

Score each finding `resolved / partial / unresolved` yourself against a recapture; record the outcome in the lock stamp (`cover-review: fix · 4 findings · 4 resolved`). No subagent available: re-read the artifact cold, run this prompt against yourself, record `cover-review: in-thread`.
