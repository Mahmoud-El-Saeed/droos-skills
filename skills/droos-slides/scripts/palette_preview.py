#!/usr/bin/env python3
"""G3 previews: palettes × styles matrix + a flip-through gallery.

The design-lock question is two independent choices, so the preview is a
matrix, not three colour swaps on one layout:

  palettes.json: {"palettes": [3 candidates], "styles": [3 candidates]}
  (a bare palette list still works — default styles kick in)

For every palette × style combination this writes a small standalone
deck (cover + content slide, real lock fonts embedded, tokens applied)
reusing the exact template/base CSS of the HTML route — so each preview
IS the style that would ship. A gallery.html then references all
combinations like a photo gallery with INDEPENDENT palette and style
selectors (pick any colour with any layout, preview updates live),
thumbnails for every combination, arrows/keyboard, and a choose button;
served by serve_previews.py the choice POSTs back as
{palette, style, ...} into choice.json. Link first, then the chat
question decides — the gallery choice is only a pre-selection shortcut.

Usage:
  palette_preview.py --deck DIR --palettes palettes.json --title "..."
      [--styles styles.json] [--subtitle "..."] [--lang ar|en]
      [--badge "..."] [--kicker "..."] [--sample-title "..."]
      [--out previews/palettes]

Palette entry: {"name", "recommend", "why", "tokens": {...}, "fonts": {...}}
Style entry — THREE forms, in preference order:
  1. Agent-authored (preferred): {"id", "name", "why",
     "coverHtml": "<section class='slide'>…</section>",
     "contentHtml": "…", "css": "…"} — the agent designs the preview
     itself from the dealt material + draw fingerprint + real topic
     content. Placeholders: {{TITLE}} {{SUBTITLE}} {{BADGE}} {{KICKER}}
     {{SAMPLE_TITLE}} {{ROWS}} {{VALUE}} {{LABEL}} {{TEXT}} (first sample).
     CSS vars (--paper, --accent, --font-display…) and viewport-base
     classes (head-<system>, points-<variant>, slide, badge…) are live.
  2. Fingerprint fields: {"id", "name", "why", "cover":
     "bleed|split|poster|index|stat-led|quote-led", "heading":
     "top-clean|top-rule|centered|statement-large|compact", "body":
     "dots|numbered|ruled|cards|marginalia|statement", "divider":
     "rule|hairline|negative-space|bleed-block|double-rule"} — generated
     from the draw; previews then match what the builders ship.
  3. Legacy built-in id: "editorial|bold-split|soft-cards" (deprecated
     fixed skeletons; kept so old palettes.json files still render).
Derive palette candidates first with check_contrast.py --derive.
"""
import argparse
import html as H
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_html import font_faces_css, sanitize_html, theme_css, SKILL  # noqa: E402

TOKEN_ORDER = ["paper", "surface", "ink", "accent", "accentInk", "accentOn", "line"]


def esc(s):
    return H.escape(str(s or ""), quote=True)


def slugify(s):
    s = re.sub(r"[^a-z0-9]+", "-", str(s).lower()).strip("-")
    return s[:50] or "palette"


# ---------------------------------------------------------------------------
# Style skeletons: each returns (cover_html, content_html) + extra CSS.
# All three use the SAME tokens/fonts — the layout/motif is what differs.
# ---------------------------------------------------------------------------

def _editorial(args, sample):
    cover = f"""<section class="slide" data-layout="preview-cover" data-slide-id="p-cover">
  <div class="cover-in" style="background:var(--ink)">
    <div class="badge reveal d1">{esc(args.badge)}</div>
    <h1 class="reveal d2">{sanitize_html(args.title)}</h1>
    <p class="cover-sub reveal d3">{sanitize_html(args.subtitle)}</p>
  </div>
</section>"""
    cards = "".join(
        f'<div class="stat reveal d{min(2+i,5)}"><div class="num">{esc(v)}</div>'
        f"<h3>{esc(label)}</h3><p>{esc(text)}</p></div>"
        for i, (v, label, text) in enumerate(sample))
    content = f"""<section class="slide" data-layout="preview-content" data-slide-id="p-content">
  <div class="head">
    <div class="kicker reveal d1">{esc(args.kicker)}</div>
    <h2 class="reveal d2">{esc(args.sample_title)}</h2>
    <div class="rule reveal d3"></div>
  </div>
  <div class="stats">{cards}</div>
</section>"""
    return cover, content, ""


_BOLD_CSS = """
.pv-bold-cover{display:grid;grid-template-columns:1.08fr .92fr;height:100%}
.pv-bold-side{background:var(--ink);color:#fff;padding:110px 90px;display:flex;flex-direction:column;justify-content:center}
.pv-bold-side .badge{align-self:flex-start}
.pv-bold-side h1{font-family:var(--font-display);font-size:92px;line-height:1.22;font-weight:700;color:#fff;margin-top:8px}
.pv-bold-side p{font-size:32px;line-height:1.7;color:#fff;margin-top:26px;opacity:.92}
.pv-bold-block{background:var(--accent);color:var(--accent-on);display:flex;flex-direction:column;align-items:center;justify-content:center;text-align:center;padding:80px;gap:10px}
.pv-bold-big{font-family:var(--font-display);font-size:170px;line-height:1;font-weight:700;width:340px;height:340px;border:8px solid var(--accent-on);border-radius:50%;display:flex;align-items:center;justify-content:center}
.pv-bold-block .lbl{font-size:36px;font-weight:700}
.pv-bold-content{display:grid;grid-template-columns:.85fr 1.15fr;gap:70px;padding:90px 110px;height:100%}
.pv-bold-aside{background:var(--ink);border-radius:28px;padding:64px 56px;color:var(--paper);display:flex;flex-direction:column;justify-content:center}
.pv-bold-aside .kicker{color:var(--accent)}
.pv-bold-aside h2{font-family:var(--font-display);font-size:64px;line-height:1.35;color:#fff;margin-top:14px}
.pv-bold-aside .rule{width:150px;height:8px;border-radius:99px;background:var(--accent);margin-top:26px}
.pv-bold-aside p{font-size:27px;line-height:1.8;color:var(--paper);margin-top:26px}
.pv-bold-rows{display:flex;flex-direction:column;justify-content:center}
.pv-bold-row{display:flex;gap:28px;padding:30px 6px;border-bottom:1px solid var(--line);align-items:flex-start}
.pv-bold-row:last-child{border-bottom:0}
.pv-bold-num{font-family:var(--font-display);font-size:54px;font-weight:700;color:var(--accent-ink);min-width:96px;text-align:center;line-height:1.1}
.pv-bold-row h3{font-size:34px;color:var(--ink)}
.pv-bold-row p{font-size:26px;line-height:1.75;color:var(--ink2);margin-top:6px}
"""


