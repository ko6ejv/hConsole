# name: ZBM2 CW Tool
# group: CW
# desc: CW decoder/keyer for new CW ops, neural decoder, CAT
# default: ON
m_install() {
  if [ "$HCONSOLE_DRY" = 1 ]; then note "[dry-run] ZBM2 CW Tool installer"; return 0; fi
  curl -fsSL https://raw.githubusercontent.com/ko6ejv/zbm2-cw-tool/main/install_uconsole.sh | bash >>"$HCONSOLE_LOG" 2>&1
}
