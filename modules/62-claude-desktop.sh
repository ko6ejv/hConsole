# name: Claude Desktop
# group: Remote
# desc: Anthropic's official Claude app for Linux (chat, Cowork, Claude Code) - beta, needs a paid plan
# desktop: *claude*.desktop *Claude*.desktop
# default: ON
m_install() {
  apt_install curl gnupg
  if [ "$HCONSOLE_DRY" != 1 ]; then
    sudo curl -fsSLo /usr/share/keyrings/claude-desktop-archive-keyring.asc https://downloads.claude.ai/claude-desktop/key.asc
    echo "deb [arch=amd64,arm64 signed-by=/usr/share/keyrings/claude-desktop-archive-keyring.asc] https://downloads.claude.ai/claude-desktop/apt/stable stable main" \
      | sudo tee /etc/apt/sources.list.d/claude-desktop.list >/dev/null
    APT_UPDATED=0; rm -f "$APT_STAMP"
  fi
  apt_update_once
  if apt_has claude-desktop; then
    apt_install claude-desktop
    ok "Claude Desktop installed - open it from the taskbar and sign in"
  else
    [ "$HCONSOLE_DRY" = 1 ] || sudo rm -f /etc/apt/sources.list.d/claude-desktop.list
    warn "Claude Desktop package not available for $ARCH right now"; return 1
  fi
}
