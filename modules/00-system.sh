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
  # Some uConsole images can't rebuild an initramfs ("failed to determine device for /"), which
  # leaves dpkg half-configured and breaks every later install. Their kernel boots without one
  # (no initramfs line in config.txt), so turn the rebuild off and finish any stuck packages.
  if [ "$HCONSOLE_DRY" != 1 ] && [ -f /etc/initramfs-tools/update-initramfs.conf ] \
     && ! grep -q '^initramfs' /boot/firmware/config.txt 2>/dev/null \
     && grep -q '^update_initramfs=yes' /etc/initramfs-tools/update-initramfs.conf; then
    sudo sed -i 's/^update_initramfs=.*/update_initramfs=no/' /etc/initramfs-tools/update-initramfs.conf
    note "initramfs rebuilds off (this kernel doesn't use one)"
  fi
  [ "$HCONSOLE_DRY" = 1 ] || run sudo DEBIAN_FRONTEND=noninteractive dpkg --configure -a
  # GridTracker's old apt repo is gone and breaks apt-get update for everything - remove it if present
  if [ -f /etc/apt/sources.list.d/gridtracker.list ] && [ "$HCONSOLE_DRY" != 1 ]; then
    sudo rm -f /etc/apt/sources.list.d/gridtracker.list
    note "removed GridTracker's old (dead) package repo"
  fi
  add_groups dialout audio plugdev
  apt_install curl wget unzip file gnupg ca-certificates whiptail
}
