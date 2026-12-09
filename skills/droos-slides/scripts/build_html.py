#!/usr/bin/env python3
"""Build a droos-slides HTML deck from _droos-slides/{brief,outline}.json.

Reads brief + outline (+ design-lock tokens when present; a theme preset
file is only the fallback when no lock exists — the lock always wins,
that is what "palette derived per topic" means in code). Fills locked
snippets from assets/snippets/, embeds the lock's fonts as base64 woff2,
copies prepared images beside the deck, writes <slug>.html at deck root.

Usage: build_html.py [deck_dir] [--out FILE]
Exit: 0 ok (one short line), 1 on any missing input/layout/image.
"""
import argparse
import base64
import html as H
import json
import re
import shutil
import sys
from html.parser import HTMLParser
from pathlib import Path

SKILL = Path(__file__).resolve().parent.parent
LAYOUTS = ["cover-bleed", "cover-split", "agenda", "section", "points",
           "stats-3", "image-cards", "chart", "timeline", "compare",
           "quote", "flow", "summary-close", "thanks"]
# Legacy G3 style ids -> heading systems (keep in sync with build-template.mjs).
STYLE_HEADING = {"editorial": "top-clean", "bold-split": "statement-large",
                 "soft-cards": "centered"}
HEADING_SYSTEMS = {"top-clean", "top-rule", "centered", "statement-large", "compact"}
BODY_VARIANTS = {"dots", "numbered", "ruled", "cards", "marginalia"}


def load_json(p):
    return json.loads(Path(p).read_text(encoding="utf-8"))


# --- Slide-content sanitizer -------------------------------------------------
# Outline text historically used raw HTML for <b>/<span class="hl"> emphasis.
# Raw passthrough lets a hostile outline inject <script>/event handlers into
# the generated deck, so content now passes an allowlist sanitizer: a few
# formatting tags survive, everything else (including attributes and
# script/style bodies) is stripped or escaped.
_ALLOWED_TAGS = {"b", "strong", "i", "em", "br", "span", "sub", "sup", "small", "u"}
_SKIP_TAGS = {"script", "style", "iframe", "object", "embed", "svg", "math",
              "form", "title", "textarea", "xmp", "noembed", "noframes"}


class _Sanitizer(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.out = []
        self.skip = 0

    def handle_starttag(self, tag, attrs):
        tag = tag.lower()
        if tag in _SKIP_TAGS:
            self.skip += 1
            return
        if self.skip or tag not in _ALLOWED_TAGS:
            return
        if tag == "br":
            self.out.append("<br>")
            return
        if tag == "span":
            cls = dict(attrs).get("class", "")
            if cls and re.fullmatch(r"[A-Za-z0-9 _-]+", cls):
                self.out.append(f'<span class="{H.escape(cls, quote=True)}">')
            else:
                self.out.append("<span>")
            return
        self.out.append(f"<{tag}>")

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)
        self.handle_endtag(tag)

    def handle_endtag(self, tag):
        tag = tag.lower()
        if tag in _SKIP_TAGS:
            if self.skip:
                self.skip -= 1
            return
        if self.skip or tag not in _ALLOWED_TAGS or tag == "br":
            return
        self.out.append(f"</{tag}>")

    def handle_data(self, data):
        if not self.skip:
            self.out.append(H.escape(data, quote=False))


def sanitize_html(text):
    """Allowlist-sanitize outline text (formatting tags only, no scripts)."""
    if not text:
        return ""
    parser = _Sanitizer()
    parser.feed(str(text))
    parser.close()
    return "".join(parser.out)


def _safe_css_family(family):
    return re.sub(r"[^A-Za-z0-9 _-]", "", str(family or "")).strip()


def slugify(title, fallback="deck"):
    s = re.sub(r"[^a-z0-9]+", "-", (title or "").lower()).strip("-")
    return s[:60] or fallback


def digits_convert(text, mode):
    if mode == "arabic-eastern":
        return "".join(chr(0x660 + int(c)) if c.isdigit() else c for c in text)
    return text


def font_slug(family):
    return re.sub(r"[^a-z0-9]+", "-", (family or "").lower()).strip("-")


