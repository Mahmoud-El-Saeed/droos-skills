#!/usr/bin/env python3
"""Check that the tools droos-slides needs are present.

Prints one short line per tool (PASS/FAIL/WARN) so only the output — never
this file — enters the model's context. Exits non-zero only when a tool
required by the selected --need level is missing.

Usage:
  preflight.py [--need core|html|native|all]

Levels:
  core    python3, Pillow.Image
  html    core + node + playwright (npm package resolvable + chromium)
  native  core + a JS runtime (Bun preferred, else Node) + pptx-ts in
          assets/native/node_modules (exact pin 5.0.0)
  all     every tool above

Native runtime policy (plan D4): Bun or Node >=24 preferred; Node 22
works (verified by spike) so it PASSes with a WARN note; older/missing
runtime FAILs only for --need native/all. LibreOffice is optional
(only needed to render native PPTX previews to PDF for visual QA).
"""
import argparse
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

SKILL = Path(__file__).resolve().parent.parent
PINNED = "5.0.0"


def have_module(name):
    try:
        __import__(name)
        return True
    except Exception:
        return False


def node_major():
    exe = shutil.which("node")
    if not exe:
        return None
    try:
        out = subprocess.run([exe, "--version"], capture_output=True,
                             text=True, timeout=10).stdout.strip()
        m = re.search(r"v(\d+)", out)
        return int(m.group(1)) if m else None
    except Exception:
        return None


def playwright_ok():
    """Mirror render_pdf.js resolution: local, global, ~/.npm/_npx cache."""
    cands = []
    try:
        cands.append(Path(subprocess.run(
            ["npm", "root", "-g"], capture_output=True, text=True,
            timeout=15).stdout.strip()))
    except Exception:
        pass
    npx = Path.home() / ".npm" / "_npx"
    if npx.is_dir():
        cands += sorted(p / "node_modules" for p in npx.iterdir() if p.is_dir())
    cands.append(SKILL / "assets" / "native" / "node_modules")
    if any((c / "playwright").is_dir() for c in cands if str(c)):
        return True
    return (Path.home() / ".cache" / "ms-playwright").is_dir()


def pptx_ts_version():
    pkg = SKILL / "assets" / "native" / "node_modules" / "pptx-ts" / "package.json"
    if not pkg.is_file():
        return None
    try:
        return json.loads(pkg.read_text(encoding="utf-8")).get("version")
    except Exception:
        return "unreadable"


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--need", choices=["core", "html", "native", "all"],
                    default="core", help="level whose missing tools fail")
    args = ap.parse_args()
    need = {"core": {"python3", "PIL.Image"},
            "html": {"python3", "PIL.Image", "node", "playwright"},
            "native": {"python3", "PIL.Image", "js-runtime", "pptx-ts"},
            "all": {"python3", "PIL.Image", "node", "playwright",
                    "js-runtime", "pptx-ts"}}[args.need]

    failures = warnings = 0

    def report(name, status, note=""):
        nonlocal failures, warnings
        print(f"{status} {name}" + (f" {note}" if note else ""))
        if status == "FAIL":
            failures += 1
        elif status == "WARN":
            warnings += 1

    # python3 + Pillow
    report("python3", "PASS" if sys.executable else "FAIL")
    if have_module("PIL.Image"):
        report("PIL.Image", "PASS")
    else:
        report("PIL.Image", "FAIL" if "PIL.Image" in need else "WARN",
               "missing (pip install Pillow)")

    # JS runtime for native route (D4 policy)
    bun = shutil.which("bun")
    nmaj = node_major()
    if bun:
        report("js-runtime", "PASS", f"(bun: {bun})")
    elif nmaj is not None and nmaj >= 24:
        report("js-runtime", "PASS", f"(node v{nmaj})")
    elif nmaj is not None and nmaj >= 22:
        report("js-runtime", "PASS",
               f"(node v{nmaj}; engine declares >=24, 22 spike-verified)")
    elif nmaj is not None:
        report("js-runtime", "FAIL" if "js-runtime" in need else "WARN",
               f"(node v{nmaj} too old; need bun or node>=22)")
    else:
        report("js-runtime", "FAIL" if "js-runtime" in need else "WARN",
               "missing (need bun or node)")

    # node binary (its own line, needed for html rendering scripts)
    if shutil.which("node"):
        report("node", "PASS")
    else:
        report("node", "FAIL" if "node" in need else "WARN", "missing")

    # playwright for html route
    if playwright_ok():
        report("playwright", "PASS")
    else:
        report("playwright", "FAIL" if "playwright" in need else "WARN",
               "missing (npm i -g playwright && playwright install chromium)")

    # pptx-ts pinned engine
    ver = pptx_ts_version()
    if ver == PINNED:
        report("pptx-ts", "PASS", f"(v{ver} in assets/native)")
    elif ver:
        report("pptx-ts", "WARN",
               f"(found v{ver}, skill pins {PINNED}: cd assets/native && npm install)")
        if "pptx-ts" in need:
            warnings -= 1
            failures += 0  # wrong version warns; broken API fails at build
            print(f"WARN pptx-ts version mismatch counts as warning for --need {args.need}")
    else:
        report("pptx-ts", "FAIL" if "pptx-ts" in need else "WARN",
               f"missing (cd {SKILL / 'assets' / 'native'} && npm install)")

    # optional: LibreOffice for native visual QA only
    if shutil.which("soffice") or shutil.which("libreoffice"):
        report("libreoffice", "PASS", "(optional, PPTX preview QA)")
    else:
        report("libreoffice", "WARN", "missing (optional; native QA falls back to XML checks)")

    if failures:
        print(f"preflight: {failures} required tool(s) missing")
        sys.exit(1)
    print("preflight: ok" + (" (with warnings)" if warnings else ""))


if __name__ == "__main__":
    main()
