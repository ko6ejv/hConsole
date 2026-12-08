#!/usr/bin/env bash
# hConsole bootstrap - one-line installer for ham radio tools on the ClockworkPi uConsole.
#
#   curl -fsSL https://raw.githubusercontent.com/ko6ejv/hConsole/main/install.sh | bash
#
# Fetches (or updates) hConsole into ~/.hconsole, then opens the tool checklist.
# Pass options through:  ... | bash -s -- --all     (see: hconsole --help)
set -euo pipefail

REPO="${HCONSOLE_REPO:-https://github.com/ko6ejv/hConsole}"
DEST="${HCONSOLE_DIR:-$HOME/.hconsole}"

if [ "$(id -u)" -eq 0 ]; then
  echo "Run this as your normal user, not root. hConsole asks for sudo when it needs it." >&2
  exit 1
fi

if ! command -v git >/dev/null 2>&1; then
  sudo apt-get update -qq
  sudo apt-get install -y -qq git
fi

if [ -d "$DEST/.git" ]; then
  git -C "$DEST" pull --ff-only -q
else
  git clone --depth 1 -q "$REPO" "$DEST"
fi

mkdir -p "$HOME/.local/bin"
ln -sf "$DEST/hconsole" "$HOME/.local/bin/hconsole"

# When piped from curl, stdin is the script itself: hand the menu the real terminal.
if [ -t 0 ]; then
  exec "$DEST/hconsole" "$@"
else
  exec "$DEST/hconsole" "$@" < /dev/tty
fi
