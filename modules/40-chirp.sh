# name: CHIRP
# group: Programming
# desc: Program HTs and mobiles
# default: ON
m_install() {
  apt_install python3-wxgtk4.0 pipx
  local base=https://archive.chirpmyradio.com/chirp_next d w
  d="$(curl -fsSL "$base/" | grep -o 'next-[0-9]\{8\}' | sort -u | tail -1 || true)"
  [ -n "$d" ] || { warn "couldn't reach the CHIRP download archive"; return 1; }
  w="$(curl -fsSL "$base/$d/" | grep -o 'chirp-[0-9]\{8\}-py3-none-any\.whl' | head -1 || true)"
  [ -n "$w" ] || { warn "no CHIRP wheel in $d"; return 1; }
  fetch "$base/$d/$w" "/tmp/$w"
  run pipx install --force --system-site-packages "/tmp/$w"
  run pipx ensurepath
  desktop_entry chirp "CHIRP" "$HOME/.local/bin/chirp" "" "HamRadio;"
  ok "CHIRP ${d#next-}"
}
