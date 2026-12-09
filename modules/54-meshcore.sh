# name: MeshCore
# group: Mesh
# desc: MeshCore node on the AIO LoRa radio (meshcore-uconsole app) + meshcore-cli for companion radios
# desktop: meshcore-console.desktop *meshcore-uconsole*.desktop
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
  # The AIO LoRa radio is on SPI1. Turn that bus on (not raspi-config do_spi: that's SPI0 and,
  # per meshcore-uconsole, can kill the internal display on CM5 + Trixie).
  if is_uconsole && [ "$HCONSOLE_DRY" != 1 ] && ! grep -q '^dtoverlay=spi1-1cs' /boot/firmware/config.txt 2>/dev/null; then
    echo 'dtoverlay=spi1-1cs' | sudo tee -a /boot/firmware/config.txt >/dev/null
    warn "turned on SPI1 for the AIO LoRa radio - reboot before opening MeshCore"
  elif ! is_uconsole && command -v raspi-config >/dev/null; then
    run sudo raspi-config nonint do_spi 0
  fi
  add_groups spi gpio
  # meshcore-uconsole: GTK MeshCore companion node + analyzer with an AIO preset (cwill747, built on pyMC)
  if [ "$ARCH" = arm64 ]; then
    local codename
    codename="$(. /etc/os-release && echo "${VERSION_CODENAME:-trixie}")"
    case "$codename" in bookworm|trixie) ;; *) codename=trixie ;; esac
    if [ "$HCONSOLE_DRY" != 1 ]; then
      curl -fsSL https://cwill747.github.io/meshcore-uconsole/KEY.gpg | sudo gpg --dearmor --yes -o /usr/share/keyrings/meshcore.gpg
      echo "deb [signed-by=/usr/share/keyrings/meshcore.gpg arch=arm64] https://cwill747.github.io/meshcore-uconsole $codename main" \
        | sudo tee /etc/apt/sources.list.d/meshcore.list >/dev/null
      APT_UPDATED=0; rm -f "$APT_STAMP"
    fi
    apt_update_once
    if apt_has meshcore-uconsole; then
      apt_install meshcore-uconsole
      # The AIO v2 LoRa radio is powered by GPIO 16. The app only drives it when the HG AIOv2 preset
      # is picked, so the launcher sets it every time (otherwise: "TX completion timeout").
      if [ "$HCONSOLE_DRY" != 1 ] && [ -f /usr/share/applications/meshcore-console.desktop ]; then
        mkdir -p "$APPS_DIR"
        sed 's|^Exec=meshcore-console|Exec=env MESHCORE_EN_PINS=16 meshcore-console|' \
          /usr/share/applications/meshcore-console.desktop >"$APPS_DIR/meshcore-console.desktop"
      fi
      ok "MeshCore node app installed - open 'MeshCore', Settings > Hardware > 'uConsole HG AIOv2'"
      note "Check the radio any time with: meshcore-console doctor"
    else
      [ "$HCONSOLE_DRY" = 1 ] || sudo rm -f /etc/apt/sources.list.d/meshcore.list
      warn "meshcore-uconsole repo unavailable right now - pyMC and meshcore-cli are still installed"
    fi
  fi
  note "Companion radio: meshcore-cli -s /dev/ttyACM0   (or -a <BLE address>)"
  note "AIO radio: pyMC is in $venv. AIO v2 needs use_dio3_tcxo: true and use_dio2_rf: true in the sx1262 config."
  note "MeshCore and Meshtastic can't share the AIO radio at once - run one daemon at a time."
}