def font_faces_css(families):
    """@font-face with data-URI woff2 for the lock's families.

    Discovery is by file naming ({slug}-{subset}-{weight}-normal.woff2),
    so any family fetched with scripts/fetch_font.py works automatically
    without code changes."""
    out = []
    seen = set()
    fonts_dir = SKILL / "assets" / "fonts"
    for fam in families:
        if not fam or fam in seen:
            continue
        seen.add(fam)
        prefix = font_slug(fam)
        for f in sorted(fonts_dir.glob(f"{prefix}-*-normal.woff2")):
            m = re.match(rf"^{re.escape(prefix)}-(.+)-(\d+)-normal\.woff2$", f.name)
            if not m:
                continue
            subset, weight = m.group(1), m.group(2)
            b64 = base64.b64encode(f.read_bytes()).decode()
            ur = "unicode-range:U+0000-00FF;" if subset == "latin" else ""
            out.append(
                f'@font-face{{font-family:"{_safe_css_family(fam)}";src:url(data:font/woff2;base64,{b64}) '
                f'format("woff2");font-weight:{weight};font-style:normal;font-display:swap;{ur}}}')
    return "\n".join(out)


def theme_css(tokens, fonts):
    v = {"paper": "--paper", "surface": "--surface", "ink": "--ink",
         "ink2": "--ink2", "accent": "--accent", "accentInk": "--accent-ink",
         "accentOn": "--accent-on", "line": "--line"}
    lines = []
    for k in v:
        if k in tokens:
            val = str(tokens[k])
            val = val if val.startswith("#") else "#" + val
            if not re.fullmatch(r"#[0-9a-fA-F]{3,8}", val):
                continue  # refuse non-colour token values (CSS injection)
            lines.append(f"{v[k]}:{val.lower()};")
    lines.append(f'--font-display:"{_safe_css_family(fonts.get("display")) or "Cairo"}",sans-serif;')
    lines.append(f'--font-body:"{_safe_css_family(fonts.get("body")) or "Tajawal"}",sans-serif;')
    return ":root{\n" + "\n".join(lines) + "\n}"


def parse_theme_file(css_text):
    """Fallback path: pull --vars out of a preset theme file."""
    return {m.group(1): m.group(2).strip()
            for m in re.finditer(r"--([\w-]+)\s*:\s*([^;]+);", css_text)}


