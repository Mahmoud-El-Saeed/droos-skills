#!/usr/bin/env python3
"""Prepare images into standard slide slots (Pillow) + licence manifest.

Per input: probe (dims/EXIF/size) -> EXIF-transpose -> crop-to-slot
(ImageOps.fit with focal anchor; contain slots never crop) -> resize to
cap (never upscale) -> optional darken/duotone bake (native scrims) ->
encode per route within budget -> manifest entry. Originals untouched.

Standard slots (cap = max output px on the long side at slot ratio):
  bleed-16x9 1920x1080 | hero-21x9 1920x823 | split-16x10 1280x800
  split-3x4 900x1200   | card-3x2 1200x800  | card-1x1 1000x1000
  evidence-contain / logo-contain: fit inside, no crop (alpha kept
  for logo-contain).

Usage:
  prepare_images.py SRC... --slot bleed-16x9 --out-dir DIR [--route html|native]
      [--darken 0.20] [--duotone "#0F3D2E"] [--focal 0.5,0.4]
      [--alt "ألواح شمسية"] [--provider x --source-url U --author A
       --license "CC BY 4.0" --tier attribution-required]
      [--manifest DIR/manifest.json]
  prepare_images.py --check DIR/manifest.json [--images-dir DIR]
"""
import argparse
import json
import sys
from pathlib import Path

from PIL import Image, ImageEnhance, ImageOps

SLOTS = {  # name -> (w, h, crop?)
    "bleed-16x9": (1920, 1080, True),
    "hero-21x9": (1920, 823, True),
    "split-16x10": (1280, 800, True),
    "split-3x4": (900, 1200, True),
    "card-3x2": (1200, 800, True),
    "card-1x1": (1000, 1000, True),
    "evidence-contain": (1920, 1080, False),
    "logo-contain": (800, 800, False),
}
BUDGET_BYTES = 350 * 1024


def load_manifest(path):
    if path and Path(path).is_file():
        try:
            data = json.loads(Path(path).read_text(encoding="utf-8"))
            return data if isinstance(data, list) else data.get("images", [])
        except Exception:
            return []
    return []


def save_manifest(path, entries):
    if path:
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        Path(path).write_text(json.dumps(entries, ensure_ascii=False, indent=1),
                              encoding="utf-8")


def duotone(img, hexcol):
    c = [int(hexcol.lstrip("#")[i:i + 2], 16) for i in (0, 2, 4)]
    gray = ImageOps.grayscale(img).convert("RGB")
    tint = Image.new("RGB", img.size, tuple(c))
    return Image.blend(gray, tint, 0.35)


def prepare(src, slot, out_dir, route, darken, duo, focal, meta):
    w, h, crop = SLOTS[slot]
    im = Image.open(src)
    orig_dims = im.size
    im = ImageOps.exif_transpose(im)
    has_alpha = im.mode in ("RGBA", "LA", "P")
    if slot == "logo-contain":
        im = im.convert("RGBA") if has_alpha else im.convert("RGB")
        im.thumbnail((w, h), Image.LANCZOS)
        out_im = im
    else:
        im = im.convert("RGB")
        if crop:
            out_im = ImageOps.fit(im, (w, h), Image.LANCZOS, centering=focal)
        else:
            out_im = im.copy()
            out_im.thumbnail((w, h), Image.LANCZOS)
        if darken:
            out_im = ImageEnhance.Brightness(out_im).enhance(1.0 - darken)
        if duo:
            out_im = duotone(out_im, duo)
    stem = Path(src).stem.lower().replace(" ", "-")
    ext = ".png" if (route == "native" and has_alpha and slot == "logo-contain") else ".jpg"
    name = meta.get("name") or f"{stem}-{slot}{ext}"
    out_dir.mkdir(parents=True, exist_ok=True)
    out = out_dir / name
    if ext == ".png":
        out_im.save(out, "PNG", optimize=True)
    else:
        quality = 82
        out_im.save(out, "JPEG", quality=quality, optimize=True, progressive=True)
        while out.stat().st_size > BUDGET_BYTES and quality > 45:
            quality -= 12
            out_im.convert("RGB").save(out, "JPEG", quality=quality,
                                       optimize=True, progressive=True)
    entry = {"file": name, "slot": slot, "source": str(src),
             "orig_dims": list(orig_dims), "dims": list(out_im.size),
             "bytes": out.stat().st_size,
             "provider": meta.get("provider", "local"),
             "source_url": meta.get("source_url", ""),
             "author": meta.get("author", ""),
             "license": meta.get("license", ""),
             "tier": meta.get("tier", "manual"),
             "attribution_text": meta.get("attribution_text", ""),
             "alt": meta.get("alt", "")}
    return entry


