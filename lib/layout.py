#!/usr/bin/env python3
"""hConsole desktop layout: sort the app icons into four zones on the uConsole desktop,
set the zone wallpaper, and pin favourites to the top taskbar.

   top-left  VHF / UHF      top-right    DIGITAL
   bottom-left  HF          bottom-right ISM MESH

Edit the zones or favourites in ~/.config/hconsole/layout.ini, then run: hconsole --layout
"""
import configparser, fnmatch, glob, os, shutil, subprocess, sys

HOME = os.path.expanduser("~")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WALLPAPER = os.path.join(ROOT, "docs", "wallpaper-quadrants.png")
USER_CONF = os.path.join(HOME, ".config", "hconsole", "layout.ini")

DEFAULTS = {
    "vhf_uhf": "hconsole-chirp.desktop hconsole-field-repeaters.desktop hconsole-field-sats.desktop "
               "hconsole-yaac.desktop *xastir*.desktop *gpredict*.desktop *gqrx*.desktop *sdrpp*.desktop",
    "hf": "zbm2-cw-tool.desktop *freedv*.desktop *flrig*.desktop hconsole-field-spot.desktop "
          "*qlog*.desktop *klog*.desktop *xnec2c*.desktop",
    "digital": "wsjtx.desktop *js8call*.desktop fldigi*.desktop flmsg*.desktop flamp*.desktop "
               "*qsstv*.desktop *gridtracker*.desktop hconsole-pat.desktop",
    "ism_mesh": "meshcore-console.desktop *meshcore-uconsole*.desktop hconsole-meshtastic.desktop hconsole-meshcore.desktop hconsole-nomadnet.desktop",
    "favorites": "hconsole-hconsole.desktop *claude*.desktop wsjtx.desktop zbm2-cw-tool.desktop "
                 "hconsole-field-spot.desktop",
}
# screen + grid (uConsole: 1280x720, panel along the top)
SCREEN_W, SCREEN_H, PANEL = 1280, 720, 36
CELL_W, CELL_H, LABEL = 96, 96, 48


def desktop_dir():
    try:
        d = subprocess.run(["xdg-user-dir", "DESKTOP"], capture_output=True, text=True).stdout.strip()
    except OSError:
        d = ""
    return d if d and d != HOME else os.path.join(HOME, "Desktop")


OLD_DEFAULT_FAVS = ["hconsole-hconsole.desktop wsjtx.desktop zbm2-cw-tool.desktop "
                    "hconsole-field-spot.desktop hconsole-field-repeaters.desktop"]


def load():
    c = configparser.ConfigParser()
    c["layout"] = DEFAULTS
    c.read(USER_CONF)
    if " ".join(c["layout"].get("favorites", "").split()) in OLD_DEFAULT_FAVS:
        c["layout"]["favorites"] = DEFAULTS["favorites"]      # untouched old default -> new default
        with open(USER_CONF, "w") as f:
            c.write(f)
    if not os.path.exists(USER_CONF):
        os.makedirs(os.path.dirname(USER_CONF), exist_ok=True)
        with open(USER_CONF, "w") as f:
            f.write("# Which icons go in which zone (file-name patterns), and the 5 taskbar favourites.\n"
                    "# Change it, then run: hconsole --layout\n")
            c.write(f)
    return c["layout"]


def zone_boxes():
    half_w, top = SCREEN_W // 2, PANEL
    half_h = (SCREEN_H - PANEL) // 2
    return {  # (x0, y0, x1, y1, fill direction)
        "vhf_uhf": (8, top + LABEL, half_w - 8, top + half_h - 4, "ltr"),
        "hf": (8, top + half_h + LABEL, half_w - 8, SCREEN_H - 8, "ltr"),
        "digital": (half_w + 8, top + LABEL, SCREEN_W - 8, top + half_h - 4, "rtl"),
        "ism_mesh": (half_w + 8, top + half_h + LABEL, SCREEN_W - 8, SCREEN_H - 8, "rtl"),
    }


