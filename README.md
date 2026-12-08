<div align="center">

<img src="logo.svg" width="120" alt="droos-skills logo">

# droos-skills

**Agent skills for Arabic lessons & bilingual decks — print-ready PDFs and editable PowerPoint, fully offline.**

[![Release](https://img.shields.io/github/v/tag/Mahmoud-El-Saeed/droos-skills?label=release&color=2E7D6B)](https://github.com/Mahmoud-El-Saeed/droos-skills/releases)
[![License: MIT](https://img.shields.io/github/license/Mahmoud-El-Saeed/droos-skills?color=2E7D6B)](LICENSE)
[![skills.sh](https://skills.sh/b/Mahmoud-El-Saeed/droos-skills)](https://skills.sh/Mahmoud-El-Saeed/droos-skills)

English · [العربية](README.ar.md)

</div>

## The two skills

This repository ships **two** [Agent Skills](https://agentskills.io) for AI coding agents (OpenCode, Claude Code, Codex, Cursor, GitHub Copilot, Gemini CLI, and others):

| Skill | Builds | Output |
|---|---|---|
| [`droos-pdf`](skills/droos-pdf/) | Structured Arabic **lessons** from books, page extracts, or transcripts | Self-contained HTML + print-ready A4 PDF |
| [`droos-slides`](skills/droos-slides/) | Bilingual **slide decks** (Arabic RTL / English) from files, research, or both | Interactive HTML deck **or** native editable PowerPoint (`.pptx`) with transitions + animations |

Both share the same discipline: local fonts (no CDN), topic-derived design, explicit approval gates, and an automated verification pass before delivery. **The rest of this page documents `droos-pdf`; see [`skills/droos-slides/README.md`](skills/droos-slides/README.md) for the slides skill.**

## Contents

- [The two skills](#the-two-skills)
- [Quick start](#quick-start)
- [Preview](#preview)
- [How it works](#how-it-works)
- [Installation](#installation)
- [Updating](#updating)
- [Options](#options)
- [Repository structure](#repository-structure)
- [Requirements](#requirements)
- [License](#license)

## Quick start

Install into the current project (one command):

```bash
npx skills add Mahmoud-El-Saeed/droos-skills --skill droos-pdf -a opencode -y
```

Then ask your agent, in Arabic, for example:

- «اعمل الدرس من صفحة ١٢ لـ ١٤» — build the lesson from pages 12–14
- «حوّل التفريغ والكتاب لـ HTML/PDF» — convert book + transcript to HTML/PDF
- «لخّص المحاضرة دي» — summarize this lecture (transcript only, no book)

Install `droos-slides` instead (or alongside), then ask for شرائح / بوربوينت / a deck:

```bash
npx skills add Mahmoud-El-Saeed/droos-skills --skill droos-slides -a opencode -y
cd .opencode/skills/droos-slides/assets/native && npm install   # native PowerPoint engine, once
```

- «اعمل شرائح عربي RTL عن الدرس ده في PowerPoint قابل للتعديل» — editable Arabic native deck
- «جهّز عرض HTML عن الأهرامات وابحث انت» — HTML deck, researched for you

The skill asks once — theme, cover, optional sections, colophon — then builds. Nothing is produced that will later be deleted.

## Preview

<table>
  <tr>
    <td align="center"><a href="previews/classic-split.pdf"><img src="previews/classic-split.png" width="220" alt="Classic theme, split cover"></a><br><sub>Classic · Split cover</sub></td>
    <td align="center"><a href="previews/teal.pdf"><img src="previews/teal.png" width="220" alt="Teal theme"></a><br><sub>Teal</sub></td>
    <td align="center"><a href="previews/band-emerald.pdf"><img src="previews/band-emerald.png" width="220" alt="Band cover with Emerald theme"></a><br><sub>Band cover · Emerald</sub></td>
  </tr>
</table>

Full samples: [classic-split.pdf](previews/classic-split.pdf) · [teal.pdf](previews/teal.pdf) · [band-emerald.pdf](previews/band-emerald.pdf) · [droos-pdf sample](examples/droos-pdf/sample.pdf)

### droos-slides — presentations

<table>
  <tr>
    <td align="center"><a href="examples/droos-slides/renewable-energy-ar-native.pptx"><img src="examples/droos-slides/preview-ar.png" width="300" alt="Arabic RTL native PowerPoint deck"></a><br><sub>Arabic RTL · native PowerPoint</sub></td>
    <td align="center"><a href="examples/droos-slides/contract-law-en.pptx"><img src="examples/droos-slides/preview-en.png" width="300" alt="English editable PowerPoint deck"></a><br><sub>English · editable PowerPoint</sub></td>
  </tr>
</table>

Ready-to-open decks: [`examples/droos-slides/`](examples/droos-slides/)

## How it works

```mermaid
flowchart LR
    A[Source material<br/>book PDF · page text · transcript] --> B[Extract pages<br/>& correct the text]
    B --> C["meta.json<br/>theme · cover · sections"]
    C --> D[build.py]
    D --> E[HTML<br/>embedded fonts]
    E --> F[render_pdf.js]
    F --> G[Print-ready A4 PDF]
    G --> H[verify.py]
```

1. **Decide the mode.** Book + transcript, page text + transcript, or transcript alone — asked once, together with theme, cover, pagination, optional sections, and colophon.
2. **Correct and structure.** Spelling is corrected; book excerpts are paired with short transcript explanations; transcript-only concepts become their own sections. Quran and hadith references are verified.
3. **Build.** `build.py` assembles the lesson from a neutral template, one of five themes, and one of four independent cover+TOC designs.
4. **Render and verify.** `render_pdf.js` produces the A4 PDF; `verify.py` checks TOC links, fonts, page count, duplicated quotes, and topic-per-page starts.

## Installation

The skill is installed as a **real copy** in your project (never a symlink) — or globally, for all projects. Five ways:

```bash
# 1) skills CLI (project scope is the default; add -g for global)
npx skills add Mahmoud-El-Saeed/droos-skills --skill droos-pdf -a opencode -y

# 2) GitHub CLI
gh skill install Mahmoud-El-Saeed/droos-skills droos-pdf --agent opencode --scope project

# 3) Installer script — project by default, --scope global for global
curl -fsSL https://raw.githubusercontent.com/Mahmoud-El-Saeed/droos-skills/main/tools/install.sh | bash
curl -fsSL https://raw.githubusercontent.com/Mahmoud-El-Saeed/droos-skills/main/tools/install.sh | bash -s -- --agent claude-code --scope global

# 4) Interactive TUI (OpenTUI + Bun)
git clone https://github.com/Mahmoud-El-Saeed/droos-skills.git
cd droos-skills/tools/tui && bun install && bun run index.ts

# 5) Manual copy
cp -r droos-skills/skills/droos-pdf <your-project>/.opencode/skills/
```

Installer options: `--agent` · `--scope project|global` · `--version v1.0.0` · `--force` (replace, keeping a `.bak` backup outside the skills directory) · `--dry-run`.

Supported agents and their directories:

| Agent | Project | Global |
|---|---|---|
| OpenCode | `.opencode/skills/` | `~/.config/opencode/skills/` |
| Claude Code | `.claude/skills/` | `~/.claude/skills/` |
| Cursor | `.cursor/skills/` | `~/.cursor/skills/` |
| Codex / generic | `.agents/skills/` | `~/.agents/skills/` |
| GitHub Copilot | `.github/skills/` | `~/.copilot/skills/` |
| Gemini CLI | `.gemini/skills/` | `~/.gemini/skills/` |

## Updating

Each installed copy carries `VERSION` and `install.json` (repository, tag, commit). Update in place:

```bash
bash .opencode/skills/droos-pdf/scripts/update.sh --check          # is a newer release available?
bash .opencode/skills/droos-pdf/scripts/update.sh                  # update to the latest release
bash .opencode/skills/droos-pdf/scripts/update.sh --pin v1.1.0     # update to a specific release
```

The updater downloads the release tarball, verifies its structure, keeps a timestamped backup, and replaces the copy atomically.

## Options

Configured once per lesson in `meta.json`:

| Option | Values |
|---|---|
| Theme (5) | `classic` · `teal` · `emerald` · `navy` · `slate` |
| Cover + TOC (4, independent of theme) | `split` (recommended) · `band` · `minimal` · `frame` |
| Pagination | new page per TOC topic; related units kept together |
| Sections | drop whole sections (questions, quiz, summary…) before building; or omit the TOC with `skip_toc` |
| Cover data & closing | dynamic data rows; short or full colophon |

## Quickstart example

The smallest complete lesson lives in [`examples/droos-pdf/`](examples/droos-pdf/) (`meta.json` + `body.html` + [sample.pdf](examples/droos-pdf/sample.pdf)):

```bash
python3 <skill>/scripts/build.py meta.json body.html index.html --theme classic
node    <skill>/scripts/render_pdf.js index.html index.pdf
python3 <skill>/scripts/verify.py index.html index.pdf --phrases "فضل العلم"
```

## Companion skill: droos-slides

This repo also ships **[`droos-slides`](skills/droos-slides/)** — the same discipline applied to presentations: bilingual (Arabic RTL / English) lesson decks as interactive HTML or a native editable PowerPoint file, with topic-derived palettes, two approval gates (design lock + per-slide outline), keyless free imagery with licence manifests, optional topic-judged 3D models, and a `verify.py` PASS gate before delivery.

Install it alongside (or instead of) droos-pdf: `bash tools/install.sh --name droos-slides --local . --scope project` — see [`skills/droos-slides/README.md`](skills/droos-slides/README.md).

## Repository structure

```
droos-skills/
├── skills/
│   ├── droos-pdf/            the skill: SKILL.md, assets/, scripts/, references/, examples/
│   └── droos-slides/         bilingual decks: HTML + native editable PowerPoint
├── tools/
│   ├── install.sh            CLI installer (project/global, any agent)
│   ├── update.sh             version-aware updater
│   └── tui/                  interactive OpenTUI installer
├── previews/                 sample PDFs (and thumbnails above)
├── examples/droos-pdf/      smallest complete lesson (PDF)
├── examples/droos-slides/   presentation decks: Arabic + English previews
└── README.ar.md              Arabic (Modern Standard) documentation
```

## Requirements

Python 3 · Node.js (PDF rendering via Playwright/Chromium) · Bun 1.3+ for the TUI only. All fonts are bundled locally; no CDN is used at build or render time.

## License

MIT — see [LICENSE](LICENSE). Releases are documented in [CHANGELOG.md](CHANGELOG.md) under `vX.Y.Z` tags matching the root `VERSION` file.
