<p align="center">
  <img src="docs/banner.svg" alt="hConsole - the uConsole for hams" width="100%">
</p>

<p align="center">
  <a href="#install"><img alt="Install: one line" src="docs/badges/install.svg" height="22"></a>
  <a href="LICENSE"><img alt="MIT license" src="docs/badges/license.svg" height="22"></a>
  <img alt="uConsole CM4 | CM5" src="docs/badges/uconsole.svg" height="22">
  <img alt="Free forever" src="docs/badges/free.svg" height="22">
  <br>
  <img alt="Modes: FT8 JS8 CW APRS SSTV" src="docs/badges/modes.svg" height="22">
  <img alt="Mesh: Meshtastic + MeshCore" src="docs/badges/mesh.svg" height="22">
  <br>
  <a href="https://github.com/ko6ejv/hConsole/actions/workflows/ci.yml"><img alt="Tests" src="https://github.com/ko6ejv/hConsole/actions/workflows/ci.yml/badge.svg"></a>
</p>

<p align="center">
  <b><a href="#install">Install</a></b> &nbsp;·&nbsp;
  <a href="#whats-inside">What's inside</a> &nbsp;·&nbsp;
  <a href="#using-it">Using it</a> &nbsp;·&nbsp;
  <a href="#mesh-on-the-aio-board">Mesh</a> &nbsp;·&nbsp;
  <a href="#zbm2-field-tools">Field Tools</a> &nbsp;·&nbsp;
  <a href="#notes">Notes</a> &nbsp;·&nbsp;
  <a href="#roadmap">Roadmap</a> &nbsp;·&nbsp;
  <a href="#add-a-tool">Add a tool</a> &nbsp;·&nbsp;
  <a href="docs/BUILD.md"><b>Build your own</b></a>
</p>

# hConsole

<p align="center"><b>The uConsole for hams.<br>One line turns a ClockworkPi uConsole into a field station.</b></p>

> **h** is for **ham**. Same pocket computer, now with WSJT-X, JS8Call, CW, APRS, Winlink, SSTV, Meshtastic, MeshCore and the rest already set up and on the menu.

