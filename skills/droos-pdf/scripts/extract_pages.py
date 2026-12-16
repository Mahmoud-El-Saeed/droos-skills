#!/usr/bin/env python3
"""Render a page range from a scanned Arabic PDF and produce an OCR draft.

Usage:
  extract_pages.py BOOK.pdf START END OUTDIR [--dpi 300] [--crops] [--no-ocr]
  extract_pages.py BOOK.pdf START END OUTDIR --probe      # TEXT_LAYER_CLEAN / TEXT_LAYER_GARBLED / SCANNED
  extract_pages.py BOOK.pdf START END OUTDIR --text-only  # draft_text.txt, no images/OCR
  [--force-ocr | --force-text]  # override the probe verdict

--probe extracts the range with pdftotext only and classifies it by length
AND quality (arabic_quality.py): a broken Arabic font encoding yields plenty
of characters but wrong codepoints, so >=200 chars/page alone is not enough.
TEXT_LAYER_GARBLED must take the scanned path (render + OCR + visual fix).
--text-only needs pdftotext alone and writes one section per page to
draft_text.txt.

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

# NOTE: PIL is imported lazily inside the --crops block so that --probe /
# --text-only work with pdftotext alone on minimal setups.


def run(cmd):
    print("+ " + " ".join(str(c) for c in cmd), flush=True)
    subprocess.run([str(c) for c in cmd], check=True)


def capture(cmd):
    """Run a command and return its stdout; exit loudly on failure."""
    result = subprocess.run([str(c) for c in cmd], check=False,
                            capture_output=True, text=True)
    if result.returncode != 0:
        detail = (result.stderr or result.stdout or "").strip().splitlines()
        sys.exit(f"command failed ({result.returncode}): {' '.join(map(str, cmd))}"
                 f" — {detail[0] if detail else 'no output'}")
    return result.stdout or ""


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("pdf", type=Path)
    ap.add_argument("start", type=int)
    ap.add_argument("end", type=int)
    ap.add_argument("outdir", type=Path)
    ap.add_argument("--dpi", type=int, default=300)
    ap.add_argument("--crops", action="store_true", help="also make 3 zoomed bands per page")
    ap.add_argument("--no-ocr", action="store_true")
    mode = ap.add_mutually_exclusive_group()
    mode.add_argument("--probe", action="store_true",
                      help="print TEXT_LAYER or SCANNED for the range and exit (pdftotext only)")
    mode.add_argument("--text-only", action="store_true",
                      help="write per-page text to draft_text.txt; no images/OCR (pdftotext only)")
    ap.add_argument("--force-ocr", action="store_true",
                    help="treat the range as SCANNED even if a text layer exists")
    ap.add_argument("--force-text", action="store_true",
                    help="treat the range as TEXT_LAYER_CLEAN even if it looks garbled")
    args = ap.parse_args()

    if args.start > args.end:
        sys.exit("start must be <= end")
    if not args.pdf.is_file():
        sys.exit(f"PDF not found: {args.pdf}")

    if args.probe or args.text_only:
        if shutil.which("pdftotext") is None:
            sys.exit("missing required tool: pdftotext")
        if args.probe:
            if args.force_ocr:
                print("SCANNED")
                return
            text = capture(["pdftotext", "-f", args.start, "-l", args.end,
                            args.pdf, "-"])
            # Length + quality: a broken Arabic encoding still yields chars.
            sys.path.insert(0, str(Path(__file__).resolve().parent))
            from arabic_quality import classify_text, garble_report
            verdict = classify_text(text)
            if args.force_text and verdict == "TEXT_LAYER_GARBLED":
                verdict = "TEXT_LAYER_CLEAN"
            print(verdict)
            rep = garble_report(text)
            print(f"chars={rep['total_chars']} arabic={rep['arabic_chars']} "
                  f"suspicious={rep['suspicious_chars']} "
                  f"ratio={rep['suspicious_ratio']:.4f}", file=sys.stderr)
            return
        args.outdir.mkdir(parents=True, exist_ok=True)
        out = args.outdir / "draft_text.txt"
        with out.open("w", encoding="utf-8") as fh:
            for page in range(args.start, args.end + 1):
                fh.write(f"===== page-{page} =====\n")
                fh.write(capture(["pdftotext", "-f", page, "-l", page,
                                  args.pdf, "-"]).replace("\f", ""))
                fh.write("\n")
        print(f"done: text written to {out}")
        return

    for tool in ("pdftoppm", "tesseract"):
        if shutil.which(tool) is None:
            sys.exit(f"missing required tool: {tool}")

    args.outdir.mkdir(parents=True, exist_ok=True)
    prefix = args.outdir / "page"
    run(["pdftoppm", "-f", args.start, "-l", args.end, "-r", args.dpi,
         "-png", args.pdf, prefix])

    rendered = sorted(args.outdir.glob("page-*.png"))
    if not rendered:
        sys.exit("pdftoppm produced no images")

    if args.crops:
        from PIL import Image  # lazy: only --crops needs Pillow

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