def _bold_split(args, sample):
    cover = f"""<section class="slide" data-layout="preview-cover" data-slide-id="p-cover">
  <div class="pv-bold-cover">
    <div class="pv-bold-side">
      <div class="badge reveal d1">{esc(args.badge)}</div>
      <h1 class="reveal d2">{sanitize_html(args.title)}</h1>
      <p class="reveal d3">{sanitize_html(args.subtitle)}</p>
    </div>
    <div class="pv-bold-block reveal d3">
      <div class="pv-bold-big">{esc(sample[0][0])}</div>
      <div class="lbl">{esc(sample[0][1])}</div>
    </div>
  </div>
</section>"""
    rows = "".join(
        f'<div class="pv-bold-row reveal d{min(2+i,5)}"><div class="pv-bold-num">{esc(v)}</div>'
        f"<div><h3>{esc(label)}</h3><p>{esc(text)}</p></div></div>"
        for i, (v, label, text) in enumerate(sample))
    content = f"""<section class="slide" data-layout="preview-content" data-slide-id="p-content">
  <div class="pv-bold-content">
    <aside class="pv-bold-aside">
      <div class="kicker reveal d1">{esc(args.kicker)}</div>
      <h2 class="reveal d2">{esc(args.sample_title)}</h2>
      <div class="rule reveal d3"></div>
      <p class="reveal d4">{sanitize_html(args.subtitle)}</p>
    </aside>
    <div class="pv-bold-rows">{rows}</div>
  </div>
</section>"""
    return cover, content, _BOLD_CSS


_SOFT_CSS = """
.pv-soft-cover{height:100%;display:flex;align-items:center;justify-content:center;padding:90px 170px}
.pv-soft-card{background:var(--surface);border:1px solid var(--line);border-radius:36px;box-shadow:0 24px 60px rgba(0,0,0,.10);padding:84px 96px;text-align:center;max-width:1300px}
.pv-soft-card .badge{align-self:center}
.pv-soft-card h1{font-family:var(--font-display);font-size:100px;line-height:1.25;font-weight:700;color:var(--ink);margin-top:30px}
.pv-soft-card p{font-size:33px;line-height:1.75;color:var(--ink2);margin-top:24px}
.pv-soft-head{text-align:center}
.pv-soft-head .rule{margin-inline:auto}
"""


def _soft_cards(args, sample):
    cover = f"""<section class="slide" data-layout="preview-cover" data-slide-id="p-cover">
  <div class="pv-soft-cover">
    <div class="pv-soft-card">
      <div class="badge reveal d1">{esc(args.badge)}</div>
      <h1 class="reveal d2">{sanitize_html(args.title)}</h1>
      <p class="reveal d3">{sanitize_html(args.subtitle)}</p>
    </div>
  </div>
</section>"""
    rows = "".join(
        f'<div class="row reveal d{min(2+i,5)}"><span class="n">{esc(v)}</span>'
        f'<span class="t">{esc(label)}</span><span class="s">{esc(text)}</span></div>'
        for i, (v, label, text) in enumerate(sample))
    content = f"""<section class="slide" data-layout="preview-content" data-slide-id="p-content">
  <div class="head pv-soft-head">
    <div class="kicker reveal d1">{esc(args.kicker)}</div>
    <h2 class="reveal d2">{esc(args.sample_title)}</h2>
    <div class="rule reveal d3"></div>
  </div>
  <div class="agenda">{rows}</div>
</section>"""
    return cover, content, _SOFT_CSS


STYLE_BUILDERS = {"editorial": _editorial, "bold-split": _bold_split, "soft-cards": _soft_cards}

# ---------------------------------------------------------------------------
# Fingerprint-driven previews + agent-authored custom skeletons.
# The preview must show the DEALT structure (cover posture x heading
# system x body variant), not one of three fixed skeletons recoloured.
# ---------------------------------------------------------------------------

FP_COVERS = ["bleed", "split", "poster", "index", "stat-led", "quote-led"]
FP_HEADINGS = ["top-clean", "top-rule", "centered", "statement-large", "compact"]
FP_BODIES = ["dots", "numbered", "ruled", "cards", "marginalia", "statement"]
FP_DIVIDERS = ["rule", "hairline", "negative-space", "bleed-block", "double-rule"]

