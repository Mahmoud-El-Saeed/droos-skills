#!/usr/bin/env python3
"""Print cover helpers for book mode: standalone cover artwork + CMYK PDF.

  make_cover.py --meta META.json --html COVER.html [--theme classic] [--bleed-mm 3]
  make_cover.py --convert COVER_RGB.pdf COVER_CMYK.pdf [--profile ICC]
  make_cover.py --check COVER_CMYK.pdf

--html writes a one-page cover sized trim+bleed (default A4 210x297 + 3mm
bleed = 216x303mm). Render it at that exact size, no margins, no footer:
  node render_pdf.js COVER.html cover-rgb.pdf --width 216mm --height 303mm \
       --top 0mm --bottom 0mm --left 0mm --right 0mm --no-header-footer
--convert runs Ghostscript with CMYK output intent (profile auto-detected:
FOGRA39 coated if present, else Ghostscript's default CMYK). Spine width
is only computable once the final page count is fixed; the full wrap
(back+spine+front) is produced at full-production time, not for a pilot.
--check verifies the file really has CMYK separations (gs inkcov).
"""
import argparse
import html as html_lib
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

SKILL = Path(__file__).resolve().parent.parent
THEMES = SKILL / "assets" / "themes"

PROFILE_CANDIDATES = [
    "/usr/share/color/icc/FOGRA39L_coated.icc",
    "/usr/share/color/icc/colord/FOGRA39L_coated.icc",
    "/usr/share/texlive/texmf-dist/tex/generic/colorprofiles/FOGRA39L_coated.icc",
    "/usr/share/color/icc/ghostscript/default_cmyk.icc",
]


def find_profile(explicit):
    if explicit:
        return explicit
    for candidate in PROFILE_CANDIDATES:
        if Path(candidate).is_file():
            return candidate
    return None


def theme_css_text(meta_path, theme_name):
    name = (theme_name or "").strip()
    if not name:
        return (THEMES / "classic.css").read_text(encoding="utf-8")
    path = Path(name)
    if path.is_file():
        return path.read_text(encoding="utf-8")
    sided = Path(meta_path).parent / name
    if sided.is_file():
        return sided.read_text(encoding="utf-8")
    stem = name if name.endswith(".css") else f"{name}.css"
    return (THEMES / stem).read_text(encoding="utf-8")


def cover_html(meta, css, bleed_mm):
    esc = html_lib.escape
    w = 210 + 2 * bleed_mm
    h = 297 + 2 * bleed_mm
    title = esc(str(meta.get("title") or ""))
    subtitle = esc(str(meta.get("subtitle") or ""))
    author = esc(str(meta.get("author") or ""))
    publisher = esc(str(meta.get("publisher") or ""))
    edition = esc(str(meta.get("edition") or ""))
    pub = " — ".join(p for p in (publisher, edition) if p)
    lines = [
        "<!DOCTYPE html>",
        '<html lang="ar" dir="rtl"><head><meta charset="UTF-8">',
        f"<title>{title}</title>",
        "<style>",
        css,
        "@page{size:" + f"{w}mm {h}mm" + ";margin:0}",
        "html,body{margin:0;padding:0}",
        f".cover-art{{position:relative;width:{w}mm;height:{h}mm;"
        f"background:var(--paper);overflow:hidden}}",
        ".cover-frame{position:absolute;inset:" + f"{bleed_mm + 4}mm"
        + ";border:2px solid var(--gold);outline:1px solid var(--gold);"
        "outline-offset:4px;display:flex;flex-direction:column;"
        "align-items:center;justify-content:center;text-align:center;"
        f"padding:12mm}}",
        ".cover-art h1{font-family:\"Aref Ruqaa\",\"Reem Kufi\",\"Tajawal\",serif;"
        "font-size:34pt;line-height:1.7;color:var(--olive-dark);margin:0 0 8mm}",
        ".cover-art .c-sub{font-size:16pt;color:var(--clay-dark);margin:0 0 14mm;line-height:1.9}",
        ".cover-art .c-author{font-family:\"Reem Kufi\",\"Tajawal\",sans-serif;"
        "font-size:16pt;color:var(--olive-dark);margin:0 0 4mm}",
        ".cover-art .c-pub{font-family:\"Cairo\",\"Tajawal\",sans-serif;"
        "font-size:12pt;color:var(--brown-soft,var(--gold));margin:0}",
        "</style></head><body>",
        '<div class="cover-art"><div class="cover-frame">',
        f"<h1>{title}</h1>",
    ]
    if subtitle:
        lines.append(f'<p class="c-sub">{subtitle}</p>')
    if author:
        lines.append(f'<p class="c-author">{author}</p>')
    if pub:
        lines.append(f'<p class="c-pub">{pub}</p>')
    lines.append("</div></div></body></html>")
    return "\n".join(lines) + "\n"


