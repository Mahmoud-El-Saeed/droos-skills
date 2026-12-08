#!/usr/bin/env bash
# droos-skills installer (droos-pdf | droos-slides) — project or global scope, any supported agent.
# Usage: curl -fsSL https://raw.githubusercontent.com/Mahmoud-El-Saeed/droos-skills/main/tools/install.sh | bash -s -- [options]
set -euo pipefail

REPO="Mahmoud-El-Saeed/droos-skills"
NAME="droos-pdf"
AGENT="opencode"
SCOPE="project"
VERSION="latest"
DIR="$PWD"
FORCE=0
DRY=0
LOCAL=0
LOCAL_REPO=""
EXPECT_SHA=""

log() { printf '[droos] %s\n' "$*"; }
die() { printf '[droos] ERROR: %s\n' "$*" >&2; exit 1; }

usage() {
  cat <<'EOF'
droos-skills installer (droos-pdf | droos-slides)

  --name NAME      skill to install: droos-pdf (default) | droos-slides

Options:
  --agent NAME     opencode|claude-code|codex|cursor|github-copilot|gemini-cli|agents
                   (default: opencode)
  --scope NAME     project (current project only) | global (all projects)
                   (default: project)
  --version TAG    v1.0.0 / latest (default: latest)
  --dir PATH       project root for --scope project (default: current directory)
  --local [PATH]   install from a local clone instead of GitHub
  --expect-sha SHA verify the downloaded tarball SHA256
  --force          replace an existing install (keeps a .bak backup)
  --dry-run        show the plan, write nothing
  -h, --help       this help

Examples:
  bash install.sh --scope project --agent opencode
  bash install.sh --scope global  --agent claude-code --version v1.0.0
  bash install.sh --local /path/to/droos-skills --force
  bash install.sh --name droos-slides --scope global --agent claude-code
EOF
}

while [ $# -gt 0 ]; do
  case "$1" in
    --agent)     AGENT="${2:?--agent needs a value}"; shift 2 ;;
    --scope)     SCOPE="${2:?--scope needs a value}"; shift 2 ;;
    --version)   VERSION="${2:?--version needs a value}"; shift 2 ;;
    --dir)       DIR="${2:?--dir needs a value}"; shift 2 ;;
    --repo)      REPO="${2:?--repo needs a value}"; shift 2 ;;
    --name)      NAME="${2:?--name needs a value}"; shift 2 ;;
    --expect-sha) EXPECT_SHA="${2:?--expect-sha needs a value}"; shift 2 ;;
    --local)
      LOCAL=1
      if [ $# -gt 1 ] && [ "${2#-}" = "$2" ]; then LOCAL_REPO="$2"; shift 2; else shift; fi ;;
    --force)  FORCE=1; shift ;;
    --dry-run) DRY=1; shift ;;
    -h|--help) usage; exit 0 ;;
    *) die "unknown option: $1 (try --help)" ;;
  esac
done

case "$SCOPE" in project|global) ;; *) die "--scope must be project or global" ;; esac
case "$NAME" in
  droos-pdf|droos-slides) ;;
  *) die "--name must be droos-pdf or droos-slides" ;;
esac

case "$AGENT" in
  opencode|claude-code|codex|cursor|github-copilot|gemini-cli|agents) ;;
  *) die "unsupported agent: $AGENT (try --help)" ;;
esac

# Map agent + scope to a destination directory.
project_base() {
  case "$AGENT" in
    opencode)        printf '%s/.opencode/skills' "$1" ;;
    claude-code)     printf '%s/.claude/skills' "$1" ;;
    cursor)          printf '%s/.cursor/skills' "$1" ;;
    codex|agents)    printf '%s/.agents/skills' "$1" ;;
    github-copilot)  printf '%s/.github/skills' "$1" ;;
    gemini-cli)      printf '%s/.gemini/skills' "$1" ;;
  esac
}
global_base() {
  case "$AGENT" in
    opencode)        printf '%s/.config/opencode/skills' "$HOME" ;;
    claude-code)     printf '%s/.claude/skills' "$HOME" ;;
    cursor)          printf '%s/.cursor/skills' "$HOME" ;;
    codex|agents)    printf '%s/.agents/skills' "$HOME" ;;
    github-copilot)  printf '%s/.copilot/skills' "$HOME" ;;
    gemini-cli)      printf '%s/.gemini/skills' "$HOME" ;;
  esac
}

if [ "$SCOPE" = global ]; then
  BASE="$(global_base)"
else
  [ -d "$DIR" ] || die "--dir does not exist: $DIR"
  BASE="$(project_base "$DIR")"