_FP_CSS = """
.pv-bleed{height:100%;background:var(--ink);color:var(--paper);display:flex;flex-direction:column;justify-content:space-between;padding:90px 110px;position:relative}
.pv-bleed::after{content:"";position:absolute;inset-inline-end:0;top:0;width:26px;height:100%;background:var(--accent)}
.pv-bleed h1{font-family:var(--font-display);font-size:118px;line-height:1.15;font-weight:700;color:#fff;max-width:1400px}
.pv-bleed p{font-size:36px;line-height:1.7;color:var(--paper);opacity:.92;max-width:1250px;margin-top:24px}
.pv-split{display:grid;grid-template-columns:1.05fr .95fr;height:100%}
.pv-split-side{background:var(--ink);color:#fff;padding:110px 90px;display:flex;flex-direction:column;justify-content:center}
.pv-split-side .badge{align-self:flex-start}
.pv-split-side h1{font-family:var(--font-display);font-size:96px;line-height:1.22;font-weight:700;color:#fff;margin-top:8px}
.pv-split-side p{font-size:33px;line-height:1.7;color:#fff;margin-top:26px;opacity:.92}
.pv-split-block{background:var(--accent);color:var(--accent-on);display:flex;flex-direction:column;align-items:center;justify-content:center;text-align:center;padding:80px;gap:10px}
.pv-split-big{font-family:var(--font-display);font-size:170px;line-height:1;font-weight:700;width:340px;height:340px;border:8px solid var(--accent-on);border-radius:50%;display:flex;align-items:center;justify-content:center}
.pv-split-block .lbl{font-size:36px;font-weight:700}
.pv-poster{height:100%;background:var(--paper);color:var(--ink);display:flex;flex-direction:column;justify-content:center;padding:90px 130px}
.pv-poster .bar{width:420px;height:20px;background:var(--accent);margin-bottom:44px}
.pv-poster h1{font-family:var(--font-display);font-size:176px;line-height:1.08;font-weight:700;color:var(--ink)}
.pv-poster p{font-size:38px;line-height:1.65;color:var(--ink2);margin-top:34px;max-width:1350px}
.pv-index{background:var(--paper);color:var(--ink);padding:90px 110px;height:100%}
.pv-index h1{font-family:var(--font-display);font-size:88px;line-height:1.2;font-weight:700;color:var(--ink)}
.pv-index p.sub{font-size:33px;color:var(--ink2);margin-top:18px}
.pv-idx-rows{margin-top:52px}
.pv-idx-row{display:flex;gap:36px;align-items:baseline;padding:24px 0;border-bottom:1px solid var(--line)}
.pv-idx-n{font-family:var(--font-display);font-size:62px;font-weight:700;color:var(--accent-ink);min-width:130px}
.pv-idx-row h3{font-size:36px;color:var(--ink)}
.pv-idx-row p{font-size:26px;line-height:1.7;color:var(--ink2);margin-top:4px}
.pv-stat{height:100%;display:flex;flex-direction:column;align-items:center;justify-content:center;text-align:center;padding:80px;background:var(--paper)}
.pv-stat .big{font-family:var(--font-display);font-size:300px;line-height:1;color:var(--accent-ink);font-weight:700}
.pv-stat .blbl{font-size:34px;font-weight:700;color:var(--ink);margin-top:10px}
.pv-stat h1{font-family:var(--font-display);font-size:72px;line-height:1.3;color:var(--ink);margin-top:26px}
.pv-stat p{font-size:34px;line-height:1.7;color:var(--ink2);margin-top:16px;max-width:1300px}
.pv-quote{height:100%;display:flex;flex-direction:column;align-items:center;justify-content:center;text-align:center;padding:0 260px;background:var(--ink);color:var(--paper)}
.pv-quote .qm{font-family:var(--font-display);font-size:190px;line-height:.6;color:var(--accent)}
.pv-quote h1{font-family:var(--font-display);font-size:88px;line-height:1.4;color:#fff;margin-top:34px}
.pv-quote p{font-size:30px;line-height:1.7;color:var(--paper);opacity:.88;margin-top:28px}
.pv-stmt{padding:52px 110px 0}
.pv-stmt .big{font-family:var(--font-display);font-size:92px;line-height:1.3;font-weight:700;color:var(--ink)}
.pv-stmt .big b{color:var(--accent-ink)}
.pv-stmt p{font-size:32px;line-height:1.75;color:var(--ink2);margin-top:18px;max-width:1450px}
.pv-div-hairline .head{border-bottom:1px solid var(--line);padding-bottom:26px}
.pv-div-double .head{border-bottom:6px double var(--accent);padding-bottom:26px}
.pv-div-bleed .head{background:var(--ink);color:var(--paper);padding-bottom:44px}
.pv-div-bleed .head h2{color:#fff}
.pv-div-bleed .head .kicker{color:var(--accent)}
"""


def _fp_rows(args, sample, body):
    if body == "statement":
        _, l0, t0 = sample[0]
        rest = "".join(f"<li><b>{esc(lbl)}</b> {esc(txt)}</li>" for _, lbl, txt in sample[1:])
        return (f'<div class="pv-stmt reveal d2"><div class="big">{esc(l0)}</div>'
                f'<p class="reveal d3">{esc(t0)}</p></div>'
                f'<div class="points points-ruled reveal d4"><ul>{rest}</ul></div>')
    lis = "".join(f'<li class="reveal d{min(2+i,5)}"><b>{esc(label)}</b> {esc(text)}</li>'
                  for i, (_, label, text) in enumerate(sample))
    return f'<div class="points points-{body}"><ul>{lis}</ul></div>'


