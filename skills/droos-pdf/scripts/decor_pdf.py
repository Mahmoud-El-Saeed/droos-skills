#!/usr/bin/env python3
"""Decorative page background and folio for book PDFs.

Two independent layers, both drawn with reportlab and merged with pikepdf:

  --make OUT.pdf            write an A4 decor layer: ivory paper, large
                            zellige lattice, double margin frame, corner
                            rosettes. Used as an *underlay* so it always
                            sits behind the text.
  --apply IN OUT            underlay the decor layer on every page.
  --folio IN OUT            stamp a decorative folio (page number only,
                            inside a ring) on every page. Arabic-Indic
                            digits, matching the book's numbering.

Options:
  --decor PATH   reuse a decor PDF instead of generating one
  --start N      first folio number (default 1)
  --skip-first   leave page 1 (title page) without a folio
  --font PATH    TTF for the digits (default: Amiri, then Noto/DejaVu)

The decor is a real background layer, not a body background: it renders
full-bleed in the page margins, behind the text, and never over it.
"""
import argparse
import os
import shutil
import sys
from pathlib import Path

from reportlab.lib.colors import Color
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas

try:
    import pikepdf
except ImportError:  # pragma: no cover - environment guard
    sys.exit("pikepdf is required: pip install pikepdf")

# Theme palettes mirror the CSS :root vars of assets/themes/*.css so the
# decor layer belongs to the chosen theme, never a single global look.
THEMES = {
    "classic": {"paper": "#fcf8ef", "gold": "#a88954", "primary": "#4d6b59", "accent": "#9b5a3b"},
    "teal":    {"paper": "#fffdf8", "gold": "#b08d47", "primary": "#1e847f", "accent": "#c1543d"},
    "emerald": {"paper": "#fbfaf3", "gold": "#b08d57", "primary": "#0e6b56", "accent": "#8b5728"},
    "navy":    {"paper": "#fdfcf8", "gold": "#b8912f", "primary": "#173f66", "accent": "#7d4d18"},
    "slate":   {"paper": "#fbfbf9", "gold": "#c8963e", "primary": "#2f4858", "accent": "#7c4a20"},
}
PALETTE = THEMES["classic"]


def hex_color(value):
    value = value.lstrip("#")
    return Color(int(value[0:2], 16) / 255, int(value[2:4], 16) / 255,
                 int(value[4:6], 16) / 255)

W, H = A4

FONT_CANDIDATES = [
    "/usr/share/fonts/opentype/fonts-hosny-amiri/Amiri-Regular.ttf",
    "/usr/share/fonts/truetype/noto/NotoNaskhArabic-Regular.ttf",
    os.path.expanduser("~/.local/share/fonts/NotoSansArabic-Regular.ttf"),
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
]


def find_font(explicit=None):
    for path in ([explicit] if explicit else []) + FONT_CANDIDATES:
        if path and Path(path).exists():
            return path
    return None


def register_font(path):
    if not path:
        return "Helvetica"
    try:
        pdfmetrics.registerFont(TTFont("Folio", path))
        return "Folio"
    except Exception:
        return "Helvetica"


def colors():
    return (hex_color(PALETTE["paper"]), hex_color(PALETTE["gold"]),
            hex_color(PALETTE["primary"]), hex_color(PALETTE["accent"]))


def square(c, cx, cy, side, angle=0.0):
    c.saveState()
    c.translate(cx, cy)
    c.rotate(angle)
    h = side / 2.0
    c.rect(-h, -h, side, side, stroke=1, fill=0)
    c.restoreState()


def zellige(c, tile=52 * mm, alpha=0.20, lw=0.5):
    """Large eight-point star lattice: the book's background motif."""
    ivory, gold, primary, accent = colors()
    c.saveState()
    c.setStrokeColor(gold)
    c.setStrokeAlpha(alpha)
    c.setLineWidth(lw)
    step = tile
    nx = int(W / step) + 2
    ny = int(H / step) + 2
    side = step * 0.46
    for i in range(-1, nx):
        for j in range(-1, ny):
            cx = i * step + step / 2
            cy = j * step + step / 2
            square(c, cx, cy, side)
            square(c, cx, cy, side, 45)
            # faint link to the neighbouring star so the lattice reads
            # as one continuous ornament, not isolated tiles
            c.saveState()
            c.setStrokeAlpha(alpha * 0.45)
            square(c, cx, cy, side * 1.42, 45)
            c.restoreState()
    c.restoreState()


def rosette(c, cx, cy, r=6 * mm, alpha=0.5):
    ivory, gold, primary, accent = colors()
    c.saveState()
    c.setStrokeColor(gold)
    c.setStrokeAlpha(alpha)
    c.setLineWidth(0.7)
    c.circle(cx, cy, r * 0.30, stroke=1, fill=0)
    for k in range(4):
        c.saveState()
        c.translate(cx, cy)
        c.rotate(45 + k * 90)
        p = c.beginPath()
        p.moveTo(0, r * 0.30)
        p.curveTo(r * 0.62, r * 0.34, r * 0.62, r * 0.94, 0, r)
        p.curveTo(-r * 0.62, r * 0.94, -r * 0.62, r * 0.34, 0, r * 0.30)
        c.drawPath(p, stroke=1, fill=0)
        c.restoreState()
    c.setFillColor(accent)
    c.setFillAlpha(alpha)
    c.circle(cx, cy, r * 0.10, stroke=0, fill=1)
    c.restoreState()


