# Changelog

All notable changes to this repository are documented here. Versions follow
[Semantic Versioning](https://semver.org/). The tag `vX.Y.Z` always matches the
root `VERSION` file.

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
