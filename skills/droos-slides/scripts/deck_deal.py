#!/usr/bin/env python3
"""Deal a material (3 candidates) and draw a deck structure — the
anti-convergence core borrowed from Hallmark's theme.mjs, adapted to
slides. Deterministic given (prompt, rotation-log snapshot, --reroll,
salt); the resulting seed is recorded in design-lock.json so a deck
rebuilds identically while the NEXT deck is steered away from the
recent ones.

Subcommands:
  deal  --prompt "..." [--genre G] [--lang ar|en] [--n 3] [--reroll K]
        [--log PATH] [--allow-repeat] [--json]
  draw  --kind photo|diagram|data|words|product --job teach|persuade|
        report|workshop|reference [--theme SLUG] [--seed HEX]
        [--log PATH] [--json]
  check --axes "light/grotesk-sans/cool" | --face "Fraunces" | --hue 205
  tokens <slug> --lang ar|en [--dial name=value ...] [--json]
  index [--json]     list the catalog

Deal excludes the themes and axes-triples of the last 3 logged decks
(unless --allow-repeat). Draw deals archetype, cover posture, the
6-axis fingerprint, signature suggestion, 2 compositions to leave
out, and the closing move; candidates are scored against the log so
no more than 3 of 6 fingerprint axes are shared with any recent deck
when avoidable.
"""
import argparse
import hashlib
import json
import random
import re
import sys
from pathlib import Path

SKILL = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(Path(__file__).resolve().parent))
import deck_rotation as rot  # noqa: E402

MAT = SKILL / "assets" / "materials"

# Deck archetypes: fingerprint defaults live here so draw and the
# references/archetypes.md index stay in sync (this table wins).
HEADINGS = ["top-clean", "top-rule", "centered", "statement-large", "compact"]
BODIES = ["ruled", "dots", "numbered", "marginalia", "cards", "statement"]
DIVIDERS = ["rule", "hairline", "negative-space", "bleed-block", "double-rule"]
IMAGES = ["bleed", "matted", "margin-aligned", "diagram-led", "none"]
REVEALS = ["fade", "wipe", "per-click-groups", "cascade", "none"]
COVERS = ["bleed", "split", "poster", "index", "stat-led", "quote-led"]

ARCHETYPES = {
    "museum-exhibit": dict(heading="top-clean", body="statement", divider="negative-space", image="matted", reveal="fade", cover="bleed",
                           kinds=["photo"], compositions=["points", "agenda"], close="last strong object + credit line"),
    "editorial-lecture": dict(heading="top-clean", body="ruled", divider="hairline", image="margin-aligned", reveal="per-click-groups", cover="split",
                              kinds=["words", "diagram"], compositions=["image-cards", "stats-3"], close="the one-line takeaway, set large"),
    "workbench": dict(heading="compact", body="ruled", divider="hairline", image="diagram-led", reveal="wipe", cover="split",
                      kinds=["diagram", "product", "data"], compositions=["quote", "thanks"], close="the worked example's result"),
    "manifesto": dict(heading="statement-large", body="statement", divider="bleed-block", image="none", reveal="fade", cover="poster",
                      kinds=["words"], compositions=["image-cards", "chart"], close="verdict slide: the decision alone"),
    "lesson-notebook": dict(heading="top-clean", body="marginalia", divider="hairline", image="margin-aligned", reveal="per-click-groups", cover="split",
                            kinds=["words", "diagram", "photo"], compositions=["stats-3"], close="checkpoint question, answers in notes"),
    "atlas": dict(heading="compact", body="ruled", divider="double-rule", image="diagram-led", reveal="fade", cover="index",
                  kinds=["diagram", "data", "photo"], compositions=["flow", "quote"], close="index of sources/plates"),
    "stat-led-briefing": dict(heading="statement-large", body="statement", divider="negative-space", image="none", reveal="per-click-groups", cover="stat-led",
                             kinds=["data", "words"], compositions=["image-cards", "timeline"], close="the figure that decides, restated once"),
    "comparison-tribunal": dict(heading="centered", body="cards", divider="bleed-block", image="none", reveal="cascade", cover="split",
                                kinds=["words", "data"], compositions=["timeline", "quote"], close="the verdict row, side by side"),
    "chronicle": dict(heading="top-clean", body="ruled", divider="hairline", image="margin-aligned", reveal="per-click-groups", cover="index",
                      kinds=["words", "photo", "diagram"], compositions=["stats-3", "flow"], close="where the chronicle stands now"),
    "interview": dict(heading="statement-large", body="ruled", divider="negative-space", image="none", reveal="per-click-groups", cover="quote-led",
                      kinds=["words"], compositions=["image-cards", "agenda"], close="the last answer, unadorned"),
    "gallery": dict(heading="top-clean", body="statement", divider="negative-space", image="bleed", reveal="fade", cover="bleed",
                    kinds=["photo"], compositions=["points", "chart"], close="the strongest piece again, smaller"),
    "dashboard-report": dict(heading="compact", body="cards", divider="hairline", image="diagram-led", reveal="wipe", cover="stat-led",
                             kinds=["data", "diagram"], compositions=["quote", "section"], close="exceptions and next actions"),
}
CLOSING_BY_JOB = {
    "teach": "checkpoint question (answers in speaker notes)",
    "persuade": "verdict slide: the decision alone, set large",
    "report": "exceptions + next actions + sources line",
    "workshop": "the task, set large, with its first step",
    "reference": "index/sources appendix (no thanks template)",
}
LEAD_BY_KIND = {
    "photo": "the strongest real photograph, full-bleed or matted large",
    "diagram": "the real diagram built big (architecture/map/process)",
    "data": "the deciding figure at statement size with unit+source",
    "words": "the claim at poster size, one supporting line",
    "product": "the real artefact/screen captured, not a mock",
}


