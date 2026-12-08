# name: SDR basics (AIO / RTL-SDR)
# group: SDR
# desc: rtl-sdr, Gqrx, rtl_433 sensors, dump1090 ADS-B
# desktop: *gqrx*.desktop
# default: OFF
m_install() {
  apt_install rtl-sdr gqrx-sdr rtl-433 dump1090-mutability
  if [ "$HCONSOLE_DRY" != 1 ]; then
    echo 'blacklist dvb_usb_rtl28xxu' | sudo tee /etc/modprobe.d/hconsole-rtlsdr.conf >/dev/null
  fi
  note "Test the dongle with: rtl_test -t   (unplug/replug or reboot once first)"
}
