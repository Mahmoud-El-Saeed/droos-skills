# Changelog

All notable changes to this repository are documented here. Versions follow
[Semantic Versioning](https://semver.org/). The tag `vX.Y.Z` always matches the
root `VERSION` file.

## 1.1.0 — 2026-12-07

Skill restructure: general inputs, conditional loading, persistent config.

- `SKILL.md` is now a thin router (124 lines, 435-char description) with a
  dispatch table; `references/workflow.md` is split into `ingest.md`,
  `compose.md`, `build-verify.md`, and `research.md`, read only when the
  task needs them. Always-read instructions drop from 17,858B to the router
  alone (~7.2KB).
- General Arabic-material inputs beyond book+transcript: authored articles
  (title only), notes/Markdown, page-image folders, mixed files with
  per-block provenance, and text-layer PDFs probed before OCR
  (`extract_pages.py --probe` / `--text-only`). Page ranges are optional.
- Series config `.droos.json` (bounded lesson→parent search, confirm once,
  lesson override) replaces per-lesson re-asking; priority-ladder question
  policy replaces the absolute ask-first rule.
- Web research is explicit-request/asked only, never automatic, with
  sources recorded in `_droos/sources.md`; licensed image credits live in
  `_droos/licenses.md`, never in the PDF.
- Folder layout: expressive-title PDF at the lesson root, all work files
  (HTML, body, meta, sources) in a sibling `_droos/` folder.
- New `scripts/preflight.py` tool check; `build.py` reads `theme` from
  `meta.json` and defaults `kind` safely for legacy metas; `verify.py`
  `--topic-start` uses a single pdftotext pass.
- Evals fixed to `@droos-pdf` and expanded (article, series config,
  topic-ask, explicit research, regeneration, negative selection).

## 1.0.0 — 2026-12-04

First public release.

- `droos-pdf` skill: Arabic RTL lesson builder (HTML + print-ready A4 PDF).
- Five themes: `classic`, `teal`, `emerald`, `navy`, `slate`.
- Four independent cover+TOC variants: `split`, `band`, `minimal`, `frame`.
- `meta.json` options: cover, pagination, section filtering, dynamic meta rows,
  short/long colophon.
- Local fonts (no CDN), reusable snippets, and `build.py` / `render_pdf.js` /
  `verify.py` / `extract_pages.py`.
- Installers: `tools/install.sh` (CLI), `tools/tui/` (OpenTUI), `gh skill install`,
  `npx skills add`, and manual copy.
- `tools/update.sh`: version-aware, `--check`, `--dry-run`, `--pin`, `--force`,
  atomic replacement with `.bak` backup.
