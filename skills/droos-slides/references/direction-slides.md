# Custom direction — a deck of its own (opt-in only)

Taken **only** when the user says custom / bespoke / derive it / من غير
قالب / عالم خاص. Silence deals a material. On a custom run: no deal, no
material file, no archetype, no draw. What remains binding: the Floor
gates (`slide-gates.md`), slidelint, verification, credits/sources rules,
and the cover review. Everything else — structure, look, slide kinds — is
your design decision for this one deck.

## Before the first slide

1. **Learn the subject.** What only this deck has: its name and meaning,
   its place, its real numbers/dates, its people's words, what its world
   makes or uses. Put a competitor's name on the cover; if it still works,
   keep going.
2. **Set aside the deck you would make anyway.** Picture the obvious one:
   bleed cover with badge → agenda → dotted points → three cards → thanks.
   Two of those in one plan means the plan is the template: start again
   from the idea.
3. **Go wide, then choose.** Sketch three directions as far apart as you
   can (two lines each: idea, structure, look) inside the Picks block;
   build the one a design lead would fight for, never the safest.
4. **Let one idea run the deck** — in type, colour, structure, image
   treatment, or the presenter's path — top to bottom, not just the cover.
5. **Let the content build the structure**, in the order the audience must
   meet it (`anatomy.md` still advises), ending on the job's closing move.

## Spent (refused on sight in custom)

- Cream paper + high-contrast serif + terracotta/clay accent (the named
  generated look), near-black + one neon, purple→blue gradient, hue picked
  by category (blue for tech, green for health).
- Eyebrow kickers, tracked capitals, mono labels as costume, one coloured
  word per heading, middle-dot meta, badge+chips cover furniture.
- Equal card grids, dotted bullet walls, drawn fake-object illustration,
  empty gradient panels where a real picture belongs.
- Subject painted on instead of known: ornaments pretending to be the
  topic (gears, landmarks, patterns) with no factual job.

## Pictures

Only when the subject has something to show; every picture passes the
deletion test (remove it, the deck loses a fact). Software/technical:
real diagrams/screenshots. Places/objects/craft: few, large, credited.
Ideas/arguments: type and colour may carry everything.

## Mechanics

- **Lock:** `material: {slug: "custom", dials: {}}`, `archetype: "custom"`,
  explicit `fingerprint{...}`, `headingSystem`, and an `idea: "<one sentence>"`
  + `vibe: "<4–8 words>"` in the stamp. Faces/axes checked with
  `deck_deal.py check --face/--hue/--axes` so custom still lands clear of
  the catalog and the recent log.
- **Experimental structures:** a slide layout outside the locked pool is
  allowed only here: register it in `lock.experimentalLayouts`, ship its
  HTML snippet at `_droos-slides/body/<name>.html` (HTML route), and record
  a waiver. Native PPTX has no experimental geometry path — custom decks
  that need invented structures go HTML-first; native gets the standard
  compositions. Say so in the delivery report, do not fake it.
- Stamp + rotation log still happen: a custom deck is logged with
  `theme: custom` so the next deal avoids converging onto it either.
