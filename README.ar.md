<div dir="rtl" align="center">

<img src="logo.svg" width="120" alt="شعار droos-skills">

# droos-skills

**مهاراتٌ لوكلاء الذكاء الاصطناعي للدروس العربية والعروض ثنائية اللغة — ملفات PDF جاهزة للطباعة وPowerPoint أصلي قابل للتعديل، كله دون اتصال بالشبكة.**

[![Release](https://img.shields.io/github/v/tag/Mahmoud-El-Saeed/droos-skills?label=release&color=2E7D6B)](https://github.com/Mahmoud-El-Saeed/droos-skills/releases)
[![License: MIT](https://img.shields.io/github/license/Mahmoud-El-Saeed/droos-skills?color=2E7D6B)](LICENSE)
[![skills.sh](https://skills.sh/b/Mahmoud-El-Saeed/droos-skills)](https://skills.sh/Mahmoud-El-Saeed/droos-skills)

[English](README.md) · العربية

</div>

<div dir="rtl">

## المهارتان

يضمّ هذا المستودع **مهارتين** وفقَ معيار [Agent Skills](https://agentskills.io) لأدوات البرمجة بالذكاء الاصطناعي (OpenCode وClaude Code وCodex وCursor وGitHub Copilot وGemini CLI وغيرها):

| المهارة | تُنتج | المخرجات |
|---|---|---|
| [`droos-pdf`](skills/droos-pdf/) | **دروسًا** عربية منظّمة من كتبٍ أو نصوص صفحات أو تفريغات محاضرات | صفحة HTML مستقلة + نسخة PDF جاهزة للطباعة A4 |
| [`droos-slides`](skills/droos-slides/) | **عروض شرائح** ثنائية اللغة (عربي RTL / إنجليزي) من ملفاتٍ أو بحثٍ أو كليهما | عرض HTML تفاعلي **أو** PowerPoint أصلي (`.pptx`) قابل للتعديل مع انتقالات وحركات |

وتشترك المهارتان في الانضباط نفسه: خطوطٌ محلية (من غير CDN)، وتصميمٌ مشتقٌّ من الموضوع، وبوابات اعتمادٍ صريحة، ومرحلة تحقّقٍ آليّة قبل التسليم. **بقيّة هذه الصفحة توثّق «droos-pdf»؛ وانظر [`skills/droos-slides/README.md`](skills/droos-slides/README.md) لمهارة الشرائح.**

إن «droos-pdf» تستقبل كتابًا ممسوحًا ضوئيًا مع نصٍّ مفرّغ، أو نصًّا مستخرجًا من الصفحات، أو تفريغَ محاضرةٍ وحده، فتُنتج درسًا عربيًّا منظّمًا: صفحةَ HTML مستقلةً ونسخةَ PDF جاهزةً للطباعة بصيغة A4، بفهرسٍ حقيقيٍّ وترقيمِ صفحاتٍ وخطوطٍ محلية، مع مرحلة تحقّقٍ أخيرة.

## المحتويات

- [المهارتان](#المهارتان)
- [البدء السريع](#البدء-السريع)
- [المعاينة](#المعاينة)
- [كيفية العمل](#كيفية-العمل)
- [التثبيت](#التثبيت)
- [التحديث](#التحديث)
- [الخيارات](#الخيارات)
- [بنية المستودع](#بنية-المستودع)
- [المتطلبات](#المتطلبات)
- [الترخيص](#الترخيص)

## البدء السريع

ثبّت المهارة في المشروع الحالي بأمرٍ واحد:

```bash
npx skills add Mahmoud-El-Saeed/droos-skills --skill droos-pdf -a opencode -y
```

ثم خاطب وكيلك بالعربية، مثلًا:

- «اعمل الدرس من صفحة ١٢ لـ ١٤»
- «حوّل التفريغ والكتاب لـ HTML/PDF»
- «لخّص المحاضرة دي» (تفريغٌ وحده، من غير كتاب)

ثبّت «droos-slides» بدلًا منها (أو إلى جانبها)، ثم اطلب شرائح / بوربوينت / عرضًا تقديميًّا:

```bash
npx skills add Mahmoud-El-Saeed/droos-skills --skill droos-slides -a opencode -y
cd .opencode/skills/droos-slides/assets/native && npm install   # محرك PowerPoint الأصلي، مرة واحدة
```

- «اعمل شرائح عربي RTL عن الدرس ده في PowerPoint قابل للتعديل»
- «جهّز عرض HTML عن الأهرامات وابحث انت»

تسأل المهارةُ مرةً واحدة — عن الثيم والغلاف والأقسام الاختيارية والخاتمة — ثم تبني. ولا يُنتَج شيءٌ سيُحذف لاحقًا.

## المعاينة

<table>
  <tr>
    <td align="center"><a href="previews/classic-split.pdf"><img src="previews/classic-split.png" width="220" alt="الثيم الكلاسيكي، الغلاف المنقسم"></a><br><sub>الكلاسيكي · الغلاف المنقسم</sub></td>
    <td align="center"><a href="previews/teal.pdf"><img src="previews/teal.png" width="220" alt="الثيم الفيروزي"></a><br><sub>الفيروزي (Teal)</sub></td>
    <td align="center"><a href="previews/band-emerald.pdf"><img src="previews/band-emerald.png" width="220" alt="غلاف الشريط مع الثيم الزمردي"></a><br><sub>غلاف الشريط · الزمردي</sub></td>
  </tr>
</table>

نماذج كاملة: [classic-split.pdf](previews/classic-split.pdf) · [teal.pdf](previews/teal.pdf) · [band-emerald.pdf](previews/band-emerald.pdf) · [نموذج دروس PDF](examples/droos-pdf/sample.pdf)

### droos-slides — العروض التقديمية

<table>
  <tr>
    <td align="center"><a href="examples/droos-slides/renewable-energy-ar-native.pptx"><img src="examples/droos-slides/preview-ar.png" width="300" alt="عرض PowerPoint أصلي بالعربية RTL"></a><br><sub>عربي RTL · PowerPoint أصلي</sub></td>
    <td align="center"><a href="examples/droos-slides/contract-law-en.pptx"><img src="examples/droos-slides/preview-en.png" width="300" alt="عرض PowerPoint إنجليزي قابل للتعديل"></a><br><sub>English · PowerPoint قابل للتعديل</sub></td>
  </tr>
</table>

عروض جاهزة للفتح: [`examples/droos-slides/`](examples/droos-slides/)

## كيفية العمل

</div>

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

<div dir="rtl">

١. **تحديد النمط.** كتابٌ مع تفريغ، أو نصُّ صفحاتٍ مع تفريغ، أو تفريغٌ وحده — يُسأل مرةً واحدة، مع الثيم والغلاف والترقيم والأقسام الاختيارية والخاتمة.
٢. **تصحيح النص وتنظيمه.** تُصحَّح الأخطاء الإملائية، وتُقرَن مقاطع الكتاب بشرحٍ موجزٍ من التفريغ، وتصير المفاهيم المستقلة أقسامًا قائمةً بذاتها، مع التحقق من مراجع القرآن والحديث.
٣. **البناء.** يجمّع `build.py` الدرسَ من قالبٍ محايد، وواحدٍ من خمسة ثيمات، وواحدٍ من أربعة تصاميم مستقلةٍ للغلاف والفهرس.
٤. **الإخراج والتحقق.** ينتج `render_pdf.js` نسخةَ PDF بصيغة A4، ويفحص `verify.py` روابطَ الفهرس والخطوط وعددَ الصفحات وتكرارَ الاقتباسات وبدايةَ كل موضوعٍ في صفحةٍ جديدة.

## التثبيت

تُثبَّت المهارة **نسخةً حقيقيةً** داخل مشروعك (لا رابطًا رمزيًا)، أو عالميًا لجميع المشاريع. وثمة خمس طرائق:

</div>

```bash
# 1) واجهة skills الرسمية (النطاق الافتراضي: المشروع الحالي؛ أضف -g للعالمي)
npx skills add Mahmoud-El-Saeed/droos-skills --skill droos-pdf -a opencode -y

# 2) واجهة GitHub
gh skill install Mahmoud-El-Saeed/droos-skills droos-pdf --agent opencode --scope project

# 3) سكربت التثبيت — المشروع افتراضيًا، و--scope global للعالمي
curl -fsSL https://raw.githubusercontent.com/Mahmoud-El-Saeed/droos-skills/main/tools/install.sh | bash
curl -fsSL https://raw.githubusercontent.com/Mahmoud-El-Saeed/droos-skills/main/tools/install.sh | bash -s -- --agent claude-code --scope global

# 4) واجهة تفاعلية TUI (OpenTUI + Bun)
git clone https://github.com/Mahmoud-El-Saeed/droos-skills.git
cd droos-skills/tools/tui && bun install && bun run index.ts

# 5) نسخٌ يدوي
cp -r droos-skills/skills/droos-pdf <your-project>/.opencode/skills/
```

<div dir="rtl">

خيارات المثبِّت: `--agent` · `--scope project|global` · `--version v1.0.0` · `--force` (استبدالٌ مع نسخةٍ احتياطية `.bak` خارج مجلد المهارات) · `--dry-run`.

الوكلاء المدعومون ومساراتهم:

| الوكيل | المشروع | العالمي |
|---|---|---|
| OpenCode | `.opencode/skills/` | `~/.config/opencode/skills/` |
| Claude Code | `.claude/skills/` | `~/.claude/skills/` |
| Cursor | `.cursor/skills/` | `~/.cursor/skills/` |
| Codex / عام | `.agents/skills/` | `~/.agents/skills/` |
| GitHub Copilot | `.github/skills/` | `~/.copilot/skills/` |
| Gemini CLI | `.gemini/skills/` | `~/.gemini/skills/` |

## التحديث

تحمل كلُّ نسخةٍ مثبّتةٍ ملفَّي `VERSION` و`install.json` (المستودع والوسم والـ commit). وللتحديث في الموضع نفسه:

</div>

```bash
bash .opencode/skills/droos-pdf/scripts/update.sh --check          # هل توجد نسخةٌ أحدث؟
bash .opencode/skills/droos-pdf/scripts/update.sh                  # التحديث إلى آخر نسخة
bash .opencode/skills/droos-pdf/scripts/update.sh --pin v1.1.0     # التحديث إلى نسخةٍ محددة
```

<div dir="rtl">

ينزّل المحدِّث حزمةَ الإصدار، ويتحقق من بنيتها، ويحتفظ بنسخةٍ احتياطيةٍ مؤرّخة، ثم يستبدل النسخةَ استبدالًا ذرّيًا.

## الخيارات

تُضبط مرةً واحدةً لكل درسٍ في `meta.json`:

| الخيار | القيم |
|---|---|
| الثيم (٥) | `classic` · `teal` · `emerald` · `navy` · `slate` |
| الغلاف والفهرس (٤، مستقلٌ عن الثيم) | `split` (موصىً به) · `band` · `minimal` · `frame` |
| الترقيم | صفحةٌ جديدةٌ لكل موضوعٍ في الفهرس، مع إبقاء الوحدات المرتبطة مجتمعةً |
| الأقسام | حذف أقسامٍ كاملة (أسئلة، اختبار، ملخّص…) قبل البناء، أو حذف الفهرس بـ `skip_toc` |
| بيانات الغلاف والخاتمة | صفوف بياناتٍ ديناميكية، وخاتمةٌ مختصرةٌ أو كاملة |

## مثال البدء السريع

أصغر درسٍ مكتملٍ موجودٌ في [`examples/droos-pdf/`](examples/droos-pdf/) (`meta.json` و`body.html` و[sample.pdf](examples/droos-pdf/sample.pdf)):

</div>

```bash
python3 <skill>/scripts/build.py meta.json body.html index.html --theme classic
node    <skill>/scripts/render_pdf.js index.html index.pdf
python3 <skill>/scripts/verify.py index.html index.pdf --phrases "فضل العلم"
```

<div dir="rtl">

## مهارة مرافقة: droos-slides

يضم هذا الريبو أيضاً مهارة **[`droos-slides`](skills/droos-slides/)** — نفس الانضباط لكن للعروض التقديمية: شرائح دراسية ثنائية اللغة (عربي RTL / إنجليزي) كـ HTML تفاعلي أو PowerPoint أصلي قابل للتعديل، بألوان مشتقة من الموضوع، وبوابتي اعتماد (قفل التصميم + مخطط الشرائح)، وصور حرة بلا مفاتيح API مع سجل تراخيص، وبوابة تحقق آلية قبل التسليم.

ثبّتها جنب droos-pdf أو بدلاً منها: `bash tools/install.sh --name droos-slides --local . --scope project` — التفاصيل في [`skills/droos-slides/README.md`](skills/droos-slides/README.md).

## بنية المستودع

</div>

```
droos-skills/
├── skills/
│   ├── droos-pdf/            المهارة: SKILL.md وassets وscripts وreferences وexamples
│   └── droos-slides/         شرائح ثنائية اللغة: HTML + PowerPoint أصلي قابل للتعديل
├── tools/
│   ├── install.sh            مثبّت سطر الأوامر (مشروع/عالمي، أي وكيل)
│   ├── update.sh             محدِّثٌ واعٍ بالإصدارات
│   └── tui/                  مثبّت TUI تفاعلي (OpenTUI)
├── previews/                 نماذج PDF (ومصغّراتها أعلاه)
├── examples/droos-pdf/      أصغر درسٍ مكتمل (PDF)
├── examples/droos-slides/   عروض تقديمية: معاينة عربي + إنجليزي
└── README.md                 التوثيق بالإنجليزية
```

<div dir="rtl">

## المتطلبات

Python 3 · وNode.js (لإنتاج PDF عبر Playwright/Chromium) · وBun 1.3+ لواجهة TUI وحده. جميع الخطوط مضمّنةٌ محليًا؛ ولا يُستخدَم أي CDN في البناء أو الإخراج.

## الترخيص

رخصة MIT — انظر [LICENSE](LICENSE). والإصدارات موثّقةٌ في [CHANGELOG.md](CHANGELOG.md) بوسوم `vX.Y.Z` مطابقةٍ لملف `VERSION` في الجذر.

</div>
