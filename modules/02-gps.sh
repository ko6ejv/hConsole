# name: GPS time + location (gpsd, chrony)
# group: System
# desc: AIO/USB GPS -> accurate clock for FT8 and your grid square
# default: ON
m_install() {
  apt_install gpsd gpsd-clients chrony
  local dev="" p aio_on=0 need_reboot=0
  # AIO v2: the GPS starts powered off - it's switched by GPIO 27 (high = on)
  if is_uconsole && command -v pinctrl >/dev/null && [ "$HCONSOLE_DRY" != 1 ]; then
    sudo pinctrl set 27 op dh && aio_on=1 && sleep 3
  fi
  for p in /dev/ttyS0 /dev/ttyAMA0 /dev/ttyAMA1 /dev/ttyACM0 /dev/ttyUSB0; do
    [ -e "$p" ] || continue
    if [ "$HCONSOLE_DRY" != 1 ] && sudo timeout 3 sh -c "stty -F $p 9600 raw 2>/dev/null; head -c 600 $p" 2>/dev/null | grep -q '\$G[PN]'; then
      dev="$p"; break
    fi
  done
  if [ -z "$dev" ] && is_uconsole && command -v raspi-config >/dev/null && [ "$HCONSOLE_DRY" != 1 ] \
     && ! grep -q '^enable_uart=1' /boot/firmware/config.txt 2>/dev/null; then
    # the AIO GPS sits on the GPIO 14/15 serial port, which is off on a fresh image
    run sudo raspi-config nonint do_serial_cons 1   # no login console on it
    run sudo raspi-config nonint do_serial_hw 0     # serial port hardware on
    need_reboot=1
  fi
  if [ -z "$dev" ] && is_uconsole; then
    # Don't wait around: point gpsd at the AIO GPS port now. After the next boot the GPS powers on,
    # gpsd picks it up and finds satellites in the background - nothing to babysit.
    dev=/dev/serial0; aio_on=1
  fi
  if [ -z "$dev" ]; then
    warn "no GPS found - plug one in and run: hconsole --only gps"
    return 0
  fi
  [ "$HCONSOLE_DRY" = 1 ] && return 0
  if [ "$aio_on" = 1 ]; then
    # keep it powered after every boot (set after boot, not in config.txt: GPS chatter at power-on upsets the bootloader)
    printf '[Unit]\nDescription=hConsole: power on the uConsole AIO v2 GPS\nBefore=gpsd.service\n[Service]\nType=oneshot\nExecStart=/usr/bin/pinctrl set 27 op dh\nExecStartPost=/bin/sleep 2\n[Install]\nWantedBy=multi-user.target\n' \
      | sudo tee /etc/systemd/system/hconsole-aio-gps.service >/dev/null
    run sudo systemctl daemon-reload
    run sudo systemctl enable hconsole-aio-gps.service
  fi
  printf 'START_DAEMON="true"\nUSBAUTO="true"\nDEVICES="%s"\nGPSD_OPTIONS="-n"\n' "$dev" | sudo tee /etc/default/gpsd >/dev/null
  if ! grep -q 'refclock SHM 0' /etc/chrony/chrony.conf 2>/dev/null; then
    echo 'refclock SHM 0 refid GPS offset 0.2 delay 0.2 noselect' | sudo tee -a /etc/chrony/chrony.conf >/dev/null
  fi
  run sudo systemctl enable --now gpsd
  run sudo systemctl restart chrony
  if [ "$need_reboot" = 1 ]; then
    ok "GPS set up on $dev - it starts by itself after the next reboot and gets a fix in the background"
  else
    ok "GPS on $dev - getting a fix in the background (peek any time with: cgps)"
  fi
}
