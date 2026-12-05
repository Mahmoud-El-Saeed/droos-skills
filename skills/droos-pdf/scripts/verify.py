#!/usr/bin/env python3
"""Verify lesson outputs.

Checks:
  - files exist and are non-trivial (txt is optional for transcript-only lessons)
  - HTML: no leftover placeholders, no external CDN URLs, local fonts,
    TOC anchors resolve, theme CSS present, print disables motion
  - PDF: plausible page count, footer "صفحة X من N", no browser-default header,
    fonts embedded

Usage:
  verify.py index.html index.pdf [نص_الصفحات_X_إلى_Y.txt] \
      --phrases "شروط التكفير" "خلاصة الدرس" --min-pages 8
"""
import argparse
import re
import shutil
import subprocess
import sys
import unicodedata
from pathlib import Path

INVISIBLE = ("\u200e", "\u200f", "\u202a", "\u202c")
ALLOWED = set("﴿﴾ﷺًٍََُِّْٰـ•—–«»،؛؟١٢٣٤٥٦٧٨٩٠←·")


def norm_ar(text):
    """Strip tashkeel and unify Arabic variants so fingerprints match."""
    text = "".join(c for c in unicodedata.normalize("NFKD", text)
                   if not unicodedata.combining(c))
    text = (text.replace("ـ", "").replace("إ", "ا").replace("أ", "ا")
                .replace("آ", "ا").replace("ة", "ه").replace("ى", "ي"))
    return re.sub(r"[^\u0600-\u06ff0-9]", "", text)


