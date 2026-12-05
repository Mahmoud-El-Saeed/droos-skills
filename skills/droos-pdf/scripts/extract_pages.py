#!/usr/bin/env python3
"""Render a page range from a scanned Arabic PDF and produce an OCR draft.

Usage:
  extract_pages.py BOOK.pdf START END OUTDIR [--dpi 300] [--crops] [--no-ocr]

Outputs in OUTDIR:
  page-START.png ... page-END.png   rendered pages
  crops/                            three overlapping upscaled bands per page (with --crops)
  draft_ocr.txt                     tesseract draft, one section per page (unless --no-ocr)

OCR is a draft only. Always read the rendered images and correct it by hand,
especially verses, hadith wording, hadith numbers and footnotes.
"""
import argparse
import shutil
import subprocess
import sys
from pathlib import Path

from PIL import Image


def run(cmd):
    print("+ " + " ".join(str(c) for c in cmd), flush=True)
    subprocess.run([str(c) for c in cmd], check=True)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("pdf", type=Path)
    ap.add_argument("start", type=int)
    ap.add_argument("end", type=int)
    ap.add_argument("outdir", type=Path)
    ap.add_argument("--dpi", type=int, default=300)
    ap.add_argument("--crops", action="store_true", help="also make 3 zoomed bands per page")
    ap.add_argument("--no-ocr", action="store_true")
    args = ap.parse_args()

    if args.start > args.end:
        sys.exit("start must be <= end")
    for tool in ("pdftoppm", "tesseract"):
        if shutil.which(tool) is None:
            sys.exit(f"missing required tool: {tool}")
    if not args.pdf.is_file():
        sys.exit(f"PDF not found: {args.pdf}")

    args.outdir.mkdir(parents=True, exist_ok=True)
    prefix = args.outdir / "page"
    run(["pdftoppm", "-f", args.start, "-l", args.end, "-r", args.dpi,
         "-png", args.pdf, prefix])

    rendered = sorted(args.outdir.glob("page-*.png"))
    if not rendered:
        sys.exit("pdftoppm produced no images")

    if args.crops:
        cropdir = args.outdir / "crops"
        cropdir.mkdir(exist_ok=True)
        bands = [(0.0, 0.38), (0.30, 0.72), (0.64, 1.0)]
        for img_path in rendered:
            im = Image.open(img_path)
            w, h = im.size
            for i, (a, b) in enumerate(bands, 1):
                part = im.crop((0, int(h * a), w, int(h * b)))
                part = part.resize((int(part.width * 1.25), int(part.height * 1.25)),
                                   Image.LANCZOS)
                part.save(cropdir / f"{img_path.stem}_part{i}.png")
        print(f"crops written to {cropdir}", flush=True)

    if not args.no_ocr:
        draft = args.outdir / "draft_ocr.txt"
        with draft.open("w", encoding="utf-8") as out:
            for img_path in rendered:
                out.write(f"===== {img_path.stem} =====\n")
                out.flush()
                subprocess.run(["tesseract", str(img_path), "-", "-l", "ara",
                                "--psm", "6"],
                               stdout=out, check=True)
                out.write("\n")
        print(f"OCR draft written to {draft}", flush=True)

    print(f"done: {len(rendered)} page images in {args.outdir}", flush=True)


if __name__ == "__main__":
    main()
