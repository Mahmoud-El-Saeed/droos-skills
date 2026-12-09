#!/usr/bin/env python3
"""slidelint — anti-slop gates for slide decks (Hallmark sloplint analog).

Three modes:

  audit <file.pptx> [--json] [--texts]
      Read-only report on an existing PPTX: per-slide shape boxes
      (0.5in buckets), the header-skeleton signature per slide, how
      much of the deck shares one head, fonts/colors, and template
      tells (tracked-caps labels, eyebrow kickers, middle-dot meta
      strings). Stdlib only — no python-pptx needed.

  check <deck_dir> [--pptx FILE] [--html FILE] [--json]
      Outline (+deliverable) gates: SG-HEADREP (shared head skeleton),
      SG-POINTS (points share), SG-KICKER (kicker share), SG-CAPS
      (tracked-caps kickers), SG-DOTMETA (middle-dot meta on cover),
      SG-WORDS (visible words vs density budget), SG-SOURCE (numeric
      claims without a source ref on the slide). FAIL blocks, REFLEX
      needs a waiver recorded in design-lock.json, NOTE is bookkeeping.
      Aggregated skeleton shares can also come from a PPTX via --pptx.

  kept <before.pptx> <after.pptx>
      Redesign guard: every text run in <before> must still exist in
      <after> (page numbers/brand footer excluded). Exit 1 lists what
      went missing.

Exit codes: 0 clean/audit-ok, 1 FAIL or missing kept-text, 2 usage/io.
"""
import argparse
import collections
import json
import re
import sys
import zipfile
import xml.etree.ElementTree as ET
from pathlib import Path

NS = {"a": "http://schemas.openxmlformats.org/drawingml/2006/main",
      "p": "http://schemas.openxmlformats.org/presentationml/2006/main"}
EMU_IN = 914400
CONTENT_LAYOUTS = {"agenda", "points", "stats-3", "image-cards", "chart",
                   "timeline", "compare", "flow"}
BANNED_DISPLAY = {"inter", "roboto", "open sans", "poppins", "lato", "montserrat"}
STYLE_HEADING = {"editorial": "top-clean", "bold-split": "statement-large",
                 "soft-cards": "centered"}


def _num(v):
    return int(v) / EMU_IN if v else 0.0


def _bucket(v):
    return round(v * 2) / 2


def pptx_slides(path):
    """Yield (texts_by_shape, boxes, fonts, colors) per slide."""
    z = zipfile.ZipFile(path)
    pres = z.read("ppt/presentation.xml")
    root = ET.fromstring(pres)
    sz = root.find(".//p:sldSz", NS)
    W = _num(sz.get("cx")) if sz is not None else 13.333
    names = sorted((n for n in z.namelist()
                    if re.match(r"ppt/slides/slide\d+\.xml$", n)),
                   key=lambda s: int(re.search(r"(\d+)", s).group(1)))
    slides = []
    for sn in names:
        r = ET.fromstring(z.read(sn))
        shapes = []
        for sp in r.findall(".//p:sp", NS):
            xfrm = sp.find(".//a:xfrm", NS)
            off = xfrm.find("a:off", NS) if xfrm is not None else None
            ext = xfrm.find("a:ext", NS) if xfrm is not None else None
            if off is None:
                continue
            box = (_bucket(_num(off.get("x"))), _bucket(_num(off.get("y"))),
                   _bucket(_num(ext.get("cx"))) if ext is not None else 0.0,
                   _bucket(_num(ext.get("cy"))) if ext is not None else 0.0)
            text = "".join(t.text or "" for t in sp.findall(".//a:t", NS)).strip()
            shapes.append((box, text))
        fonts = collections.Counter()
        colors = collections.Counter()
        for el in r.iter():
            if el.tag.endswith("}latin") and el.get("typeface"):
                fonts[el.get("typeface")] += 1
            if el.tag.endswith("}srgbClr") and el.get("val"):
                colors[el.get("val")] += 1
        slides.append({"shapes": shapes, "fonts": fonts, "colors": colors, "W": W})
    return slides


def head_signature(slide):
    return tuple(sorted(b for b, _ in slide["shapes"] if b[1] < 2.2))


def skeleton_signature(slide):
    return tuple(sorted(b for b, _ in slide["shapes"]))