def slots(box):
    x0, y0, x1, y1, way = box
    cols = max(1, (x1 - x0) // CELL_W)
    rows = max(1, (y1 - y0) // CELL_H)
    for r in range(rows):
        for c in range(cols):
            x = x0 + c * CELL_W if way == "ltr" else x1 - (c + 1) * CELL_W
            yield x, y0 + r * CELL_H


def assign(icons, conf):
    """icons -> {zone: [icon, ...]}; icons matching no zone go to the emptiest zone."""
    out = {z: [] for z in ("vhf_uhf", "hf", "digital", "ism_mesh")}
    loose = []
    for icon in sorted(icons):
        if icon == "hconsole-hconsole.desktop":
            continue                                   # lives on the taskbar
        for zone in out:
            if any(fnmatch.fnmatch(icon.lower(), p.lower()) for p in conf.get(zone, "").split()):
                out[zone].append(icon)
                break
        else:
            loose.append(icon)
    for icon in loose:
        min(out.values(), key=len).append(icon)
    for zone, pats in ((z, conf.get(z, "").split()) for z in out):   # keep the order written in the config
        order = {p: i for i, p in enumerate(pats)}
        out[zone].sort(key=lambda n: min([order[p] for p in pats if fnmatch.fnmatch(n.lower(), p.lower())] or [99]))
    return out


def screen_names():
    """Wayland (labwc) keeps one desktop-items-<output>.conf per screen (uConsole: DSI-1)."""
    try:
        out = subprocess.run(["wlr-randr"], capture_output=True, text=True, timeout=5).stdout
        return [l.split()[0] for l in out.splitlines() if l and not l[0].isspace()]
    except (OSError, subprocess.SubprocessError):
        return []


def write_positions(zones, desk):
    """pcmanfm keeps icon positions per desktop folder in desktop-items-0.conf, one [file] section each."""
    boxes = zone_boxes()
    pos = {}
    for zone, icons in zones.items():
        for icon, (x, y) in zip(icons, slots(boxes[zone])):
            pos[icon] = (x, y)
    profiles = set(glob.glob(os.path.join(HOME, ".config", "pcmanfm", "*"))) | {
        os.path.join(HOME, ".config", "pcmanfm", p) for p in ("LXDE-pi", "default")}
    names = {"0"} | set(screen_names())
    paths = []
    for prof in profiles:
        os.makedirs(prof, exist_ok=True)
        names |= {os.path.basename(f)[len("desktop-items-"):-len(".conf")]
                  for f in glob.glob(os.path.join(prof, "desktop-items-*.conf"))}
    for prof in profiles:
        paths += [os.path.join(prof, f"desktop-items-{n}.conf") for n in sorted(names)]
    for path in paths:
        cp = configparser.ConfigParser(interpolation=None, strict=False)
        cp.optionxform = str
        cp.read(path)
        if "*" not in cp:
            cp["*"] = {}
        cp["*"]["wallpaper"] = WALLPAPER
        cp["*"]["wallpaper_mode"] = "crop"
        cp["*"]["desktop_bg"] = "#000000"
        cp["*"]["desktop_fg"] = "#ffb000"
        cp["*"]["desktop_shadow"] = "#000000"
        cp["*"]["show_trash"] = "0"
        cp["*"]["show_documents"] = "0"
        cp["*"]["desktop_font"] = "Sans 9"       # small labels so the zones don't overlap
        cp["*"]["folder"] = desk                  # images can ship with someone else's home here
        cp["*"]["show_mounts"] = "0"
        for icon, (x, y) in pos.items():
            cp[icon] = {"x": str(x), "y": str(y)}
        with open(path, "w") as f:
            cp.write(f, space_around_delimiters=False)
    return pos


def pin_favorites(favs):
    """wf-panel-pi: launchers are [panel] launcher_NNNNNN = file.desktop. Keep yours, add ours after."""
    path = os.path.join(HOME, ".config", "wf-panel-pi.ini")
    if not os.path.exists(path) and os.path.exists("/etc/xdg/wf-panel-pi.ini"):
        shutil.copy("/etc/xdg/wf-panel-pi.ini", path)
    cp = configparser.ConfigParser(interpolation=None, strict=False)
    cp.optionxform = str
    cp.read(path)
    if "panel" not in cp:
        cp["panel"] = {}
    have = [cp["panel"][k] for k in sorted(k for k in cp["panel"] if k.startswith("launcher_"))]
    found = [n for f in favs for n in [find_launcher(f)] if n]
    want = have + [f for f in found if f not in have]
    for k in [k for k in cp["panel"] if k.startswith("launcher_")]:
        del cp["panel"][k]
    for i, f in enumerate(want, 1):
        cp["panel"][f"launcher_{i:06d}"] = f
    shutil.copy(path, path + ".hconsole-backup") if os.path.exists(path) else None
    with open(path, "w") as f:
        cp.write(f, space_around_delimiters=False)
    return found


def find_launcher(pattern):
    """Bare .desktop file name for a favourite (glob patterns allowed), or None if not installed."""
    for d in (os.path.join(HOME, ".local", "share", "applications"), "/usr/share/applications",
              "/usr/local/share/applications", "/var/lib/flatpak/exports/share/applications"):
        try:
            names = sorted(os.listdir(d))
        except OSError:
            continue
        hits = [n for n in names if fnmatch.fnmatch(n.lower(), pattern.lower())]   # any case
        if hits:
            return hits[0]
    return None


def restart_desktop():
    """Pi OS respawns pcmanfm and the panel (lwrespawn), so a quick kill reloads them."""
    if subprocess.run(["pgrep", "-x", "lwrespawn"], capture_output=True).returncode != 0:
        return False
    for p in ("pcmanfm", "wf-panel-pi"):
        subprocess.run(["pkill", "-x", p], capture_output=True)
    return True


def pick_wallpaper():
    """Render the wallpaper with this station's callsign; fall back to the shipped one."""
    try:
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        import wallpaper
        out = os.path.join(HOME, ".config", "hconsole", "wallpaper.png")
        os.makedirs(os.path.dirname(out), exist_ok=True)
        wallpaper.render(out)            # your callsign (and Future Earth if installed)
        return out
    except Exception:   # no PIL, bad font file... the shipped one is fine
        pass
    return WALLPAPER


def main():
    global WALLPAPER
    WALLPAPER = pick_wallpaper()
    conf = load()
    desk = desktop_dir()
    icons = [os.path.basename(p) for p in glob.glob(os.path.join(desk, "*.desktop"))]
    zones = assign(icons, conf)
    write_positions(zones, desk)
    pinned = pin_favorites(conf.get("favorites", "").split())
    names = {"vhf_uhf": "VHF/UHF", "hf": "HF", "digital": "DIGITAL", "ism_mesh": "ISM MESH"}
    for z, items in zones.items():
        print(f"   {names[z]:<9} {', '.join(i.replace('hconsole-', '').replace('.desktop', '') for i in items) or '-'}")
    print(f"   taskbar   {', '.join(p.replace('hconsole-', '').replace('.desktop', '') for p in pinned) or '-'}")
    if not ("--no-restart" in sys.argv) and restart_desktop():
        print("   desktop reloaded")
    else:
        print("   log out and back in to see the new layout")


if __name__ == "__main__":
    main()
