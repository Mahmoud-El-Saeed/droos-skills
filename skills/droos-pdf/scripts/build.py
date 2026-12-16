#!/usr/bin/env python3
"""Assemble a lesson HTML from the neutral template + a theme + a body fragment.

Usage:
  build.py META.json BODY.html OUTPUT.html [--theme classic|teal|path.css] [--no-aids]
  (--theme overrides meta.json "theme"; without either, classic is used)
  Book mode is selected in meta.json: "output_mode": "book"|"collection"
  (or "length_profile": "book"). It adds a generated title page, defaults
  pagination to continuous flow (no forced section breaks, text may split
  across pages), defaults summary/quiz sections off, and honors
  "aids_level": "off" (same as --no-aids: strip @aid blocks) / "light".

META.json (only `title` is required):
{
  "title":       "عنوان الدرس",
  "theme":       "classic",               // optional; CLI --theme wins
  "book_title":  "فضل الغني الحميد",     // omit for transcript-only lessons
  "kind":        "مادة",                 // كتاب | محاضرة | مادة (write explicitly)
  "kicker":      "الدرس الثالث عشر",
  "pages":       "٧٧ — ٨٢",              // or {"start": "٧٧", "end": "٨٢"}
  "topic":       "التوحيد وأقسام الشرك",
  "source":      "تفريغ مجلس ٧٥–٨٢",
  "meta":        [{"label":"...","value":"..."}, ...],  // optional, 3 entries
  "toc_title":   "فهرس الدرس",
  "toc":         [{"id":"s1","title":"...","desc":"...","page":"ص ٧٧"}, ...],
  "colophon":    "..."                    // optional auto-generated otherwise
}

The script copies assets/fonts/ next to OUTPUT.html so the result is offline and
the PDF embeds the right fonts.
"""
import argparse
import html as html_lib
import json
import re
import shutil
import sys
from pathlib import Path

SKILL = Path(__file__).resolve().parent.parent
THEMES = SKILL / "assets" / "themes"
TEMPLATE = SKILL / "assets" / "template.html"
ARABIC = str.maketrans("0123456789", "٠١٢٣٤٥٦٧٨٩")


def ar(num):
    return str(num).translate(ARABIC)


def page_string(pages):
    if not pages:
        return ""
    if isinstance(pages, dict):
        start = pages.get("start", "")
        end = pages.get("end", "")
        return f"{start} — {end}" if start and end else (start or end)
    return str(pages)