def convert(inp, out, profile):
    if shutil.which("gs") is None:
        sys.exit("missing required tool: gs (ghostscript) for CMYK conversion")
    cmd = ["gs", "-o", str(out), "-sDEVICE=pdfwrite",
           "-dPDFSETTINGS=/prepress",
           "-sColorConversionStrategy=CMYK",
           "-dProcessColorModel=/DeviceCMYK",
           "-dEmbedAllFonts=true", "-dSubsetFonts=true"]
    prof = find_profile(profile)
    if prof:
        # gs >= 10 defaults to SAFER and refuses to read the profile file.
        cmd.append(f"--permit-file-read={prof}")
        cmd.append(f"-sOutputICCProfile={prof}")
    cmd.append(str(inp))
    print("+ " + " ".join(cmd), flush=True)
    result = subprocess.run(cmd, check=False, capture_output=True, text=True)
    if result.returncode != 0:
        detail = (result.stderr or result.stdout or "").strip()
        sys.exit(f"ghostscript failed: {detail[-500:]}")
    print(f"CMYK cover written: {out.resolve()}" + (f" (profile: {prof})" if prof else " (no ICC profile found, gs default CMYK)"))


def check(pdf):
    if shutil.which("gs") is None:
        sys.exit("missing required tool: gs (ghostscript)")
    result = subprocess.run(
        ["gs", "-o", "-", "-sDEVICE=inkcov", "-dBATCH", "-dNOPAUSE", str(pdf)],
        check=False, capture_output=True, text=True)
    out = (result.stdout or "") + (result.stderr or "")
    print(out.strip())
    if re.search(r"\bCMYK\b", out) or re.search(r"(?:\d+\.\d+\s+){3}\d+\.\d+", out):
        print("OK: CMYK separations present")
        return
    sys.exit("FAIL: no CMYK separations found (file is probably still RGB)")


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--meta", type=Path)
    ap.add_argument("--html", type=Path, help="write standalone cover HTML here")
    ap.add_argument("--theme", default=None)
    ap.add_argument("--bleed-mm", type=float, default=3)
    ap.add_argument("--convert", nargs=2, metavar=("IN.pdf", "OUT.pdf"))
    ap.add_argument("--profile")
    ap.add_argument("--check", type=Path)
    args = ap.parse_args()
    if args.convert:
        convert(Path(args.convert[0]), Path(args.convert[1]), args.profile)
        return
    if args.check:
        check(args.check)
        return
    if not args.meta or not args.html:
        sys.exit("give --meta + --html, or --convert IN OUT, or --check PDF")
    meta = json.loads(args.meta.read_text(encoding="utf-8"))
    theme = args.theme or str(meta.get("theme") or "").strip() or "classic"
    css = theme_css_text(args.meta, theme)
    args.html.parent.mkdir(parents=True, exist_ok=True)
    args.html.write_text(cover_html(meta, css, args.bleed_mm), encoding="utf-8")
    font_dst = args.html.parent / "assets" / "fonts"
    font_dst.mkdir(parents=True, exist_ok=True)
    for f in (SKILL / "assets" / "fonts").glob("*.woff2"):
        shutil.copy2(f, font_dst / f.name)
    print(f"cover HTML written: {args.html.resolve()}")


if __name__ == "__main__":
    main()