def audit_report(path, texts=False):
    slides = pptx_slides(path)
    n = len(slides)
    interior = slides[1:-1] if n >= 5 else slides[1:]
    heads = collections.Counter(head_signature(s) for s in interior)
    skels = collections.Counter(skeleton_signature(s) for s in interior)
    dom_head, dom_head_n = (heads.most_common(1)[0] if heads else ((), 0))
    fonts, colors = collections.Counter(), collections.Counter()
    for s in slides:
        fonts.update(s["fonts"])
        colors.update(s["colors"])
    tells = {"tracked_caps": 0, "dotmeta": 0}
    tell_hits = []
    for i, s in enumerate(slides, 1):
        for box, text in s["shapes"]:
            if not text:
                continue
            if text.count("·") >= 2:
                tells["dotmeta"] += 1
                tell_hits.append(f"slide {i}: middle-dot meta {text[:60]!r}")
            letters = re.sub(r"[^A-Za-z]", "", text)
            if (len(letters) >= 4 and letters.isupper() and len(text) <= 40
                    and box[3] <= 0.6 and box[1] < 1.0):
                tells["tracked_caps"] += 1
                tell_hits.append(f"slide {i}: tracked-caps label {text[:60]!r}")
    lines = [f"audit: {path}", f"slides={n} interior={len(interior)}",
             f"dominant head skeleton: {dom_head_n}/{len(interior)} "
             f"({100*dom_head_n/max(1,len(interior)):.0f}% of interior)",
             f"distinct interior skeletons: {len(skels)}",
             f"fonts: {fonts.most_common(6)}",
             f"colors(top): {colors.most_common(8)}",
             f"tells: tracked_caps={tells['tracked_caps']} dotmeta={tells['dotmeta']}"]
    if dom_head_n and len(interior) >= 4 and dom_head_n / len(interior) > 0.75:
        lines.append("FINDING SG-HEADREP: >75% of interior slides share one head skeleton")
    elif dom_head_n and len(interior) >= 4 and dom_head_n / len(interior) > 0.6:
        lines.append("FINDING SG-HEADREP (reflex): >60% share one head skeleton — vary or waive")
    lines += [f"  {h}" for h in tell_hits[:20]]
    if texts:
        for i, s in enumerate(slides, 1):
            joined = " | ".join(t for _, t in s["shapes"] if t)[:180]
            lines.append(f"{i:02}. {joined!r}")
    return "\n".join(lines), {
        "slides": n, "interior": len(interior), "dominant_head": dom_head_n,
        "distinct_skeletons": len(skels), "fonts": dict(fonts),
        "colors": dict(colors.most_common(12)), "tells": tells,
        "tell_hits": tell_hits}


def _waived(lock, gate):
    for w in lock.get("waivers") or []:
        if isinstance(w, dict) and str(w.get("gate", "")).upper() == gate.upper():
            return True
    return False


def _effective_heading(slide, lock):
    var = (slide.get("variant") or {}).get("heading")
    if var:
        return str(var)
    if lock.get("headingSystem"):
        return str(lock["headingSystem"])
    if lock.get("style") in STYLE_HEADING:
        return STYLE_HEADING[lock["style"]]
    return "top-rule"


