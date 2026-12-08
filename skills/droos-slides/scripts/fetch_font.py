#!/usr/bin/env python3
"""Download a Google Font into the skill's local font assets.

The option for missing/better fonts: if a deck needs a family that is
not in assets/fonts/, fetch it instead of substituting silently.

Downloads woff2 subsets (default: arabic + latin when the family has
them) named {slug}-{subset}-{weight}-normal.woff2 — the exact naming
build_html.py discovers — plus TTF files into assets/fonts/ttf/ for
native PowerPoint embedding (build_native.mjs discovers them by family).

Usage:
  fetch_font.py "Inter" [--weights 400,700] [--subsets arabic,latin]
  fetch_font.py "IBM Plex Sans Arabic" --weights 400,600,700
  fetch_font.py "Playfair Display" --no-ttf

Network required. Existing files are overwritten. Prints one OK line
per file; exits non-zero on any fetch failure.
"""
import argparse
import re
import sys
import urllib.request
from pathlib import Path

SKILL = Path(__file__).resolve().parent.parent
MODERN_UA = ("Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
             "(KHTML, like Gecko) Chrome/126.0 Safari/537.36")
LEGACY_UA = "Mozilla/5.0 (compatible; MSIE 9.0; Windows NT 6.1; Trident/5.0)"


def slug(family):
    return re.sub(r"[^a-z0-9]+", "-", family.lower()).strip("-")


def fetch(url, ua):
    req = urllib.request.Request(url, headers={"User-Agent": ua})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read()


def parse_css(css):
    """Yield (subset, weight, url) from Google Fonts CSS. The subset is
    the /* comment */ preceding each @font-face block."""
    out = []
    blocks = re.findall(r"/\*\s*([\w-]+)\s*\*/\s*@font-face\s*\{([^}]+)\}", css)
    if not blocks:  # legacy-UA CSS: no subset comments, one block per weight
        blocks = [("all", b) for b in re.findall(r"@font-face\s*\{([^}]+)\}", css)]
    for subset, body in blocks:
        w = re.search(r"font-weight:\s*(\d+)", body)
        u = re.search(r"url\((https://[^)]+)\)", body)
        if w and u:
            out.append((subset, w.group(1), u.group(1)))
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("family", help='e.g. "Inter" or "IBM Plex Sans Arabic"')
    ap.add_argument("--weights", default="400,700")
    ap.add_argument("--subsets", default="arabic,latin",
                    help="woff2 subsets to keep (comma list)")
    ap.add_argument("--no-ttf", action="store_true", help="skip TTF download")
    ap.add_argument("--out-dir", default=str(SKILL / "assets" / "fonts"))
    args = ap.parse_args()

    fam_slug = slug(args.family)
    fam_param = args.family.replace(" ", "+")
    weights = ",".join(w.strip() for w in args.weights.split(",") if w.strip())
    want_subsets = {s.strip() for s in args.subsets.split(",") if s.strip()}
    out_dir = Path(args.out_dir)
    ttf_dir = out_dir / "ttf"
    out_dir.mkdir(parents=True, exist_ok=True)
    ttf_dir.mkdir(parents=True, exist_ok=True)
    failures = 0
    saved = 0

    # --- woff2 subsets (modern UA) ---
    url = f"https://fonts.googleapis.com/css2?family={fam_param}:wght@{weights.replace(',', ';')}&display=swap"
    try:
        css = fetch(url, MODERN_UA).decode("utf-8")
    except Exception as e:
        print(f"FAIL css2 request: {e}")
        sys.exit(1)
    faces = parse_css(css)
    if not faces:
        print("FAIL no @font-face blocks returned (family name?)")
        sys.exit(1)
    kept = [f for f in faces if f[0] in want_subsets]
    if not kept:  # family lacks those subsets (e.g. latin-only) — take latin
        kept = [f for f in faces if f[0] == "latin"] or faces
    for subset, weight, furl in kept:
        name = f"{fam_slug}-{subset}-{weight}-normal.woff2"
        try:
            data = fetch(furl, MODERN_UA)
            (out_dir / name).write_bytes(data)
            print(f"OK {name} ({len(data)//1024}KB)")
            saved += 1
        except Exception as e:
            print(f"FAIL {name}: {e}")
            failures += 1

    # --- TTFs for native embedding ---
    # Source 1: legacy-UA css2 (serves real TTF for some families).
    # Source 2: google-webfonts-helper zip, one weight per request.
    SFNT = (b"\x00\x01\x00\x00", b"OTTO", b"true", b"ttcf")
    if not args.no_ttf:
        done_weights = set()
        weight_list = [w.strip() for w in args.weights.split(",") if w.strip()]
        try:
            css_ttf = fetch(url, LEGACY_UA).decode("utf-8")
            for subset, weight, furl in parse_css(css_ttf):
                if weight in done_weights:
                    continue
                try:
                    data = fetch(furl, LEGACY_UA)
                except Exception:
                    continue
                if data[:4] not in SFNT:
                    continue
                name = f"{args.family.replace(' ', '')}-{weight}.ttf"
                (ttf_dir / name).write_bytes(data)
                print(f"OK ttf/{name} ({len(data)//1024}KB)")
                done_weights.add(weight)
                saved += 1
        except Exception as e:
            print(f"WARN ttf legacy fetch: {e}")
        for weight in weight_list:
            if weight in done_weights:
                continue
            variant = "regular" if weight == "400" else weight
            gurl = (f"https://gwfh.mranftl.com/api/fonts/{fam_slug}"
                    f"?download=zip&subsets=latin,arabic&variants={variant}&formats=ttf")
            try:
                import io
                import zipfile
                z = zipfile.ZipFile(io.BytesIO(fetch(gurl, MODERN_UA)))
                names = [n for n in z.namelist() if n.endswith(".ttf")]
                pick = (next((n for n in names if "-arabic-" in n), None)
                        or next((n for n in names if "-latin-" in n), None)
                        or (names[0] if names else None))
                if not pick:
                    print(f"NOTE ttf {args.family} {weight}: gwfh zip has no ttf")
                    continue
                raw = z.read(pick)
                if raw[:4] not in SFNT:
                    print(f"NOTE ttf {args.family} {weight}: gwfh served non-TTF, skipped")
                    continue
                name = f"{args.family.replace(' ', '')}-{weight}.ttf"
                (ttf_dir / name).write_bytes(raw)
                print(f"OK ttf/{name} ({len(raw)//1024}KB)")
                saved += 1
            except Exception as e:
                print(f"NOTE ttf {args.family} {weight}: gwfh unavailable ({str(e)[:70]})")

    print(f"fetch_font: {args.family} -> {saved} file(s)" +
          (f", {failures} failure(s)" if failures else ""))
    sys.exit(1 if failures else 0)


if __name__ == "__main__":
    main()