def load_index():
    return json.loads((MAT / "index.json").read_text(encoding="utf-8"))


def load_tokens(slug):
    return json.loads((MAT / f"{slug}.tokens.json").read_text(encoding="utf-8"))


def axes_triple_of(entry):
    p = (entry.get("paper") or {}).get("band", "")
    d = (entry.get("display") or {}).get("class", "")
    a = (entry.get("accent") or {}).get("band", "")
    return f"{p}/{d}/{a}".lower() if p and d and a else ""


def seed_for(*parts):
    h = hashlib.sha256("·".join(str(p) for p in parts).encode("utf-8")).hexdigest()
    return h[:8]


def cmd_deal(args):
    index = load_index()
    log = rot.read_log(args.log) if args.log else []
    recent = log[:3]
    recent_themes = {str(e.get("theme") or e.get("material") or "").lower() for e in recent}
    recent_axes = {rot.axes_triple(e) for e in recent if rot.axes_triple(e)}
    prompt_words = set(re.findall(r"[a-z0-9]+", (args.prompt or "").lower()))
    prompt_l = (args.prompt or "").lower()

    def score(e):
        s = 0
        for kw in e.get("keywords") or []:
            if " " in kw:
                if kw in prompt_l:
                    s += 3
            elif kw in prompt_words:
                s += 2
        if args.genre and e.get("genre") == args.genre:
            s += 3
        if args.posture and e.get("posture") == args.posture:
            s += 1
        return s

    cands = []
    for e in index:
        if args.lang and args.lang not in (e.get("languages") or []):
            continue
        trip = axes_triple_of(e)
        if not args.allow_repeat:
            if e["slug"].lower() in recent_themes or trip in recent_axes:
                continue
        cands.append((score(e), e))
    if not cands:
        print("FAIL nothing left to deal (log excludes everything); "
              "use --allow-repeat or log a different recent deck", file=sys.stderr)
        return 1
    cands.sort(key=lambda t: -t[0])
    salt = ""
    if args.log:
        salt = rot.get_salt(args.log)
    seed = seed_for(salt, prompt_l, args.reroll)
    rng = random.Random(seed)
    # seeded shuffle within equal-fit groups, best group first: the deal
    # always contains the best-fitting material(s), order varies by seed.
    picked = []
    groups = {}
    for c in cands:
        groups.setdefault(c[0], []).append(c)
    for sc in sorted(groups, reverse=True):
        grp = groups[sc][:]
        rng.shuffle(grp)
        picked.extend(grp)
        if len(picked) >= args.n:
            break
    picked = picked[:args.n]
    if args.json:
        print(json.dumps({
            "seed": seed, "reroll": args.reroll, "genre": args.genre,
            "deal": [dict(e, fit=s) for s, e in picked],
            "avoided": sorted(recent_themes),
        }, ensure_ascii=False, indent=1))
        return 0
    print(f"deal: {seed} · genre {args.genre or '?'} · lang {args.lang or '?'}"
          f"{' · reroll ' + str(args.reroll) if args.reroll else ''}")
    for i, (s, e) in enumerate(picked, 1):
        print(f"{i}. {e['name']} ({e['slug']}) · {axes_triple_of(e)} · "
              f"posture {e['posture']} · fit {s} · {e['material']}")
        print(f"   pictured as {e['pictured']['archetype']} / {e['pictured']['cover']} cover"
              f" — look at assets/materials/{e['slug']}.md this deck's render will be generated at G3")
    if recent:
        print(f"avoid (recent): {', '.join(sorted(recent_themes))}")
    print(f"next: pick 1-{args.n} (or --reroll), then draw "
          f"--theme <slug> --seed {seed}; record deal {seed} in design-lock.json")
    return 0


