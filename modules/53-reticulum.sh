# name: Reticulum + NomadNet
# group: Mesh
# desc: Encrypted mesh networking over LoRa, packet, IP
# default: OFF
m_install() {
  ensure_pipx
  run pipx install --force rns
  run pipx install --force nomadnet
  desktop_entry nomadnet "NomadNet" "$HOME/.local/bin/nomadnet" "" "HamRadio;Network;" true
  note "Config lives in ~/.reticulum/config"
}
