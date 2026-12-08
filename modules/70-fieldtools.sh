# name: ZBM2 Field Tools
# group: Field
# desc: POTA self-spot, sat passes + Doppler, repeaters near you + one-tap tune (GPS aware)
# default: ON
m_install() {
  apt_install python3-venv libhamlib-utils
  local venv="$HCONSOLE_OPT/zbm2-field-tools" app="$HCONSOLE_ROOT/apps/zbm2-field-tools/zbm2_field.py" c
  run python3 -m venv "$venv"
  run "$venv/bin/pip" install -q --upgrade pip skyfield
  run mkdir -p "$HOME/.local/bin" "$HOME/.config/hconsole"
  if [ "$HCONSOLE_DRY" != 1 ]; then
    for c in sats repeaters where spot; do
      printf '#!/bin/sh\nexec "%s/bin/python" "%s" %s "$@"\n' "$venv" "$app" "$c" >"$HOME/.local/bin/field-$c"
      chmod +x "$HOME/.local/bin/field-$c"
    done
    if [ ! -f "$HOME/.config/hconsole/station.ini" ]; then
      cat >"$HOME/.config/hconsole/station.ini" <<'INI'
# ZBM2 Field Tools settings. GPS (gpsd) is used when it has a fix; grid is the fallback.
[station]
callsign = N0CALL
grid =
elev_m = 0

# Radio control through Hamlib rigctld. Leave model blank if you start rigctld yourself.
# Find your model number with: rigctl -l
[rig]
host = 127.0.0.1
port = 4532
model =
device = /dev/ttyUSB0
baud =

# Repeaters near your GPS position. Sources: hearham (free, US/Canada and more), papa (SoCal PAPA system).
# csv = a CHIRP or RepeaterBook export of your own, merged in.
[repeaters]
sources = hearham,papa
radius_km = 80
csv =
INI
      warn "set your callsign and grid in ~/.config/hconsole/station.ini"
    fi
  fi
  desktop_entry field-sats "Field: Satellite passes" "sh -c '$HOME/.local/bin/field-sats; echo; read -p \"Enter to close\" x'" "$HCONSOLE_ROOT/docs/hconsole-icon.png" "HamRadio;" true
  desktop_entry field-repeaters "Field: Nearest repeaters" "sh -c '$HOME/.local/bin/field-repeaters; echo; read -p \"Enter to close\" x'" "$HCONSOLE_ROOT/docs/hconsole-icon.png" "HamRadio;" true
  desktop_entry field-spot "Field: POTA spot" "sh -c '$HOME/.local/bin/field-spot --auto; echo; read -p \"Enter to close\" x'" "$HCONSOLE_ROOT/docs/hconsole-icon.png" "HamRadio;" true
  note "Try: field-sats   field-repeaters   field-spot (POTA self-spot)   field-spot --auto"
}