hConsole is a free, open-source installer that runs **on top of** your uConsole image (ClockworkPi or Rex's Bookworm / Trixie, CM4 or CM5). Your screen, keyboard, battery and AIO-board drivers stay exactly as they are. You tick the tools you want, press Enter, and it installs them, adds menu icons and sets the serial-port and audio permissions.

It also works on any 64-bit Raspberry Pi OS or Debian machine.

**Don't have a uConsole yet?** See **[Build your own](docs/BUILD.md)**: the full parts list (kit, compute module, batteries, AIO board, [ZBM2 antennas](https://zbm2industries.com/collections/mesh)) and assembly notes.

## Install

On the uConsole, open a terminal and paste:

```
curl -fsSL https://raw.githubusercontent.com/ko6ejv/hConsole/main/install.sh | bash
```

<p align="center"><img src="docs/menu.svg" alt="The hConsole checklist" width="70%"></p>

Tick what you want with **Space**, press **Enter**, and let it run. Every app gets an icon in the menu **and on the desktop**, plus an hConsole icon to reopen the checklist. Then log out and back in once so the radio and audio permissions take effect. Run `hconsole` again any time to add tools or update the ones you have.

## What's inside

<p align="center"><img src="docs/inside.svg" alt="What's inside hConsole" width="100%"></p>

| Group | Tools | Notes |
|---|---|---|
| **System** | SD-card expand, WiFi power-save off, permissions, gpsd + chrony | GPS sets the clock for FT8 and your grid square |
| **Rig control** | Hamlib (rigctl / rigctld) **latest release, built from source**, flrig | CAT for almost every radio, including brand-new ones like the FTX-1 |
| **Digital** | WSJT-X, JS8Call, FreeDV, fldigi + flmsg + flamp, QSSTV, GridTracker | flmsg / flamp are the NBEMS emcomm forms |
| **CW** | [ZBM2 CW Tool](https://github.com/ko6ejv/zbm2-cw-tool) | Neural CW decoder, auto-reply, CAT |
| **APRS** | Direwolf, YAAC, Xastir | Starter `~/direwolf.conf` included |
| **Winlink** | Pat, ARDOP (ardopcf) | Packet on VHF, ARDOP on HF |
| **Packet** | LinBPQ *(experimental)* | Node + BBS |
| **Programming** | CHIRP | HTs and mobiles |
| **Mesh** | Meshtastic (meshtasticd), MeshCore (**meshcore-uconsole** node app, meshcore-cli, pyMC), Reticulum + NomadNet | Runs on the AIO's LoRa radio |
| **SDR** | rtl-sdr, Gqrx, rtl_433, dump1090, SDR++ | AIO board or any RTL-SDR |
| **Logging** | QLog, KLog | POTA / SOTA / WWFF reference fields |
| **More** | Gpredict, xnec2c | Logging, satellites, antenna modeling |
| **Field** | ZBM2 Field Tools | POTA self-spot, sat passes + Doppler, repeaters near you + one-tap tune. See below |
| **Keyboard** | Community QMK keyboard firmware (opt-in) | Smoother trackball, Select + ball to scroll, Select + ball click for precision mode |
| **Remote** | Tailscale, Raspberry Pi Connect, Claude Desktop (official Linux beta) | Tailscale: `sudo tailscale up --ssh`. Pi Connect: `rpi-connect signin`, then use the uConsole's screen from any browser |

## Using it

```
hconsole                     # open the checklist
hconsole --defaults          # recommended set, no menu
hconsole --only wsjtx,pat    # just these
hconsole --all               # everything
hconsole --list              # every module and its id
hconsole --dry-run --all     # show what would happen, change nothing
hconsole --update            # update hConsole, then open the checklist
hconsole --desktop           # put desktop icons on for everything already installed
hconsole --report            # something broke? saves system info + log, opens a pre-filled GitHub issue
hconsole --check-update      # is there a newer hConsole?
hconsole --callsign          # set your callsign + grid (shown on the desktop)
hconsole --fix-keyring       # forgot the keyring password? reset it, no more prompts
hconsole --layout            # sort icons into the four zones + pin taskbar favourites
```

Everything is logged to `~/.hconsole.log`. If a tool isn't packaged for your OS yet, hConsole says so and carries on with the rest.

## Mesh on the AIO board

- **Meshtastic:** installs `meshtasticd`. Pick the AIO's LoRa module in `/etc/meshtasticd/config.yaml` (examples in `/etc/meshtasticd/available.d`), then `sudo systemctl enable --now meshtasticd`.
- **MeshCore:** turns the uConsole itself into a MeshCore companion node with [meshcore-uconsole](https://github.com/cwill747/meshcore-uconsole), a desktop app that drives the AIO's LoRa radio directly (pick the HackerGadgets AIO preset). Also installs `meshcore-cli` for companion radios (T-Deck, Heltec, RAK over USB or BLE) and **pyMC**, a Linux-native MeshCore stack for the AIO's SX1262. On the **AIO v2**, add `use_dio3_tcxo: true` and `use_dio2_rf: true` to the sx1262 section of its config.
- Both want the same radio. Install both if you like, but **run one at a time**.

## ZBM2 Field Tools

Made to pair with the **ZBM2 Field Antenna System**. Ported from [hamkit.ai](https://hamkit.ai) and VERA (Voice Enabled Radio Assistant). Uses the AIO's GPS when it has a fix, otherwise your grid square.

```
field-sats                      # next satellite passes from where you're standing
field-sats track SO-50 --cat    # live az/el + Doppler, pushes RX/TX to the radio
field-sats info AO-91           # live transmitters from SatNOGS - flags dead birds
field-repeaters                 # repeaters around you (GPS) with bearing and distance
field-repeaters --band 2m --fm  # just 2m analog
field-repeaters --radius 200    # look further out
field-repeaters tune W6NWG      # tune one: freq, shift, offset, CTCSS or DCS/DPL
field-spot                      # POTA self-spot: freq + mode from the radio, park from GPS
field-spot --auto               # stay running, re-spot every time you QSY
field-where                     # your position and grid
```

**Get spotted faster.** `field-spot` reads your frequency and mode straight off the radio, picks the park you're standing in from GPS, and posts to pota.app in one command (it remembers the park for the rest of the activation). Run it with `--auto` and it re-spots by itself every time you change band or mode, waiting until you've settled on the new frequency. On CW, POTA's RBN gateway keeps your spot fresh once you've been spotted: call `CQ POTA` with clean spacing.

### Screenshots

| ZBM2 Field Tools: satellite passes with Doppler-ready frequencies | Nearest repeaters from GPS, one key to tune the radio |
|---|---|
| ![field-sats](docs/shots/sats.svg) | ![field-repeaters](docs/shots/repeaters.svg) |
| **ZBM2 CW Tool: live QSO** | **ZBM2 CW Tool: pileup** |
| ![CW Tool QSO](docs/shots/cw-qso.png) | ![CW Tool pileup](docs/shots/cw-pileup.png) |

![field-spot](docs/shots/spot.svg)

<sub>Field Tools shots are the real programs run by `tools/term_shots.py` on saved data (repeater list is sample data). Regenerate them with `python3 tools/term_shots.py`.</sub>

### Updates and bug reports

hConsole checks GitHub for a newer version when you run it, and pops up a desktop notice after you log in when one is out. `hconsole --update` installs it and shows what's new (see [CHANGELOG.md](CHANGELOG.md)). To turn the check off, set `update_check = no` in `~/.config/hconsole/hconsole.ini`.

Something didn't install? Run `hconsole --report`. It saves a report file (your hConsole version, board, OS and the end of the install log - no passwords) and opens a pre-filled [GitHub issue](https://github.com/ko6ejv/hConsole/issues/new/choose): describe what happened and drag the file in.

### Desktop zones

![zones](docs/wallpaper-quadrants.png)

Every install ends by sorting the desktop icons into four corners (no lines or labels, just the icons grouped) on the ZBM2 uConsole / Field Tools wallpaper (title in Audiowide; install the [Future Earth](https://www.cufonfonts.com/font/future-earth) font yourself and `hconsole --layout` switches to it): **VHF / UHF** top left, **HF** bottom left, **DIGITAL** top right, **ISM MESH** bottom right. Five favourites are pinned to the top taskbar: hConsole, Claude, WSJT-X, ZBM2 CW Tool and POTA spot. Move things between zones or change the favourites in `~/.config/hconsole/layout.ini`, then run `hconsole --layout`.

### Field Tools setup

Set your callsign and grid in `~/.config/hconsole/station.ini`. The radio is controlled through Hamlib `rigctld`: start it yourself, or put your rig model and port in the `[rig]` section and the tools start it for you. Repeaters come from the free [HearHam](https://hearham.com/repeaters) directory (US, Canada and beyond) plus the SoCal PAPA system, filtered to the area around your GPS position. Add your own list with `[repeaters] csv` (a CHIRP or RepeaterBook export). The directory is cached, so it keeps working offline in the field.

## Notes

- **VARA** is closed-source Windows software and doesn't run on 64-bit ARM. Use ARDOP on HF, packet on VHF, or an open VARA-FM-compatible modem.
- **Storage:** a full install is several GB. hConsole expands the system to fill your card first; a 256 GB+ A2 card is a good field size.
- **Battery:** SDR and LoRa daemons draw power. Stop the ones you aren't using.

## Roadmap

Coming from [hamkit.ai](https://hamkit.ai), adapted for the uConsole:

- [x] **Sat tracker:** *(ZBM2 Field Tools)* pass predictions, live SatNOGS transmitters, dead-bird flags, CAT Doppler. Portable sat station: uConsole + HT/IC-705 + handheld Yagi.
- [x] **Nearest repeaters:** *(ZBM2 Field Tools)* repeater directory with bearing and distance from the AIO GPS, one-tap tune (incl. DCS/DPL).
- [ ] **Remote ops:** browser PTT page, so you can leave the uConsole and radio in the field and operate from your phone over Tailscale.
- [ ] **VERA (Voice Enabled Radio Assistant):** talk to your radio ("tune CLARA", "next ISS pass"). Bring your own API key.
- [ ] **FTX-1 control head:** keyboard-driven front panel for the Yaesu FTX-1.
- [ ] **Anytone 578 controller:** zone and channel by name over the mic-port COM mode.

## Add a tool

Each tool is one file in [`modules/`](modules): four header lines (`name`, `group`, `desc`, `default`) and an `m_install` function. Helpers live in [`lib/common.sh`](lib/common.sh) (`apt_install`, `gh_asset`, `desktop_entry`, `add_groups` ...). Copy one, change it, open a pull request.

The art in `docs/` is generated by [`tools/make_art.py`](tools/make_art.py) in the same amber pixel style as the ZBM2 CW Tool.

## Credits

hConsole only installs other people's excellent software; all credit to their authors. Inspired by KM4ACK's **Build-a-Pi**, The Tech Prepper's **EmComm Tools**, **HamPi** and **DigiPi**. Fonts: Px437 IBM VGA (CC BY-SA 4.0) and Press Start 2P (OFL), see [`fonts/`](fonts).

<p align="center"><img src="docs/zbm2-logo.svg" alt="ZBM2" width="140"><br><b>73 de KO6EJV</b><br><sub>-.-. --.- -.. . --.. -... -- ..---</sub></p>