fi
TARGET="$BASE/$NAME"

# Resolve the requested version to a tag.
resolve_tag() {
  if [ "$VERSION" = latest ]; then
    TAGS="$(git ls-remote --tags --refs "https://github.com/$REPO.git" 'v*' 2>/dev/null \
            | awk '{print $2}' | sed 's#refs/tags/##' || true)"
    [ -n "$TAGS" ] || die "could not read tags from $REPO (check network/repo name)"
    printf '%s\n' "$TAGS" | sort -V | tail -1
  else
    printf '%s\n' "$VERSION"
  fi
}

TMP="$(mktemp -d "${TMPDIR:-/tmp}/droos-install.XXXXXX")"
trap 'rm -rf "$TMP"' EXIT

if [ "$LOCAL" -eq 1 ]; then
  if [ -z "$LOCAL_REPO" ]; then
    LOCAL_REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
  fi
  [ -d "$LOCAL_REPO/skills/$NAME" ] || die "local repo missing skills/$NAME: $LOCAL_REPO"
  TAG="$(cat "$LOCAL_REPO/VERSION" 2>/dev/null | tr -d '[:space:]' || printf 'local')"
  TAG="v${TAG#v}"
  SRC="$LOCAL_REPO/skills/$NAME"
  SHA="local"
  log "source: local clone $LOCAL_REPO"
else
  TAG="$(resolve_tag)"
  TARBALL="$TMP/release.tar.gz"
  URL="https://github.com/$REPO/archive/refs/tags/$TAG.tar.gz"
  log "downloading $TAG from $REPO"
  curl -fsSL "$URL" -o "$TARBALL" || die "download failed: $URL"
  SHA="$(sha256sum "$TARBALL" | awk '{print $1}')"
  if [ -n "$EXPECT_SHA" ] && [ "$SHA" != "$EXPECT_SHA" ]; then
    die "SHA256 mismatch: expected $EXPECT_SHA, got $SHA"
  fi
  tar -xzf "$TARBALL" -C "$TMP"
  SRC="$(find "$TMP" -type d -path "*/skills/$NAME" -print -quit)"
  [ -n "$SRC" ] || die "tarball has no skills/$NAME folder"
fi

# Structural integrity check (per-skill required files).
if [ "$NAME" = "droos-slides" ]; then
  REQUIRED="SKILL.md scripts/preflight.py scripts/build_html.py scripts/verify.py scripts/update.sh assets/template.html assets/viewport-base.css assets/native/engine-adapter.mjs"
else
  REQUIRED="SKILL.md scripts/build.py scripts/verify.py scripts/update.sh assets/template.html"
fi
for f in $REQUIRED; do
  [ -f "$SRC/$f" ] || die "downloaded skill is incomplete (missing $f)"
done

COMMIT="$(git ls-remote "https://github.com/$REPO.git" "refs/tags/$TAG" 2>/dev/null | awk '{print $1}' || true)"

if [ "$DRY" -eq 1 ]; then
  log "DRY RUN — nothing written"
  log "  agent=$AGENT scope=$SCOPE tag=$TAG"
  log "  target=$TARGET"
  log "  sha256=$SHA"
  exit 0
fi

if [ -e "$TARGET" ] && [ "$FORCE" -eq 0 ]; then
  die "$TARGET already exists. Re-run with --force to replace it (a .bak is kept)."
fi
if [ -e "$TARGET" ]; then
  # Keep backups OUTSIDE the skills dir so loaders don't see a duplicate.
  BACKUP="$(dirname "$BASE")/${NAME}.bak.$(date +%Y%m%d%H%M%S)"
  mv "$TARGET" "$BACKUP"
  log "backup: $BACKUP"
fi

mkdir -p "$BASE"
STAGE="$TMP/stage/$NAME"
mkdir -p "$TMP/stage"
cp -a "$SRC" "$STAGE"
printf '%s\n' "${TAG#v}" > "$STAGE/VERSION"
cat > "$STAGE/install.json" <<JSON
{
  "name": "$NAME",
  "repo": "$REPO",
  "tag": "$TAG",
  "commit": "$COMMIT",
  "agent": "$AGENT",
  "scope": "$SCOPE",
  "installedAt": "$(date -u +%Y-%m-%dT%H:%M:%SZ)",
  "tarballSha256": "$SHA"
}
JSON

mv "$STAGE" "$TARGET"
log "installed $NAME $TAG -> $TARGET"
log "update later with: bash $TARGET/scripts/update.sh"
