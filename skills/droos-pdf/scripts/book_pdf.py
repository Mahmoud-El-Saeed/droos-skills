#!/usr/bin/env python3
"""Render a book-mode HTML to PDF with the book's folio and screen decor.

Usage:
  book_pdf.py INPUT.html OUTPUT.pdf [--variant print|screen]
             [--no-folio] [--first-folio N] [--allow-title-folio]

Steps:
  1. render_pdf.js --no-header-footer  (Chrome footer is replaced)
  2. stamp a decorative folio (page number only, in a ring, Arabic-Indic
     digits) on every page except the title page, via decor_pdf.py --folio
  3. for --variant screen, underlay the zellige + double-frame decor on
     every page via decor_pdf.py --apply (a real background layer behind
     the text, full-bleed, never over the words)

If pikepdf/reportlab are unavailable, falls back to the plain Chrome
footer so the build never breaks.
"""
import argparse
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
RENDER = HERE / "render_pdf.js"
DECOR = HERE / "decor_pdf.py"


def have_pdf_libs():
    try:
        import pikepdf  # noqa: F401
        import reportlab  # noqa: F401
        return True
    except Exception:
        return False


def run(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        sys.exit(f"failed: {' '.join(map(str, cmd))}\n{(r.stderr or r.stdout).strip()[-500:]}")
    return r.stdout.strip()


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("input")
    ap.add_argument("output")
    ap.add_argument("--variant", choices=("print", "screen"), default="print")
    ap.add_argument("--theme", choices=("classic", "teal", "emerald", "navy", "slate"),
                    default=None,
                    help="decor/folio palette (default: read <meta name=droos-theme> from INPUT)")
    ap.add_argument("--no-folio", action="store_true")
    ap.add_argument("--first-folio", type=int, default=1)
    ap.add_argument("--allow-title-folio", action="store_true",
                    help="also number page 1 (title page)")
    args = ap.parse_args()

    inp = Path(args.input)
    out = Path(args.output)
    if not inp.exists():
        sys.exit(f"HTML not found: {inp}")

    use_libs = have_pdf_libs() and not args.no_folio
    node_cmd = ["node", str(RENDER), str(inp), str(out)]
    if not use_libs:
        if not args.no_folio and not have_pdf_libs():
            print("NOTE: pikepdf/reportlab missing; using plain Chrome footer",
                  file=sys.stderr)
        run(node_cmd)
        print(f"PDF written: {out.resolve()}")
        return

    with tempfile.TemporaryDirectory(prefix="droos-book-") as td:
        td = Path(td)
        tmp_raw = td / "body.pdf"
        run(["node", str(RENDER), str(inp), str(tmp_raw), "--no-header-footer"])

        theme = args.theme
        if not theme:
            m = re.search(r'<meta\s+name="droos-theme"\s+content="([a-z]+)"', inp.read_text(encoding="utf-8"))
            theme = m.group(1) if m else "classic"

        cur = tmp_raw
        if args.variant == "screen":
            decorated = td / "decor.pdf"
            run([sys.executable, str(DECOR), "--apply", str(cur), str(decorated), "--theme", theme])
            cur = decorated

        final = out
        cmd = [sys.executable, str(DECOR), "--folio", str(cur), str(final),
               "--start", str(args.first_folio), "--theme", theme]
        if not args.allow_title_folio:
            cmd.append("--skip-first")
        run(cmd)

    print(f"PDF written: {out.resolve()}")
    print(f"Variant: {args.variant} (decor underlay)" if args.variant == "screen"
          else f"Variant: {args.variant}")


if __name__ == "__main__":
    main()
