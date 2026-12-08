# name: GridTracker
# group: Digital
# desc: Live map of FT8/JS8 activity from WSJT-X (GridTracker 2)
# desktop: gridtracker*.desktop GridTracker*.desktop
# default: ON
m_install() {
  # GridTracker dropped its apt repo; take the newest .deb straight from their downloads page.
  [ "$HCONSOLE_DRY" = 1 ] || sudo rm -f /etc/apt/sources.list.d/gridtracker.list
  local debarch url tmp
  case "$ARCH" in arm64) debarch=arm64 ;; amd64) debarch=amd64 ;; armhf) debarch=armv7l ;; *) warn "no GridTracker build for $ARCH"; return 1 ;; esac
  url="$(curl -fsSL https://gridtracker.org/index.php/downloads/gridtracker-downloads 2>/dev/null \
    | grep -oE "https://download2\.gridtracker\.org/GridTracker2-[0-9.]+-${debarch}\.deb" | sort -uV | tail -1 || true)"
  [ -n "$url" ] || { warn "couldn't find the GridTracker download for $debarch - get it from gridtracker.org"; return 1; }
  if [ "$HCONSOLE_DRY" = 1 ]; then note "[dry-run] install $url"; return 0; fi
  tmp="$(mktemp -d)"
  fetch "$url" "$tmp/$(basename "$url")"
  DEBIAN_FRONTEND=noninteractive run sudo apt-get install -y -q "$tmp/$(basename "$url")"
  rm -rf "$tmp"
  ok "$(basename "$url" .deb) installed"
  note "In WSJT-X: Settings > Reporting > tick 'Accept UDP requests' (port 2237)"
}
