# Slide gates — anti-slop tiers for decks

Adapted from Hallmark's `gates.md` tiers. `scripts/slidelint.py` implements
the M (machine) checks; `scripts/verify.py` calls it and blocks delivery on
FAIL. R = needs a render; J = judged in the fresh-context review
(`references/review-cover.md`).

## Tiers

- **Floor** — never waivable. Correctness, honesty, access, and the house
  bans: eyebrow kickers (SG-KICKER carries a fact or it goes), tracked-caps
  labels (SG-CAPS), middle-dot meta strings (SG-DOTMETA), invented figures.
- **Reflex** — model defaults. Fix, or waive on the record in
  `design-lock.json` `waivers[]` as `{gate, guard, reason}` (reason ≥24
  chars, deck-specific, never boilerplate). Three waivers of the same gate
  in a row across the rotation log = a house style; promote it to the lock
  or stop waiving.
- **Finish** — craft detail, reported and answered, never blocking.
- **Ledger** — repetition bookkeeping vs the rotation log and within the
  deck (SG-HEADREP measured, SG-FINGERPRINT vs last 3 logged decks).

## The gates

| Gate | Tier | Class | Tell | Fix |
|---|---|---|---|---|
| SG-KICKER | Floor | M | Short inert label above every title announcing it | Open another way: statement title, numbered structure, marginalia, or make the label the heading when it carries the meaning |
| SG-CAPS | Floor | M | Tracked/uppercase small labels (EN decks: `THE PROBLEM`) | Body face a step smaller, sentence case, untracked. Arabic never letter-spaced |
| SG-DOTMETA | Floor | M | `A · B · C` meta strings on covers/footers | Lines, columns, or hairlines instead |
| SG-FACT | Floor | M/J | Invented numbers, quotes, logos; numeric claim without `sources[]` on the slide | Real figure with source, or absent |
| SG-CONTRAST | Floor | M | Token pairs under threshold (check_contrast.py) | Repair in the derivation loop |
| SG-OVERFLOW | Floor | R | Text overflows its box / overlaps another element | Split the slide, never shrink type |
| SG-HEADREP | Floor>75% / Reflex>60% | M (outline) + R (PPTX audit) | One heading system (or measured head skeleton) on >60% of interior slides | Deal varies it; deck passport states the heading system per slide group |
| SG-POINTS | Reflex | M | `points` layout >40% of interior slides | Ruled statements, marginalia, worked example well, split-board |
| SG-CARDS3 | Reflex | J | Three equal cards, icon above heading each | Vary widths, inline the icon, or rule the rows instead |
| SG-PHOTOWALL | Reflex | R/J | Photo-led slides >⅓ of deck with no type-led beat between | Keep strongest images; carry the rest in the material's Range |
| SG-THIN | Reflex | R | Slide mostly empty (title + one line) that is not a statement | Statement at size, a visual with mass, or merge slides |
| SG-CENTER | Reflex | J | Every heading centred | At most one centred system per deck unless the material is a poster |
| SG-ACCENTWORD | Reflex | M/J | One word coloured/bolded in every heading | Whole head one way; the signature slide may do it once |
| SG-RULE | Reflex | M | Accent pill rule under every title | Only `top-rule` heading system, chosen in the lock |
| SG-THANKS | Reflex | J | Template thanks close on a teach/persuade deck | Close on the job: checkpoint, verdict, task, sources |
| SG-FONT | Reflex | M | Inter/Roboto/Open Sans/Poppins/Lato/Montserrat as *display* | A display face from the material (body may stay) |
| SG-WORDS | Reflex | M | Visible words >1.5× density budget | Split the slide |
| SG-FINGERPRINT | Ledger | M | >3 of 6 fingerprint axes shared with a recent logged deck | Change a composition or the order; name the delta |

## Stamp

The first block of `design-lock.md` is the deck stamp: material (slug,
dials, axes, deal seed), archetype, fingerprint
(`heading|body|divider|image|reveal|cover`), signature slide, waivers,
hero-review outcome. If a decision is not in the stamp, it was not taken
deliberately.

## Reviews

Two cold looks (Hallmark §6 analog): **cover review** after the
cover+signature preview build (`--only`), before the rest of the deck;
**finish review** on rendered slides before delivery. Fresh context
(subagent) preferred; in-thread cold re-read is the recorded fallback.
Act on the first word: `recapture | rebuild | fix | ship`.