def _fp_cover(args, sample, cover):
    badge = f'<div class="badge reveal d1">{esc(args.badge)}</div>' if args.badge else ""
    title = sanitize_html(args.title)
    sub = sanitize_html(args.subtitle)
    v0, l0, _ = sample[0]
    if cover == "poster":
        inner = f'<div class="bar reveal d1"></div><h1 class="reveal d2">{title}</h1><p class="reveal d3">{sub}</p>'
        return f'<div class="pv-poster">{inner}</div>'
    if cover == "index":
        rows = "".join(
            f'<div class="pv-idx-row reveal d{min(2+i,5)}"><div class="pv-idx-n">{esc(v)}</div>'
            f"<div><h3>{esc(lbl)}</h3><p>{esc(txt)}</p></div></div>"
            for i, (v, lbl, txt) in enumerate(sample))
        return (f'<div class="pv-index">{badge}<h1 class="reveal d2">{title}</h1>'
                f'<p class="sub reveal d3">{sub}</p><div class="pv-idx-rows">{rows}</div></div>')
    if cover == "stat-led":
        return (f'<div class="pv-stat"><div class="big reveal d1">{esc(v0)}</div>'
                f'<div class="blbl reveal d2">{esc(l0)}</div>'
                f'<h1 class="reveal d3">{title}</h1><p class="reveal d4">{sub}</p></div>')
    if cover == "quote-led":
        return (f'<div class="pv-quote"><div class="qm reveal d1">”</div>'
                f'<h1 class="reveal d2">{title}</h1><p class="reveal d3">{sub}</p></div>')
    if cover == "split":
        return (f'<div class="pv-split"><div class="pv-split-side">{badge}'
                f'<h1 class="reveal d2">{title}</h1><p class="reveal d3">{sub}</p></div>'
                f'<div class="pv-split-block reveal d3"><div class="pv-split-big">{esc(v0)}</div>'
                f'<div class="lbl">{esc(l0)}</div></div></div>')
    # bleed (default)
    return (f'<div class="pv-bleed"><div>{badge}</div>'
            f'<div><h1 class="reveal d2">{title}</h1><p class="reveal d3">{sub}</p></div></div>')


def _fingerprint_preview(args, sample, style):
    cover = style.get("cover", "bleed")
    heading = style.get("heading", "top-clean")
    body = style.get("body", "dots")
    divider = style.get("divider", "rule")
    cover_html = (f'<section class="slide" data-layout="preview-cover" data-cover="{cover}" data-slide-id="p-cover">'
                  f'{_fp_cover(args, sample, cover)}</section>')
    content_html = (
        f'<section class="slide pv-div-{divider}" data-layout="preview-content" '
        f'data-head="{heading}" data-body="{body}" data-divider="{divider}" data-slide-id="p-content">'
        f'<div class="head head-{heading}">'
        f'<div class="kicker reveal d1">{esc(args.kicker)}</div>'
        f'<h2 class="reveal d2">{esc(args.sample_title)}</h2>'
        f'<div class="rule reveal d3"></div></div>'
        f'{_fp_rows(args, sample, body)}</section>')
    return cover_html, content_html, _FP_CSS


def _strip_scripts(html_text):
    return re.sub(r"<script\b[^>]*>.*?</script>", "", str(html_text or ""),
                  flags=re.S | re.I)


def _custom_preview(args, sample, style):
    rows_html = _fp_rows(args, sample, style.get("body", "dots"))
    v0, l0, t0 = sample[0]
    subs = {"{{TITLE}}": sanitize_html(args.title),
            "{{SUBTITLE}}": sanitize_html(args.subtitle),
            "{{BADGE}}": esc(args.badge), "{{KICKER}}": esc(args.kicker),
            "{{SAMPLE_TITLE}}": esc(args.sample_title), "{{ROWS}}": rows_html,
            "{{VALUE}}": esc(v0), "{{LABEL}}": esc(l0), "{{TEXT}}": esc(t0)}

    def fill(tpl, kind):
        out = _strip_scripts(tpl)
        for k, v in subs.items():
            out = out.replace(k, v)
        if "<section" not in out:
            out = (f'<section class="slide" data-layout="preview-{kind}" '
                   f'data-slide-id="p-{kind}">{out}</section>')
        return out

    css = _strip_scripts(style.get("css", "")).replace("</style>", "")
    return (fill(style.get("coverHtml", ""), "cover"),
            fill(style.get("contentHtml", ""), "content"), css)


FP_KEYS = ("cover", "heading", "body", "divider")


def style_kind(s):
    if isinstance(s, dict) and (s.get("coverHtml") or s.get("contentHtml")):
        return "custom"
    if isinstance(s, dict) and any(k in s for k in FP_KEYS):
        return "fingerprint"
    if isinstance(s, dict) and s.get("id") in STYLE_BUILDERS:
        return "legacy"
    return None


def default_styles(lang):
    # Fallback fingerprint combos — varied covers/headings/bodies, NOT the
    # legacy fixed trio. Agents should pass draw-derived styles (or
    # agent-authored coverHtml/contentHtml) instead of relying on this.
    if lang == "ar":
        return [
            {"id": "fp-poster-ruled", "cover": "poster", "heading": "statement-large",
             "body": "ruled", "divider": "bleed-block", "name": "ملصق بياني", "recommend": True,
             "why": "غلاف ملصق بعنوان ضخم وشريط لون سميك، ومحتوى بعناوين كبيرة وصفوف مخطوطة"},
            {"id": "fp-index-numbered", "cover": "index", "heading": "compact",
             "body": "numbered", "divider": "hairline", "name": "فهرس مضغوط", "recommend": False,
             "why": "الغلاف فهرس مرقّم، وهيدر مضغوط في سطر واحد، ونقاط مرقّمة بأرقام كبيرة"},
            {"id": "fp-bleed-marginalia", "cover": "bleed", "heading": "top-clean",
             "body": "marginalia", "divider": "negative-space", "name": "معرض هادئ", "recommend": False,
             "why": "غلاف داكن بعنوان في الأسفل، وهوامش جانبية ملونة للنقاط — رحلة بصرية هادئة"},
        ]
    return [
        {"id": "fp-poster-ruled", "cover": "poster", "heading": "statement-large",
         "body": "ruled", "divider": "bleed-block", "name": "Poster statement", "recommend": True,
         "why": "Poster cover with huge title + thick accent bar; large heads, ruled rows"},
        {"id": "fp-index-numbered", "cover": "index", "heading": "compact",
         "body": "numbered", "divider": "hairline", "name": "Compact index", "recommend": False,
         "why": "Cover is a numbered index; one-line compact heads; big numbered points"},
        {"id": "fp-bleed-clean", "cover": "bleed", "heading": "top-clean",
         "body": "marginalia", "divider": "negative-space", "name": "Quiet bleed", "recommend": False,
         "why": "Dark bleed cover, title anchored low; marginalia points with edge bars"},
    ]


