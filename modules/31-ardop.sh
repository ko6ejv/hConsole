# name: ARDOP (ardopcf)
# group: Winlink
# desc: Open HF soundcard modem for Winlink via Pat
# default: ON
m_install() {
  local url
  url="$(gh_asset pflarue/ardop '(arm64|aarch64)' | grep -vi '\.exe$' || true)"
  [ -n "$url" ] || { warn "no ardopcf build for $ARCH - see github.com/pflarue/ardop"; return 1; }
  run mkdir -p "$HOME/.local/bin"
  fetch "$url" "$HOME/.local/bin/ardopcf"
  run chmod +x "$HOME/.local/bin/ardopcf"
  note "Run: ardopcf 8515 plughw:1,0 plughw:1,0   then connect from Pat with transport ardop"
}
