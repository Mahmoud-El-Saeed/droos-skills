#!/usr/bin/env python3
"""Validate the droos-slides material catalog (assets/materials/).

Checks per material: index entry exists, md <= 8KB with required
frontmatter fields, tokens.json has every required token, contrast
pairs pass (ink on paper >= 7:1, accentInk on paper >= 4.5:1,
accentOn on accent >= 4.5:1), display face is not a banned default,
languages/axes values are valid.

Usage: materials.py check [--json]
Exit: 0 ok, 1 problems listed.
"""
import argparse
import json
import sys
from pathlib import Path

SKILL = Path(__file__).resolve().parent.parent
MAT = SKILL / "assets" / "materials"
REQUIRED_TOKENS = ["paper", "surface", "ink", "ink2", "accent",
                   "accentInk", "accentOn", "line", "paper2", "accent2"]
BANNED_DISPLAY = {"inter", "roboto", "open sans", "poppins", "lato", "montserrat"}
PAPER_BANDS = {"light", "mid", "dark"}
GENRES = {"editorial", "technical", "educational", "data", "narrative", "modern-minimal"}


def _lum(hexv):
    h = str(hexv).lstrip("#")
    if len(h) == 3:
        h = "".join(c * 2 for c in h)
    rgb = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    rgb = [c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4 for c in rgb]
    return 0.2126 * rgb[0] + 0.7152 * rgb[1] + 0.0722 * rgb[2]


def contrast(a, b):
    la, lb = _lum(a), _lum(b)
    hi, lo = max(la, lb), min(la, lb)
    return (hi + 0.05) / (lo + 0.05)


def check():
    problems = []
    idx_p = MAT / "index.json"
    if not idx_p.is_file():
        return [f"missing {idx_p}"]
    index = json.loads(idx_p.read_text(encoding="utf-8"))
    seen = set()
    for e in index:
        slug = e.get("slug", "?")
        if slug in seen:
            problems.append(f"{slug}: duplicate slug")
        seen.add(slug)
        md_p, tok_p = MAT / e.get("file", ""), MAT / e.get("tokens", "")
        if not md_p.is_file():
            problems.append(f"{slug}: missing {e.get('file')}")
            continue
        md = md_p.read_text(encoding="utf-8")
        if len(md.encode("utf-8")) > 8192:
            problems.append(f"{slug}: md over 8KB ({len(md.encode('utf-8'))} bytes)")
        for field in ("genre:", "paper:", "display:", "accent:", "posture:", "material:", "pictured:"):
            if field not in md:
                problems.append(f"{slug}: md frontmatter missing {field}")
        if not tok_p.is_file():
            problems.append(f"{slug}: missing {e.get('tokens')}")
            continue
        data = json.loads(tok_p.read_text(encoding="utf-8"))
        tokens = data.get("tokens") or {}
        for k in REQUIRED_TOKENS:
            if k not in tokens:
                problems.append(f"{slug}: token missing {k}")
        if all(k in tokens for k in ("paper", "ink", "accent", "accentInk", "accentOn")):
            pairs = [("ink/paper", tokens["ink"], tokens["paper"], 7.0),
                     ("accentInk/paper", tokens["accentInk"], tokens["paper"], 4.5),
                     ("accentOn/accent", tokens["accentOn"], tokens["accent"], 4.5)]
            for name, fg, bg, need in pairs:
                c = contrast(fg, bg)
                if c < need:
                    problems.append(f"{slug}: {name} contrast {c:.2f} < {need}")
        fonts = data.get("fonts") or {}
        for lang, pair in fonts.items():
            disp = str((pair or {}).get("display") or "")
            if lang == "en" and disp.lower() in BANNED_DISPLAY:
                problems.append(f"{slug}: banned display face {disp!r}")
        if e.get("genre") not in GENRES:
            problems.append(f"{slug}: genre {e.get('genre')!r} not in {sorted(GENRES)}")
        if (e.get("paper") or {}).get("band") not in PAPER_BANDS:
            problems.append(f"{slug}: paper band invalid")
        if not e.get("languages"):
            problems.append(f"{slug}: languages empty")
        for dn, dv in (data.get("dials") or {}).items():
            if not isinstance(dv, dict) or "default" not in dv:
                problems.append(f"{slug}: dial {dn} missing default")
    return problems


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("cmd", choices=["check"])
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()
    problems = check()
    if args.json:
        print(json.dumps({"problems": problems}, ensure_ascii=False, indent=1))
    elif problems:
        for p in problems:
            print("FAIL:", p)
        print(f"materials: {len(problems)} problem(s)")
    else:
        n = len(json.loads((MAT / "index.json").read_text(encoding="utf-8")))
        print(f"PASS: {n} materials valid")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