def cmd_draw(args):
    index = {e["slug"]: e for e in load_index()}
    log = rot.read_log(args.log) if args.log else []
    recent = log[:3]
    theme = index.get(args.theme) if args.theme else None
    seed = args.seed or seed_for(args.kind, args.job, args.theme or "",
                                  rot.get_salt(args.log) if args.log else "")
    rng = random.Random(seed)
    kind_archetypes = [name for name, a in ARCHETYPES.items() if args.kind in a["kinds"]]
    if not kind_archetypes:
        kind_archetypes = list(ARCHETYPES)
    # candidate archetypes sampled from the material's pictured one + kind fits
    pool = list(dict.fromkeys(
        ([theme["pictured"]["archetype"]] if theme else []) + kind_archetypes))
    rng.shuffle(pool)
    pictured_combo = None
    if theme:
        pictured_combo = (theme["pictured"]["archetype"], theme["pictured"]["cover"])

    def fingerprint_for(name):
        a = ARCHETYPES[name]
        fp = {k: a[k] for k in rot.AXES_KEYS}
        # small seeded jitter away from the pictured combo when possible
        if pictured_combo and fp["cover"] == pictured_combo[1] and len(pool) > 1 and rng.random() < 0.5:
            alts = [c for c in COVERS if c != fp["cover"]]
            fp["cover"] = rng.choice(alts)
        return fp

    best = None
    for name in pool:
        fp = fingerprint_for(name)
        worst = 0
        for e in recent:
            efp = rot.fingerprint_of(e)
            shared = sum(1 for k in rot.AXES_KEYS if efp.get(k) and efp.get(k) == fp[k])
            worst = max(worst, shared)
        cand = (worst, name, fp)
        if best is None or cand[0] < best[0]:
            best = cand
        if worst <= 3:
            best = cand
            break
    _, archetype, fp = best
    comps_pool = ["points", "stats-3", "image-cards", "timeline", "flow",
                  "compare", "agenda", "chart", "quote"]
    leave_out = rng.sample([c for c in comps_pool if c not in ARCHETYPES[archetype]["compositions"]][:6], 2) \
        if len(comps_pool) >= 2 else []
    out = {
        "seed": seed, "kind": args.kind, "job": args.job,
        "archetype": archetype, "fingerprint": fp,
        "cover": fp["cover"], "headingSystem": fp["heading"],
        "signature": LEAD_BY_KIND.get(args.kind, ""),
        "leaveOut": leave_out,
        "close": CLOSING_BY_JOB.get(args.job, ARCHETYPES[archetype]["close"]),
        "archetypeClose": ARCHETYPES[archetype]["close"],
        "worstSharedAxesVsRecent": best[0],
        "mirrorTest": "Would a neighbouring prompt in the same category get this exact "
                      "material+archetype+fingerprint? If yes, change one decision and record it.",
    }
    if args.json:
        print(json.dumps(out, ensure_ascii=False, indent=1))
        return 0
    print(f"draw {seed} (kind={args.kind} job={args.job}"
          f"{' · clear of the material picture' if pictured_combo else ''})")
    print(f"archetype: {archetype} · cover: {fp['cover']} · heading: {fp['heading']}")
    print(f"fingerprint: {'|'.join(fp[k] for k in rot.AXES_KEYS)}")
    print(f"leave out this deck: {' and '.join(leave_out)}")
    print(f"signature lead: {out['signature']}")
    print(f"close on: {out['close']} (anatomy for job '{args.job}')")
    print(f"worst shared axes vs last 3 logged: {best[0]} of 6 (gate: <=3)")
    print("take the draw unless the material refuses a pick; record swaps in the Picks block; "
          f"stamp draw: {seed}")
    return 0


