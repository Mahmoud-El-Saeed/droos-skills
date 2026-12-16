#!/usr/bin/env python3
"""Assemble book/collection body.html from per-chapter fragments + manifest.

Usage:
  assemble_book.py MANIFEST.json OUT_BODY.html [--base DIR]

Manifest (book_manifest.json) shape:
  {"mode": "book" | "collection",
   "books": [{"id": "b1", "title": "...", "author": "...",
              "kicker": "الكتاب الأول",
              "fragments": ["chapter-01.html", "chapter-02.html"]}, ...]}
A single-book manifest may instead use top-level "fragments".
Fragment paths resolve against --base (default: the manifest's folder).

Fails loudly on: missing/duplicate fragments, unbalanced @aid markers,
or a book with no fragments. Book order comes from the manifest only;
this script never reorders anything inside a fragment.
"""
import argparse
import html as html_lib
import json
import re
import sys
from pathlib import Path

AID_OPEN = re.compile(r'<!--\s*@aid(?::[A-Za-z0-9_-]+)?\s*-->')
AID_CLOSE = re.compile(r'<!--\s*/@aid\s*-->')


def part_title_html(book, index):
    esc = html_lib.escape
    ordinal = book.get("kicker") or ""
    lines = ['<section class="part-title">']
    if ordinal:
        lines.append(f'  <p class="pt-num">{esc(str(ordinal))}</p>')
    lines.append(f'  <h2>{esc(str(book.get("title") or ""))}</h2>')
    author = str(book.get("author") or "").strip()
    if author:
        lines.append(f'  <p class="pt-author">{esc(author)}</p>')
    lines.append('</section>')
    return "\n".join(lines)


def normalize_books(manifest):
    books = manifest.get("books")
    if books:
        return books
    if manifest.get("fragments"):
        return [{"id": "b1", "fragments": manifest["fragments"]}]
    return []


def assemble(manifest, base):
    base = Path(base)
    books = normalize_books(manifest)
    if not books:
        sys.exit("manifest has no books/fragments")
    seen = set()
    parts = []
    multi = len(books) > 1
    for i, book in enumerate(books, 1):
        fragments = book.get("fragments") or []
        if not fragments:
            sys.exit(f"book {book.get('id', i)} has no fragments")
        if multi:
            parts.append(part_title_html(book, i))
        for name in fragments:
            path = Path(name)
            if not path.is_absolute():
                path = base / path
            key = str(path.resolve()) if path.exists() else str(path)
            if key in seen:
                sys.exit(f"duplicate fragment: {name}")
            seen.add(key)
            if not path.is_file():
                sys.exit(f"fragment not found: {path}")
            text = path.read_text(encoding="utf-8").strip()
            opens = len(AID_OPEN.findall(text))
            closes = len(AID_CLOSE.findall(text))
            if opens != closes:
                sys.exit(f"unbalanced @aid markers in {name}: {opens} open / {closes} close")
            parts.append(text)
    return "\n\n".join(parts) + "\n"


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("manifest", type=Path)
    ap.add_argument("out", type=Path)
    ap.add_argument("--base", type=Path, default=None,
                    help="folder fragments resolve against (default: manifest folder)")
    args = ap.parse_args()
    manifest = json.loads(args.manifest.read_text(encoding="utf-8"))
    base = args.base or args.manifest.parent
    body = assemble(manifest, base)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(body, encoding="utf-8")
    print(f"assembled body written: {args.out.resolve()}")


if __name__ == "__main__":
    main()