def run(cmd):
    return subprocess.run(cmd, check=False, capture_output=True, text=True)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("html", type=Path)
    ap.add_argument("pdf", type=Path)
    ap.add_argument("txt", type=Path, nargs="?", default=None)
    ap.add_argument("--phrases", nargs="*", default=[])
    ap.add_argument("--min-pages", type=int, default=8)
    ap.add_argument("--max-pages", type=int, default=80)
    ap.add_argument("--strict-quotes", action="store_true",
                    help="turn duplicated-quote notes into failures")
    ap.add_argument("--topic-start", action="store_true",
                    help="report topics whose heading is not near the top of a page")
    args = ap.parse_args()

    failures, notes = [], []

    for p in (args.html, args.pdf):
        if not p.is_file():
            failures.append(f"missing file: {p}")
        elif p.stat().st_size < 2000:
            failures.append(f"file suspiciously small: {p} ({p.stat().st_size} bytes)")
    if args.txt is not None and not args.txt.is_file():
        failures.append(f"missing file: {args.txt}")

    if failures:
        for f in failures:
            print("FAIL:", f)
        sys.exit(1)

    html = args.html.read_text(encoding="utf-8")

    leftovers = sorted(set(re.findall(r"\{\{[A-Z_]+\}\}", html)))
    if leftovers:
        failures.append(f"unfilled template placeholders: {leftovers}")

    external = re.findall(r'(?:src|href)="(https?://[^"]+)"', html)
    if external:
        failures.append(f"external URLs found (lesson must be offline): {external[:3]}")

    if "assets/fonts/" not in html:
        failures.append("HTML does not reference local fonts in assets/fonts/")

    if "{{" not in html and "--olive" not in html:
        failures.append("theme CSS does not appear to be injected")

    compact = html.replace(" ", "")
    if "@keyframes" in compact and "animation:none!important" not in compact:
        failures.append("HTML has animations but print CSS does not disable them (motion may leak into PDF)")

    anchors = set(re.findall(r'href="#([^"]+)"', html))
    ids = set(re.findall(r'\bid="([^"]+)"', html))
    broken = sorted(anchors - ids)
    if broken:
        failures.append(f"TOC anchors without matching ids: {broken}")

    for phrase in args.phrases:
        if phrase not in html:
            failures.append(f"HTML missing expected phrase: {phrase}")

    if shutil.which("pdfinfo"):
        info = run(["pdfinfo", str(args.pdf)]).stdout
        m = re.search(r"Pages:\s+(\d+)", info)
        pages = int(m.group(1)) if m else 0
        if not (args.min_pages <= pages <= args.max_pages):
            failures.append(f"PDF page count {pages} outside [{args.min_pages},{args.max_pages}]")
        else:
            notes.append(f"PDF pages: {pages}")
    else:
        notes.append("pdfinfo unavailable; skipped page count")

    if shutil.which("pdftotext"):
        text = run(["pdftotext", str(args.pdf), "-"]).stdout
        for ch in INVISIBLE:
            text = text.replace(ch, "")
        if not re.search(r"صفحة\s*\d+\s*من\s*\d+", text):
            failures.append("PDF footer missing page-number pattern")
        if re.search(r"\b\d{1,2}/\d{1,2}/\d{2,4}\b", text):
            failures.append("PDF appears to contain a default browser header (date)")
        for phrase in args.phrases:
            frag = phrase[:8]
            if frag and frag not in text:
                notes.append(f"pdftotext cannot match fragment {frag!r} (shaping, not necessarily missing)")
    else:
        notes.append("pdftotext unavailable; skipped text checks")

    if shutil.which("pdffonts"):
        fonts = run(["pdffonts", str(args.pdf)]).stdout
        names = ("Amiri", "Reem", "Tajawal", "Cairo", "Scheherazade")
        if not any(n in fonts for n in names):
            failures.append("PDF does not embed any expected Arabic font")
        else:
            notes.append("fonts embedded: " + ", ".join(n for n in names if n in fonts))
    else:
        notes.append("pdffonts unavailable; skipped font check")

    # Duplicate quotes — a NOTE, never an automatic deletion.
    quotes = re.findall(r"<q[^>]*>(.*?)</q>", html, re.S)
    seen = {}
    for q in quotes:
        plain = re.sub(r"<[^>]+>", "", q).strip()
        key = norm_ar(plain)[:14]
        if len(key) < 8:
            continue
        seen.setdefault(key, [0, plain])
        seen[key][0] += 1
    for count, original in seen.values():
        if count > 1:
            msg = f"quote repeated {count}x: «{original[:70]}»"
            (failures if args.strict_quotes else notes).append(msg)

    # Stray non-Arabic characters in the lesson body (typos from transcription).
    body = html.split("</nav>", 1)[-1].split('<p class="colophon"', 1)[0]
    body = re.sub(r"<style.*?</style>|<script.*?</script>", "", body, flags=re.S)
    body_text = re.sub(r"<[^>]+>", " ", body)
    common = {"skill", "PDF", "HTML", "CSS"}
    latin = sorted(set(re.findall(r"[A-Za-z]{3,}", body_text)) - common)
    other = sorted(set(c for c in body_text if ord(c) > 127
                       and not (0x600 <= ord(c) <= 0x6ff) and c not in ALLOWED))
    if latin or other:
        notes.append(f"unexpected characters in body: latin={latin[:5]} other={''.join(other[:12])!r}")

    # Topic headings should sit near the top of a page.
    if args.topic_start and shutil.which("pdftotext"):
        info = run(["pdfinfo", str(args.pdf)]).stdout
        pm = re.search(r"Pages:\s+(\d+)", info)
        total = int(pm.group(1)) if pm else 0
        page_texts = [norm_ar(run(["pdftotext", "-f", str(p), "-l", str(p),
                                   str(args.pdf), "-"]).stdout)[:250]
                      for p in range(1, total + 1)]
        for raw in re.findall(r'<span class="toc-title">(.*?)</span>', html, re.S):
            title = norm_ar(re.sub(r"<[^>]+>", "", raw))
            # pdftotext can drop a letter from a shaped Arabic heading, so use
            # several short shingles instead of one exact fingerprint.
            shingles = [title[i:i + 6] for i in (0, 2, 4, 6) if len(title[i:i + 6]) >= 5]
            if shingles and not any(any(sh in pt for sh in shingles) for pt in page_texts):
                notes.append(f"topic not near a page top: {title[:18]}")

    for n in notes:
        print("NOTE:", n)
    for f in failures:
        print("FAIL:", f)
    if failures:
        sys.exit(1)
    print("OK: all checks passed")


if __name__ == "__main__":
    main()
