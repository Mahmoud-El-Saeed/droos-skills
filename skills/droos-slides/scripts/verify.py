#!/usr/bin/env python3
"""Verify a droos-slides deck against its brief/outline/design-lock.

FAIL blocks delivery. Checks:
  content    no placeholders; outline titles present in order; notes
             complete on every slide when brief enables them, absent
             when disabled (whole-deck rule)
  brief      hex colours subset of lock tokens (white/black allowed);
             fonts subset of lock; layouts from the registered pool;
             slide count == outline; dir/lang match brief
  images     manifest complete; referenced files exist; no hotlinks;
             alt present (explicit decorative alt="" allowed)
  native     pptx zip valid; slide count matches; transitions +
             animations present when level != none; no external rels;
             embedded-font parts when embedding was attempted
Measured text overflow needs a renderer: when Playwright (python) is
available it checks bounding boxes; otherwise it WARNs (render via
render_pdf.js and eyeball / read screenshots at QA).

Usage: verify.py [deck_dir] [--html FILE] [--pptx FILE] [--strict]
"""
import argparse
import json
import re
import sys
import zipfile
from pathlib import Path

SKILL = Path(__file__).resolve().parent.parent
PLACEHOLDER = re.compile(r"\{\{[A-Z_]+\}\}|xxx|lorem|TODO|\[insert", re.I)


def load(p):
    return json.loads(Path(p).read_text(encoding="utf-8")) if Path(p).is_file() else None


