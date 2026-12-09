<div align="center">

# droos-slides

**An agent skill that turns lesson material into professional bilingual slide decks — interactive HTML or native editable PowerPoint.**

English · [العربية](#العربية)

</div>

`droos-slides` is an [Agent Skill](https://agentskills.io) for AI coding agents (OpenCode, Claude Code, Codex, Cursor, GitHub Copilot, Gemini CLI). Given supplied files (PDFs, notes, transcripts), web research, or a mix, it produces a lesson/presentation deck in **Arabic (true RTL) or English** via one of two routes:

- **HTML route** — a single offline `deck.html` (1920×1080 stage, locked layouts, presenter mode with speaker notes/timers, CSS motion). Exports: print-ready PDF, screenshot PPTX.
- **Native route** — an editable `.pptx` (real text/shapes/charts) written with the pinned `pptx-ts@5.0.0` engine behind `assets/native/engine-adapter.mjs`, with slide transitions and presenter-paced entrance animations. Falls back to official PptxGenJS + `scripts/animate_inject.py`.

## How it works

Two approval gates, always: a **design lock** (a material dealt from the 12-material catalog, cleared against a cross-deck rotation log so consecutive decks don't converge; palette derived from the topic and contrast-checked with WCAG math) and a **per-slide outline** you approve before anything is built. Anti-slop lint (`slidelint.py`) measures head-skeleton repetition, kicker share, and fingerprint novelty before delivery. Intake runs through the structured question tool (source, language, output, depth, slide count, speaker notes whole-deck on/off, motion, images). Images come from keyless free sources by default (Wikimedia Commons, Openverse, NASA, Art Institute of Chicago) — downloaded locally, licences recorded in a manifest. 3D models are proposed only when the topic genuinely benefits (car → 3D car, tree → 3D tree), judged at outline time.

Every build ends with `scripts/verify.py` (content, brief compliance, colours/fonts/layouts ⊆ lock, image manifest, animation counts) — no delivery before PASS.

## Install

```bash
# from this repo (local clone):
bash tools/install.sh --name droos-slides --local /path/to/droos-skills --scope project
# or global:
bash tools/install.sh --name droos-slides --scope global --agent opencode
# native engine deps (once, pinned pptx-ts@5.0.0):
cd assets/native && npm install
```

## Layout

- `SKILL.md` — router + non-negotiables (dispatch table to references)
- `references/` — intake/schemas, research, design system, images/3D, HTML route, native route, Arabic RTL, build/verify
- `assets/` — template + base CSS, locked layout snippets, materials catalog (`assets/materials/`: tokens + material sheets), legacy variables-only theme presets, local fonts (woff2 + TTF), native engine adapter + components, three pilot decks in `assets/examples/`
- `scripts/` — `preflight.py`, `build_html.py`, `render_pdf.js`, `screenshot_pptx.js`, `prepare_images.py`, `check_contrast.py`, `build_native.mjs`, `animate_inject.py`, `verify.py`, `update.sh`
- `evals/` — behaviour evals + trigger queries (AR/EN)

---

## العربية

مهارة تحوّل أي مادة دراسية (ملفات مقدمة منك، أو بحث ويب، أو الاتنين) إلى عرض شرائح احترافي **عربي RTL حقيقي أو إنجليزي**، بمسارين:

- **HTML:** ملف عرض واحد أوفلاين (خطوط محلية مضمّنة، صور محلية) مع وضع مقدم (ملاحظات + مؤقتات) وحركة CSS، وتصدير PDF جاهز للطباعة.
- **Native PPTX:** ملف PowerPoint أصلي قابل للتعديل (نصوص وأشكال ورسوم بيانية حقيقية) مع Transitions وحركات دخول مُقدَّرة بإيقاع المقدم، وخط Cairo مضمّن داخل الملف.

المميزات: الألوان **تُشتق من موضوع الدرس** (قانون = عنابي وذهبي، إسلامي = زمردي…) وتُفحص آلياً بالتباين قبل الاعتماد، وبوابتي اعتماد صريحتين (قفل التصميم + مخطط الشرائح شريحة بشريحة)، وملاحظات مقدم للعرض كله أو بدونه إطلاقاً، وصور من مصادر حرة بلا مفاتيح API (تنزيل محلي + سجل تراخيص)، ونماذج 3D اختيارية عندما يليق الموضوع فعلياً (عربية ← موديل عربية، شجرة ← موديل شجرة).

كل بناء ينتهي بفحص آلي شامل (`verify.py`) — لا تسليم قبل PASS.
