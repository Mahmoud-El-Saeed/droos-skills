#!/usr/bin/env bash
# droos-slides updater — updates an installed (real-copy) skill in place.
# Install it at <skill>/scripts/update.sh, then run:
#   bash .opencode/skills/droos-slides/scripts/update.sh [--check|--dry-run|--pin vX.Y.Z|--force]
set -euo pipefail

log() { printf '[droos-slides update] %s\n' "$*"; }
die() { printf '[droos-slides update] ERROR: %s\n' "$*" >&2; exit 1; }

CHECK=0
DRY=0
FORCE=0
PIN=""
ROOT=""

while [ $# -gt 0 ]; do
  case "$1" in
    --check)   CHECK=1; shift ;;
    --dry-run) DRY=1; shift ;;
    --force)   FORCE=1; shift ;;
    --pin)     PIN="${2:?--pin needs a tag}"; shift 2 ;;
    --path)    ROOT="${2:?--path needs a directory}"; shift 2 ;;
    -h|--help) cat <<'EOF'
droos-slides updater

  --check        print current vs latest, write nothing
  --dry-run      show what would change, write nothing
  --pin TAG      install a specific tag instead of latest
  --force        replace even if already at that version
  --path DIR     skill root (auto-detected when run from <skill>/scripts/)
  -h, --help     this help
EOF
      exit 0 ;;
    *) die "unknown option: $1 (try --help)" ;;
  esac
done

# Locate the installed skill root.
if [ -z "$ROOT" ]; then
  case "$(cd "$(dirname "$0")" && pwd)" in
    */scripts) ROOT="$(cd "$(dirname "$0")/.." && pwd)" ;;
    *) ROOT="$(cd "$(dirname "$0")" && pwd)" ;;
  esac
fi
[ -f "$ROOT/SKILL.md" ] || die "not a skill root: $ROOT"
[ -f "$ROOT/install.json" ] || die "missing install.json — was this installed with install.sh? $ROOT"

NAME="$(python3 -c 'import json,sys;print(json.load(open(sys.argv[1])).get("name","droos-slides"))' "$ROOT/install.json" 2>/dev/null || printf 'droos-slides')"
REPO="$(python3 -c 'import json,sys;print(json.load(open(sys.argv[1])).get("repo","Mahmoud-El-Saeed/droos-skills"))' "$ROOT/install.json" 2>/dev/null || printf 'Mahmoud-El-Saeed/droos-skills')"
CURRENT="$(python3 -c 'import json,sys;print(json.load(open(sys.argv[1])).get("tag",""))' "$ROOT/install.json" 2>/dev/null || true)"
[ -n "$CURRENT" ] || CURRENT="v$(tr -d '[:space:]' < "$ROOT/VERSION" 2>/dev/null || printf '0.0.0')"

LATEST="$(git ls-remote --tags --refs "https://github.com/$REPO.git" 'v*' 2>/dev/null \
          | awk '{print $2}' | sed 's#refs/tags/##' | sort -V | tail -1 || true)"
[ -n "$LATEST" ] || die "could not read tags from $REPO"
TARGET="${PIN:-$LATEST}"

if [ "$CHECK" -eq 1 ]; then
  log "installed: $CURRENT"
  log "latest:    $LATEST"
  if [ "$CURRENT" = "$TARGET" ]; then
    log "status:    up to date"
  else
    log "status:    UPDATE AVAILABLE ($CURRENT -> $TARGET)"
  fi
  exit 0
fi

if [ "$CURRENT" = "$TARGET" ] && [ "$FORCE" -eq 0 ]; then
  log "already at $TARGET (use --force to reinstall)"
  exit 0
fi

TMP="$(mktemp -d "${TMPDIR:-/tmp}/droos-update.XXXXXX")"
trap 'rm -rf "$TMP"' EXIT
TARBALL="$TMP/release.tar.gz"
URL="https://github.com/$REPO/archive/refs/tags/$TARGET.tar.gz"
log "downloading $TARGET"
curl -fsSL "$URL" -o "$TARBALL" || die "download failed: $URL"
SHA="$(sha256sum "$TARBALL" | awk '{print $1}')"
tar -xzf "$TARBALL" -C "$TMP"
SRC="$(find "$TMP" -type d -path "*/skills/$NAME" -print -quit)"
[ -n "$SRC" ] || die "tarball has no skills/$NAME folder"
for f in SKILL.md scripts/preflight.py scripts/verify.py scripts/update.sh assets/template.html; do
  [ -f "$SRC/$f" ] || die "download incomplete (missing $f)"
done
COMMIT="$(git ls-remote "https://github.com/$REPO.git" "refs/tags/$TARGET" 2>/dev/null | awk '{print $1}' || true)"

if [ "$DRY" -eq 1 ]; then
  log "DRY RUN — nothing written"
  log "  $CURRENT -> $TARGET"
  log "  target=$ROOT"
  log "  sha256=$SHA"
  exit 0
fi

# Keep backups OUTSIDE the skills dir so loaders don't see a duplicate.
BACKUP="$(dirname "$ROOT")/${NAME}.bak.$(date +%Y%m%d%H%M%S)"
mv "$ROOT" "$BACKUP"
log "backup: $BACKUP"

STAGE="$TMP/stage/$NAME"
mkdir -p "$TMP/stage"
cp -a "$SRC" "$STAGE"
printf '%s\n' "${TARGET#v}" > "$STAGE/VERSION"
python3 - "$BACKUP" "$STAGE" "$TARGET" "$COMMIT" "$SHA" <<'PY'
import json, sys
from datetime import datetime, timezone
old_path, stage, tag, commit, sha = sys.argv[1:]
info = json.load(open(f"{old_path}/install.json", encoding="utf-8"))
info.update(tag=tag, commit=commit, tarballSha256=sha,
            installedAt=datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"))
with open(f"{stage}/install.json", "w", encoding="utf-8") as f:
    json.dump(info, f, ensure_ascii=False, indent=2)
PY

PARENT="$(dirname "$ROOT")"
mv "$STAGE" "$ROOT"
log "updated $NAME: $CURRENT -> $TARGET at $ROOT"
if [ -d "$ROOT/assets/native" ]; then log "next (once): cd \"$ROOT/assets/native\" && npm install  # pinned pptx-ts engine"; fi