class Builder:
    def __init__(self, deck, brief, outline, lock, tokens, fonts):
        self.deck = deck
        self.brief = brief
        self.outline = outline
        self.lock = lock or {}
        # normalise tokens to #HEX (locks store #HEX; presets may not)
        self.tokens = {k: (v if str(v).startswith("#") else "#" + str(v))
                       for k, v in tokens.items()}
        self.fonts = fonts
        _dir = brief.get("dir")
        self.dir = _dir if _dir in ("rtl", "ltr") else None
        _lang = str(brief.get("lang") or "")
        self.lang = _lang if re.fullmatch(r"[A-Za-z]{2,3}(-[A-Za-z0-9]+)*", _lang) else None
        if not self.dir:
            self.dir = "rtl" if self.lang == "ar" else "ltr"
        if not self.lang:
            self.lang = "ar" if self.dir == "rtl" else "en"
        self.digits = brief.get("digits") or "western"
        self.notes_on = bool(brief.get("notes"))
        self.anim_level = brief.get("animationLevel") or "calm"
        self.work = deck / "_droos-slides"
        self.img_src_dir = self.work / "images"
        self.img_out_dir = deck / "assets" / "images"
        self.manifest = {}
        mf = self.img_src_dir / "manifest.json"
        if mf.is_file():
            data = load_json(mf)
            entries = data if isinstance(data, list) else data.get("images", [])
            self.manifest = {e["file"]: e for e in entries}
        self.slides = outline.get("slides") or []
        self.total = len(self.slides)
        _hs = lock.get("headingSystem") or brief.get("headingSystem")
        self.heading_system = _hs if _hs in HEADING_SYSTEMS else \
            STYLE_HEADING.get(lock.get("style"), "top-rule")
        _bv = lock.get("bodyVariant") or brief.get("bodyVariant") or "dots"
        self.body_variant = _bv if _bv in BODY_VARIANTS else "dots"

    # ---------- helpers ----------
    def esc(self, s):
        return H.escape(str(s or ""), quote=True)

    def raw(self, s):
        # Historical name; content is allowlist-sanitized, never raw HTML.
        return sanitize_html(s or "")

    def img_url(self, fname):
        if not fname:
            return ""
        fname = str(fname)
        if fname in (".", "..") or "/" in fname or "\\" in fname or Path(fname).name != fname:
            raise SystemExit(f"FAIL image name must be a plain file name: {fname!r}")
        src_dir = self.img_src_dir.resolve()
        src = (src_dir / fname).resolve()
        if src.parent != src_dir:
            raise SystemExit(f"FAIL image escapes images dir: {fname!r}")
        if not src.is_file():
            # maybe already beside the deck
            alt_dir = (self.deck / "assets" / "images").resolve()
            alt = (alt_dir / fname).resolve()
            if alt.parent == alt_dir and alt.is_file():
                return f"assets/images/{fname}"
            raise SystemExit(f"FAIL image missing: {src} (run prepare_images.py first)")
        self.img_out_dir.mkdir(parents=True, exist_ok=True)
        dst = (self.img_out_dir.resolve() / fname).resolve()
        if dst.parent != self.img_out_dir.resolve():
            raise SystemExit(f"FAIL image copy escapes output dir: {fname!r}")
        shutil.copy2(src, dst)
        return f"assets/images/{fname}"

    def credit_html(self, slide):
        fname = slide.get("image")
        text = slide.get("imageCredit") or ""
        if not text and fname and fname in self.manifest:
            e = self.manifest[fname]
            if e.get("tier") == "attribution-required":
                text = e.get("attribution_text") or e.get("author", "")
        if text:
            return f'<div class="credit">{self.esc(text)}</div>'
        return ""

    def footer_html(self, i):
        brand = self.brief.get("footerBrand") or self.outline.get("title", "")
        page = digits_convert(f"{i+1} / {self.total}", self.digits)
        return (f'<div class="footbrand">{self.esc(brand)}</div>'
                f'<div class="pagenum">{self.esc(page)}</div>')

    def notes_html(self, slide):
        if not self.notes_on:
            return ""
        n = slide.get("notes") or {}
        text = n.get("text") if isinstance(n, dict) else str(n)
        if not text:
            return '<aside class="notes"></aside>'
        return f'<aside class="notes">{self.esc(text)}</aside>'

    def badge_html(self, slide, cls="badge reveal d1"):
        b = slide.get("badge")
        return f'<div class="{cls}">{self.esc(b)}</div>' if b else ""

    def meta_html(self, slide):
        meta = slide.get("meta") or []
        if not meta:
            return ""
        spans = "".join(f"<span>{self.esc(m)}</span>" for m in meta)
        return f'<div class="cover-meta reveal d4">{spans}</div>'

    def d(self, i, base=2):
        return min(base + i, 5)

    # ---------- per-layout block renderers ----------
    def bullets_html(self, items):
        lis = []
        for i, it in enumerate(items):
            lis.append(f'<li class="reveal d{min(2+i,5)}">{self.raw(it)}</li>')
        return "<ul>" + "".join(lis) + "</ul>"

    def body_points(self, slide, variant="dots"):
        blocks = slide.get("blocks") or []
        parts, items = [], []
        for b in blocks:
            if b.get("type") == "bullets":
                items += b.get("items") or []
            elif b.get("type") == "text":
                parts.append(f'<p class="lead reveal d2">{self.raw(b.get("text", ""))}</p>')
        if items:
            parts.append(self.bullets_html(items))
        body = "".join(parts)
        if slide.get("image"):
            return (f'<div class="points-split"><div class="points points-{variant}" style="padding:0">{body}</div>'
                    f'<div class="side reveal d3"><img src="{self.img_url(slide["image"])}" '
                    f'alt="{self.esc(slide.get("imageAlt", ""))}"></div></div>')
        return f'<div class="points points-{variant}">{body}</div>'

    def body_agenda(self, slide):
        rows = []
        for i, b in enumerate(slide.get("blocks") or []):
            n = digits_convert(str(i + 1), self.digits)
            rows.append(f'<div class="row reveal d{min(2+i,5)}"><span class="n">{n}</span>'
                        f'<span class="t">{self.raw(b.get("title", ""))}</span>'
                        f'<span class="s">{self.raw(b.get("text", b.get("subtitle", "")))}</span></div>')
        return "".join(rows)

    def body_stats(self, slide):
        cards = []
        for i, b in enumerate(slide.get("blocks") or []):
            if b.get("type") != "stat":
                continue
            unit = f'<small>{self.esc(b["unit"])}</small>' if b.get("unit") else ""
            cards.append(f'<div class="stat reveal d{min(2+i,5)}">'
                         f'<div class="num">{self.esc(b.get("value", ""))}{unit}</div>'
                         f'<h3>{self.raw(b.get("label", b.get("title", "")))}</h3>'
                         f'<p>{self.raw(b.get("text", ""))}</p></div>')
        return "".join(cards)

    def body_cards(self, slide):
        cards = []
        for i, b in enumerate(slide.get("blocks") or []):
            if b.get("type") != "card":
                continue
            img = (f'<div class="ph"><img src="{self.img_url(b.get("image", ""))}" '
                   f'alt="{self.esc(b.get("imageAlt", ""))}"></div>') if b.get("image") else ""
            cred = b.get("imageCredit") or ""
            if not cred and b.get("image") in self.manifest:
                e2 = self.manifest[b["image"]]
                if e2.get("tier") == "attribution-required":
                    cred = e2.get("attribution_text") or e2.get("author", "")
            cred_html = f'<div class="credit">{self.esc(cred)}</div>' if cred else ""
            cards.append(f'<div class="card reveal d{min(2+i,5)}">{img}'
                         f'<div class="body"><h3>{self.raw(b.get("title", ""))}</h3>'
                         f'<p>{self.raw(b.get("text", ""))}</p>{cred_html}</div></div>')
        return "".join(cards)

    def body_chart(self, slide):
        chart = next((b for b in slide.get("blocks") or [] if b.get("type") == "chart"), {})
        series = chart.get("series") or []
        cats = chart.get("categories") or []
        unit = chart.get("unit", "")
        colors = [self.tokens.get("accent", "#147A5E"), self.tokens.get("ink2", "#5F7269"),
                  self.tokens.get("accentInk", "#0E5C46"), self.tokens.get("line", "#D8CFB4")]
        mx = 0
        for s in series:
            for v in s.get("values") or []:
                mx = max(mx, float(v))
        mx = mx or 1
        legend = "".join(
            f'<span><i style="background:{colors[i % len(colors)].lower()}"></i>{self.esc(s.get("name", ""))}</span>'
            for i, s in enumerate(series))
        groups = []
        for ci, cat in enumerate(cats):
            rows = []
            for si, s in enumerate(series):
                vals = s.get("values") or []
                v = vals[ci] if ci < len(vals) else 0
                w = round(float(v) / mx * 100, 1)
                val = digits_convert(f"{v:,}" if isinstance(v, (int, float)) else str(v), self.digits)
                rows.append(f'<div class="rowline"><div class="track">'
                            f'<div class="fill" data-w="{w}%" style="background:{colors[si % len(colors)].lower()}"></div>'
                            f'</div><div class="val">{val} {self.esc(unit)}</div></div>')
            groups.append(f'<div class="group"><div class="gname">{self.raw(cat)}</div>{"".join(rows)}</div>')
        return f'<div class="legend">{legend}</div>' + "".join(groups)

    def body_steps(self, slide, numbered=True):
        steps = []
        for i, b in enumerate(slide.get("blocks") or []):
            if b.get("type") not in ("step", "item"):
                continue
            n = digits_convert(str(i + 1), self.digits) if numbered else ""
            steps.append(f'<div class="step reveal d{min(2+i,5)}"><div class="dot">{n}</div>'
                         f'<h3>{self.raw(b.get("title", ""))}</h3>'
                         f'<p>{self.raw(b.get("text", ""))}</p></div>')
        return "".join(steps), len(steps)

    def body_flow(self, slide):
        boxes = []
        items = [b for b in slide.get("blocks") or [] if b.get("type") in ("step", "item")]
        arrow = "←" if self.dir == "rtl" else "→"
        for i, b in enumerate(items):
            arr = f'<span class="arr">{arrow}</span>' if i < len(items) - 1 else ""
            boxes.append(f'<div class="flowbox reveal d{min(2+i,5)}">{arr}'
                         f'<h3>{self.raw(b.get("title", ""))}</h3>'
                         f'<p>{self.raw(b.get("text", ""))}</p></div>')
        return "".join(boxes), len(items)

    def body_compare(self, slide):
        comp = next((b for b in slide.get("blocks") or [] if b.get("type") == "compare"), {})
        cols = []
        for j, side in enumerate([comp.get("a") or {}, comp.get("b") or {}]):
            if not side:
                continue
            lis = "".join(f"<li>{self.raw(x)}</li>" for x in side.get("items") or [])
            cls = "col hot reveal d3" if j == 1 else "col reveal d2"
            cols.append(f'<div class="{cls}"><h3>{self.raw(side.get("title", ""))}</h3><ul>{lis}</ul></div>')
        return "".join(cols)

    def body_quote(self, slide):
        q = next((b for b in slide.get("blocks") or [] if b.get("type") == "quote"), {})
        cite = f'<cite>{self.raw(q.get("cite", ""))}</cite>' if q.get("cite") else ""
        return (f'<blockquote class="reveal d2">{self.raw(q.get("text", ""))}</blockquote>'
                f'<div class="reveal d3">{cite}</div>')

    def body_summary(self, slide):
        lis = []
        for b in slide.get("blocks") or []:
            if b.get("type") == "bullets":
                lis += [f'<li class="reveal d{min(2+k,5)}">{self.raw(x)}</li>'
                        for k, x in enumerate(b.get("items") or [])]
            elif b.get("type") == "text":
                lis.append(f'<li class="reveal d2">{self.raw(b.get("text", ""))}</li>')
        return "".join(lis)

    # ---------- slide assembly ----------
    def render_slide(self, slide, i):
        layout = slide.get("layout", "")
        variant = slide.get("variant") or {}
        head_sys = variant.get("heading") if variant.get("heading") in HEADING_SYSTEMS \
            else self.heading_system
        body_var = variant.get("body") if variant.get("body") in BODY_VARIANTS \
            else self.body_variant
        if layout not in LAYOUTS:
            # Custom mode (Phase 4): deck-local experimental snippets are
            # allowed only when registered in the lock's experimentalLayouts.
            experimental = self.lock.get("experimentalLayouts") or []
            local = None
            if (layout in experimental and re.fullmatch(r"[a-z0-9][a-z0-9-]*", layout or "")):
                cand = self.work / "body" / f"{layout}.html"
                if cand.is_file():
                    local = cand
            if local is None:
                raise SystemExit(f"FAIL unknown layout {layout!r} on slide {slide.get('id')} "
                                 f"(locked layouts: {', '.join(LAYOUTS)}; experimental layouts "
                                 f"need lock.experimentalLayouts + _droos-slides/body/{layout}.html)")
            tpl = local.read_text(encoding="utf-8")
        else:
            snip = SKILL / "assets" / "snippets" / f"{layout}.html"
            if not snip.is_file():
                raise SystemExit(f"FAIL snippet missing: {snip}")
            tpl = snip.read_text(encoding="utf-8")

        def has_credit():
            return bool(self.credit_html(slide)) if slide.get("image") else False

        vals = {
            "ID": slide.get("id") or f"s{i+1}",
            "ANIMROOT": " no-anim" if self.anim_level == "none" else "",
            "KICKER": self.esc(slide.get("kicker", "")),
            "TITLE": self.raw(slide.get("title", "")),
            "SUBTITLE": self.raw(slide.get("subtitle", "")),
            "BADGE": self.badge_html(slide),
            "META": self.meta_html(slide),
            "IMAGE": self.img_url(slide.get("image", "")) if slide.get("image") else "",
            "IMAGEALT": self.esc(slide.get("imageAlt", "")),
            "CREDIT": self.credit_html(slide),
            "NOTES": self.notes_html(slide),
            "FOOTER": "" if layout in ("cover-bleed", "cover-split", "section",
                                       "summary-close", "thanks") else self.footer_html(i),
            "CARDN": "", "STEPN": "",
            "BODY": "", "MESSAGE": "", "THANKS": "",
        }
        if has_credit():
            # nudge page number up when a credit line shares the corner
            vals["FOOTER"] = vals["FOOTER"].replace('class="pagenum"', 'class="pagenum" style="bottom:74px"')

        if layout == "points":
            vals["BODY"] = self.body_points(slide, body_var)
        elif layout == "agenda":
            vals["BODY"] = self.body_agenda(slide)
        elif layout == "stats-3":
            vals["BODY"] = self.body_stats(slide)
            msg = slide.get("message", "")
            vals["MESSAGE"] = (f'<div class="note-line reveal d5">{self.raw(msg)}</div>' if msg else "")
        elif layout == "image-cards":
            vals["BODY"] = self.body_cards(slide)
            n = len([b for b in slide.get("blocks") or [] if b.get("type") == "card"])
            vals["CARDN"] = str(max(2, min(4, n)))
        elif layout == "chart":
            vals["BODY"] = self.body_chart(slide)
            msg = slide.get("message", "")
            vals["MESSAGE"] = (f'<h3>{self.raw(slide.get("messageTitle", ""))}</h3>'
                               f'<p>{self.raw(msg)}</p>') if msg else ""
        elif layout == "timeline":
            vals["BODY"], n = self.body_steps(slide)
            vals["STEPN"] = str(max(3, min(5, n)))
        elif layout == "flow":
            vals["BODY"], n = self.body_flow(slide)
            vals["STEPN"] = str(max(3, min(4, n)))
        elif layout == "compare":
            vals["BODY"] = self.body_compare(slide)
        elif layout == "quote":
            vals["BODY"] = self.body_quote(slide)
        elif layout == "summary-close":
            vals["BODY"] = self.body_summary(slide)
            th = slide.get("thanks", "")
            vals["THANKS"] = f'<div class="thanks reveal d5">{self.raw(th)}</div>' if th else ""
        elif layout == "cover-split":
            blocks = slide.get("blocks") or []
            items = []
            for b in blocks:
                if b.get("type") == "bullets":
                    items += b.get("items") or []
                elif b.get("type") == "text":
                    items.append(str(b.get("text", "")))
            if items:
                vals["BODY"] = "<ul>" + "".join(
                    f'<li class="reveal d{min(3+k,5)}">{self.raw(x)}</li>'
                    for k, x in enumerate(items)) + "</ul>"

        out = tpl
        for k, v in vals.items():
            out = out.replace("{{" + k + "}}", v)
        # heading-system / body-variant hooks for viewport-base.css
        out = out.replace(f'data-layout="{layout}"',
                          f'data-layout="{layout}" data-head="{head_sys}" data-body="{body_var}"', 1)
        out = out.replace('<div class="head">', f'<div class="head head-{head_sys}">', 1)
        return out

    def build(self, out_path):
        out_path = Path(out_path).resolve()
        deck_res = self.deck.resolve()
        if out_path.suffix.lower() != ".html" or not (out_path == deck_res or deck_res in out_path.parents):
            raise SystemExit(f"FAIL output must be an .html file inside the deck folder: {out_path}")
        sections = "\n".join(self.render_slide(s, i) for i, s in enumerate(self.slides))
        leftover = sorted(set(re.findall(r"\{\{[A-Z_]+\}\}", sections)))
        if leftover:
            raise SystemExit(f"FAIL unfilled placeholders: {leftover}")
        template = (SKILL / "assets" / "template.html").read_text(encoding="utf-8")
        base_css = (SKILL / "assets" / "viewport-base.css").read_text(encoding="utf-8")
        title = self.outline.get("title") or self.brief.get("title") or "Slides"
        families = [self.fonts.get("display"), self.fonts.get("body")]
        html = (template
                .replace("{{LANG}}", self.lang)
                .replace("{{DIR}}", self.dir)
                .replace("{{TITLE}}", self.esc(title))
                .replace("{{FONTS_CSS}}", font_faces_css(families))
                .replace("{{THEME_CSS}}", theme_css(self.tokens, self.fonts))
                .replace("{{BASE_CSS}}", base_css)
                .replace("{{SLIDES}}", sections))
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(html, encoding="utf-8")
        return out_path


