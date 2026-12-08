# name: GridTracker
# group: Digital
# desc: Live map of FT8/JS8 activity from WSJT-X
# desktop: gridtracker*.desktop
# default: ON
m_install() {
  if [ "$HCONSOLE_DRY" != 1 ]; then
    curl -fsSL https://debian.gridtracker.org/gridtracker-debrepo.gpg | sudo tee /usr/share/keyrings/gridtracker.asc >/dev/null
    echo 'deb [signed-by=/usr/share/keyrings/gridtracker.asc] https://debian.gridtracker.org/debian/ ./' | sudo tee /etc/apt/sources.list.d/gridtracker.list >/dev/null
    APT_UPDATED=0
  fi
  apt_update_once
  if apt_has gridtracker2; then apt_install gridtracker2
  elif apt_has gridtracker; then apt_install gridtracker
  else warn "GridTracker has no package for $ARCH in its repo yet"; return 1
  fi
  note "In WSJT-X: Settings > Reporting > tick 'Accept UDP requests' (port 2237)"
}
