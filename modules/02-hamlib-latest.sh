# name: Hamlib (latest release)
# group: Rig
# desc: Newest Hamlib built from source, used by every app - new rigs like the FTX-1 (~15 min on a CM4)
# default: ON
m_install() {
  apt_install build-essential pkg-config libusb-1.0-0-dev libreadline-dev
  local api=https://api.github.com/repos/Hamlib/Hamlib/releases/latest json ver tarurl sumurl have tmp top
  json="$(curl -fsSL "$api" 2>/dev/null || true)"
  ver="$(printf '%s' "$json" | grep -o '"tag_name": *"[^"]*"' | cut -d'"' -f4 | sed 's/^v//' || true)"
  [ -n "$ver" ] || { warn "can't reach GitHub to check Hamlib"; return 1; }
  # /usr/local/lib has to be searched before the OS's lib folder, or the new rigctl loads the old
  # packaged libhamlib (and reports the old version). Doing it system-wide also gives WSJT-X,
  # fldigi, flrig etc. the new rig support (same libhamlib.so.4 interface).
  if [ "$HCONSOLE_DRY" != 1 ] && [ ! -f /etc/ld.so.conf.d/00-hconsole-hamlib.conf ]; then
    echo /usr/local/lib | sudo tee /etc/ld.so.conf.d/00-hconsole-hamlib.conf >/dev/null
    sudo ldconfig
  fi
  have="$(/usr/local/bin/rigctl --version 2>/dev/null | grep -o '[0-9][0-9.]*' | head -1 || true)"
  if [ "$have" = "$ver" ]; then ok "Hamlib $ver already installed"; return 0; fi
  tarurl="$(printf '%s' "$json" | grep -o '"browser_download_url": *"[^"]*"' | cut -d'"' -f4 | grep -E "/hamlib-${ver}\.tar\.gz$" | head -1 || true)"
  sumurl="$(printf '%s' "$json" | grep -o '"browser_download_url": *"[^"]*"' | cut -d'"' -f4 | grep -E "/SHA256SUM-${ver}$" | head -1 || true)"
  [ -n "$tarurl" ] || { warn "Hamlib $ver has no source download yet"; return 1; }
  if [ "$HCONSOLE_DRY" = 1 ]; then note "[dry-run] build Hamlib $ver into /usr/local"; return 0; fi
  tmp="$(mktemp -d)"
  fetch "$tarurl" "$tmp/hamlib-$ver.tar.gz"
  if [ -n "$sumurl" ]; then
    fetch "$sumurl" "$tmp/SHA256SUM"
    if ! (cd "$tmp" && grep " hamlib-$ver.tar.gz" SHA256SUM | sha256sum -c - >>"$HCONSOLE_LOG" 2>&1); then
      warn "Hamlib download didn't match its checksum - not installing"; rm -rf "$tmp"; return 1
    fi
    ok "checksum verified"
  fi
  tar -xzf "$tmp/hamlib-$ver.tar.gz" -C "$tmp"
  top="$tmp/hamlib-$ver"
  note "building Hamlib $ver - about 15 minutes on a CM4, longer on battery saver"
  (cd "$top" && run ./configure --prefix=/usr/local --without-cxx-binding --disable-static LDFLAGS="-Wl,-rpath,/usr/local/lib" \
     && run make -j"$(nproc)" && run sudo make install && run sudo ldconfig)
  rm -rf "$tmp"
  ok "$(/usr/local/bin/rigctl --version | head -1)  (rigctl / rigctld in /usr/local/bin win over the packaged ones)"
}
