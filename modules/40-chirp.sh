# name: CHIRP
# group: Programming
# desc: Program HTs and mobiles
# default: ON
m_install() {
  # CHIRP's download archive refuses non-browser downloads, so install from its source on GitHub
  apt_install python3-wxgtk4.0 pipx git
  run pipx install --force --system-site-packages "git+https://github.com/kk7ds/chirp.git"
  run pipx ensurepath
  desktop_entry chirp "CHIRP" "$HOME/.local/bin/chirp" "" "HamRadio;"
  ok "CHIRP installed (update later with: pipx upgrade chirp)"
}
