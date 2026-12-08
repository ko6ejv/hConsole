# name: SDR++
# group: SDR
# desc: Fast, light SDR receiver with waterfall
# desktop: *sdrpp*.desktop
# default: OFF
m_install() {
  if apt_has sdrpp; then apt_install sdrpp; return; fi
  local url codename
  codename="$(. /etc/os-release; echo "$VERSION_CODENAME")"
  url="$(curl -fsSL https://api.github.com/repos/AlexandreRouma/SDRPlusPlus/releases/tags/nightly 2>/dev/null \
    | grep -o '"browser_download_url": *"[^"]*"' | cut -d'"' -f4 \
    | grep -E "(debian|raspios)_${codename}_(arm64|aarch64)\.deb$" | head -1 || true)"
  [ -n "$url" ] || { warn "no SDR++ build for ${codename}/${ARCH} yet"; return 1; }
  fetch "$url" /tmp/sdrpp.deb
  run sudo apt-get install -y /tmp/sdrpp.deb
}
