# name: GridTracker
# group: Digital
# desc: Live map of FT8/JS8 activity from WSJT-X
# desktop: gridtracker*.desktop
# default: ON
GT_LIST=/etc/apt/sources.list.d/gridtracker.list
m_install() {
  # The GridTracker repo sometimes serves no Release file; a broken repo breaks apt for everything,
  # so only add it while it actually works, and take it back out if it doesn't.
  if ! curl -fsI -m 20 https://debian.gridtracker.org/debian/Release >/dev/null 2>&1 \
     && ! curl -fsI -m 20 https://debian.gridtracker.org/debian/InRelease >/dev/null 2>&1; then
    [ "$HCONSOLE_DRY" = 1 ] || sudo rm -f "$GT_LIST"
    warn "GridTracker's package server is down or broken right now - skipped. Try again later: hconsole --only gridtracker"
    return 1
  fi
  if [ "$HCONSOLE_DRY" != 1 ]; then
    curl -fsSL https://debian.gridtracker.org/gridtracker-debrepo.gpg | sudo tee /usr/share/keyrings/gridtracker.asc >/dev/null
    echo 'deb [signed-by=/usr/share/keyrings/gridtracker.asc] https://debian.gridtracker.org/debian/ ./' | sudo tee "$GT_LIST" >/dev/null
    APT_UPDATED=0; rm -f "$APT_STAMP"
  fi
  apt_update_once
  if apt_has gridtracker2; then apt_install gridtracker2
  elif apt_has gridtracker; then apt_install gridtracker
  else
    [ "$HCONSOLE_DRY" = 1 ] || sudo rm -f "$GT_LIST"
    warn "GridTracker has no package for $ARCH in its repo yet - removed the repo again"; return 1
  fi
  note "In WSJT-X: Settings > Reporting > tick 'Accept UDP requests' (port 2237)"
}
