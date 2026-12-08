# hConsole

**The uConsole for hams.** One line turns a ClockworkPi uConsole into a field ham station. Free and open source (MIT).

```
curl -fsSL https://raw.githubusercontent.com/ko6ejv/hConsole/main/install.sh | bash
```

A checklist opens. Tick what you want, press Enter, and hConsole installs it, adds menu icons, and sets the permissions. Run it again any time to add tools or update them.

hConsole runs **on top of** a uConsole image (ClockworkPi / Rex's Bookworm or Trixie, CM4 or CM5), so your screen, keyboard, battery and AIO board drivers stay intact. It also works on any 64-bit Raspberry Pi OS or Debian machine.

## What it installs

| Group | Tools |
|---|---|
| System | Fills the SD card, WiFi power-save off, serial/audio permissions, GPS time (gpsd + chrony) |
| Rig control | Hamlib (rigctl / rigctld), flrig |
| Digital | WSJT-X, JS8Call, FreeDV, fldigi + flmsg + flamp, QSSTV, GridTracker |
| CW | [ZBM2 CW Tool](https://github.com/ko6ejv/zbm2-cw-tool) |
| APRS | Direwolf, YAAC, Xastir |
| Winlink | Pat, ARDOP (ardopcf) |
| Packet | LinBPQ (experimental) |
| Programming | CHIRP |
| Mesh | Meshtastic (meshtasticd), MeshCore (meshcore-cli + pyMC for the AIO radio), Reticulum + NomadNet |
| SDR | rtl-sdr, Gqrx, rtl_433, dump1090, SDR++ |
| Other | KLog, Gpredict, xnec2c |

`hconsole --list` shows everything with its id.

## Usage

```
hconsole                    # checklist
hconsole --defaults         # recommended set, no menu
hconsole --only wsjtx,pat   # just these
hconsole --all              # everything
hconsole --dry-run --all    # show what would happen
hconsole --update           # update hConsole, then open the checklist
```

Everything is logged to `~/.hconsole.log`. Log out and back in once after the first run so serial-port and audio permissions apply.

## Notes

- **VARA** is closed-source Windows software and does not run on 64-bit ARM. Use ARDOP on HF, packet on VHF, or an open VARA-FM-compatible modem.
- **Meshtastic and MeshCore** both want the AIO's LoRa radio. Install both if you like, but run one at a time.
- **AIO v2 + MeshCore (pyMC):** add `use_dio3_tcxo: true` and `use_dio2_rf: true` to the sx1262 section of its config.
- If a tool isn't in your OS's package list, hConsole says so and carries on with the rest.

## Adding a tool

Each tool is one file in `modules/`: a short header (`name`, `group`, `desc`, `default`) and an `m_install` function. Helpers are in `lib/common.sh` (`apt_install`, `gh_asset`, `desktop_entry`, ...). Pull requests welcome.

## Credits

Inspired by KM4ACK's Build-a-Pi, The Tech Prepper's EmComm Tools, HamPi and DigiPi. hConsole just installs other people's excellent software; all credit to their authors.

73 de KO6EJV