def check_deck(deck, pptx_path=None, html_path=None):
    deck = Path(deck)
    work = deck / "_droos-slides"
    brief = json.loads((work / "brief.json").read_text(encoding="utf-8")) if (work / "brief.json").is_file() else {}
    outline = json.loads((work / "outline.json").read_text(encoding="utf-8")) if (work / "outline.json").is_file() else {}
    lock = json.loads((work / "design-lock.json").read_text(encoding="utf-8")) if (work / "design-lock.json").is_file() else {}
    slides = outline.get("slides") or []
    interior = [s for s in slides if s.get("layout") in CONTENT_LAYOUTS]
    fails, reflex, notes = [], [], []

    def gate(gid, msg, tier):
        if _waived(lock, gid):
            notes.append(f"WAIVED {gid}: {msg}")
        elif tier == "FAIL":
            fails.append(f"{gid}: {msg}")
        else:
            reflex.append(f"{gid}: {msg}")

    # Only lock-v2 decks FAIL on repetition; legacy locks warn (their
    # builders defaulted to top-rule long before this gate existed).
    strict = int(lock.get("version", 1)) >= 2
    if len(interior) >= 4:
        heads = collections.Counter(_effective_heading(s, lock) for s in interior)
        dom, dom_n = heads.most_common(1)[0]
        share = dom_n / len(interior)
        msg = f"heading system '{dom}' on {dom_n}/{len(interior)} interior slides ({share:.0%})"
        if share > 0.75:
            gate("SG-HEADREP", msg + " (>75%)", "FAIL" if strict else "REFLEX")
        elif share > 0.6:
            gate("SG-HEADREP", msg + " (>60%)", "REFLEX")
        pts = [s for s in interior if s.get("layout") == "points"]
        if len(interior) >= 5 and len(pts) / len(interior) > 0.4:
            gate("SG-POINTS", f"points layout {len(pts)}/{len(interior)} interior slides (>40%)", "REFLEX")
        kicks = [s for s in interior if str(s.get("kicker") or "").strip()]
        if len(kicks) / len(interior) > 0.3:
            gate("SG-KICKER", f"kicker on {len(kicks)}/{len(interior)} interior slides (>30%)", "REFLEX")
        for s in interior:
            k = str(s.get("kicker") or "").strip()
            letters = re.sub(r"[^A-Za-z]", "", k)
            if len(letters) >= 4 and letters.isupper():
                gate("SG-CAPS", f"tracked-caps kicker on {s.get('id')}: {k[:40]!r}", "REFLEX")
                break
        # words vs density budget
        budget = {"low": 40, "medium": 90, "high": 160}.get(
            brief.get("density") or lock.get("density") or "medium", 90)
        for s in interior:
            words = 0
            for b in s.get("blocks") or []:
                stack = [b]
                while stack:
                    cur = stack.pop()
                    if isinstance(cur, dict):
                        for v in cur.values():
                            if isinstance(v, str):
                                words += len(re.sub(r"<[^>]+>", " ", v).split())
                            elif isinstance(v, (dict, list)):
                                stack.append(v)
                    elif isinstance(cur, list):
                        stack.extend(cur)
            if words > budget * 1.5:
                gate("SG-WORDS", f"{s.get('id')} ~{words} words > 1.5x {brief.get('density','medium')} budget ({budget})", "REFLEX")
                break
        # numeric claims need a source ref on the slide
        for s in slides:
            text = " ".join(re.findall(r"\d+(?:[.,]\d+)?\s*%", json.dumps(s, ensure_ascii=False)))
            if text and not s.get("sources"):
                gate("SG-SOURCE", f"{s.get('id')} carries %-figures without sources[]", "REFLEX")
                break
    # cover middle-dot meta
    for s in slides:
        for m in s.get("meta") or []:
            if str(m).count("·") >= 2:
                gate("SG-DOTMETA", f"cover meta joins with middle dots: {str(m)[:50]!r}", "REFLEX")
                break
    # banned display faces (interim font rule)
    disp = str(((lock.get("fonts") or {}).get("display") or ""))
    if disp.lower() in BANNED_DISPLAY:
        gate("SG-FONT", f"display face '{disp}' is a banned default (use a display face, body may stay)", "REFLEX")
    # PPTX skeleton share (measured, not declared)
    pptx_note = None
    if pptx_path and Path(pptx_path).is_file():
        rep = audit_report(str(pptx_path))[1]
        if rep["interior"] >= 4 and rep["dominant_head"]:
            share = rep["dominant_head"] / rep["interior"]
            pptx_note = (f"PPTX measured head skeleton: {rep['dominant_head']}/"
                         f"{rep['interior']} ({share:.0%})")
            if share > 0.75:
                gate("SG-HEADREP", pptx_note + " (>75%)", "FAIL" if strict else "REFLEX")
            elif share > 0.6:
                gate("SG-HEADREP", pptx_note + " (>60%)", "REFLEX")
    if pptx_note:
        notes.append(pptx_note)
    return fails, reflex, notes


def kept_check(before, after):
    def texts_of(p):
        out = []
        for s in pptx_slides(p):
            for _, t in s["shapes"]:
                t = re.sub(r"\s+", " ", t).strip()
                if not t or re.fullmatch(r"\d+\s*/\s*\d+", t):
                    continue
                out.append(t)
        return out
    b, a = texts_of(before), texts_of(after)
    aset = set(a)
    missing = [t for t in dict.fromkeys(b) if t not in aset]
    return missing, len(b), len(a)


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("audit")
    p.add_argument("file")
    p.add_argument("--json", action="store_true")
    p.add_argument("--texts", action="store_true")
    p = sub.add_parser("check")
    p.add_argument("deck")
    p.add_argument("--pptx")
    p.add_argument("--html")
    p.add_argument("--json", action="store_true")
    p = sub.add_parser("kept")
    p.add_argument("before")
    p.add_argument("after")
    args = ap.parse_args()
    try:
        if args.cmd == "audit":
            text, data = audit_report(args.file, texts=args.texts)
            print(json.dumps(data, ensure_ascii=False, indent=1) if args.json else text)
            return 0
        if args.cmd == "kept":
            missing, nb, na = kept_check(args.before, args.after)
            print(f"kept: before={nb} runs after={na} runs missing={len(missing)}")
            for m in missing[:20]:
                print(f"  MISSING: {m[:100]!r}")
            return 1 if missing else 0
        fails, reflex, notes = check_deck(args.deck, args.pptx, args.html)
    except (OSError, zipfile.BadZipFile, json.JSONDecodeError, ET.ParseError) as e:
        print(f"FAIL slidelint io/parse error: {e}")
        return 2
    if args.json:
        print(json.dumps({"fail": fails, "reflex": reflex, "notes": notes},
                         ensure_ascii=False, indent=1))
    else:
        for m in notes:
            print("NOTE:", m)
        for m in reflex:
            print("REFLEX:", m)
        for m in fails:
            print("FAIL:", m)
        print(f"slidelint: {'FAIL' if fails else 'PASS'} "
              f"({len(fails)} fail, {len(reflex)} reflex open)")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