def check(manifest_path, images_dir):
    entries = load_manifest(manifest_path)
    base = Path(images_dir) if images_dir else Path(manifest_path).parent
    fails = warns = 0
    for e in entries:
        f = base / e["file"]
        if not f.is_file():
            print(f"FAIL missing {e['file']}")
            fails += 1
            continue
        slot = e.get("slot", "")
        if slot in SLOTS and SLOTS[slot][2]:
            tw, th, _ = SLOTS[slot]
            if abs(e["dims"][0] / max(e["dims"][1], 1) - tw / th) > 0.01:
                print(f"FAIL {e['file']} ratio {e['dims']} != slot {slot}")
                fails += 1
        if e["bytes"] > BUDGET_BYTES:
            print(f"WARN {e['file']} {e['bytes']//1024}KB over budget")
            warns += 1
        if not e.get("alt"):
            print(f"NOTE {e['file']} no alt (decorative alt=\"\" must be explicit in outline)")
    print(f"check: {len(entries)} entries, {fails} fail, {warns} warn")
    return 1 if fails else 0


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("srcs", nargs="*", help="source images")
    ap.add_argument("--slot", choices=sorted(SLOTS), default="card-3x2")
    ap.add_argument("--slot-for", action="append", default=[],
                    help="per-file slot: SRC=slot (repeatable)")
    ap.add_argument("--out-dir")
    ap.add_argument("--name", help="output filename (single input only)")
    ap.add_argument("--route", choices=["html", "native"], default="html")
    ap.add_argument("--darken", type=float, default=0.0)
    ap.add_argument("--duotone")
    ap.add_argument("--focal", help="x,y in 0..1 (default 0.5,0.5)")
    ap.add_argument("--alt", default="")
    ap.add_argument("--provider", default="local")
    ap.add_argument("--source-url", default="")
    ap.add_argument("--author", default="")
    ap.add_argument("--license", default="")
    ap.add_argument("--tier", default="manual",
                    choices=["no-attribution", "attribution-required", "manual"])
    ap.add_argument("--attribution-text", default="")
    ap.add_argument("--manifest")
    ap.add_argument("--check", metavar="MANIFEST")
    ap.add_argument("--images-dir")
    args = ap.parse_args()

    if args.check:
        sys.exit(check(args.check, args.images_dir))
    if not args.srcs or not args.out_dir:
        ap.error("need SRC... and --out-dir (or --check MANIFEST)")

    focal = (0.5, 0.5)
    if args.focal:
        x, y = args.focal.split(",")
        focal = (float(x), float(y))
    slot_for = {}
    for item in args.slot_for:
        k, v = item.split("=", 1)
        slot_for[k] = v

    manifest = load_manifest(args.manifest)
    by_file = {e["file"]: e for e in manifest}
    done = []
    for src in args.srcs:
        meta = {"provider": args.provider, "source_url": args.source_url,
                "author": args.author, "license": args.license,
                "tier": args.tier, "attribution_text": args.attribution_text,
                "alt": args.alt}
        if len(args.srcs) == 1 and args.name:
            meta["name"] = args.name
        e = prepare(Path(src), slot_for.get(src, args.slot), Path(args.out_dir),
                    args.route, args.darken, args.duotone, focal, meta)
        by_file[e["file"]] = e
        done.append(e)
        print(f"OK {e['file']} {e['dims']} {e['bytes']//1024}KB slot={e['slot']}")
    if args.manifest:
        save_manifest(args.manifest, list(by_file.values()))
        print(f"manifest: {args.manifest} ({len(by_file)} entries)")
    sys.exit(0)


if __name__ == "__main__":
    main()
