# name: Keyboard + trackball firmware (QMK)
# group: System
# desc: Community QMK keyboard firmware - much smoother trackball, Select+ball scroll, precision mode. Flashes the keyboard (off by default)
# default: OFF
QMK_MARK="$HOME/.config/hconsole/qmk-keyboard-version"
m_install() {
  is_uconsole || { warn "only for the uConsole keyboard"; return 1; }
  apt_install dfu-util
  local rel ver tmp
  rel="$(curl -fsSL https://api.github.com/repos/j1n6/qmk-uconsole/releases/latest 2>/dev/null || true)"
  ver="$(printf '%s' "$rel" | grep -o '"tag_name": *"[^"]*"' | cut -d'"' -f4 || true)"
  [ -n "$ver" ] || { warn "can't reach GitHub to check the keyboard firmware"; return 1; }
  if [ -f "$QMK_MARK" ] && [ "$(cat "$QMK_MARK")" = "$ver" ]; then ok "keyboard already on QMK $ver"; return 0; fi
  if [ "$HCONSOLE_DRY" = 1 ]; then note "[dry-run] flash QMK $ver to the keyboard"; return 0; fi
  tmp="$(mktemp -d)"
  fetch https://github.com/clockworkpi/uConsole/raw/master/Bin/uconsole_keyboard_flash.tar.gz "$tmp/flash.tar.gz"
  tar -xzf "$tmp/flash.tar.gz" -C "$tmp"
  fetch "https://github.com/j1n6/qmk-uconsole/releases/download/$ver/clockworkpi_uconsole_default.bin" \
        "$tmp/uconsole_keyboard_flash/clockworkpi_uconsole_default.bin"
  # the stock upload script's 750 ms waits are too short on some units ("serial port not ready")
  grep -Iq . "$tmp/uconsole_keyboard_flash/maple_upload" && sed -i 's/750/1500/g' "$tmp/uconsole_keyboard_flash/maple_upload"
  warn "flashing the keyboard now - don't touch it or unplug power until this finishes"
  if [ -f "$QMK_MARK" ]; then
    # already QMK: dfu-util waits until the keyboard enters bootloader
    note "When it says 'waiting for device': press Left Alt + Right Alt + Start together"
    # shellcheck disable=SC2024  # the log is ours
    (cd "$tmp/uconsole_keyboard_flash" && sudo dfu-util -w -d 1eaf:0003 -a 2 -D clockworkpi_uconsole_default.bin -R </dev/tty >>"$HCONSOLE_LOG" 2>&1) || true
  else
    (cd "$tmp/uconsole_keyboard_flash" && run sudo ./maple_upload ttyACM0 2 1EAF:0003 clockworkpi_uconsole_default.bin) || true
  fi
  sleep 4
  if ls /dev/input/by-id/ 2>/dev/null | grep -q 'event-kbd'; then
    mkdir -p "$(dirname "$QMK_MARK")"; echo "$ver" >"$QMK_MARK"
    ok "keyboard flashed with QMK $ver - Select + trackball scrolls, Select + ball click = precision mode"
    rm -rf "$tmp"
  else
    warn "keyboard didn't come back - reboot and run: hconsole --only keyboard-qmk"
    warn "still dead? recovery: github.com/j1n6/qmk-uconsole#-recovery-unbricking-your-keyboard (files kept in $tmp)"
    return 1
  fi
}