# --- غلاف/فهرس مستقل عن الثيم: يُختار بـ "cover" في meta.json -----------------
COVER_CSS = {
    "split": """
@media print{
  .masthead{display:grid;grid-template-columns:2fr 1fr;grid-template-areas:"kick side" "title side" "sub side" "orn side";gap:0 10mm;align-items:start;margin:6mm 0 0;padding:0;background:none;border:0;box-shadow:none}
  .masthead .kicker{grid-area:kick}
  .masthead h1{grid-area:title}
  .masthead .sub{grid-area:sub}
  .masthead .ornament-line{grid-area:orn}
  .masthead .lesson-meta{grid-area:side;display:block;margin:0}
  .masthead .lesson-meta .meta{display:block;margin-bottom:9pt;text-align:right}
  .masthead .band{display:none}
  .toc ol{display:grid;grid-template-columns:repeat(2,1fr);gap:5pt}
  .toc ol li{border:1px solid var(--line-soft);border-radius:5px;padding:5pt 7pt;background:var(--paper);margin:0}
}
""",
    "band": """
@media print{
  .masthead{margin:12mm auto 0;padding:14mm 16mm;width:fit-content;max-width:90%;min-height:0;overflow:visible;display:flex!important;flex-direction:column;align-items:center;justify-content:center;text-align:center;background:var(--olive-dark);color:#fff;border:0!important;outline:0!important;border-radius:6px;box-shadow:none}
  .masthead h1{color:#fff;font-size:26pt;line-height:1.45;margin:8pt 0}
  .masthead .kicker,.masthead .sub{color:var(--gold-soft)}
  .masthead .band{display:none}
  .masthead .lesson-meta{max-width:140mm;margin:16pt auto 0}
  .masthead .lesson-meta .meta{background:rgba(255,255,255,.12);border-color:rgba(255,255,255,.28)}
  .masthead .lesson-meta .ml,.masthead .lesson-meta .mv{color:#fff}
  .masthead::before,.masthead::after{content:"";display:block;position:static!important;inset:auto!important;border:0!important;width:45mm;height:1px;background:var(--gold-soft)}
  .masthead::before{margin:0 0 12pt!important}
  .masthead::after{margin:12pt 0 0!important}
  .toc{max-width:90%;margin:9mm auto 0}
  .toc ol{display:grid;grid-template-columns:repeat(2,1fr);gap:6pt}
  .toc ol li{background:var(--paper2);border:1px solid var(--line);border-radius:6px;padding:6pt 8pt;margin:0}
}
""",
    "minimal": """
@media print{
  .masthead{margin:0 0 8mm;padding:0;background:none;border:0;text-align:right;box-shadow:none}
  .masthead h1{font-size:24pt;line-height:1.5;margin:6pt 0}
  .masthead .band,.masthead .ornament-line{display:none}
  .masthead::before,.masthead::after{display:none!important;border:0!important}
  .masthead .lesson-meta{margin:12pt 0 0}
  .masthead .lesson-meta .meta{display:block;text-align:center;background:none;border:0;border-top:1px solid var(--line);border-radius:0;padding:6pt 0}
  .masthead .lesson-meta .ml,.masthead .lesson-meta .mv{display:block;margin:0;line-height:1.6}
  .toc{border:0;background:none;box-shadow:none;padding:0;margin:0}
  .toc h2{border:0;text-align:right;padding:0 0 6pt}
  .toc ol li{border-bottom:1px solid var(--line-soft);padding:7pt 2pt;margin:0}
}
""",
    "frame": """
@media print{
  .masthead{margin:6mm 10mm 0;padding:18mm 12mm 14mm;border:2px solid var(--gold);outline:1px solid var(--gold);outline-offset:4px;background:var(--paper);text-align:center;box-shadow:none}
  .masthead::before{content:"بسم الله الرحمن الرحيم";display:block;font-size:10pt;color:var(--gold);margin-bottom:12pt}
  .masthead h1{font-size:25pt;line-height:1.5;margin:10pt 0}
  .masthead .band{display:none}
  .masthead .lesson-meta{max-width:135mm;margin:14pt auto 0}
  .toc{margin:9mm 10mm 0;max-width:155mm}
  .toc ol li{border-bottom:1px dotted var(--line);padding:5pt 2pt}
}
""",
    "zellige": """
@media print{
  .masthead{margin:8mm 10mm 0;padding:16mm 12mm 12mm;border:2px solid var(--olive);outline:1px solid var(--gold);outline-offset:5px;text-align:center;box-shadow:none;background-color:var(--paper);background-image:radial-gradient(ellipse at 50% 38%,rgba(255,255,255,.94),rgba(255,255,255,.78) 65%,rgba(255,255,255,.55)),url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='64' height='64' viewBox='0 0 64 64'%3E%3Cg fill='none' stroke='%23B08D47' stroke-opacity='0.4' stroke-width='1'%3E%3Crect x='16' y='16' width='32' height='32'/%3E%3Crect x='16' y='16' width='32' height='32' transform='rotate(45 32 32)'/%3E%3Crect x='-16' y='-16' width='32' height='32'/%3E%3Crect x='-16' y='-16' width='32' height='32' transform='rotate(45 0 0)'/%3E%3Crect x='48' y='48' width='32' height='32'/%3E%3Crect x='48' y='48' width='32' height='32' transform='rotate(45 64 64)'/%3E%3Crect x='48' y='-16' width='32' height='32'/%3E%3Crect x='48' y='-16' width='32' height='32' transform='rotate(45 64 0)'/%3E%3Crect x='-16' y='48' width='32' height='32'/%3E%3Crect x='-16' y='48' width='32' height='32' transform='rotate(45 0 64)'/%3E%3C/g%3E%3C/svg%3E");background-size:auto,150px 150px;background-position:center,center}
  .masthead .band{display:none}
  .masthead::before{content:"بسم الله الرحمن الرحيم";display:block;font-size:12pt;color:var(--olive-dark);margin-bottom:10pt;font-family:"Aref Ruqaa","Reem Kufi","Tajawal",sans-serif}
  .masthead h1{font-size:28pt;line-height:1.5;margin:8pt 0}
  .masthead .lesson-meta{max-width:135mm;margin:14pt auto 0}
  .toc{margin:9mm 10mm 0;max-width:155mm}
  .toc ol li{border-bottom:1px dotted var(--line);padding:5pt 2pt}
}
""",
}


def theme_vars(css):
    """Pull the theme's :root custom properties (hex colors) from its CSS."""
    out = {}
    for k in ("paper", "gold", "olive", "olive-dark", "brown", "clay"):
        m = re.search(rf"--{re.escape(k)}\s*:\s*(#[0-9A-Fa-f]{{3,8}})", css)
        if m:
            out[k] = m.group(1)
    return out