def tokens_from_lock_or_theme(deck, brief, lock):
    if lock and lock.get("tokens"):
        fonts = lock.get("fonts") or brief.get("fonts") or {}
        return lock["tokens"], fonts
    # Material path (lock v2): tokens come from assets/materials/<slug>.tokens.json
    # with the lock's dial choices applied; lock.tokens (when present, above)
    # is the snapshot of the same decision and always wins.
    mat = (lock or {}).get("material") or {}
    slug = str(mat.get("slug") or "")
    if slug and re.fullmatch(r"[A-Za-z0-9_-]+", slug):
        tok_file = SKILL / "assets" / "materials" / f"{slug}.tokens.json"
        if tok_file.is_file():
            data = load_json(tok_file)
            tokens = dict(data.get("tokens") or {})
            for dn, opt in (mat.get("dials") or {}).items():
                override = ((data.get("dials") or {}).get(dn) or {}).get(opt)
                if isinstance(override, dict):
                    tokens.update(override)
            lang = brief.get("lang") or ("ar" if brief.get("dir") == "rtl" else "en")
            fonts = lock.get("fonts") or brief.get("fonts") or \
                (data.get("fonts") or {}).get(lang) or {}
            return tokens, fonts
    # fallback: preset theme file named by brief.palette.name (seed only)
    name = str((brief.get("palette") or {}).get("name", "emerald-energy"))
    if not re.fullmatch(r"[A-Za-z0-9_-]+", name):
        name = "emerald-energy"  # refuse path separators / traversal in theme names
    css_file = SKILL / "assets" / "themes" / f"{name}.css"
    deck_theme = deck / "_droos-slides" / "theme.css"
    text = (deck_theme.read_text(encoding="utf-8") if deck_theme.is_file()
            else css_file.read_text(encoding="utf-8"))
    vars_ = parse_theme_file(text)
    keymap = {"paper": "paper", "surface": "surface", "ink": "ink",
              "ink2": "ink2", "accent": "accent", "accent-ink": "accentInk",
              "accent-on": "accentOn", "line": "line"}
    tokens = {v: vars_[k].lstrip("#").upper() for k, v in keymap.items() if k in vars_}
    fonts = brief.get("fonts") or {"display": "Cairo", "body": "Tajawal"}
    return tokens, fonts


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("deck", nargs="?", default=".", help="deck folder")
    ap.add_argument("--out", help="output html path (default <deck>/<slug>.html)")
    ap.add_argument("--only", help="comma-separated slide ids: build a preview subset "
                                    "(hero-first review: cover + signature slide)")
    args = ap.parse_args()
    deck = Path(args.deck).resolve()
    work = deck / "_droos-slides"
    for req in ("brief.json", "outline.json"):
        if not (work / req).is_file():
            print(f"FAIL missing {work / req}")
            sys.exit(1)
    brief = load_json(work / "brief.json")
    outline = load_json(work / "outline.json")
    if args.only:
        want = {s.strip() for s in args.only.split(",") if s.strip()}
        subset = [s for s in outline.get("slides") or [] if s.get("id") in want]
        if not subset:
            print(f"FAIL --only matched no slides: {args.only}")
            sys.exit(1)
        print(f"preview subset (--only): {', '.join(s.get('id', '?') for s in subset)}")
        outline = {**outline, "slides": subset}
    lock = load_json(work / "design-lock.json") if (work / "design-lock.json").is_file() else {}
    tokens, fonts = tokens_from_lock_or_theme(deck, brief, lock)
    slug = brief.get("slug") or slugify(brief.get("title") or outline.get("title"))
    out = Path(args.out) if args.out else deck / f"{slug}.html"
    b = Builder(deck, brief, outline, lock, tokens, fonts)
    b.build(out)
    print(f"OK {out} ({len(b.slides)} slides, {out.stat().st_size//1024}KB)")


if __name__ == "__main__":
    main()
