# name: LinBPQ (experimental)
# group: Packet
# desc: Packet node + BBS; needs your own bpq32.cfg
# default: OFF
m_install() {
  local u d="$HCONSOLE_OPT/linbpq"
  run mkdir -p "$d"
  for u in \
    https://www.cantab.net/users/john.wiseman/Downloads/Beta/pilinbpq64 \
    https://www.cantab.net/users/john.wiseman/Downloads/pilinbpq64 ; do
    if [ "$HCONSOLE_DRY" = 1 ]; then note "[dry-run] try $u"; return 0; fi
    if curl -fsSL -o "$d/linbpq" "$u" 2>>"$HCONSOLE_LOG" && file "$d/linbpq" | grep -q 'aarch64'; then
      chmod +x "$d/linbpq"; ok "LinBPQ in $d (add bpq32.cfg, then run ./linbpq)"; return 0
    fi
  done
  rm -f "$d/linbpq"
  warn "couldn't fetch a 64-bit ARM LinBPQ - download it from John Wiseman's site into $d"
  return 1
}
