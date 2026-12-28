#!/usr/bin/env bash
# Pasang skill pihak ketiga (commit dipin) ke .claude/skills. Tidak di-commit ke repo.
set -euo pipefail
ROOT="$(git -C "$(dirname "$0")" rev-parse --show-toplevel)"
DEST="$ROOT/.claude/skills"
TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT
fetch() { # url commit dir
  git init -q "$3"
  git -C "$3" fetch -q --depth 1 "$1" "$2"
  git -C "$3" checkout -q FETCH_HEAD
}
# Cinetic v3 (MIT), tag v3.0.0
fetch https://github.com/Leonxlnx/cinetic.git ba59853731b5c1a8053fcdc979120f62921ce040 "$TMP/cinetic"
# Skill resmi Remotion, versi 4.0.551
fetch https://github.com/remotion-dev/skills.git 2d814248b8204fd4ee081ec67a8d334f020a3b88 "$TMP/remotion"
mkdir -p "$DEST"
for src in "$TMP/cinetic/skills/cinetic-studio" "$TMP"/remotion/skills/*; do
  rm -rf "$DEST/$(basename "$src")"
  cp -R "$src" "$DEST/"
done
"$ROOT/studio/scripts/setup-suara.sh"
ls "$DEST"