def build_combo_file(pal, style, args, sample, template):
    tokens = {k: (v if str(v).startswith("#") else "#" + str(v))
              for k, v in pal["tokens"].items()}
    fonts = pal.get("fonts") or args.fonts
    kind = style_kind(style)
    if kind == "custom":
        cover, content, extra_css = _custom_preview(args, sample, style)
    elif kind == "fingerprint":
        cover, content, extra_css = _fingerprint_preview(args, sample, style)
    elif kind == "legacy":
        cover, content, extra_css = STYLE_BUILDERS[style["id"]](args, sample)
    else:
        raise ValueError(f"unknown style {style.get('id')!r}: use coverHtml/contentHtml, "
                         f"fingerprint fields {FP_KEYS}, or legacy ids {sorted(STYLE_BUILDERS)}")
    base_css = (SKILL / "assets" / "viewport-base.css").read_text(encoding="utf-8")
    return (template
            .replace("{{LANG}}", args.lang)
            .replace("{{DIR}}", "rtl" if args.lang == "ar" else "ltr")
            .replace("{{TITLE}}", esc(args.title_text))
            .replace("{{FONTS_CSS}}", font_faces_css([fonts.get("display"), fonts.get("body")]))
            .replace("{{THEME_CSS}}", theme_css(tokens, fonts))
            .replace("{{BASE_CSS}}", base_css + "\n" + extra_css)
            .replace("{{SLIDES}}", cover + "\n" + content)
            .replace("<body>", '<body class="exporting">'))


# ---------------------------------------------------------------------------
# Gallery page (palette selector × style selector + stage + thumbnails)
# ---------------------------------------------------------------------------