def norm_hex(h):
    h = h.lstrip("#").upper()
    if len(h) == 3:
        h = "".join(c * 2 for c in h)
    return h


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("deck", nargs="?", default=".")
    ap.add_argument("--html")
    ap.add_argument("--pptx")
    ap.add_argument("--strict", action="store_true",
                    help="turn WARNs (e.g. unmeasured overflow) into FAILs")
    args = ap.parse_args()
    deck = Path(args.deck).resolve()
    work = deck / "_droos-slides"
    brief = load(work / "brief.json") or {}
    outline = load(work / "outline.json") or {}
    lock = load(work / "design-lock.json") or {}
    tokens = {}
    for k, v in (lock.get("tokens") or {}).items():
        tokens[k] = norm_hex(str(v))
    lock_families = set()
    for src in (lock.get("fonts") or {}, brief.get("fonts") or {}):
        lock_families.update(v for v in src.values() if v)

    fails, warns, notes = [], [], []

    def fail(m): fails.append(m)
    def warn(m): warns.append(m)

    html_path = Path(args.html) if args.html else None
    pptx_path = Path(args.pptx) if args.pptx else None
    if not html_path:
        cands = sorted(deck.glob("*.html"))
        html_path = cands[0] if cands else None
    if not pptx_path:
        cands = sorted(deck.glob("*.pptx"))
        # prefer the brief-slug pptx, else first
        pptx_path = cands[0] if cands else None
    if not html_path and not pptx_path:
        fail("no .html or .pptx deliverable found in deck folder")

    slides = outline.get("slides") or []
    total = len(slides)
    pool = {p.stem for p in (SKILL / "assets" / "snippets").glob("*.html")}
    pool |= {str(x) for x in (lock.get("experimentalLayouts") or [])}

    # ---------- HTML checks ----------
    html_text = ""
    if html_path and Path(html_path).is_file():
        html_text = Path(html_path).read_text(encoding="utf-8")
        bad = sorted(set(PLACEHOLDER.findall(html_text)))
        # 'xxx' inside base64 font data would false-positive; strip data URIs
        stripped = re.sub(r"base64,[A-Za-z0-9+/=]+", "base64,", html_text)
        bad = sorted(set(PLACEHOLDER.findall(stripped)))
        if bad:
            fail(f"HTML placeholders left: {bad[:5]}")
        ext = re.findall(r'(?:src|href)="(https?://[^"]+)"', stripped)
        if ext:
            fail(f"HTML external URLs (must be offline): {ext[:3]}")
        m = re.search(r'<html lang="([^"]+)" dir="([^"]+)"', html_text)
        if m:
            if brief.get("lang") and m.group(1) != brief["lang"]:
                fail(f"HTML lang {m.group(1)} != brief {brief['lang']}")
            if brief.get("dir") and m.group(2) != brief["dir"]:
                fail(f"HTML dir {m.group(2)} != brief {brief['dir']}")
        else:
            fail("HTML missing <html lang dir>")
        layouts_used = re.findall(r'data-layout="([^"]+)"', html_text)
        if total and len(layouts_used) != total:
            fail(f"HTML slide sections {len(layouts_used)} != outline {total}")
        for lay in set(layouts_used):
            if pool and lay not in pool:
                fail(f"HTML layout not in registered pool: {lay}")
        # titles in order
        pos = 0
        for s in slides:
            t = re.sub(r"<[^>]+>", "", s.get("title", "")).strip()
            if not t:
                continue
            idx = html_text.find(t[:24], pos)
            if idx < 0:
                fail(f"HTML missing/out-of-order title: {t[:40]}")
                break
            pos = idx
        # notes whole-deck rule
        note_texts = re.findall(r'<aside class="notes">(.*?)</aside>', html_text, re.S)
        if brief.get("notes"):
            if len(note_texts) != total:
                fail(f"notes on but {len(note_texts)} asides != {total} slides")
            elif any(not n.strip() for n in note_texts):
                fail("notes on but some slides have empty notes")
        else:
            if any(n.strip() for n in note_texts):
                fail("notes OFF in brief but HTML carries note text")
        # colours subset of tokens
        if tokens:
            allowed = set(tokens.values()) | {"FFFFFF", "000000"}
            used = {norm_hex(h) for h in re.findall(r"#([0-9a-fA-F]{3,6})\b", stripped)}
            extra = sorted(used - allowed)
            if extra:
                fail(f"HTML colours outside lock tokens: {extra[:6]}")
        # fonts subset of lock
        if lock_families:
            fams = {f.strip().strip('"') for f in
                    re.findall(r'@font-face\{font-family:"([^"]+)"', html_text)}
            extra = fams - lock_families
            if extra:
                fail(f"HTML @font-face families outside lock: {sorted(extra)}")
        # images exist + alt
        for src, alt in re.findall(r'<img[^>]+src="([^"]+)"[^>]*alt="([^"]*)"', html_text):
            if src.startswith(("http://", "https://", "data:")):
                fail(f"HTML hotlinked/remote image: {src[:60]}")
                continue
            if not (deck / src).is_file():
                fail(f"HTML image missing on disk: {src}")
        imgs_no_alt = re.findall(r"<img(?![^>]*alt=)[^>]*>", html_text)
        if imgs_no_alt:
            fail(f"HTML {len(imgs_no_alt)} <img> without alt attribute")
        # measured overflow (best effort)
        try:
            from playwright.sync_api import sync_playwright  # noqa
            with sync_playwright() as pw:
                b = pw.chromium.launch()
                pg = b.new_page(viewport={"width": 1920, "height": 1080})
                pg.goto("file://" + str(html_path))
                pg.wait_for_timeout(600)
                over = pg.evaluate("""() => {
                  const bad = [];
                  document.querySelectorAll('.slide').forEach((sl, i) => {
                    sl.querySelectorAll('*').forEach(el => {
                      const r = el.getBoundingClientRect();
                      if (r.width && (r.right > innerWidth + 4 || r.bottom > innerHeight + 4))
                        bad.push(i + ':' + (el.className || el.tagName));
                    });
                  });
                  return bad.slice(0, 8);
                }""")
                b.close()
            if over:
                fail(f"HTML overflow beyond stage: {over}")
            else:
                notes.append("HTML measured overflow: none")
        except Exception:
            warn("HTML measured overflow not checked (no python playwright); "
                 "render PDF/screenshots and inspect visually")
    elif html_path:
        fail(f"HTML declared but missing: {html_path}")

    # ---------- PPTX checks ----------
    if pptx_path and Path(pptx_path).is_file():
        try:
            z = zipfile.ZipFile(pptx_path)
            names = z.namelist()
        except zipfile.BadZipFile:
            fail(f"PPTX not a valid zip: {pptx_path}")
            names = []
        slide_xmls = sorted(n for n in names if re.match(r"ppt/slides/slide\d+\.xml$", n))
        if total and len(slide_xmls) != total:
            fail(f"PPTX slides {len(slide_xmls)} != outline {total}")
        level = brief.get("animationLevel") or "calm"
        trans = anims = 0
        for n in slide_xmls:
            xml = z.read(n).decode("utf-8", "ignore")
            trans += xml.count("<p:transition")
            anims += xml.count("presetID")
        if level != "none" and slide_xmls:
            if trans < len(slide_xmls):
                fail(f"PPTX transitions {trans} < slides {len(slide_xmls)} (level={level})")
            if anims == 0:
                fail("PPTX has zero animations but level != none")
            else:
                notes.append(f"PPTX transitions={trans} animation effects={anims}")
        # speaker notes parts
        note_parts = [n for n in names if re.match(r"ppt/notesSlides/notesSlide\d+\.xml$", n)]
        note_texts = []
        for n in note_parts:
            xml = z.read(n).decode("utf-8", "ignore")
            txts = re.findall(r"<a:t>([^<]*)</a:t>", xml)
            note_texts.append(" ".join(txts).strip())
        if brief.get("notes"):
            if len([t for t in note_texts if t]) != total:
                fail(f"notes on but {len([t for t in note_texts if t])} non-empty "
                     f"notesSlides != {total} slides")
        elif any(note_texts):
            fail("notes OFF in brief but PPTX carries note text")
        # external rels (hotlinks)
        for n in names:
            if n.endswith(".rels"):
                rels = z.read(n).decode("utf-8", "ignore")
                ext = re.findall(r'Target="(https?://[^"]+)"[^>]*TargetMode="External"', rels)
                ext += re.findall(r'TargetMode="External"[^>]*Target="(https?://[^"]+)"', rels)
                if ext:
                    fail(f"PPTX external rel in {n}: {ext[:2]}")
        fonts_part = [n for n in names if n.startswith("ppt/fonts/")]
        if fonts_part:
            notes.append(f"PPTX embedded fonts: {len(fonts_part)} part(s)")
        else:
            warn("PPTX has no embedded fonts (ok if lock did not request embedding)")
        if lock.get("embedFonts") and not fonts_part:
            fail("design-lock requests embedFonts but PPTX has no /ppt/fonts parts")
    elif pptx_path:
        fail(f"PPTX declared but missing: {pptx_path}")

    # ---------- images manifest ----------
    mf = work / "images" / "manifest.json"
    used_files = set()
    for s in slides:
        if s.get("image"):
            used_files.add(s["image"])
        for b in s.get("blocks") or []:
            if b.get("image"):
                used_files.add(b["image"])
    if used_files:
        if not mf.is_file():
            warn(f"{len(used_files)} images used but no manifest.json (licences unrecorded)")
        else:
            data = load(mf)
            entries = data if isinstance(data, list) else (data or {}).get("images", [])
            have = {e.get("file") for e in entries}
            missing = sorted(used_files - have)
            if missing:
                fail(f"images missing from manifest: {missing}")
            for e in entries:
                if e.get("file") in used_files and e.get("tier") == "attribution-required" \
                        and not e.get("attribution_text"):
                    fail(f"attribution-required image lacks attribution_text: {e['file']}")

    # ---------- anti-convergence gates (slidelint) ----------
    # Novelty is judged here, not just lock compliance: shared-head
    # skeleton share, points share, kicker share, tracked caps,
    # middle-dot meta, word budget, unsourced figures, banned display
    # faces. REFLEX findings become WARNs (delivery report must name
    # them or record a waiver in design-lock.json waivers[]).
    try:
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        import slidelint as _sl
        sf, sr, sn = _sl.check_deck(
            deck,
            str(pptx_path) if pptx_path and Path(pptx_path).is_file() else None,
            str(html_path) if html_path and Path(html_path).is_file() else None)
        for m in sn:
            notes.append("slidelint " + m)
        for m in sr:
            warn("slidelint REFLEX " + m)
        for m in sf:
            fail("slidelint " + m)
    except Exception as e:
        warn(f"slidelint check unavailable: {e}")

    for n in notes:
        print("NOTE:", n)
    for w in warns:
        print("FAIL:" if args.strict else "WARN:", w)
        if args.strict:
            fails.append(w)
    for f in fails:
        print("FAIL:", f)
    if fails:
        print(f"verify: FAIL ({len(fails)} failures)")
        sys.exit(1)
    print("PASS: all checks passed" + (f" ({len(warns)} warnings)" if warns else ""))


if __name__ == "__main__":
    main()
