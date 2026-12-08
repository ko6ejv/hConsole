# name: Rig control (Hamlib + flrig)
# group: Rig
# desc: CAT control for most radios - rigctl/rigctld and flrig
# desktop: flrig*.desktop
# default: ON
m_install() {
  apt_install libhamlib-utils flrig
  ok "$(rigctl --version 2>/dev/null | head -1)"
}
