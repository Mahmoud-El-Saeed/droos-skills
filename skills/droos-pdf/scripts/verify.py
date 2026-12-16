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
import json
import re
import shutil
import subprocess
import sys
import unicodedata
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
try:
    from arabic_quality import garble_report
except Exception:  # book checks degrade to a note-less skip
    garble_report = None
try:
    from resolve_toc import find_heading_page, heading_search_start
except Exception:
    find_heading_page = None
    heading_search_start = None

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


def _digits(text):
    return "".join(str(int(c)) if c.isdigit() else c for c in str(text)
                   ).translate(str.maketrans("٠١٢٣٤٥٦٧٨٩", "0123456789"))


def manifest_chapters(node):
    """Yield chapter dicts ({id, phrases}) anywhere in a manifest tree."""
    if isinstance(node, dict):
        chapters = node.get("chapters")
        if isinstance(chapters, list):
            for chapter in chapters:
                if isinstance(chapter, dict):
                    yield chapter
        for value in node.values():
            yield from manifest_chapters(value)
    elif isinstance(node, list):
        for item in node:
            yield from manifest_chapters(item)


def page_fill_ratios(pdf):
    """Content-bottom ratio (0..1) per PDF page via pdftotext -bbox.

    The footer zone (below 93% of page height) is excluded so the printed
    page number cannot mask a wasted gap above it.
    """
    result = run(["pdftotext", "-bbox", str(pdf), "-"])
    xml = result.stdout or ""
    ratios = []
    for page_match in re.finditer(r'<page[^>]*width="([\d.]+)"[^>]*height="([\d.]+)"[^>]*>(.*?)</page>',
                                  xml, re.S):
        height = float(page_match.group(2))
        body = page_match.group(3)
        ymax = 0.0
        words = 0
        for word in re.finditer(r'<word xMin="([\d.]+)" yMin="([\d.]+)" xMax="([\d.]+)" yMax="([\d.]+)">([^<]+)</word>', body):
            words += 1
            ymin, ymax_w = float(word.group(2)), float(word.group(4))
            if ymin > 0.93 * height:
                continue
            ymax = max(ymax, ymax_w)
        ratios.append((ymax / height if height else 0.0, words))
    return ratios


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
    # --- book mode (references/book.md) ---
    ap.add_argument("--book", action="store_true",
                    help="enable book checks: garble-free body, footnote pairing")
    ap.add_argument("--manifest", type=Path, default=None,
                    help="book_manifest.json: every chapter id + sampled verbatim phrases must appear")
    ap.add_argument("--meta", type=Path, default=None,
                    help="with --book: TOC page numbers must match actual heading pages")
    ap.add_argument("--aids-max", type=int, default=None,
                    help="fail when @aid blocks in the HTML exceed this count (brevity cap)")
    ap.add_argument("--allow-missing-toc", action="store_true",
                    help="pilot samples only: TOC entries for not-yet-produced sections may lack ids (NOTE not FAIL)")
    ap.add_argument("--check-fill", action="store_true",
                    help="fail pages whose content ends well above the page bottom (wasted gap)")
    ap.add_argument("--fill-min", type=float, default=0.72,
                    help="minimum content-bottom ratio for --check-fill (default 0.72)")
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
        if args.allow_missing_toc:
            notes.append(f"pilot sample: {len(broken)} TOC entries point to sections not yet produced: {broken}")
        else:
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

    pdf_text = None
    if shutil.which("pdftotext"):
        text = run(["pdftotext", str(args.pdf), "-"]).stdout
        pdf_text = text
        for ch in INVISIBLE:
            text = text.replace(ch, "")
        # lesson footer: "صفحة X من N"; book folio: Arabic-Indic page number
        # alone inside a ring (decor_pdf.py --folio), so accept either.
        lesson_footer = re.search(r"صفحة\s*\d+\s*من\s*\d+", text)
        arabic_folio = re.search(r"[\u0660-\u0669]", text) and bool(args.book or args.allow_missing_toc)
        if not lesson_footer and not arabic_folio:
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
        names = ("Amiri", "Reem", "Aref", "Tajawal", "Cairo", "Scheherazade")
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

    # --- Book-mode checks (references/book.md) ---
    if args.book and garble_report is not None:
        rep = garble_report(body_text)
        if rep["suspicious_ratio"] > 0.01:
            failures.append(
                f"book body looks garbled: suspicious ratio {rep['suspicious_ratio']:.4f} "
                f"({rep['suspicious_chars']} chars)")
        elif rep["total_chars"] >= 200:
            notes.append(f"book garble check ok (suspicious ratio {rep['suspicious_ratio']:.4f})")

    if args.book:
        fn_refs = [_digits(x) for x in re.findall(r'class="fnr"[^>]*>\(([^)]+)\)', html)]
        fn_defs = [_digits(x) for x in re.findall(r'class="fnum"[^>]*>\(([^)]+)\)', html)]
        if sorted(fn_refs) != sorted(fn_defs):
            failures.append(f"footnote refs/defs mismatch: refs={fn_refs} defs={fn_defs}")
        elif fn_refs:
            notes.append(f"footnotes paired: {len(fn_refs)}")

    if args.aids_max is not None:
        aid_count = len(re.findall(r'<!--\s*@aid(?::[A-Za-z0-9_-]+)?\s*-->', html))
        if aid_count > args.aids_max:
            failures.append(f"aid blocks {aid_count} exceed cap --aids-max {args.aids_max}")
        else:
            notes.append(f"aid blocks: {aid_count} (cap {args.aids_max})")

    if args.manifest:
        if not args.manifest.is_file():
            failures.append(f"missing manifest: {args.manifest}")
        else:
            manifest = json.loads(args.manifest.read_text(encoding="utf-8"))
            chapters = list(manifest_chapters(manifest))
            if not chapters:
                failures.append("manifest contains no chapters")
            ids_present = set(re.findall(r'\bid="([^"]+)"', html))
            body_norm = norm_ar(body_text)
            for chapter in chapters:
                cid = chapter.get("id")
                if cid and cid not in ids_present:
                    failures.append(f"manifest chapter id missing in HTML: {cid}")
                for phrase in chapter.get("phrases") or []:
                    if norm_ar(str(phrase)) not in body_norm:
                        failures.append(f"manifest phrase missing in HTML ({cid}): {str(phrase)[:40]!r}")

    if args.book and args.meta and find_heading_page and shutil.which("pdftotext"):
        if not args.meta.is_file():
            failures.append(f"missing meta: {args.meta}")
        else:
            meta = json.loads(args.meta.read_text(encoding="utf-8"))
            toc = meta.get("toc") or []
            full_text = pdf_text or run(["pdftotext", str(args.pdf), "-"]).stdout
            pages_norm = [norm_ar(t) for t in full_text.split("\f")]
            start = heading_search_start(pages_norm, [norm_ar(str(it.get("title", ""))) for it in toc]) \
                if heading_search_start else 0
            for item in toc:
                claimed_raw = str(item.get("page") or "")
                claimed = _digits(claimed_raw)
                if not claimed.isdigit():
                    continue  # unresolved entries are resolve_toc's job to report
                actual = find_heading_page(str(item.get("title", "")), pages_norm, start)
                if actual is not None and int(claimed) != actual:
                    failures.append(
                        f"TOC page mismatch for {str(item.get('title'))[:30]!r}: "
                        f"claimed {claimed} actual {actual}")

    if args.check_fill and shutil.which("pdftotext"):
        ratios = page_fill_ratios(args.pdf)
        full_text = pdf_text or run(["pdftotext", str(args.pdf), "-"]).stdout
        raw_pages = full_text.split("\f")
        for idx, (ratio, words) in enumerate(ratios):
            page_no = idx + 1
            if page_no == 1 or page_no == len(ratios) or words < 25:
                continue  # title page, last page, part-title/short pages
            page_head = norm_ar(raw_pages[idx][:400]) if idx < len(raw_pages) else ""
            if "فهرس" in (raw_pages[idx][:400] if idx < len(raw_pages) else ""):
                continue  # TOC pages legitimately end early
            if ratio and ratio < args.fill_min:
                failures.append(
                    f"page {page_no} fill {ratio:.0%} below {args.fill_min:.0%} "
                    f"(wasted gap before next page?)")

    # Topic headings should sit near the top of a page.
    if args.topic_start and shutil.which("pdftotext"):
        # Reuse the single full-document pass above; \f separates pages.
        full_text = pdf_text or run(["pdftotext", str(args.pdf), "-"]).stdout
        page_texts = [norm_ar(t)[:250] for t in full_text.split("\f")]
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