def cmd_check(args):
    index = load_index()
    log = rot.read_log(args.log) if args.log else []
    bad = near = 0
    if args.axes:
        parts = [p.strip().lower() for p in args.axes.split("/")]
        if len(parts) != 3:
            print('FAIL --axes needs "<paper>/<display>/<accent>"')
            return 2
        for e in index:
            if axes_triple_of(e) == "/".join(parts):
                near += 1
                print(f"near: {e['name']} sits on {axes_triple_of(e)} · vary an axis or accept knowingly")
        for e in log[:3]:
            if rot.axes_triple(e) == "/".join(parts):
                near += 1
                print(f"recent: a logged deck used {args.axes} · vary another decision")
    if args.face:
        for e in index:
            faces = {str((e.get("display") or {}).get("face", "")).lower()}
            toks = load_tokens(e["slug"]).get("fonts") or {}
            for pair in toks.values():
                faces.add(str((pair or {}).get("display") or "").lower())
                faces.add(str((pair or {}).get("body") or "").lower())
            if args.face.lower() in faces:
                bad += 1
                print(f"collision: {e['name']} already uses face {args.face!r}")
    if args.hue is not None:
        for e in index:
            h = (e.get("accent") or {}).get("hue")
            if h is not None and abs((h - args.hue + 180) % 360 - 180) <= 10:
                near += 1
                print(f"near: {e['name']} accent hue {h} within 10° of {args.hue}")
    if not bad and not near:
        print("clear: no catalog material and no recent deck sits there")
    return 1 if bad else 0


def cmd_tokens(args):
    data = load_tokens(args.slug)
    tokens = dict(data.get("tokens") or {})
    fonts = dict((data.get("fonts") or {}).get(args.lang) or {})
    dials = data.get("dials") or {}
    applied = {}
    for d in args.dial or []:
        if "=" not in d:
            print(f"FAIL --dial needs name=value, got {d!r}", file=sys.stderr)
            return 2
        name, val = d.split("=", 1)
        if name not in dials:
            print(f"FAIL unknown dial {name!r} for {args.slug} (have: {', '.join(dials)})", file=sys.stderr)
            return 2
        override = (dials[name] or {}).get(val)
        if override is None and val != (dials[name] or {}).get("default"):
            print(f"FAIL unknown option {val!r} for dial {name!r}", file=sys.stderr)
            return 2
        if isinstance(override, dict):
            tokens.update(override)
        applied[name] = val
    out = {"material": args.slug, "lang": args.lang, "tokens": tokens,
           "fonts": fonts, "dials": applied}
    print(json.dumps(out, ensure_ascii=False, indent=1))
    return 0


def cmd_index(args):
    index = load_index()
    if args.json:
        print(json.dumps(index, ensure_ascii=False, indent=1))
    else:
        for e in index:
            print(f"{e['slug']:18} {e['genre']:15} {axes_triple_of(e):38} "
                  f"{','.join(e.get('languages') or [])}  {e['material'][:70]}")
    return 0


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("deal")
    p.add_argument("--prompt", required=True)
    p.add_argument("--genre")
    p.add_argument("--posture")
    p.add_argument("--lang", choices=["ar", "en"])
    p.add_argument("--n", type=int, default=3)
    p.add_argument("--reroll", type=int, default=0)
    p.add_argument("--log")
    p.add_argument("--allow-repeat", action="store_true")
    p.add_argument("--json", action="store_true")
    p = sub.add_parser("draw")
    p.add_argument("--kind", required=True, choices=["photo", "diagram", "data", "words", "product"])
    p.add_argument("--job", required=True,
                   choices=["teach", "persuade", "report", "workshop", "reference"])
    p.add_argument("--theme")
    p.add_argument("--seed")
    p.add_argument("--log")
    p.add_argument("--json", action="store_true")
    p = sub.add_parser("check")
    p.add_argument("--axes")
    p.add_argument("--face")
    p.add_argument("--hue", type=int)
    p.add_argument("--log")
    p = sub.add_parser("tokens")
    p.add_argument("slug")
    p.add_argument("--lang", choices=["ar", "en"], default="en")
    p.add_argument("--dial", action="append")
    p = sub.add_parser("index")
    p.add_argument("--json", action="store_true")
    args = ap.parse_args()
    return {"deal": cmd_deal, "draw": cmd_draw, "check": cmd_check,
            "tokens": cmd_tokens, "index": cmd_index}[args.cmd](args)


if __name__ == "__main__":
    sys.exit(main())
