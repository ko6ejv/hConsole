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
APT_STAMP="${TMPDIR:-/tmp}/hconsole-apt-updated.$$"
apt_update_once() {
  # modules run in subshells, so remember the update in a stamp file for the rest of this run
  [ "$APT_UPDATED" = 1 ] && return 0
  [ -f "$APT_STAMP" ] && { APT_UPDATED=1; return 0; }
  APT_UPDATED=1
  local out
  out="$(mktemp)"
  echo "+ sudo apt-get update -q" >>"$HCONSOLE_LOG"
  if [ "$HCONSOLE_DRY" = 1 ]; then note "[dry-run] apt-get update"; rm -f "$out"; return 0; fi
  # one broken third-party repo makes apt-get update exit non-zero; carry on with what we have
  # shellcheck disable=SC2024  # the temp file is ours on purpose
  if ! sudo apt-get update -q >"$out" 2>&1; then
    warn "apt-get update reported errors (a repo may be down or broken) - continuing:"
    grep -E '^E:' "$out" | sort -u | head -3 | sed 's/^/      /'
  fi
  cat "$out" >>"$HCONSOLE_LOG"; rm -f "$out"
  touch "$APT_STAMP"
  return 0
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

desktop_dir() {
  local d
  d="$(xdg-user-dir DESKTOP 2>/dev/null || true)"
  [ -n "$d" ] && [ "$d" != "$HOME" ] || d="$HOME/Desktop"
  echo "$d"
}

# put_on_desktop FILE.desktop - copy a launcher to the desktop, runnable without the "execute?" prompt
put_on_desktop() {
  local src="$1" d
  [ -f "$src" ] || return 0
  [ "$HCONSOLE_DRY" = 1 ] && { note "[dry-run] desktop icon: $(basename "$src")"; return 0; }
  d="$(desktop_dir)"; mkdir -p "$d"
  cp -f "$src" "$d/" && chmod +x "$d/$(basename "$src")"
  command -v gio >/dev/null 2>&1 && gio set "$d/$(basename "$src")" metadata::trusted true 2>/dev/null
  return 0
}

# desktop_icons "glob glob ..." - find installed launchers by name and put them on the desktop
desktop_icons() {
  local p f found=0
  for p in $1; do
    for f in /usr/share/applications/$p /usr/local/share/applications/$p "$APPS_DIR"/$p \
             /var/lib/flatpak/exports/share/applications/$p; do
      [ -f "$f" ] && { put_on_desktop "$f"; found=1; }
    done
  done
  return 0
}

# pcmanfm (Pi OS desktop): launch .desktop icons straight away instead of asking every time
desktop_quick_exec() {
  [ "$HCONSOLE_DRY" = 1 ] && return 0
  local c="$HOME/.config/libfm/libfm.conf"
  mkdir -p "$(dirname "$c")"
  if [ -f "$c" ] && grep -q '^quick_exec=' "$c"; then
    sed -i 's/^quick_exec=.*/quick_exec=1/' "$c"
  elif [ -f "$c" ] && grep -q '^\[config\]' "$c"; then
    sed -i '/^\[config\]/a quick_exec=1' "$c"
  else
    printf '[config]\nquick_exec=1\n' >>"$c"
  fi
}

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
  put_on_desktop "$APPS_DIR/hconsole-$id.desktop"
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

# --- station (callsign / grid), shared by the wallpaper and the Field Tools ---
STATION_INI="$HOME/.config/hconsole/station.ini"
station_template() {
  [ -f "$STATION_INI" ] && return 0
  mkdir -p "$(dirname "$STATION_INI")"
  cat >"$STATION_INI" <<'INI'
# ZBM2 Field Tools settings. GPS (gpsd) is used when it has a fix; grid is the fallback.
[station]
callsign = N0CALL
grid =
elev_m = 0

# Radio control through Hamlib rigctld. Leave model blank if you start rigctld yourself.
# Find your model number with: rigctl -l
[rig]
host = 127.0.0.1
port = 4532
model =
device = /dev/ttyUSB0
baud =

# Repeaters near your GPS position. Sources: hearham (free, US/Canada and more), papa (SoCal PAPA system).
# csv = a CHIRP or RepeaterBook export of your own, merged in.
[repeaters]
sources = hearham,papa
radius_km = 80
csv =
INI
}
station_get() { sed -n "s/^$1[[:space:]]*=[[:space:]]*//p" "$STATION_INI" 2>/dev/null | head -1; }
station_set() {   # station_set key value  (in the [station] section)
  if grep -q "^$1[[:space:]]*=" "$STATION_INI"; then sed -i "0,/^$1[[:space:]]*=.*/s//$1 = $2/" "$STATION_INI"
  else sed -i "/^\[station\]/a $1 = $2" "$STATION_INI"; fi
}
# Ask for callsign + grid once (or again with: hconsole --callsign)
station_setup() {
  local force="${1:-}" call grid
  station_template
  call="$(station_get callsign)"; grid="$(station_get grid)"
  if [ -z "$force" ] && [ -n "$call" ] && [ "$call" != N0CALL ]; then return 0; fi
  [ -t 0 ] || [ -r /dev/tty ] || return 0
  call="$(whiptail --title "hConsole - your station" --inputbox "Your callsign (shown on the desktop, used for POTA spots):" 9 60 "${call/N0CALL/}" 3>&1 1>&2 2>&3 </dev/tty)" || return 0
  call="$(printf '%s' "$call" | tr '[:lower:]' '[:upper:]' | tr -cd 'A-Z0-9/')"
  grid="$(whiptail --title "hConsole - your station" --inputbox "Your grid square (e.g. DM12ls), blank to use GPS:" 9 60 "$grid" 3>&1 1>&2 2>&3 </dev/tty)" || grid=""
  grid="$(printf '%s' "$grid" | tr -cd 'A-Za-z0-9')"
  [ -n "$call" ] && station_set callsign "$call"
  station_set grid "$grid"
  ok "station: ${call:-N0CALL} ${grid}"
}
