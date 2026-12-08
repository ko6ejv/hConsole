# name: Raspberry Pi Connect
# group: Remote
# desc: Screen sharing + remote shell from any web browser (connect.raspberrypi.com)
# default: ON
m_install() {
  # Full version shares the desktop (Wayland); lite is shell-only
  if [ -n "${WAYLAND_DISPLAY:-}" ] || pgrep -x labwc >/dev/null 2>&1 || pgrep -x wayfire >/dev/null 2>&1; then
    apt_install rpi-connect || apt_install rpi-connect-lite
  else
    apt_install rpi-connect-lite
  fi
  run loginctl enable-linger "$USER"
  run rpi-connect on || true
  note "Sign in once with: rpi-connect signin   (open the link, then use connect.raspberrypi.com)"
}
