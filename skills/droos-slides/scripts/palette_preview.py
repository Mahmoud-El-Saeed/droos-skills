#!/usr/bin/env python3
"""G3 palette previews: one HTML file per candidate palette + a gallery.

For each candidate palette this writes a small standalone deck (cover +
content sample slide, real lock fonts embedded, tokens applied) reusing
the exact template/base CSS of the HTML route — so what the user flips
through IS the style that will ship. A gallery.html then references the
three files like a photo gallery (arrows, dots, thumbnails, swatches,
keyboard) and lets the user pick one; served by serve_previews.py the
"choose" button POSTs the decision back (choice.json).

Usage:
  palette_preview.py --deck DIR --palettes palettes.json --title "..."
      [--subtitle "..."] [--lang ar|en] [--badge "..."] [--kicker "..."]
      [--sample-title "..."] [--out previews/palettes]

palettes.json: [{"name": "...", "recommend": true, "why": "...",
                 "tokens": {"paper": "#...", ...},
                 "fonts": {"display": "Cairo", "body": "Tajawal"}}]
Derive candidates first with check_contrast.py --derive.
"""
import argparse
import html as H
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_html import font_faces_css, theme_css, SKILL  # noqa: E402

TOKEN_ORDER = ["paper", "surface", "ink", "accent", "accentInk", "accentOn", "line"]


def esc(s):
    return H.escape(str(s or ""), quote=True)


def slugify(s):
    s = re.sub(r"[^a-z0-9]+", "-", str(s).lower()).strip("-")
    return s[:50] or "palette"


def cover_slide(pal, args):
    return f"""<section class="slide" data-layout="preview-cover" data-slide-id="p-cover">
  <div class="cover-in" style="background:var(--ink)">
    <div class="badge reveal d1">{esc(args.badge)}</div>
    <h1 class="reveal d2">{args.title}</h1>
    <p class="cover-sub reveal d3">{esc(args.subtitle)}</p>
  </div>
</section>"""


def content_slide(pal, args, sample):
    cards = []
    for i, (value, label, text) in enumerate(sample):
        cards.append(f"""<div class="stat reveal d{min(2+i,5)}"><div class="num">{esc(value)}</div><h3>{esc(label)}</h3><p>{esc(text)}</p></div>""")
    return f"""<section class="slide" data-layout="preview-content" data-slide-id="p-content">
  <div class="head">
    <div class="kicker reveal d1">{esc(args.kicker)}</div>
    <h2 class="reveal d2">{esc(args.sample_title)}</h2>
    <div class="rule reveal d3"></div>
  </div>
  <div class="stats">{''.join(cards)}</div>
</section>"""


def build_palette_file(pal, args, sample, template):
    tokens = {k: (v if str(v).startswith("#") else "#" + str(v))
              for k, v in pal["tokens"].items()}
    fonts = pal.get("fonts") or args.fonts
    slides = cover_slide(pal, args) + "\n" + content_slide(pal, args, sample)
    html = (template
            .replace("{{LANG}}", args.lang)
            .replace("{{DIR}}", "rtl" if args.lang == "ar" else "ltr")
            .replace("{{TITLE}}", esc(args.title_text))
            .replace("{{FONTS_CSS}}", font_faces_css([fonts.get("display"), fonts.get("body")]))
            .replace("{{THEME_CSS}}", theme_css(tokens, fonts))
            .replace("{{BASE_CSS}}", (SKILL / "assets" / "viewport-base.css").read_text(encoding="utf-8"))
            .replace("{{SLIDES}}", slides)
            .replace("<body>", '<body class="exporting">'))
    return html


