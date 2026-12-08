# name: MeshCore
# group: Mesh
# desc: meshcore-cli for companion radios + pyMC for the AIO LoRa radio
# default: ON
m_install() {
  ensure_pipx
  # Companion radios (T-Deck, Heltec, RAK...) over USB serial, BLE or TCP
  run pipx install --force meshcore-cli
  desktop_entry meshcore "MeshCore CLI" "$HOME/.local/bin/meshcore-cli" "" "HamRadio;Network;" true
  # Native MeshCore stack on the uConsole AIO's SX1262 (SPI)
  apt_install python3-venv python3-dev
  local venv="$HCONSOLE_OPT/pymc"
  run python3 -m venv "$venv"
  run "$venv/bin/pip" install -q --upgrade pip
  run "$venv/bin/pip" install -q "pymc-core[hardware]"
  if command -v raspi-config >/dev/null; then run sudo raspi-config nonint do_spi 0; fi
  add_groups spi gpio
  note "Companion radio: meshcore-cli -s /dev/ttyACM0   (or -a <BLE address>)"
  note "AIO radio: pyMC is in $venv. AIO v2 needs use_dio3_tcxo: true and use_dio2_rf: true in the sx1262 config."
  note "MeshCore and Meshtastic can't share the AIO radio at once - run one daemon at a time."
}
