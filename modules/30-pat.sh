# name: Pat (Winlink)
# group: Winlink
# desc: Winlink email client - packet, ARDOP, VARA-compatible modems
# default: ON
m_install() {
  local url
  url="$(gh_asset la5nta/pat "_(${ARCH})\.deb$")"
  [ -n "$url" ] || { warn "no Pat release for $ARCH"; return 1; }
  fetch "$url" /tmp/pat.deb
  run sudo apt-get install -y /tmp/pat.deb
  desktop_entry pat "Pat Winlink" "xdg-open http://localhost:8080" "" "HamRadio;Network;"
  note "First run: pat configure   (callsign, locator, Winlink password); then: pat http"
}