def gallery_html(palettes, args, files):
    rtl = args.lang == "ar"
    metas = []
    for pal, f in zip(palettes, files):
        metas.append({
            "name": pal.get("name", "palette"),
            "file": f,
            "why": pal.get("why", ""),
            "recommend": bool(pal.get("recommend")),
            "tokens": {k: pal["tokens"].get(k, "") for k in TOKEN_ORDER},
        })
    metas_json = json.dumps(metas, ensure_ascii=False)
    L = {
        "choose": "اختر هذه البالت" if rtl else "Choose this palette",
        "chosen": "تم اختيار" if rtl else "Chosen",
        "say_in_chat": "قول الاسم في المحادثة، أو شغّل المعاينة بسيرفر serve_previews.py عشان الاختيار يوصل تلقائياً." if rtl else "Say the name in chat, or serve previews with serve_previews.py so the choice arrives automatically.",
        "hint": "قلّب بالأسهم أو النقاط أو الصور المصغرة عشان تشوف كل باليتة. اختيارك الفعلي بيتم في سؤال المحادثة اللي هييجي بعد اللينك — زرار الاختيار هنا اختياري وبيجهّز لك الاختيار بس. كل معاينة شريحة غلاف + محتوى بفونتات وألوان البالتة نفسها." if rtl else "Flip with arrows, dots or thumbnails to compare. Your actual pick happens in the chat question right after this link — the choose button here is optional. Each preview is a cover + content slide in that palette's real fonts and colours.",
        "palette": "البالتة" if rtl else "Palette",
        "recommended": "موصى بها" if rtl else "Recommended",
    }
    return f"""<!DOCTYPE html>
<html lang="{args.lang}" dir="{'rtl' if rtl else 'ltr'}">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(L['palette'])} — {esc(args.title_text)}</title>
<style>
*{{margin:0;padding:0;box-sizing:border-box}}
body{{font-family:Tahoma,Arial,sans-serif;background:#101512;color:#e8e4d8;min-height:100vh;padding:22px 18px 34px}}
header{{max-width:1180px;margin:0 auto 14px;text-align:center}}
h1{{font-size:26px;margin-bottom:6px}}
.hint{{opacity:.75;font-size:15px;line-height:1.7}}
.stage-wrap{{position:relative;max-width:1180px;margin:0 auto}}
.stage{{position:relative;width:100%;aspect-ratio:16/9;background:#000;border-radius:14px;overflow:hidden;box-shadow:0 20px 60px rgba(0,0,0,.5)}}
.stage iframe{{position:absolute;inset:0;width:100%;height:100%;border:0}}
.navbtn{{position:absolute;top:50%;transform:translateY(-50%);width:52px;height:52px;border-radius:50%;border:0;background:rgba(20,26,22,.82);color:#fff;font-size:26px;cursor:pointer;z-index:3}}
.navbtn:hover{{background:rgba(20,26,22,1)}}
#prevBtn{{inset-inline-start:12px}} #nextBtn{{inset-inline-end:12px}}
.meta{{max-width:1180px;margin:16px auto 0;text-align:center}}
.pname{{font-size:24px;font-weight:bold}}
.rec{{display:inline-block;background:#f2b234;color:#14201a;border-radius:999px;padding:2px 12px;font-size:13px;margin-inline-start:8px;vertical-align:middle}}
.why{{opacity:.8;margin-top:4px;font-size:15px}}
.swatches{{display:flex;gap:8px;justify-content:center;margin-top:14px;flex-wrap:wrap}}
.sw{{width:86px;text-align:center;font-size:11px;opacity:.95}}
.sw i{{display:block;height:34px;border-radius:8px;border:2px solid rgba(255,255,255,.35);margin-bottom:4px}}
.dots{{margin-top:14px}}
.dot{{width:14px;height:14px;border-radius:50%;border:0;background:#5a6a61;margin:0 5px;cursor:pointer;display:inline-block}}
.dot.on{{background:#f2b234}}
.thumbs{{display:flex;gap:14px;justify-content:center;margin-top:18px;flex-wrap:wrap}}
.thumb{{width:250px;cursor:pointer;border-radius:10px;overflow:hidden;border:3px solid transparent;background:#000}}
.thumb.on{{border-color:#f2b234}}
.thumb .frame{{width:250px;height:141px;overflow:hidden;position:relative}}
.thumb iframe{{position:absolute;top:0;left:0;width:1920px;height:1080px;border:0;pointer-events:none;transform:scale(.1302);transform-origin:0 0}}
.thumb .tname{{text-align:center;padding:6px 0;font-size:14px;background:#1a211c}}
.choose{{margin-top:20px;background:#f2b234;color:#14201a;border:0;border-radius:999px;padding:12px 34px;font-size:18px;font-weight:bold;cursor:pointer}}
.choose:hover{{filter:brightness(1.07)}}
#banner{{display:none;max-width:1180px;margin:16px auto 0;background:#175c43;color:#eafff5;border-radius:12px;padding:14px 20px;text-align:center;font-size:17px;line-height:1.7}}
</style>
</head>
<body>
<header>
  <h1>{esc(L['palette'])} — {esc(args.title_text)}</h1>
  <p class="hint">{esc(L['hint'])}</p>
</header>
<div id="banner"></div>
<div class="stage-wrap">
  <div class="stage">
    <iframe id="stageFrame" title="palette preview"></iframe>
    <button class="navbtn" id="prevBtn" aria-label="previous">&#8249;</button>
    <button class="navbtn" id="nextBtn" aria-label="next">&#8250;</button>
  </div>
</div>
<div class="meta">
  <div><span class="pname" id="pName"></span><span class="rec" id="pRec" style="display:none">{esc(L['recommended'])}</span></div>
  <div class="why" id="pWhy"></div>
  <div class="swatches" id="swatches"></div>
  <div class="dots" id="dots"></div>
  <button class="choose" id="chooseBtn">&#10003; {esc(L['choose'])}</button>
</div>
<div class="thumbs" id="thumbs"></div>
<script>
var PALETTES={metas_json};
var RTL={'true' if rtl else 'false'};
var L={json.dumps(L, ensure_ascii=False)};
var idx=0;
var frame=document.getElementById('stageFrame');
function renderSwatches(p){{
  var box=document.getElementById('swatches'); box.innerHTML='';
  Object.keys(p.tokens).forEach(function(k){{
    var v=p.tokens[k]; if(!v) return;
    var d=document.createElement('div'); d.className='sw';
    var hex=v.charAt(0)==='#'?v:'#'+v;
    d.innerHTML='<i style="background:'+hex+'"></i>'+k+'<br><span dir="ltr">'+hex+'</span>';
    box.appendChild(d);
  }});
}}
function show(n){{
  idx=((n%PALETTES.length)+PALETTES.length)%PALETTES.length;
  var p=PALETTES[idx];
  frame.src=p.file;
  document.getElementById('pName').textContent=p.name;
  document.getElementById('pWhy').textContent=p.why||'';
  document.getElementById('pRec').style.display=p.recommend?'inline-block':'none';
  renderSwatches(p);
  Array.prototype.forEach.call(document.querySelectorAll('.dot'),function(d,i){{d.className='dot'+(i===idx?' on':'');}});
  Array.prototype.forEach.call(document.querySelectorAll('.thumb'),function(t,i){{t.className='thumb'+(i===idx?' on':'');}});
}}
function step(d){{ show(idx+d); }}
document.getElementById('prevBtn').onclick=function(){{step(RTL?1:-1);}};
document.getElementById('nextBtn').onclick=function(){{step(RTL?-1:1);}};
addEventListener('keydown',function(e){{
  if(e.key==='ArrowLeft') step(RTL?1:-1);
  else if(e.key==='ArrowRight') step(RTL?-1:1);
  else if(e.key==='Home') show(0);
  else if(e.key==='End') show(PALETTES.length-1);
}});
var dotsBox=document.getElementById('dots');
PALETTES.forEach(function(p,i){{ var b=document.createElement('button'); b.className='dot'; b.onclick=function(){{show(i);}}; dotsBox.appendChild(b); }});
var thumbsBox=document.getElementById('thumbs');
PALETTES.forEach(function(p,i){{
  var t=document.createElement('div'); t.className='thumb';
  t.innerHTML='<div class="frame"><iframe src="'+p.file+'" tabindex="-1"></iframe></div><div class="tname">'+p.name+'</div>';
  t.onclick=function(){{show(i);}}; thumbsBox.appendChild(t);
}});
function banner(msg){{ var b=document.getElementById('banner'); b.style.display='block'; b.textContent=msg; }}
try{{ var saved=JSON.parse(localStorage.getItem('droos-palette-choice')||'null');
  if(saved && saved.name) banner(L.chosen+': '+saved.name); }}catch(e){{}}
document.getElementById('chooseBtn').onclick=function(){{
  var p=PALETTES[idx];
  try{{ localStorage.setItem('droos-palette-choice', JSON.stringify({{index:idx,name:p.name}})); }}catch(e){{}}
  fetch('choose', {{method:'POST', headers:{{'Content-Type':'application/json'}}, body:JSON.stringify({{index:idx,name:p.name}})}})
    .then(function(r){{ return r.json(); }})
    .then(function(){{ banner(L.chosen+': '+p.name+' ✓'); }})
    .catch(function(){{ banner(L.chosen+': '+p.name+' — '+L.say_in_chat); }});
}};
show({next(i for i,p in enumerate(palettes) if p.get('recommend')) if any(p.get('recommend') for p in palettes) else 0});
</script>
</body>
</html>
"""


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--deck", required=True, help="deck folder (previews go under _droos-slides/)")
    ap.add_argument("--palettes", required=True, help="palettes.json (3 candidates)")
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
    palettes = json.loads(Path(args.palettes).read_text(encoding="utf-8"))
    if not (1 <= len(palettes) <= 5):
        print("FAIL palettes.json must hold 1-5 candidates")
        sys.exit(1)
    args.title_text = args.title_text or re.sub(r"<[^>]+>", "", args.title)
    if args.badge is None:
        args.badge = "عرض تقديمي" if args.lang == "ar" else "Presentation"
    if args.kicker is None:
        args.kicker = "المحتوى" if args.lang == "ar" else "Content"
    if args.sample_title is None:
        args.sample_title = "نقاط رئيسية" if args.lang == "ar" else "Key points"
    args.fonts = {"display": "Cairo", "body": "Tajawal"} if args.lang == "ar" \
        else {"display": "Montserrat", "body": "Inter"}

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
    files = []
    for i, pal in enumerate(palettes, 1):
        if "tokens" not in pal:
            print(f"FAIL palette {pal.get('name')} missing tokens")
            sys.exit(1)
        fname = f"palette-{i}-{slugify(pal.get('name', 'palette'))}.html"
        (out_dir / fname).write_text(build_palette_file(pal, args, sample, template), encoding="utf-8")
        files.append(fname)
        print(f"OK {fname} ({pal.get('name')})")

    (out_dir / "gallery.html").write_text(gallery_html(palettes, args, files), encoding="utf-8")
    manifest = {"palettes": [{"index": i, "name": p.get("name"), "file": f,
                               "recommend": bool(p.get("recommend")), "why": p.get("why", ""),
                               "tokens": p.get("tokens")} for i, (p, f) in enumerate(zip(palettes, files))],
                "gallery": "gallery.html"}
    (out_dir / "palettes.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"OK gallery.html -> {out_dir / 'gallery.html'}")
    print("serve with: python3 scripts/serve_previews.py " + str(out_dir) + " --detach")


if __name__ == "__main__":
    main()