GALLERY_TEMPLATE = """<!DOCTYPE html>
<html lang="__LANG__" dir="__DIR__">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>__TITLE__</title>
<style>
*{margin:0;padding:0;box-sizing:border-box}
body{font-family:Tahoma,Arial,sans-serif;background:#101512;color:#e8e4d8;min-height:100vh;padding:22px 18px 40px}
header{max-width:1180px;margin:0 auto 16px;text-align:center}
h1{font-size:26px;margin-bottom:6px}
.hint{opacity:.78;font-size:15px;line-height:1.8;max-width:900px;margin:0 auto}
.pick-label{max-width:1180px;margin:18px auto 8px;font-size:15px;font-weight:bold;opacity:.9}
.pick-label .count{opacity:.6;font-weight:normal}
.selectors{max-width:1180px;margin:0 auto;display:grid;gap:12px}
.sel-row{display:grid;gap:12px}
.sel-row.cols3{grid-template-columns:repeat(3,1fr)}
.selbtn{background:#1a211c;border:3px solid transparent;border-radius:14px;padding:14px 16px;cursor:pointer;text-align:start;color:#e8e4d8;font-family:inherit}
.selbtn:hover{border-color:#3d4a41}
.selbtn.on{border-color:#f2b234}
.selbtn .sname{font-size:17px;font-weight:bold;display:block}
.selbtn .swhy{opacity:.72;font-size:13px;line-height:1.65;display:block;margin-top:4px}
.rec{display:inline-block;background:#f2b234;color:#14201a;border-radius:999px;padding:1px 10px;font-size:12px;margin-inline-start:8px;vertical-align:middle;font-weight:bold}
.swstrip{display:flex;gap:5px;margin-top:10px}
.swstrip i{flex:1;height:20px;border-radius:5px;border:1px solid rgba(255,255,255,.3)}
.stage-wrap{position:relative;max-width:1180px;margin:18px auto 0}
.stage{position:relative;width:100%;aspect-ratio:16/9;background:#000;border-radius:14px;overflow:hidden;box-shadow:0 20px 60px rgba(0,0,0,.5)}
.stage iframe{position:absolute;inset:0;width:100%;height:100%;border:0}
.navbtn{position:absolute;top:50%;transform:translateY(-50%);width:52px;height:52px;border-radius:50%;border:0;background:rgba(20,26,22,.82);color:#fff;font-size:26px;cursor:pointer;z-index:3}
.navbtn:hover{background:rgba(20,26,22,1)}
#prevBtn{inset-inline-start:12px} #nextBtn{inset-inline-end:12px}
.meta{max-width:1180px;margin:16px auto 0;text-align:center}
.combo-name{font-size:24px;font-weight:bold}
.meta .why{opacity:.8;margin-top:3px;font-size:14px}
.viewtoggle{display:flex;gap:8px;justify-content:center;margin-top:12px}
.vtbtn{background:#232b25;color:#e8e4d8;border:2px solid transparent;border-radius:999px;padding:8px 22px;font-size:15px;cursor:pointer;font-family:inherit}
.vtbtn.on{background:#f2b234;color:#14201a;font-weight:bold}
.choose{margin-top:16px;background:#f2b234;color:#14201a;border:0;border-radius:999px;padding:12px 34px;font-size:18px;font-weight:bold;cursor:pointer;font-family:inherit}
.choose:hover{filter:brightness(1.07)}
.thumbs{max-width:1180px;margin:22px auto 0;display:grid;grid-template-columns:repeat(3,1fr);gap:16px}
.thumb{cursor:pointer;border-radius:10px;overflow:hidden;border:3px solid transparent;background:#000}
.thumb.on{border-color:#f2b234}
.thumb .frame{width:100%;aspect-ratio:16/9;overflow:hidden;position:relative}
.thumb iframe{position:absolute;top:0;left:0;width:1920px;height:1080px;border:0;pointer-events:none;transform:scale(.197);transform-origin:0 0}
.thumb .tname{text-align:center;padding:7px 6px;font-size:13px;background:#1a211c;line-height:1.5}
#banner{display:none;max-width:1180px;margin:16px auto 0;background:#175c43;color:#eafff5;border-radius:12px;padding:14px 20px;text-align:center;font-size:17px;line-height:1.7}
@media (max-width:820px){.sel-row.cols3,.thumbs{grid-template-columns:1fr}}
</style>
</head>
<body>
<header>
  <h1>__HEADING__</h1>
  <p class="hint">__HINT__</p>
</header>
<div id="banner"></div>
<div class="pick-label">__PAL_LBL__ <span class="count">(__PAL_COUNT__)</span></div>
<div class="selectors"><div class="sel-row cols3" id="palBtns"></div></div>
<div class="pick-label">__STY_LBL__ <span class="count">(__STY_COUNT__)</span></div>
<div class="selectors"><div class="sel-row cols3" id="styBtns"></div></div>
<div class="stage-wrap">
  <div class="stage">
    <iframe id="stageFrame" title="palette x style preview"></iframe>
    <button class="navbtn" id="prevBtn" aria-label="previous">&#8249;</button>
    <button class="navbtn" id="nextBtn" aria-label="next">&#8250;</button>
  </div>
</div>
<div class="viewtoggle">
  <button class="vtbtn on" id="viewCoverBtn">__VIEW_COVER__</button>
  <button class="vtbtn" id="viewContentBtn">__VIEW_CONTENT__</button>
</div>
<div class="meta">
  <div class="combo-name" id="comboName"></div>
  <div class="why" id="comboWhy"></div>
  <button class="choose" id="chooseBtn">&#10003; __CHOOSE__</button>
</div>
<div class="thumbs" id="thumbs"></div>
<script>
var PALETTES=__PALETTES_JSON__;
var STYLES=__STYLES_JSON__;
var COMBOS=__COMBOS_JSON__;
var DEFAULT_P=__DEFAULT_P__; var DEFAULT_S=__DEFAULT_S__;
var RTL=__RTL__;
var L=__LABELS_JSON__;
var pi=DEFAULT_P, si=DEFAULT_S, view=0;
var frame=document.getElementById('stageFrame');
function applyView(){try{var w=frame.contentWindow; if(w&&w.__go) w.__go(view);}catch(e){}}
frame.addEventListener('load',applyView);
function setView(v){view=v;
  document.getElementById('viewCoverBtn').className='vtbtn'+(v===0?' on':'');
  document.getElementById('viewContentBtn').className='vtbtn'+(v===1?' on':'');
  applyView();}
document.getElementById('viewCoverBtn').onclick=function(){setView(0);};
document.getElementById('viewContentBtn').onclick=function(){setView(1);};
function comboFile(p,s){return COMBOS[p*STYLES.length+s].file;}
function swatchStrip(tokens){
  var h='<div class="swstrip">';
  Object.keys(tokens).forEach(function(k){var v=tokens[k]; if(!v)return;
    var hex=v.charAt(0)==='#'?v:'#'+v;
    h+='<i style="background:'+hex+'" title="'+k+' '+hex+'"></i>';});
  return h+'</div>';
}
function buildSelectors(){
  var pb=document.getElementById('palBtns'); pb.innerHTML='';
  PALETTES.forEach(function(p,i){
    var b=document.createElement('button'); b.className='selbtn pal-btn'; b.setAttribute('data-p',i);
    b.innerHTML='<span class="sname">'+p.name+(p.recommend?'<span class="rec">'+L.recommended+'</span>':'')+'</span>'
      +'<span class="swhy">'+(p.why||'')+'</span>'+swatchStrip(p.tokens);
    b.onclick=function(){show(i,si);}; pb.appendChild(b);
  });
  var sb=document.getElementById('styBtns'); sb.innerHTML='';
  STYLES.forEach(function(s,i){
    var b=document.createElement('button'); b.className='selbtn style-btn'; b.setAttribute('data-s',i);
    b.innerHTML='<span class="sname">'+s.name+(s.recommend?'<span class="rec">'+L.recommended+'</span>':'')+'</span>'
      +'<span class="swhy">'+(s.why||'')+'</span>';
    b.onclick=function(){show(pi,i);}; sb.appendChild(b);
  });
}
function show(p,s){
  pi=((p%PALETTES.length)+PALETTES.length)%PALETTES.length;
  si=((s%STYLES.length)+STYLES.length)%STYLES.length;
  var pal=PALETTES[pi], sty=STYLES[si];
  frame.src=comboFile(pi,si);
  document.getElementById('comboName').textContent=pal.name+'  ×  '+sty.name;
  document.getElementById('comboWhy').textContent=(pal.why?pal.name+': '+pal.why+' — ':'')+(sty.why||'');
  Array.prototype.forEach.call(document.querySelectorAll('.pal-btn'),function(b,i){b.className='selbtn pal-btn'+(i===pi?' on':'');});
  Array.prototype.forEach.call(document.querySelectorAll('.style-btn'),function(b,i){b.className='selbtn style-btn'+(i===si?' on':'');});
  var flat=pi*STYLES.length+si;
  Array.prototype.forEach.call(document.querySelectorAll('.thumb'),function(t,i){t.className='thumb'+(i===flat?' on':'');});
  try{history.replaceState(null,'','#p='+pi+'&s='+si);}catch(e){}
}
function step(d){var flat=pi*STYLES.length+si+d; var total=PALETTES.length*STYLES.length;
  flat=((flat%total)+total)%total; show(Math.floor(flat/STYLES.length), flat%STYLES.length);}
document.getElementById('prevBtn').onclick=function(){step(RTL?1:-1);};
document.getElementById('nextBtn').onclick=function(){step(RTL?-1:1);};
addEventListener('keydown',function(e){
  if(e.key==='ArrowLeft') step(RTL?1:-1);
  else if(e.key==='ArrowRight') step(RTL?-1:1);
  else if(e.key==='Home') show(DEFAULT_P,DEFAULT_S);
  else if(e.key==='End') step(-1);
});
function banner(msg){var b=document.getElementById('banner'); b.style.display='block'; b.textContent=msg;}
try{
  var m=location.hash.match(/p=(\\d+)&s=(\\d+)/);
  if(m){pi=parseInt(m[1],10)||0; si=parseInt(m[2],10)||0;}
}catch(e){}
buildSelectors();
var thumbsBox=document.getElementById('thumbs');
COMBOS.forEach(function(c){
  var t=document.createElement('div'); t.className='thumb';
  t.innerHTML='<div class="frame"><iframe src="'+c.file+'" tabindex="-1"></iframe></div><div class="tname">'+PALETTES[c.p].name+' × '+STYLES[c.s].name+'</div>';
  t.onclick=function(){show(c.p,c.s);}; thumbsBox.appendChild(t);
});
try{var saved=JSON.parse(localStorage.getItem('droos-palette-choice')||'null');
  if(saved){banner(L.chosen+': '+(saved.name||((saved.palette||'')+' × '+(saved.style||''))));}}catch(e){}
document.getElementById('chooseBtn').onclick=function(){
  var pal=PALETTES[pi], sty=STYLES[si];
  var payload={paletteIndex:pi, styleIndex:si, palette:pal.name, style:sty.name,
               styleId:sty.id, name:pal.name+' + '+sty.name, file:comboFile(pi,si)};
  try{localStorage.setItem('droos-palette-choice', JSON.stringify(payload));}catch(e){}
  fetch('choose', {method:'POST', headers:{'Content-Type':'application/json'}, body:JSON.stringify(payload)})
    .then(function(r){return r.json();})
    .then(function(){banner(L.chosen+': '+payload.name+' ✓');})
    .catch(function(){banner(L.chosen+': '+payload.name+' — '+L.say_in_chat);});
};
show(pi,si);
</script>
</body>
</html>
"""


