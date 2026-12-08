# name: GPS time + location (gpsd, chrony)
# group: System
# desc: AIO/USB GPS -> accurate clock for FT8 and your grid square
# default: ON
m_install() {
  apt_install gpsd gpsd-clients chrony
  local dev="" p
  for p in /dev/ttyS0 /dev/ttyAMA0 /dev/ttyAMA1 /dev/ttyACM0 /dev/ttyUSB0; do
    [ -e "$p" ] || continue
    if [ "$HCONSOLE_DRY" != 1 ] && sudo timeout 3 sh -c "stty -F $p 9600 raw 2>/dev/null; head -c 600 $p" 2>/dev/null | grep -q '\$G[PN]'; then
      dev="$p"; break
    fi
  done
  if [ -z "$dev" ]; then
    warn "no GPS talking on the usual ports - plug one in (or enable the AIO GPS) and run this module again"
    return 0
  fi
  [ "$HCONSOLE_DRY" = 1 ] && return 0
  printf 'START_DAEMON="true"\nUSBAUTO="true"\nDEVICES="%s"\nGPSD_OPTIONS="-n"\n' "$dev" | sudo tee /etc/default/gpsd >/dev/null
  if ! grep -q 'refclock SHM 0' /etc/chrony/chrony.conf 2>/dev/null; then
    echo 'refclock SHM 0 refid GPS offset 0.2 delay 0.2 noselect' | sudo tee -a /etc/chrony/chrony.conf >/dev/null
  fi
  run sudo systemctl enable --now gpsd
  run sudo systemctl restart chrony
  ok "GPS on $dev (check with: cgps)"
}
