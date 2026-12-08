#!/usr/bin/env python3
"""WCAG contrast check / repair / palette derivation for droos-slides.

Palettes are derived from the topic locally (no external API): seed ->
harmony -> tokens -> contrast repair loop. This script is that math.

Usage:
  check_contrast.py tokens.json            # check a {token: #HEX} map
  check_contrast.py --fix tokens.json      # print repaired tokens JSON
  check_contrast.py --derive "#6E1F2E"     # derive tokens from a seed
  check_contrast.py --derive "#0E6B4F" --paper "#FAF6EE"

Token roles (design-system.md):
  paper/surface backgrounds, ink (body text, >=7:1), ink2 (secondary,
  >=4.5:1), accent (fills/large shapes), accentInk (small text on
  paper, >=4.5:1), accentOn (text on accent, >=4.5:1), line (hairline,
  decorative only). Exit 1 when a required pair fails (check mode).
"""
import argparse
import colorsys
import json
import sys
from pathlib import Path


def hx(c):
    c = c.lstrip("#")
    if len(c) == 3:
        c = "".join(ch * 2 for ch in c)
    return tuple(int(c[i:i + 2], 16) / 255 for i in (0, 2, 4))


def to_hex(rgb):
    return "#" + "".join(f"{round(max(0, min(1, v)) * 255):02X}" for v in rgb)


def lum(rgb):
    def f(v):
        return v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4
    r, g, b = (f(v) for v in rgb)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def ratio(a, b):
    la, lb = lum(hx(a)), lum(hx(b))
    hi, lo = max(la, lb), min(la, lb)
    return (hi + 0.05) / (lo + 0.05)


# (fg_token, bg_token, minimum)
PAIRS = [("ink", "paper", 7.0), ("ink", "surface", 7.0),
         ("ink2", "paper", 4.5), ("accentInk", "paper", 4.5),
         ("accentInk", "surface", 4.5), ("accentOn", "accent", 4.5)]


def check(tokens):
    rows, ok_all = [], True
    for fg, bg, need in PAIRS:
        if fg not in tokens or bg not in tokens:
            rows.append((fg, bg, need, None, False))
            ok_all = False
            continue
        r = ratio(tokens[fg], tokens[bg])
        ok = r >= need
        ok_all = ok_all and ok
        rows.append((fg, bg, need, round(r, 2), ok))
    return rows, ok_all


def shift_lightness(hexcol, dl):
    r, g, b = hx(hexcol)
    h, l, s = colorsys.rgb_to_hls(r, g, b)
    l = max(0.0, min(1.0, l + dl))
    return to_hex(colorsys.hls_to_rgb(h, l, s))


def fix_pair(fg, bg, need):
    """Move fg lightness (hue kept) until it passes on bg."""
    if ratio(fg, bg) >= need:
        return fg
    step = -0.01 if lum(hx(bg)) > 0.35 else 0.01  # darker on light bg
    cur = fg
    for _ in range(60):
        cur = shift_lightness(cur, step)
        if ratio(cur, bg) >= need:
            return cur
    return cur


def fix_tokens(tokens):
    t = dict(tokens)
    # ink first (anchor), then ink2, accentInk vs paper/surface, accentOn.
    t["ink"] = fix_pair(t.get("ink", "#1A1A1A"), t.get("paper", "#FFFFFF"), 7.0)
    t["ink2"] = fix_pair(t.get("ink2", "#555555"), t.get("paper", "#FFFFFF"), 4.5)
    base = t.get("accentInk", t.get("accent", "#333333"))
    t["accentInk"] = base
    for bg in ("paper", "surface"):
        if bg in t:
            t["accentInk"] = fix_pair(t["accentInk"], t[bg], 4.5)
    if "accent" in t:
        t["accentOn"] = fix_pair(t.get("accentOn", "#FFFFFF"), t["accent"], 4.5)
    return t


def derive(seed, paper=None):
    """Seed -> harmonious token set (split-complementary accent pair)."""
    sr, sg, sb = hx(seed)
    h, l, s = colorsys.rgb_to_hls(sr, sg, sb)
    if paper is None:
        # warm paper: seed hue at very low saturation, high lightness
        paper = to_hex(colorsys.hls_to_rgb(h, 0.96, min(s, 0.18) * 0.5))
    paper_rgb = hx(paper)
    ph, pl, ps = colorsys.rgb_to_hls(*paper_rgb)
    ink = to_hex(colorsys.hls_to_rgb(h, 0.13, max(s * 0.55, 0.10)))
    surface = "#FFFFFF"
    accent = to_hex(colorsys.hls_to_rgb(h, min(max(l, 0.28), 0.42),
                                          max(s, 0.45)))
    accent_ink = to_hex(colorsys.hls_to_rgb(h, 0.30, max(s, 0.45)))
    line = to_hex(colorsys.hls_to_rgb(ph, max(pl - 0.13, 0.55),
                                       max(ps, 0.22)))
    tokens = {"paper": paper, "surface": surface, "ink": ink,
              "ink2": shift_lightness(ink, 0.30), "accent": accent,
              "accentInk": accent_ink, "accentOn": "#FFFFFF",
              "line": line}
    return fix_tokens(tokens)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("tokens", nargs="?", help="JSON file with token map")
    ap.add_argument("--fix", action="store_true", help="print repaired tokens")
    ap.add_argument("--derive", metavar="HEX", help="derive tokens from seed")
    ap.add_argument("--paper", help="paper colour when deriving")
    args = ap.parse_args()

    if args.derive:
        tokens = derive(args.derive, args.paper)
        print(json.dumps(tokens, ensure_ascii=False, indent=1))
        rows, ok = check(tokens)
        for fg, bg, need, r, passed in rows:
            print(f"{'PASS' if passed else 'FAIL'} {fg} on {bg}: {r} (need {need})",
                  file=sys.stderr)
        sys.exit(0 if ok else 1)

    if not args.tokens:
        ap.error("give a tokens.json or --derive HEX")
    data = json.loads(Path(args.tokens).read_text(encoding="utf-8"))
    tokens = data.get("tokens", data)
    if args.fix:
        fixed = fix_tokens(tokens)
        print(json.dumps(fixed, ensure_ascii=False, indent=1))
        _, ok = check(fixed)
        sys.exit(0 if ok else 1)

    rows, ok = check(tokens)
    for fg, bg, need, r, passed in rows:
        if r is None:
            print(f"FAIL {fg} on {bg}: token missing")
        else:
            print(f"{'PASS' if passed else 'FAIL'} {fg} on {bg}: {r} (need {need})")
    print("contrast: " + ("PASS" if ok else "FAIL"))
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
