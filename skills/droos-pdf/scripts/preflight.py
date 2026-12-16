#!/usr/bin/env python3
"""Check that the system tools droos-pdf needs are present.

Prints one short line per tool (PASS/FAIL/WARN) so only the output — never
this file — enters the model's context. Exits non-zero only when a tool
required by the selected --need level is missing.

Usage:
  preflight.py [--need core|ocr|render|extract|book|all]

Levels are explicit tool sets, not a cumulative ladder:
  core    python3, Pillow.Image, node, pdftotext, pdfinfo
  render  core + pdffonts
  extract core + pdftoppm + tesseract (default scanned path, incl. ara data)
  ocr     same set as extract
  book    render + gs + pikepdf + reportlab (CMYK cover, decor/folio layers)
  all     every tool above
"""
import argparse
import shutil
import subprocess
import sys

# name -> (is_python_module, needs_tesseract_lang_check)
TOOLS = [
    ("python3", False),
    ("PIL.Image", True),
    ("node", False),
    ("pdftotext", False),
    ("pdfinfo", False),
    ("pdffonts", False),
    ("pdftoppm", False),
    ("tesseract", False),
    ("gs", False),
    ("pikepdf", True),
    ("reportlab", True),
]
CORE = {"python3", "PIL.Image", "node", "pdftotext", "pdfinfo"}
NEEDS = {
    "core": set(CORE),
    "render": CORE | {"pdffonts"},
    "extract": CORE | {"pdftoppm", "tesseract"},
    "ocr": CORE | {"pdftoppm", "tesseract"},
    "book": CORE | {"pdffonts", "gs", "pikepdf", "reportlab"},
    "all": {name for name, _ in TOOLS},
}


def present(name, is_module):
    if is_module:
        try:
            __import__(name)
            return True
        except Exception:
            return False
    return shutil.which(name) is not None


def tesseract_has_arabic():
    try:
        out = subprocess.run(["tesseract", "--list-langs"], check=False,
                             capture_output=True, text=True).stdout
    except Exception:
        return False
    return "ara" in out.splitlines()


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--need", choices=sorted(NEEDS), default="core",
                    help="level whose missing tools fail (default: core)")
    args = ap.parse_args()
    required = NEEDS[args.need]

    failures = warnings = 0
    for name, is_module in TOOLS:
        ok = present(name, is_module)
        if ok:
            print(f"PASS {name}")
        elif name in required:
            print(f"FAIL {name} missing (required for --need {args.need})")
            failures += 1
        else:
            print(f"WARN {name} missing (optional for --need {args.need})")
            warnings += 1

    # The default extraction path runs tesseract with `-l ara`.
    if "tesseract" in required and present("tesseract", False):
        if tesseract_has_arabic():
            print("PASS tesseract ara data")
        else:
            print("FAIL tesseract ara data missing (required for --need "
                  f"{args.need})")
            failures += 1

    if failures:
        print(f"preflight: {failures} required tool(s) missing")
        sys.exit(1)
    print("preflight: ok" + (" (with warnings)" if warnings else ""))


if __name__ == "__main__":
    main()
