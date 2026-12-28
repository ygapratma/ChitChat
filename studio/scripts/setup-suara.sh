#!/usr/bin/env bash
# Pasang real-sfx dan earshot (commit dipin). Aman diulang: yang sudah terpasang dilewati.
# Skill openverse sudah ada di repo. Tidak ada yang di-commit.
set -euo pipefail
ROOT="$(git -C "$(dirname "$0")" rev-parse --show-toplevel)"
SKILLS="$ROOT/.claude/skills"
VENV="$HOME/.local/share/chitchat/earshot-venv"
STOK="$ROOT/studio/public/private/stok/suara"
EARSHOT=613c86743cc912c1dbbbf7a8c54ac472184b5b05 # Leonxlnx/earshot 1.0.0 (MIT)
REALSFX=edbefcbc3474869e6cc1e8a7ca583b0efd0dab7e # Clipwing/skills (skrip MIT, uisfx CC0)
TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT
fetch() { # url commit dir
  git init -q "$3"
  git -C "$3" fetch -q --depth 1 "$1" "$2"
  git -C "$3" checkout -q FETCH_HEAD
}
terpasang() { [ "$(cat "$1/.commit" 2>/dev/null)" = "$2" ]; }
mkdir -p "$SKILLS" "$STOK" "$HOME/.local/bin"

pasang_realsfx() {
  local d="$SKILLS/real-sfx"
  if ! terpasang "$d" "$REALSFX"; then
    fetch https://github.com/Clipwing/skills.git "$REALSFX" "$TMP/clipwing"
    rm -rf "$d"
    cp -R "$TMP/clipwing/skills/real-sfx" "$d"
    python3 "$d/scripts/setup.py" add-library stok "$STOK" >/dev/null || true # keluar 1 selama indeks belum ada
    python3 "$d/scripts/listen.py" install --yes >/dev/null
    echo "$REALSFX" > "$d/.commit"
  fi
  python3 "$d/scripts/build_index.py" >/dev/null
  python3 "$d/scripts/setup.py" check >/dev/null
}

pasang_earshot() {
  # venv sendiri, supaya torch milik vo.py tidak berubah
  if ! terpasang "$VENV" "$EARSHOT"; then
    rm -rf "$VENV"
    python3 -m venv "$VENV"
    "$VENV/bin/pip" install -q --disable-pip-version-check torch --index-url https://download.pytorch.org/whl/cpu
    "$VENV/bin/pip" install -q --disable-pip-version-check \
      "earshot[listen,measure,images] @ git+https://github.com/Leonxlnx/earshot@$EARSHOT"
    echo "$EARSHOT" > "$VENV/.commit"
  fi
  ln -sf "$VENV/bin/earshot" "$HOME/.local/bin/earshot"
  if ! terpasang "$SKILLS/earshot" "$EARSHOT"; then
    fetch https://github.com/Leonxlnx/earshot.git "$EARSHOT" "$TMP/earshot"
    rm -rf "$SKILLS/earshot"
    cp -R "$TMP/earshot/skills/earshot" "$SKILLS/earshot"
    echo "$EARSHOT" > "$SKILLS/earshot/.commit"
  fi
  # model pendengar sekitar 1,1 GB; bila gagal, earshot mengunduhnya saat pertama dipakai
  "$VENV/bin/earshot" doctor --fetch >/dev/null 2>&1 || echo "PERINGATAN: model pendengar earshot belum terunduh"
}

pasang_earshot & e=$!
pasang_realsfx & r=$!
gagal=0
wait $e || { echo "GAGAL: earshot"; gagal=1; }
wait $r || { echo "GAGAL: real-sfx"; gagal=1; }
[ $gagal = 0 ] && echo "Siap: openverse, real-sfx, earshot"
exit $gagal
