# hConsole changelog

`hconsole --update` gets the newest version and shows what changed since yours.

## 0.2.0 - 2026-12-08
- **Updates:** hConsole tells you when a new version is out, at install time and with a desktop pop-up after login (turn off with `update_check = no` in `~/.config/hconsole/hconsole.ini`). `hconsole --update` shows what's new.
- **Bug reports:** `hconsole --report` saves your system info + log and opens a pre-filled GitHub issue.
- **Your callsign on the desktop:** asked once at install (`hconsole --callsign` to change); shown on the wallpaper and used by the Field Tools.
- **Wallpaper:** bigger skull, "ZBM2 uConsole / Field Tools" title (Audiowide, or Future Earth if you install it), clean zones.
- **Taskbar:** hConsole, Claude, WSJT-X, CW Tool, POTA spot.
- **New modules:** Claude Desktop (official Linux app), Keyboard + trackball firmware (QMK, opt-in), MeshCore node app for the AIO radio (meshcore-uconsole).
- **GPS:** AIO v2 GPS is powered on and set up in one pass - no reboot-and-rerun, no waiting for a fix.
- **Hamlib:** the newest build is used by every app (FTX-1 support in WSJT-X, fldigi, flrig).
- **Fixes:** dead GridTracker repo (now installs GridTracker 2 from its .deb), broken initramfs on uConsole images, ARDOP arm64 download, CHIRP (installed from source), QLog (Flathub), readsb for ADS-B, apt-get update runs once per install.
- **Keyring:** `hconsole --fix-keyring` resets a forgotten keyring password.
- **Build your own:** docs/BUILD.md parts list with ZBM2 antennas and the NESTOUT case.

## 0.1.0 - 2026-12-07
- First release: one-line installer, 30 ham tools, ZBM2 Field Tools (satellites, nearest repeaters, POTA spotting), desktop icons and zones.
