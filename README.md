# droos-skills — مهارة `droos-pdf`

مهارة (Skill) لأدوات الذكاء الاصطناعي تحوّل المصادر العربية — كتابًا ممسوحًا مع تفريغ، أو نصًّا مستخرجًا، أو محاضرة مسجّلة وحدها — إلى درس عربي RTL أنيق: صفحة HTML مستقلة وPDF جاهز للطباعة A4، بفهرس حقيقي وترقيم صفحات وخطوط محلية (بدون CDN).

**المعاينات:** [Classic + غلاف Split](previews/classic-split.pdf) · [Teal](previews/teal.pdf) · [Band + Emerald](previews/band-emerald.pdf) · [مثال سريع](examples/quickstart/sample.pdf)

## التثبيت

المهارة تُثبَّت **نسخة حقيقية داخل المشروع** (ليست symlink)، ويمكن تثبيتها لمشروع واحد أو عالميًا لكل المشاريع، لأي وكيل: OpenCode، Claude Code، Cursor، Codex، GitHub Copilot، Gemini CLI.

```bash
# 1) CLI الرسمي (Vercel skills) — مشروع واحد
npx skills add Mahmoud-El-Saeed/droos-skills --skill droos-pdf -a opencode -y

# 2) GitHub CLI — مشروع واحد
gh skill install Mahmoud-El-Saeed/droos-skills droos-pdf --agent opencode --scope project

# 3) سكربت التثبيت (project افتراضيًا) — أضف --scope global للعالمي
curl -fsSL https://raw.githubusercontent.com/Mahmoud-El-Saeed/droos-skills/main/tools/install.sh | bash -s -- --agent opencode
curl -fsSL https://raw.githubusercontent.com/Mahmoud-El-Saeed/droos-skills/main/tools/install.sh | bash -s -- --agent claude-code --scope global

# 4) واجهة تفاعلية TUI (OpenTUI + Bun)
git clone https://github.com/Mahmoud-El-Saeed/droos-skills.git && cd droos-skills/tools/tui
bun install && bun run index.ts

# 5) يدوي
git clone https://github.com/Mahmoud-El-Saeed/droos-skills.git
cp -r droos-skills/skills/droos-pdf <مشروعك>/.opencode/skills/
```

الأوبشنز: `--agent` · `--scope project|global` · `--version v1.0.0` · `--force` (استبدال مع نسخة احتياطية `.bak`) · `--dry-run`.

## التحديث

```bash
bash .opencode/skills/droos-pdf/scripts/update.sh --check   # هل توجد نسخة أحدث؟
bash .opencode/skills/droos-pdf/scripts/update.sh           # التحديث لأحدث نسخة
bash .opencode/skills/droos-pdf/scripts/update.sh --pin v1.1.0  # نسخة محددة
```

كل نسخة مثبّتة تحمل `VERSION` و`install.json` (المستودع، الـ tag، الـ commit)؛ والتحديث يتم لنسخة المشروع الحالية فقط، مع احتفاظ بنسخة احتياطية خارج مجلد المهارات.

## مثال سريع

[`examples/quickstart/`](examples/quickstart/) يحتوي أصغر درس ممكن (`meta.json` + `body.html` + [`sample.pdf`](examples/quickstart/sample.pdf)):

```bash
python3 /path/to/droos-pdf/scripts/build.py meta.json body.html index.html --theme classic
node    /path/to/droos-pdf/scripts/render_pdf.js index.html index.pdf
python3 /path/to/droos-pdf/scripts/verify.py index.html index.pdf --phrases "فضل العلم"
```

## الخيارات

|  |  |
|---|---|
| الثيمات (٥) | `classic` · `teal` · `emerald` · `navy` · `slate` |
| الغلاف + الفهرس (٤، مستقل عن الثيم) | `split` (موصى به) · `band` · `minimal` · `frame` |
| الترقيم | بداية صفحة جديدة لكل موضوع + تماسك الوحدات المرتبطة في صفحة واحدة |
| الأقسام | إلغاء أقسام كاملة (أسئلة/quiz/ملخّص…) قبل البناء عبر `sections`، أو إلغاء الفهرس بـ `skip_toc` |
| البيانات والخاتمة | صفوف بيانات ديناميكية في الغلاف + خاتمة مختصرة أو كاملة (`colophon`) |

## المتطلبات

Python 3 · Node (لـ PDF عبر Playwright/Chromium) · Bun 1.3+ لتشغيل الـ TUI فقط. الخطوط محلية داخل المهارة.

## الترخيص

MIT — انظر [LICENSE](LICENSE). الإصدارات موثّقة في [CHANGELOG.md](CHANGELOG.md) ووسوم `vX.Y.Z`.