SCREEN_DECOR_SVG = (
    "%3Csvg xmlns='http://www.w3.org/2000/svg' width='64' height='64' viewBox='0 0 64 64'%3E"
    "%3Cg fill='none' stroke='{gold}' stroke-opacity='0.30' stroke-width='1'%3E"
    "%3Crect x='16' y='16' width='32' height='32'/%3E"
    "%3Crect x='16' y='16' width='32' height='32' transform='rotate(45 32 32)'/%3E"
    "%3Crect x='-16' y='-16' width='32' height='32'/%3E"
    "%3Crect x='-16' y='-16' width='32' height='32' transform='rotate(45 0 0)'/%3E"
    "%3Crect x='48' y='48' width='32' height='32'/%3E"
    "%3Crect x='48' y='48' width='32' height='32' transform='rotate(45 64 64)'/%3E"
    "%3Crect x='48' y='-16' width='32' height='32'/%3E"
    "%3Crect x='48' y='-16' width='32' height='32' transform='rotate(45 64 0)'/%3E"
    "%3Crect x='-16' y='48' width='32' height='32'/%3E"
    "%3Crect x='-16' y='48' width='32' height='32' transform='rotate(45 0 64)'/%3E"
    "%3C/g%3E%3C/svg%3E"
)


def screen_decor_css(vars_):
    gold = (vars_.get("gold") or "#a88954").lstrip("#")
    paper = vars_.get("paper") or "#fcf8ef"
    svg = SCREEN_DECOR_SVG.format(gold="%23" + gold)
    return (
        "/* زخرفة نسخة الشاشة بألوان الثيم (الطبقة الحقيقية تُركب في PDF) */\n"
        "@media screen{body.screen-decor{"
        f"background-color:{paper};"
        f'background-image:url("data:image/svg+xml,{svg}");'
        "background-size:42mm 42mm}}\n"
    )


def is_book_meta(meta):
    mode = str(meta.get("output_mode") or meta.get("mode") or "").strip()
    return mode in ("book", "collection") or str(meta.get("length_profile") or "").strip() == "book"


def options_css(meta, meta_count, book=False):
    """Inline CSS generated from meta.json options — no hand-editing of body.html.

    Book mode inverts the lesson defaults: no forced section page breaks and
    text blocks may split across pages, so no page ends with a wasted gap
    while the next block starts on the following page. Only small blocks
    (standalone verse, short notes) stay together.
    """
    pg = meta.get("pagination") or {}
    rules = []
    if pg.get("topic_start_page", not book):
        rules.append(".section{break-before:page!important;page-break-before:always!important}")
        rules.append(".section.first{break-before:auto!important;page-break-before:auto!important}")
        rules.append("#c1{break-before:page!important;page-break-before:always!important}")
    if pg.get("keep_units_together", not book):
        rules.append(".unit,.concept,.note,.callout,.diagram,.table-wrap,.term,.timeline,.dates,.compare,.keyterms,.benefit,.ex,.qa,.steps,.matn,.archbox,.mindmap{break-inside:avoid!important;page-break-inside:avoid!important}")
    else:
        # Aids are atomic even in continuous book flow: a mindmap or a note
        # split across a page break reads as a broken page.
        rules.append(".ayah,.verse,.note,.callout,.term,.benefit,.mindmap{break-inside:avoid!important;page-break-inside:avoid!important}")
        rules.append(".table-wrap{break-inside:auto!important;page-break-inside:auto!important}")
        rules.append("tr{break-inside:avoid!important;page-break-inside:avoid!important}")
        rules.append("p,li{orphans:2!important;widows:2!important}")
    if book:
        rules.append(".title-page{break-after:page!important;page-break-after:always!important}")
        rules.append("#toc{break-after:page!important;page-break-after:always!important}")
    rules.append(".section-head,.unit-label,.card-head,.concept-head,.sec-head,.sub-head,.mini-head{break-after:avoid!important;page-break-after:avoid!important}")
    rules.append(".closing,.colophon{break-inside:avoid!important;page-break-inside:avoid!important}")
    cols = max(1, min(meta_count, 3))
    base = f".lesson-meta{{grid-template-columns:repeat({cols},minmax(0,1fr))}}\n"
    cover = COVER_CSS.get((meta.get("cover") or "").strip(), "")
    return base + "@media print{\n" + "\n".join(rules) + "\n}\n" + cover


def strip_sections(body, sections):
    """Remove blocks wrapped in <!-- @section:name --> ... <!-- /@section:name -->."""
    for name, enabled in (sections or {}).items():
        if enabled is False:
            pattern = rf'<!--\s*@section:{re.escape(name)}\s*-->.*?<!--\s*/@section:{re.escape(name)}\s*-->'
            body = re.sub(pattern, '', body, flags=re.S)
    return body


