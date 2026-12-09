# name: ARDOP (ardopcf)
# group: Winlink
# desc: Open HF soundcard modem for Winlink via Pat
# default: ON
m_install() {
  local pat url
  case "$ARCH" in
    arm64) pat='ardopcf_arm_Linux_64$' ;;
    armhf) pat='ardopcf_arm_Linux_32$' ;;
    amd64) pat='ardopcf_amd64_Linux_64$' ;;
    *) warn "no ardopcf build for $ARCH"; return 1 ;;
  esac
  url="$(gh_asset pflarue/ardop "$pat")"
  [ -n "$url" ] || { warn "couldn't find the ardopcf download for $ARCH - see github.com/pflarue/ardop"; return 1; }
  run mkdir -p "$HOME/.local/bin"
  fetch "$url" "$HOME/.local/bin/ardopcf"
  run chmod +x "$HOME/.local/bin/ardopcf"
  ok "ardopcf $(basename "$(dirname "$url")")"
  note "Run: ardopcf 8515 plughw:1,0 plughw:1,0   then connect from Pat with transport ardop"
}
