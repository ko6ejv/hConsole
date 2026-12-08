# name: Meshtastic (meshtasticd)
# group: Mesh
# desc: Linux-native Meshtastic node on the AIO LoRa radio
# default: ON
m_install() {
  local ver
  ver="$(. /etc/os-release; echo "$VERSION_ID")"
  if [ "$HCONSOLE_DRY" != 1 ]; then
    curl -fsSL "https://download.opensuse.org/repositories/network:/Meshtastic:/beta/Debian_${ver}/Release.key" \
      | gpg --dearmor | sudo tee /usr/share/keyrings/meshtastic.gpg >/dev/null
    echo "deb [signed-by=/usr/share/keyrings/meshtastic.gpg] https://download.opensuse.org/repositories/network:/Meshtastic:/beta/Debian_${ver}/ /" \
      | sudo tee /etc/apt/sources.list.d/meshtastic.list >/dev/null
    APT_UPDATED=0; rm -f "$APT_STAMP"
  fi
  apt_install meshtasticd
  desktop_entry meshtastic "Meshtastic (web)" "xdg-open http://localhost:9443" "$HCONSOLE_ROOT/docs/hconsole-icon.png" "HamRadio;Network;" false
  note "MeshCore and Meshtastic cannot use the AIO radio at the same time."
  note "Set the LoRa module in /etc/meshtasticd/config.yaml (see /etc/meshtasticd/available.d), then: sudo systemctl enable --now meshtasticd"
}