def gallery_html(palettes, styles, combos, args):
    rtl = args.lang == "ar"
    n = len(combos)
    L = {
        "choose": "اختر هذا المزيج (بالتة + ستايل)" if rtl else "Choose this mix (palette + style)",
        "chosen": "تم اختيار" if rtl else "Chosen",
        "say_in_chat": "قول المزيج في المحادثة، أو شغّل المعاينة بسيرفر serve_previews.py عشان الاختيار يوصل تلقائياً." if rtl else "Say the mix in chat, or serve previews with serve_previews.py so the choice arrives automatically.",
        "hint": (f"جرّب أي تركيبة براحتك: اختار باليتة من فوق وستايل من تحت بشكل مستقل — المعاينة الكبيرة هتتحدث فوراً، وفيه {n} تركيبة جاهزة تحت بالصور المصغرة، وزرار «شريحة محتوى» يعرض شكل المحتوى في نفس الستايل. اختيارك الفعلي بيتم في سؤال المحادثة اللي هييجي بعد اللينك؛ زرار الاختيار هنا بيجهّز اختيارك بس." if rtl
                 else f"Mix freely: pick a palette above and a style below independently — the big preview updates instantly, all {n} combinations are thumbnailed below, and the Content button shows that style's content slide. Your actual pick happens in the chat question after this link; the choose button here only pre-selects it."),
        "palette": "الألوان / البالتة" if rtl else "Colours / palette",
        "style": "الستايل / الشكل" if rtl else "Style / layout",
        "mix": "المزيج (بالتة × ستايل)" if rtl else "The mix (palette × style)",
        "recommended": "موصى به" if rtl else "Recommended",
        "view_cover": "الغلاف" if rtl else "Cover",
        "view_content": "شريحة محتوى" if rtl else "Content slide",
    }
    pal_metas = [{"name": p.get("name", "palette"), "why": p.get("why", ""),
                  "recommend": bool(p.get("recommend")),
                  "tokens": {k: p["tokens"].get(k, "") for k in TOKEN_ORDER}} for p in palettes]
    sty_metas = [{"id": s["id"], "name": s.get("name", s["id"]), "why": s.get("why", ""),
                  "recommend": bool(s.get("recommend"))} for s in styles]
    def first_rec(items):
        return next((i for i, x in enumerate(items) if x.get("recommend")), 0)
    return (GALLERY_TEMPLATE
            .replace("__LANG__", args.lang)
            .replace("__DIR__", "rtl" if rtl else "ltr")
            .replace("__TITLE__", esc(f"{L['mix']} — {args.title_text}"))
            .replace("__HEADING__", esc(f"{L['mix']} — {args.title_text}"))
            .replace("__HINT__", esc(L["hint"]))
            .replace("__PAL_LBL__", esc(L["palette"]))
            .replace("__PAL_COUNT__", str(len(palettes)))
            .replace("__STY_LBL__", esc(L["style"]))
            .replace("__STY_COUNT__", str(len(styles)))
            .replace("__CHOOSE__", esc(L["choose"]))
            .replace("__VIEW_COVER__", esc(L["view_cover"]))
            .replace("__VIEW_CONTENT__", esc(L["view_content"]))
            .replace("__PALETTES_JSON__", json.dumps(pal_metas, ensure_ascii=False))
            .replace("__STYLES_JSON__", json.dumps(sty_metas, ensure_ascii=False))
            .replace("__COMBOS_JSON__", json.dumps(combos, ensure_ascii=False))
            .replace("__DEFAULT_P__", str(first_rec(palettes)))
            .replace("__DEFAULT_S__", str(first_rec(styles)))
            .replace("__RTL__", "true" if rtl else "false")
            .replace("__LABELS_JSON__", json.dumps(L, ensure_ascii=False)))


# ---------------------------------------------------------------------------

