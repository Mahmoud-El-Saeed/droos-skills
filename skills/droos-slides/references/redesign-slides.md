# Audit & redesign verbs

Only when the user names the verb (Hallmark rule): never redesign an
existing deck as a side effect of an edit request.

## audit <pptx|html deck>

Read-only. Run `scripts/slidelint.py audit <file.pptx>` for PPTX (head
skeleton share, fonts/colors, tracked-caps/dot-meta tells, per-slide
texts with `--texts`), or `slidelint.py check <deck>` for a `_droos-slides`
folder. Report: fingerprint as-found, SG findings with counts, and how it
compares with the rotation log's recent decks. No files change.

For HTML decks, audit reads `data-layout`/`data-head` attributes and the
outline; skeleton shares come from the outline's declared variants.

## redesign <deck folder | pptx>

A full redesign keeps **content and wiring**, changes system and structure:

1. **Inventory first.** From the source deck extract every text run, every
   figure with its source, image credits, and speaker notes. For PPTX:
   `slidelint.py audit --texts` + treat charts/tables as manual-rebuild
   items (named in the report, never silently dropped or faked).
2. **Deal fresh.** The new deck must differ from the audited original's
   fingerprint (≤3 of 6 axes shared) — deal/draw against the log with the
   original's fingerprint temporarily excluded as if logged.
3. **Keep-guard.** After building, `slidelint.py kept <before.pptx>
   <after.pptx>` must pass: no text run lost (page numbers/footer brand
   excluded). For outline-based sources, diff the extracted text sets the
   same way. A redesign that loses a source, credit, or note has failed.
4. **Handoff.** Before/after contact evidence: audit report of the old
   file, skeleton shares of the new one, kept-check result. State what was
   deliberately dropped (empty template slides, invented decorations) with
   reasons — `dropped:` lines in the lock.

`keep the layout` = restyle (new material, same fingerprint);
`polish` = only fix Floor-gate tells in place. Say which depth you ran in
the stamp (`redesign: full|restyle|polish`).
