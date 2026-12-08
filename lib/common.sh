#!/usr/bin/env bash
# Shared helpers for hConsole modules.
# shellcheck disable=SC2034

HCONSOLE_ROOT="${HCONSOLE_ROOT:-$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)}"
HCONSOLE_LOG="${HCONSOLE_LOG:-$HOME/.hconsole.log}"
HCONSOLE_OPT="${HCONSOLE_OPT:-$HOME/.local/opt/hconsole}"
HCONSOLE_DRY="${HCONSOLE_DRY:-0}"
ARCH="$(dpkg --print-architecture 2>/dev/null || uname -m)"
APPS_DIR="$HOME/.local/share/applications"

c_yel=$'\033[1;33m'; c_grn=$'\033[1;32m'; c_red=$'\033[1;31m'; c_dim=$'\033[2m'; c_off=$'\033[0m'

say()  { printf '%s>> %s%s\n' "$c_yel" "$*" "$c_off"; echo ">> $*" >>"$HCONSOLE_LOG"; }
ok()   { printf '%s   ok: %s%s\n' "$c_grn" "$*" "$c_off"; echo "   ok: $*" >>"$HCONSOLE_LOG"; }
warn() { printf '%s   !! %s%s\n' "$c_red" "$*" "$c_off"; echo "   !! $*" >>"$HCONSOLE_LOG"; }
note() { printf '%s   %s%s\n' "$c_dim" "$*" "$c_off"; echo "   $*" >>"$HCONSOLE_LOG"; }

# run CMD...  - runs (or prints in dry-run), output to the log
run() {
  echo "+ $*" >>"$HCONSOLE_LOG"
  if [ "$HCONSOLE_DRY" = 1 ]; then note "[dry-run] $*"; return 0; fi
  "$@" >>"$HCONSOLE_LOG" 2>&1
}

APT_UPDATED=0
apt_update_once() {
  [ "$APT_UPDATED" = 1 ] && return 0
  run sudo apt-get update -q && APT_UPDATED=1
}

# apt_has PKG - true when apt can install PKG on this machine
apt_has() {
  local cand
  cand="$(apt-cache policy "$1" 2>/dev/null | awk '/Candidate:/ {print $2}')"
  [ -n "$cand" ] && [ "$cand" != "(none)" ]
}

# apt_install PKG... - installs the ones apt knows, reports the rest; fails only if none installed
apt_install() {
  apt_update_once
  local want=() missing=() p
  for p in "$@"; do
    if apt_has "$p"; then want+=("$p"); else missing+=("$p"); fi
  done
  if [ ${#missing[@]} -gt 0 ]; then warn "not in this OS's package list: ${missing[*]}"; fi
  [ ${#want[@]} -eq 0 ] && return 1
  DEBIAN_FRONTEND=noninteractive run sudo apt-get install -y -q "${want[@]}"
}

# gh_asset OWNER/REPO REGEX - prints the download URL of the newest release asset matching REGEX
gh_asset() {
  curl -fsSL "https://api.github.com/repos/$1/releases/latest" 2>/dev/null \
    | grep -o '"browser_download_url": *"[^"]*"' | cut -d'"' -f4 | grep -E "$2" | head -1 || true
}

# fetch URL DEST
fetch() { run curl -fL --retry 3 -o "$2" "$1"; }

# desktop_entry ID "Name" "Exec" "Icon" "Categories" ["Terminal=true|false"]
desktop_entry() {
  local id="$1" name="$2" exec="$3" icon="${4:-}" cats="${5:-HamRadio;}" term="${6:-false}"
  [ "$HCONSOLE_DRY" = 1 ] && { note "[dry-run] menu entry: $name"; return 0; }
  mkdir -p "$APPS_DIR"
  cat >"$APPS_DIR/hconsole-$id.desktop" <<EOF
[Desktop Entry]
Type=Application
Name=$name
Exec=$exec
Icon=$icon
Terminal=$term
Categories=$cats
EOF
}

add_groups() {
  local g
  for g in "$@"; do
    if getent group "$g" >/dev/null; then run sudo usermod -aG "$g" "$USER"; fi
  done
  return 0
}

ensure_pipx() {
  command -v pipx >/dev/null 2>&1 || apt_install pipx
  run pipx ensurepath
}

is_uconsole() { grep -qi 'clockworkpi-uconsole' /boot/firmware/config.txt 2>/dev/null; }
board_model() { tr -d '\0' </proc/device-tree/model 2>/dev/null || echo unknown; }