AID_OPEN = re.compile(r'<!--\s*@aid(?::[A-Za-z0-9_-]+)?\s*-->')
AID_BLOCK = re.compile(r'<!--\s*@aid(?::[A-Za-z0-9_-]+)?\s*-->.*?<!--\s*/@aid\s*-->', re.S)


def count_aid_blocks(body):
    return len(AID_OPEN.findall(body or ""))


def strip_aid_blocks(body):
    """Remove every editor-added aid block (<!-- @aid:name -->...<!-- /@aid -->).

    Aids must not nest; the first closing marker ends the block.
    """
    return AID_BLOCK.sub('', body or "")


def title_page_html(meta):
    """Generated book title page (book/collection mode only)."""
    if not is_book_meta(meta):
        return ""
    esc = html_lib.escape
    lines = ['<section class="title-page">']
    kicker = str(meta.get("title_kicker") or meta.get("kicker") or "").strip()
    if kicker:
        lines.append(f'  <p class="tp-kicker">{esc(kicker)}</p>')
    lines.append(f'  <h1>{esc(str(meta.get("title") or ""))}</h1>')
    subtitle = str(meta.get("subtitle") or "").strip()
    if subtitle:
        lines.append(f'  <p class="tp-sub">{esc(subtitle)}</p>')
    author = str(meta.get("author") or "").strip()
    if author:
        lines.append(f'  <p class="tp-author">{esc(author)}</p>')
    publisher = str(meta.get("publisher") or "").strip()
    edition = str(meta.get("edition") or "").strip()
    pub = " — ".join(p for p in (publisher, edition) if p)
    if pub:
        lines.append(f'  <p class="tp-pub">{esc(pub)}</p>')
    lines.append('</section>')
    return "\n".join(lines)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("meta", type=Path)
    ap.add_argument("body", type=Path)
    ap.add_argument("output", type=Path)
    ap.add_argument("--theme", default=None,
                    help="classic, teal, or a path to a .css file "
                         "(default: meta.json \"theme\", else classic)")
    ap.add_argument("--no-aids", action="store_true",
                    help="strip every @aid block (pure original text)")
    args = ap.parse_args()

    meta = json.loads(args.meta.read_text(encoding="utf-8"))
    title = str(meta.get("title") or "").strip()
    if not title:
        sys.exit("META.json must contain a non-empty 'title'")
    if not args.body.is_file():
        sys.exit(f"body file not found: {args.body}")

    theme_name = (args.theme or "").strip() or str(meta.get("theme") or "").strip() or "classic"
    theme_css = Path(theme_name)
    if not theme_css.is_file() and (args.meta.parent / theme_name).is_file():
        theme_css = args.meta.parent / theme_name
    if not theme_css.is_file():
        theme_css = THEMES / f"{theme_name}" if theme_name.endswith(".css") else THEMES / f"{theme_name}.css"
    if not theme_css.is_file():
        sys.exit(f"theme not found: {theme_name} (looked in {THEMES})")
    theme_text = theme_css.read_text(encoding="utf-8").strip()
    t_vars = theme_vars(theme_text)
    css = theme_text + "\n\n"
    extras = (THEMES / "extras.css").read_text(encoding="utf-8").strip()
    css += extras + "\n"
    if meta.get("screen_decor"):
        css += screen_decor_css(t_vars) + "\n"

    book = str(meta.get("book_title") or "").strip()
    raw_kind = str(meta.get("kind") or "").strip()
    if raw_kind:
        kind = raw_kind
    else:
        # Legacy metas without kind: a book_title implies a book lesson.
        # Warn rather than silently changing a rebuild's masthead.
        kind = "كتاب" if book else "مادة"
        print(f"warning: meta.json has no 'kind'; defaulting to {kind!r} "
              f"(write \"kind\" explicitly to silence this)", file=sys.stderr)
    pages = page_string(meta.get("pages"))
    source = str(meta.get("source") or "").strip()
    topic = str(meta.get("topic") or "").strip()

    source_label = f"{kind} «{book}»" if book else kind
    subtitle_parts = [source_label]
    if pages:
        subtitle_parts.append(f"من صفحة {pages}" if kind == "كتاب" else pages)
    subtitle = " — ".join(subtitle_parts)

    description = meta.get("description") or (
        f"{title} — {source_label}" + (f"، صفحات {pages}" if pages else "") +
        (f"، {topic}" if topic else "")
    )

    metas = meta.get("meta")
    if not metas:
        metas = [
            {"label": "الموضوع", "value": topic or "—"},
            {"label": "الصفحات" if kind == "كتاب" else "النطاق", "value": pages or "—"},
            {"label": "المصدر", "value": source or "—"},
        ]
    skip_toc = set(meta.get("skip_toc") or [])
    toc_items = meta.get("toc_items")
    if toc_items is None:
        lines = []
        toc_source = [it for it in meta.get("toc", []) if it.get("id") not in skip_toc]
        for i, item in enumerate(toc_source, 1):
            anchor = item.get("id", f"s{i}")
            title_txt = item.get("title", "")
            desc = item.get("desc", "")
            page = item.get("page", "")
            desc_html = f' <span class="small">— {desc}</span>' if desc else ""
            page_html = f'<span class="toc-page">{page}</span>' if page else ""
            classes = []
            if item.get("minor"):
                classes.append("minor")
            if item.get("level") == 2:
                classes.append("lvl2")
            li_cls = f' class="{" ".join(classes)}"' if classes else ""
            lines.append(
                f'    <li{li_cls}><a href="#{anchor}"><span class="toc-num">{ar(i)}</span>'
                f'<span class="toc-title">{title_txt}{desc_html}</span>{page_html}</a></li>'
            )
        toc_items = "\n".join(lines)

    colophon = meta.get("colophon") or (
        f"{title}" + (f" — صفحات {pages}" if pages else "") +
        (f"<br>أُعدّ من {source}، مع تصحيح الأخطاء اللغوية والإملائية." if source else "")
    )

    # A pilot/sample note (provisional TOC numbers) belongs under the TOC,
    # not alone on a trailing page that would look like a wasted page.
    toc_note = ""
    if str(meta.get("colophon_position") or "").strip() == "toc" and colophon:
        toc_note = f'<p class="colophon toc-note">{colophon}</p>'
        colophon = ""

    book_mode = is_book_meta(meta)
    body_classes = []
    if book_mode:
        body_classes.append("book")
    if meta.get("screen_decor"):
        body_classes.append("screen-decor")
    effective_sections = meta.get("sections")
    if book_mode and not effective_sections:
        effective_sections = {"summary": False, "quiz": False, "answers": False}
    body_html = strip_sections(args.body.read_text(encoding="utf-8").strip(), effective_sections)
    aids_off = args.no_aids or str(meta.get("aids_level") or "").strip() == "off"
    if aids_off:
        body_html = strip_aid_blocks(body_html)

    values = {
        "{{TITLE}}": title,
        "{{TITLE_PAGE}}": title_page_html(meta),
        "{{BODY_CLASS}}": " ".join(body_classes),
        "{{BOOK_TITLE}}": book or kind,
        "{{DESCRIPTION}}": description,
        "{{THEME_CSS}}": css,
        "{{THEME_NAME}}": theme_css.stem if theme_css.parent == THEMES else "classic",
        "{{KICKER}}": meta.get("kicker", "درس"),
        "{{SUBTITLE}}": subtitle,
        "{{META_ROWS}}": "\n".join(
            f'      <div class="meta"><span class="ml">{m.get("label", "")}</span>'
            f'<span class="mv">{m.get("value", "")}</span></div>'
            for m in metas if (m.get("label") or m.get("value"))
        ),
        "{{OPTIONS_CSS}}": options_css(meta, sum(1 for m in metas if (m.get("label") or m.get("value"))), book=book_mode),
        "{{TOC_TITLE}}": meta.get("toc_title", "فهرس الكتاب" if book_mode else "فهرس الدرس"),
        "{{TOC_ITEMS}}": toc_items,
        "{{TOC_NOTE}}": toc_note,
        "{{BODY}}": body_html,
        "{{COLOPHON_BLOCK}}": (f'<p class="colophon">{colophon}</p>' if colophon else ""),
    }

    html = TEMPLATE.read_text(encoding="utf-8")
    for key, value in values.items():
        html = html.replace(key, str(value))

    leftover = [k for k in values if k in html]
    if leftover:
        sys.exit(f"template still contains placeholders: {leftover}")

    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(html, encoding="utf-8")

    font_dst = args.output.parent / "assets" / "fonts"
    font_dst.mkdir(parents=True, exist_ok=True)
    for f in (SKILL / "assets" / "fonts").glob("*.woff2"):
        shutil.copy2(f, font_dst / f.name)

    print(f"HTML written: {args.output.resolve()}")
    print(f"Theme: {theme_css.name} (+ extras.css)")
    print(f"Fonts copied: {len(list(font_dst.glob('*.woff2')))} woff2")


if __name__ == "__main__":
    main()
