# name: QLog
# group: Logging
# desc: Logbook with POTA / SOTA / WWFF fields, DX cluster, LoTW and Hamlib
# desktop: *qlog*.desktop *QLog*.desktop
# default: ON
m_install() {
  # not packaged for Debian/arm64 - comes from Flathub
  if apt_has qlog; then apt_install qlog; return 0; fi
  apt_install flatpak
  run sudo flatpak remote-add --if-not-exists flathub https://dl.flathub.org/repo/flathub.flatpakrepo
  if run sudo flatpak install -y --noninteractive flathub io.github.foldynl.QLog; then
    ok "QLog installed from Flathub"
  else
    warn "QLog isn't available from Flathub for $ARCH"; return 1
  fi
}
