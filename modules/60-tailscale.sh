# name: Tailscale
# group: Remote
# desc: Reach your uConsole from anywhere (SSH, Pat, rigctld) - free personal tier
# default: ON
m_install() {
  if command -v tailscale >/dev/null 2>&1; then
    ok "Tailscale already installed"
  elif [ "$HCONSOLE_DRY" = 1 ]; then
    note "[dry-run] Tailscale install script"
  else
    curl -fsSL https://tailscale.com/install.sh | sh >>"$HCONSOLE_LOG" 2>&1
  fi
  run sudo systemctl enable --now tailscaled
  note "Log in once with: sudo tailscale up --ssh   (open the link it prints)"
}
