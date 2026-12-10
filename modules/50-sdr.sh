# name: SDR basics (AIO / RTL-SDR)
# group: SDR
# desc: rtl-sdr, Gqrx, rtl_433 sensors, readsb ADS-B
# desktop: *gqrx*.desktop
# default: OFF
m_install() {
  apt_install rtl-sdr gqrx-sdr rtl-433 readsb
  if [ "$HCONSOLE_DRY" != 1 ]; then
    echo 'blacklist dvb_usb_rtl28xxu' | sudo tee /etc/modprobe.d/hconsole-rtlsdr.conf >/dev/null
    if is_uconsole; then
      # AIO v2: SDR power is GPIO 7, internal USB hub is GPIO 23 - both off after boot, so SDR++/Gqrx see nothing
      printf '[Unit]\nDescription=hConsole: power on the uConsole AIO v2 SDR\n[Service]\nType=oneshot\nExecStart=/usr/bin/pinctrl set 23 op dh\nExecStart=/usr/bin/pinctrl set 7 op dh\nExecStartPost=/bin/sleep 2\n[Install]\nWantedBy=multi-user.target\n' \
        | sudo tee /etc/systemd/system/hconsole-aio-sdr.service >/dev/null
      run sudo systemctl daemon-reload
      run sudo systemctl enable --now hconsole-aio-sdr.service
    fi
  fi
  note "Test the SDR with: rtl_test   (\"No E4000 tuner\" from rtl_test -t is normal on an R820T)"
}