def make_decor(path):
    ivory, gold, primary, accent = colors()
    c = canvas.Canvas(str(path), pagesize=A4)
    c.setFillColor(ivory)
    c.rect(0, 0, W, H, stroke=0, fill=1)
    zellige(c)

    # soft ivory wash over the text column keeps the lattice a texture,
    # never competition for the words
    c.saveState()
    c.setFillColor(ivory)
    c.setFillAlpha(0.45)
    c.rect(7 * mm, 7 * mm, W - 14 * mm, H - 14 * mm, stroke=0, fill=1)
    c.restoreState()

    c.setStrokeColor(gold)
    c.setStrokeAlpha(0.55)
    c.setLineWidth(1.0)
    c.rect(11 * mm, 11 * mm, W - 22 * mm, H - 22 * mm, stroke=1, fill=0)
    c.setStrokeColor(primary)
    c.setStrokeAlpha(0.30)
    c.setLineWidth(0.5)
    c.rect(13.6 * mm, 13.6 * mm, W - 27.2 * mm, H - 27.2 * mm, stroke=1, fill=0)

    for x in (11 * mm, W - 11 * mm):
        for y in (11 * mm, H - 11 * mm):
            rosette(c, x, y, 6 * mm, 0.45)
    c.showPage()
    c.save()
    return path


AR = str.maketrans("0123456789", "٠١٢٣٤٥٦٧٨٩")


def make_folio(path, count, start=1, skip_first=False, font_path=None):
    ivory, gold, primary, accent = colors()
    font = register_font(find_font(font_path))
    c = canvas.Canvas(str(path), pagesize=A4)
    for i in range(count):
        num = start + i
        if skip_first and i == 0:
            c.showPage()
            continue
        cx, cy, r = W / 2.0, 12.5 * mm, 4.6 * mm
        c.setFillColor(ivory)
        c.setFillAlpha(0.96)
        c.setStrokeColor(gold)
        c.setStrokeAlpha(0.75)
        c.setLineWidth(0.9)
        c.circle(cx, cy, r, stroke=1, fill=1)
        c.setFillColor(accent)
        c.setFillAlpha(1)
        c.setFont(font, 9.5)
        text = str(num).translate(AR)
        c.drawCentredString(cx, cy - 3.3, text)
        c.setFillColor(gold)
        c.setFillAlpha(0.55)
        for dx in (-r - 5, r + 5):
            c.circle(cx + dx, cy, 0.7, stroke=0, fill=1)
        c.showPage()
    c.save()
    return path


def merge(src, out, layer, underlay):
    with pikepdf.open(src) as pdf:
        with pikepdf.open(layer) as lay:
            pages = lay.pages
            for i, page in enumerate(pdf.pages):
                lp = pages[min(i, len(pages) - 1)]
                if underlay:
                    page.add_underlay(lp)
                else:
                    page.add_overlay(lp)
        pdf.save(out)
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("input", nargs="?")
    ap.add_argument("output", nargs="?")
    ap.add_argument("--make", metavar="OUT")
    ap.add_argument("--apply", nargs=2, metavar=("IN", "OUT"))
    ap.add_argument("--folio", nargs=2, metavar=("IN", "OUT"))
    ap.add_argument("--decor")
    ap.add_argument("--start", type=int, default=1)
    ap.add_argument("--skip-first", action="store_true")
    ap.add_argument("--font")
    ap.add_argument("--theme", default="classic", choices=sorted(THEMES),
                    help="theme palette for decor/folio (default classic)")
    args = ap.parse_args()
    global PALETTE
    PALETTE = THEMES.get(args.theme, THEMES["classic"])

    if args.make:
        make_decor(args.make)
        print(f"decor layer written: {Path(args.make).resolve()}")
        return

    if args.apply:
        src, out = args.apply
        if args.decor:
            layer = args.decor
        else:
            layer = str(Path(out).with_suffix(".decor.pdf"))
            make_decor(layer)
        merge(src, out, layer, underlay=True)
        if not args.decor:
            Path(layer).unlink(missing_ok=True)
        print(f"decor applied: {Path(out).resolve()}")
        return

    if args.folio:
        src, out = args.folio
        with pikepdf.open(src) as pdf:
            count = len(pdf.pages)
        layer = str(Path(out).with_suffix(".folio.pdf"))
        make_folio(layer, count, start=args.start,
                   skip_first=args.skip_first, font_path=args.font)
        merge(src, out, layer, underlay=False)
        Path(layer).unlink(missing_ok=True)
        print(f"folio stamped: {Path(out).resolve()} ({count} pages)")
        return

    ap.error("choose --make, --apply or --folio")


if __name__ == "__main__":
    main()
