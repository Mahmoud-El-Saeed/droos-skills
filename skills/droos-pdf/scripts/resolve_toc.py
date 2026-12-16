#!/usr/bin/env python3
"""Second TOC pass: fill toc page numbers from the rendered PDF itself.

Usage:
  resolve_toc.py BOOK.pdf META.json OUT_META.json

For every toc item in META.json it finds the first PDF page (1-based,
matching the printed footer "صفحة X من N") whose text contains the heading,
ignoring the TOC pages themselves, and writes that page (Arabic-Indic
digits) into the item's "page" in OUT_META.json. Run build+render, then
this, then build+render again; iterate until the printed table is stable.
Items whose heading is not found keep their page (blank if unset) and are
reported on stderr.
"""
import argparse
import json
import re
import shutil
import subprocess
import sys
import unicodedata
from pathlib import Path

ARABIC = str.maketrans("0123456789", "٠١٢٣٤٥٦٧٨٩")


def ar(num):
    return str(num).translate(ARABIC)


def norm_ar(text):
    text = "".join(c for c in unicodedata.normalize("NFKD", text)
                   if not unicodedata.combining(c))
    text = (text.replace("ـ", "").replace("إ", "ا").replace("أ", "ا")
                .replace("آ", "ا").replace("ة", "ه").replace("ى", "ي")
                .replace("ؤ", "و").replace("ئ", "ي"))
    return re.sub(r"[^\u0600-\u06ff0-9]", "", text)


def pdftotext_pages(pdf):
    if shutil.which("pdftotext") is None:
        sys.exit("missing required tool: pdftotext")
    out = subprocess.run(["pdftotext", str(pdf), "-"], check=False,
                         capture_output=True, text=True)
    if out.returncode != 0:
        sys.exit(f"pdftotext failed: {(out.stderr or '').strip()[:200]}")
    return (out.stdout or "").split("\f")


def heading_search_start(pages_norm, titles_norm):
    """First page index (0-based) after the TOC pages.

    The TOC page(s) contain most titles at once; body search must start
    after the last page that matches at least half of all titles.
    """
    if not titles_norm:
        return 0
    last_toc = -1
    for i, page in enumerate(pages_norm):
        hits = sum(1 for t in titles_norm if t and t in page)
        if hits >= max(2, len(titles_norm) // 2):
            last_toc = i
    return last_toc + 1


def find_heading_page(title, pages_norm, start=0):
    """1-based PDF page of the first occurrence of title at/after start."""
    needle = norm_ar(title)
    if len(needle) < 3:
        return None
    candidates = [needle]
    if needle.startswith("ال") and len(needle) > 4:
        candidates.append(needle[2:])  # heading printed without the article
    for cand in candidates:
        for i in range(start, len(pages_norm)):
            if cand in pages_norm[i]:
                return i + 1
    # Fall back to a short shingle (pdftotext sometimes drops a letter).
    for off in (0, 2, 4):
        shingle = needle[off:off + 8]
        if len(shingle) >= 6:
            for i in range(start, len(pages_norm)):
                if shingle in pages_norm[i]:
                    return i + 1
    return None


def resolve(pdf, meta):
    pages = pdftotext_pages(pdf)
    pages_norm = [norm_ar(p) for p in pages]
    toc = meta.get("toc") or []
    start = heading_search_start(pages_norm, [norm_ar(str(it.get("title", ""))) for it in toc])
    report = []
    for item in toc:
        title = str(item.get("title", ""))
        page = find_heading_page(title, pages_norm, start)
        old = item.get("page", "")
        if page is None:
            report.append(f"NOT FOUND: {title!r} (kept page={old!r})")
        else:
            item["page"] = ar(page)
            report.append(f"{title!r}: {old!r} -> {item['page']}")
    meta["toc_resolved"] = True
    return meta, report


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("pdf", type=Path)
    ap.add_argument("meta", type=Path)
    ap.add_argument("out_meta", type=Path)
    args = ap.parse_args()
    if not args.pdf.is_file():
        sys.exit(f"PDF not found: {args.pdf}")
    meta = json.loads(args.meta.read_text(encoding="utf-8"))
    meta, report = resolve(args.pdf, meta)
    args.out_meta.parent.mkdir(parents=True, exist_ok=True)
    args.out_meta.write_text(json.dumps(meta, ensure_ascii=False, indent=2) + "\n",
                             encoding="utf-8")
    for line in report:
        print(line, file=sys.stderr)
    print(f"resolved meta written: {args.out_meta.resolve()}")


if __name__ == "__main__":
    main()
