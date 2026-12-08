# name: Direwolf
# group: APRS
# desc: Software TNC/modem for APRS and packet (AX.25 / KISS)
# default: ON
m_install() {
  apt_install direwolf
  if [ ! -f "$HOME/direwolf.conf" ] && [ "$HCONSOLE_DRY" != 1 ]; then
    cat >"$HOME/direwolf.conf" <<'CONF'
# Starter Direwolf config from hConsole. Change N0CALL, check the audio device (arecord -l).
ADEVICE plughw:1,0
CHANNEL 0
MYCALL N0CALL-10
MODEM 1200
PTT RIG 2 localhost:4532
AGWPORT 8000
KISSPORT 8001
CONF
    ok "starter config at ~/direwolf.conf (set your call)"
  fi
}
