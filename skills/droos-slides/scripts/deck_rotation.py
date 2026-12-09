#!/usr/bin/env python3
"""Rotation log for droos-slides: memory across decks so consecutive
builds do not converge on the same material / structure / faces.

Stores METADATA ONLY (slugs, axes, fingerprints, fonts, dates) — never
deck content. The deal/draw scripts read the newest entries to exclude
recent themes/axes and to keep fingerprints apart (Hallmark gate 32
analog: no more than 3 of 6 fingerprint axes shared with any of the
last three logged decks).

Log path resolution (first hit wins):
  1. $DROOS_SLIDES_LOG
  2. $XDG_DATA_HOME/droos-slides/log.json  (default ~/.local/share/…)
  3. <deck>/_droos-slides/rotation-log.json (fallback when home is unwritable)

Opt out per deck with brief.rotation=false, or globally with
DROOS_SLIDES_NO_ROTATION=1. `log` then becomes a no-op (exit 0).

Usage:
  deck_rotation.py path [--deck DIR]
  deck_rotation.py log --entry '<one JSON object>' [--deck DIR]
  deck_rotation.py show [--n 5] [--deck DIR] [--json]
  deck_rotation.py salt [--deck DIR]
"""
import argparse
import json
import os
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path

CAP = 20


def log_path(deck=None):
    env = os.environ.get("DROOS_SLIDES_LOG")
    if env:
        return Path(env).expanduser()
    xdg = os.environ.get("XDG_DATA_HOME") or str(Path.home() / ".local" / "share")
    p = Path(xdg) / "droos-slides" / "log.json"
    try:
        p.parent.mkdir(parents=True, exist_ok=True)
        probe = p.parent / ".write-probe"
        probe.write_text("", encoding="utf-8")
        probe.unlink()
        return p
    except OSError:
        base = Path(deck).resolve() if deck else Path.cwd()
        return base / "_droos-slides" / "rotation-log.json"


def read_log(path):
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
        return data if isinstance(data, list) else []
    except Exception:
        return []


def write_log(path, entries):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix=".log-", dir=str(path.parent))
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(entries[:CAP], f, ensure_ascii=False, indent=1)
        os.replace(tmp, path)
    except BaseException:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise


def salt_path(for_log):
    return Path(for_log).parent / "salt"


def get_salt(for_log):
    sp = salt_path(for_log)
    try:
        if sp.is_file():
            return sp.read_text(encoding="utf-8").strip()
        sp.parent.mkdir(parents=True, exist_ok=True)
        import secrets
        salt = secrets.token_hex(8)
        sp.write_text(salt, encoding="utf-8")
        return salt
    except OSError:
        return "nosalt"


def rotation_off(deck=None):
    if os.environ.get("DROOS_SLIDES_NO_ROTATION"):
        return True
    if deck:
        brief_p = Path(deck) / "_droos-slides" / "brief.json"
        try:
            brief = json.loads(brief_p.read_text(encoding="utf-8"))
            if brief.get("rotation") is False:
                return True
        except Exception:
            pass
    return False


AXES_KEYS = ("heading", "body", "divider", "image", "reveal", "cover")


def fingerprint_of(entry):
    fp = entry.get("fingerprint") if isinstance(entry, dict) else None
    if isinstance(fp, dict):
        return {k: str(fp.get(k, "")).lower() for k in AXES_KEYS if fp.get(k)}
    return {}


def shared_axes(a, b):
    fa, fb = fingerprint_of(a), fingerprint_of(b)
    return sum(1 for k in AXES_KEYS if fa.get(k) and fa.get(k) == fb.get(k))


def axes_triple(entry):
    axes = entry.get("axes") if isinstance(entry, dict) else None
    if isinstance(axes, str) and axes.strip():
        return axes.strip().lower()
    if isinstance(axes, dict):
        return "/".join(str(axes.get(k, "")).lower()
                        for k in ("paper", "display", "accent") if axes.get(k))
    return ""


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("path", "salt"):
        p = sub.add_parser(name)
        p.add_argument("--deck")
    p = sub.add_parser("log")
    p.add_argument("--entry", required=True)
    p.add_argument("--deck")
    p = sub.add_parser("show")
    p.add_argument("--n", type=int, default=5)
    p.add_argument("--deck")
    p.add_argument("--json", action="store_true")
    args = ap.parse_args()

    path = log_path(getattr(args, "deck", None))
    if args.cmd == "path":
        print(path)
        return
    if args.cmd == "salt":
        print(get_salt(path))
        return
    if args.cmd == "show":
        entries = read_log(path)[:args.n]
        if args.json:
            print(json.dumps(entries, ensure_ascii=False, indent=1))
        elif not entries:
            print(f"(rotation log empty: {path})")
        else:
            for e in entries:
                print(f"- {e.get('date', '?')} theme={e.get('theme', '?')} "
                      f"axes={axes_triple(e) or '?'} archetype={e.get('archetype', '?')} "
                      f"prompt={str(e.get('prompt', ''))[:60]}")
        return
    if args.cmd == "log":
        if rotation_off(getattr(args, "deck", None)):
            print("rotation off (brief.rotation=false or DROOS_SLIDES_NO_ROTATION); not logged")
            return
        try:
            entry = json.loads(args.entry)
        except json.JSONDecodeError as e:
            print(f"FAIL --entry is not JSON: {e}")
            sys.exit(2)
        if not isinstance(entry, dict) or not (entry.get("theme") or entry.get("material")):
            print("FAIL --entry needs at least theme/material (rotation cannot read it otherwise)")
            sys.exit(2)
        entry.setdefault("date", datetime.now(timezone.utc).date().isoformat())
        entries = [entry] + read_log(path)
        write_log(path, entries)
        print(f"logged {entry.get('theme') or entry.get('material')} in {path} "
              f"({min(len(entries), CAP)} of {CAP})")


if __name__ == "__main__":
    main()
