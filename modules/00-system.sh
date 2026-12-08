# name: uConsole system tweaks
# group: System
# desc: Fill the SD card, WiFi power-save off, serial/audio permissions
# default: ON
m_install() {
  local root_dev disk part_sz disk_sz
  root_dev="$(findmnt -no SOURCE /)"
  disk="$(lsblk -no PKNAME "$root_dev" 2>/dev/null | head -1 || true)"
  part_sz="$(lsblk -bno SIZE "$root_dev" 2>/dev/null | head -1 || true)"
  disk_sz=""
  [ -n "$disk" ] && disk_sz="$(lsblk -bdno SIZE "/dev/$disk" 2>/dev/null | head -1 || true)"
  if [ -n "$part_sz" ] && [ -n "$disk_sz" ] && [ $((part_sz * 100 / disk_sz)) -lt 90 ]; then
    if command -v raspi-config >/dev/null; then
      run sudo raspi-config nonint do_expand_rootfs
      warn "System partition will grow to fill the card on the next reboot - reboot, then run hconsole again."
    else
      warn "System partition only uses $((part_sz / 1073741824)) GB of a $((disk_sz / 1073741824)) GB card - expand it before installing much."
    fi
  else
    ok "storage already uses the whole card"
  fi
  if [ -d /etc/NetworkManager/conf.d ]; then
    [ "$HCONSOLE_DRY" = 1 ] || printf '[connection]\nwifi.powersave = 2\n' | sudo tee /etc/NetworkManager/conf.d/hconsole-wifi-powersave.conf >/dev/null
    ok "WiFi power-save off (applies after reconnect/reboot)"
  fi
  # clear out a GridTracker repo left broken by an earlier run (it fails apt-get update for everything)
  if [ -f /etc/apt/sources.list.d/gridtracker.list ] && [ "$HCONSOLE_DRY" != 1 ] \
     && ! curl -fsI -m 20 https://debian.gridtracker.org/debian/Release >/dev/null 2>&1 \
     && ! curl -fsI -m 20 https://debian.gridtracker.org/debian/InRelease >/dev/null 2>&1; then
    sudo rm -f /etc/apt/sources.list.d/gridtracker.list
    note "removed the GridTracker repo (its server is broken right now)"
  fi
  add_groups dialout audio plugdev
  apt_install curl wget unzip file gnupg ca-certificates whiptail
}