def load_candidates(path, styles_path):
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    styles = None
    if isinstance(data, dict):
        palettes, styles = data.get("palettes"), data.get("styles")
    else:
        palettes = data
    if styles_path:
        sdata = json.loads(Path(styles_path).read_text(encoding="utf-8"))
        styles = sdata.get("styles") if isinstance(sdata, dict) else sdata
    return palettes, styles


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--deck", required=True, help="deck folder (previews go under _droos-slides/)")
    ap.add_argument("--palettes", required=True, help="{palettes,styles}.json or a bare palette list")
    ap.add_argument("--styles", help="optional separate styles.json (overrides embedded styles)")
    ap.add_argument("--title", required=True, help="preview slide title (may contain <span class=hl>)")
    ap.add_argument("--title-text", default=None, help="plain title for gallery/HTML title (default: stripped)")
    ap.add_argument("--subtitle", default="")
    ap.add_argument("--badge", default=None)
    ap.add_argument("--kicker", default=None)
    ap.add_argument("--sample-title", default=None)
    ap.add_argument("--lang", choices=["ar", "en"], default="ar")
    ap.add_argument("--out", default="previews/palettes", help="output dir relative to _droos-slides/")
    args = ap.parse_args()

    deck = Path(args.deck).resolve()
    palettes, styles_in = load_candidates(args.palettes, args.styles)
    if not isinstance(palettes, list) or not (1 <= len(palettes) <= 5):
        print("FAIL palettes must hold 1-5 candidates")
        sys.exit(1)
    styles = styles_in if styles_in else default_styles(args.lang)
    if not isinstance(styles, list) or not (1 <= len(styles) <= 4):
        print("FAIL styles must hold 1-4 candidates")
        sys.exit(1)
    if len(palettes) * len(styles) > 20:
        print(f"FAIL {len(palettes)}x{len(styles)} = {len(palettes)*len(styles)} combos > 20 (too many previews)")
        sys.exit(1)
    for s in styles:
        if not isinstance(s, dict):
            print(f"FAIL style entry must be an object, got {s!r}")
            sys.exit(1)
        kind = style_kind(s)
        if kind is None and not any(k in s for k in FP_KEYS):
            print(f"FAIL unknown style {s.get('id')!r}: give coverHtml/contentHtml (agent-authored), "
                  f"fingerprint fields {FP_KEYS}, or a legacy id ({', '.join(sorted(STYLE_BUILDERS))})")
            sys.exit(1)
        if kind == "fingerprint":
            for key, allowed in (("cover", FP_COVERS), ("heading", FP_HEADINGS),
                                 ("body", FP_BODIES), ("divider", FP_DIVIDERS)):
                if key in s and s[key] not in allowed:
                    print(f"FAIL style {s.get('id')!r}: {key}={s[key]!r} not in {allowed}")
                    sys.exit(1)
        if not s.get("id"):
            s["id"] = slugify("fp-" + "-".join(str(s.get(k, "")) for k in FP_KEYS if s.get(k)) or "custom")
        s.setdefault("name", s["id"])
        s.setdefault("why", "")

    args.title_text = args.title_text or re.sub(r"<[^>]+>", "", args.title)
    if args.badge is None:
        args.badge = "عرض تقديمي" if args.lang == "ar" else "Presentation"
    if args.kicker is None:
        args.kicker = "المحتوى" if args.lang == "ar" else "Content"
    if args.sample_title is None:
        args.sample_title = "نقاط رئيسية" if args.lang == "ar" else "Key points"
    args.fonts = {"display": "Cairo", "body": "Tajawal"} if args.lang == "ar" \
        else {"display": "Fraunces", "body": "Lato"}

    if args.lang == "ar":
        sample = [("١", "النقطة الأولى", "نص تجريبي قصير يوضح شكل النص داخل الشريحة."),
                  ("٢", "النقطة الثانية", "نص تجريبي قصير يوضح شكل النص داخل الشريحة."),
                  ("٣", "النقطة الثالثة", "نص تجريبي قصير يوضح شكل النص داخل الشريحة.")]
    else:
        sample = [("01", "First point", "Short sample text showing body type in a slide."),
                  ("02", "Second point", "Short sample text showing body type in a slide."),
                  ("03", "Third point", "Short sample text showing body type in a slide.")]

    template = (SKILL / "assets" / "template.html").read_text(encoding="utf-8")
    out_dir = deck / "_droos-slides" / args.out
    out_dir.mkdir(parents=True, exist_ok=True)

    combos = []
    for pi, pal in enumerate(palettes):
        if "tokens" not in pal:
            print(f"FAIL palette {pal.get('name')} missing tokens")
            sys.exit(1)
        for si, style in enumerate(styles):
            fname = (f"palette-{pi+1}-{slugify(pal.get('name', 'palette'))}"
                     f"__style-{si+1}-{slugify(style['id'])}.html")
            (out_dir / fname).write_text(
                build_combo_file(pal, style, args, sample, template), encoding="utf-8")
            combos.append({"p": pi, "s": si, "palette": pal.get("name"),
                           "style": style.get("name", style["id"]), "styleId": style["id"],
                           "file": fname})
            print(f"OK {fname} ({pal.get('name')} + {style.get('name', style['id'])})")

    (out_dir / "gallery.html").write_text(
        gallery_html(palettes, styles, combos, args), encoding="utf-8")
    manifest = {
        "version": 2,
        "palettes": [{"index": i, "name": p.get("name"), "recommend": bool(p.get("recommend")),
                      "why": p.get("why", ""), "tokens": p.get("tokens"),
                      "fonts": p.get("fonts")} for i, p in enumerate(palettes)],
        "styles": [{"index": i, "id": s["id"], "name": s.get("name"),
                    "recommend": bool(s.get("recommend")), "why": s.get("why", ""),
                    "kind": style_kind(s),
                    **{k: s[k] for k in FP_KEYS if k in s}}
                   for i, s in enumerate(styles)],
        "combos": combos,
        "gallery": "gallery.html",
    }
    (out_dir / "palettes.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"OK gallery.html -> {out_dir / 'gallery.html'} ({len(combos)} combos)")
    print("serve with: python3 scripts/serve_previews.py " + str(out_dir) + " --detach")


if __name__ == "__main__":
    main()
