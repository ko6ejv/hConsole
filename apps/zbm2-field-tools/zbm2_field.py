#!/usr/bin/env python3
"""ZBM2 Field Tools - pairs with the ZBM2 Field Antenna System. Part of hConsole.
Ported from hamkit.ai / VERA (Voice Enabled Radio Assistant).

  field-sats                next satellite passes from where you are
  field-sats track SO-50     live az/el + Doppler; add --cat to push RX/TX freqs to the radio
  field-sats info AO-91      live transmitters from SatNOGS (flags dead birds)
  field-repeaters         repeaters near you (GPS) with bearing and distance, from HearHam + PAPA + your CSV
  field-repeaters tune 03    tune a repeater by name/number/freq (freq, offset, CTCSS or DCS/DPL)
  field-where                your position (GPS, or your grid square as a fallback)

Location: gpsd (AIO / USB GPS) first, then `grid` in ~/.config/hconsole/station.ini.
Radio: Hamlib rigctld on localhost:4532 (start it yourself, or set [rig] in station.ini).
"""
import argparse, configparser, csv, io, json, math, os, socket, subprocess, sys, time, urllib.request
from datetime import datetime, timedelta, timezone

CONF_DIR = os.path.expanduser("~/.config/hconsole")
CACHE_DIR = os.path.expanduser("~/.cache/hconsole")
CONF_FILE = os.path.join(CONF_DIR, "station.ini")
UA = {"User-Agent": "ZBM2-Field-Tools/0.1 (+https://github.com/ko6ejv/hConsole)"}

AMBER, DIM, RED, GRN, OFF = "\033[1;33m", "\033[2;33m", "\033[1;31m", "\033[1;32m", "\033[0m"
if not sys.stdout.isatty():
    AMBER = DIM = RED = GRN = OFF = ""

# ---------------------------------------------------------------- config / location
def load_conf():
    c = configparser.ConfigParser()
    c.read_dict({"station": {"callsign": "N0CALL", "grid": "", "elev_m": "0"},
                 "rig": {"host": "127.0.0.1", "port": "4532", "model": "", "device": "", "baud": ""},
                 "repeaters": {"sources": "hearham,papa", "csv": "", "radius_km": "80"}})
    c.read(CONF_FILE)
    return c


def grid_to_latlon(grid):
    """Maidenhead (4 or 6 chars) -> centre lat/lon."""
    g = grid.strip()
    if len(g) < 4:
        raise ValueError("grid needs at least 4 characters, e.g. DM12 or DM12ls")
    lon = (ord(g[0].upper()) - 65) * 20 - 180 + int(g[2]) * 2
    lat = (ord(g[1].upper()) - 65) * 10 - 90 + int(g[3])
    if len(g) >= 6:
        lon += (ord(g[4].lower()) - 97) * (5 / 60) + 2.5 / 60
        lat += (ord(g[5].lower()) - 97) * (2.5 / 60) + 1.25 / 60
    else:
        lon += 1; lat += 0.5
    return round(lat, 5), round(lon, 5)


def latlon_to_grid(lat, lon):
    lon += 180; lat += 90
    return (chr(65 + int(lon // 20)) + chr(65 + int(lat // 10)) + str(int((lon % 20) // 2)) +
            str(int(lat % 10)) + chr(97 + int((lon % 2) * 12)) + chr(97 + int((lat % 1) * 24)))


def gps_fix(timeout=4.0):
    """Ask gpsd for a fix. Returns (lat, lon, alt_m) or None."""
    try:
        s = socket.create_connection(("127.0.0.1", 2947), timeout=1.5)
    except OSError:
        return None
    try:
        s.sendall(b'?WATCH={"enable":true,"json":true};\n')
        s.settimeout(timeout)
        buf, end = b"", time.time() + timeout
        while time.time() < end:
            chunk = s.recv(4096)
            if not chunk:
                break
            buf += chunk
            while b"\n" in buf:
                line, buf = buf.split(b"\n", 1)
                try:
                    m = json.loads(line)
                except ValueError:
                    continue
                if m.get("class") == "TPV" and m.get("mode", 0) >= 2 and "lat" in m:
                    return m["lat"], m["lon"], m.get("altMSL", m.get("alt", 0.0)) or 0.0
    except OSError:
        pass
    finally:
        s.close()
    return None


def where(conf, quiet=False):
    fix = gps_fix()
    if fix:
        lat, lon, alt = fix
        src = "GPS"
    else:
        grid = conf.get("station", "grid")
        if not grid:
            sys.exit(f"{RED}No GPS fix and no grid set.{OFF} Put your grid in {CONF_FILE}:\n"
                     "  [station]\n  grid = DM12ls")
        lat, lon = grid_to_latlon(grid)
        alt, src = conf.getfloat("station", "elev_m"), f"grid {grid}"
    if not quiet:
        print(f"{DIM}position: {lat:.4f}, {lon:.4f} ({src}, {latlon_to_grid(lat, lon)}){OFF}")
    return lat, lon, alt


def bearing_km(lat1, lon1, lat2, lon2):
    la1, lo1, la2, lo2 = map(math.radians, (lat1, lon1, lat2, lon2))
    dlon = lo2 - lo1
    x = math.sin(dlon) * math.cos(la2)
    y = math.cos(la1) * math.sin(la2) - math.sin(la1) * math.cos(la2) * math.cos(dlon)
    brg = (math.degrees(math.atan2(x, y)) + 360) % 360
    a = math.sin((la2 - la1) / 2) ** 2 + math.cos(la1) * math.cos(la2) * math.sin(dlon / 2) ** 2
    return round(brg, 1), round(6371 * 2 * math.asin(math.sqrt(a)), 1)


def compass(deg):
    return ["N", "NNE", "NE", "ENE", "E", "ESE", "SE", "SSE", "S", "SSW", "SW", "WSW",
            "W", "WNW", "NW", "NNW"][int((deg + 11.25) // 22.5) % 16]


def fetch(url, timeout=20):
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=timeout) as r:
        return r.read()


def cached(name, url, max_age_h, binary=False):
    """Download url into the cache if stale; fall back to the old copy when offline."""
    os.makedirs(CACHE_DIR, exist_ok=True)
    path = os.path.join(CACHE_DIR, name)
    fresh = os.path.exists(path) and time.time() - os.path.getmtime(path) < max_age_h * 3600
    if not fresh:
        try:
            data = fetch(url)
            with open(path, "wb") as f:
                f.write(data)
        except Exception as e:
            if not os.path.exists(path):
                sys.exit(f"{RED}Can't download {name} ({e}) and no cached copy yet.{OFF}")
            print(f"{DIM}offline - using cached {name}{OFF}")
    with open(path, "rb") as f:
        data = f.read()
    return data if binary else data.decode("utf-8", "ignore")

# ---------------------------------------------------------------- radio (Hamlib rigctld)
class Rig:
    def __init__(self, conf):
        self.host = conf.get("rig", "host")
        self.port = conf.getint("rig", "port")
        self.conf = conf
        self.sock = None

    def connect(self):
        try:
            self.sock = socket.create_connection((self.host, self.port), timeout=2)
            return True
        except OSError:
            pass
        model, dev = self.conf.get("rig", "model"), self.conf.get("rig", "device")
        if model and dev:
            cmd = ["rigctld", "-m", model, "-r", dev, "-t", str(self.port)]
            if self.conf.get("rig", "baud"):
                cmd += ["-s", self.conf.get("rig", "baud")]
            subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            time.sleep(1.5)
            try:
                self.sock = socket.create_connection((self.host, self.port), timeout=2)
                return True
            except OSError:
                pass
        print(f"{RED}No rigctld on {self.host}:{self.port}.{OFF} Start it, e.g.\n"
              "  rigctld -m <model> -r /dev/ttyUSB0 &      (find your model: rigctl -l)\n"
              f"or set [rig] model/device in {CONF_FILE}")
        return False

    def cmd(self, line):
        self.sock.sendall((line + "\n").encode())
        out = b""
        self.sock.settimeout(2)
        try:
            while b"RPRT" not in out:
                chunk = self.sock.recv(1024)
                if not chunk:
                    break
                out += chunk
        except socket.timeout:
            pass
        return out.decode(errors="ignore").strip()

    def ok(self, line):
        r = self.cmd("+" + line)          # extended response always ends in RPRT n
        return "RPRT 0" in r, r

# ---------------------------------------------------------------- satellites
# (name, norad, downlink Hz, uplink Hz, mode, CTCSS)  - FM/APRS/SSTV/linear birds hams work
CATALOG = [
    ("AO-91", 43017, 145960000, 435250000, "FM", 67.0),
    ("SO-50", 27607, 436795000, 145850000, "FM", 67.0),
    ("DIWATA-2B", 43678, 145900000, 437500000, "FM", 141.3),
    ("MESAT1", 60209, 435775000, 145910000, "FM", None),
    ("LILACSAT-2", 40908, 437225000, 144350000, "FM", None),
    ("TEVEL2-1", 63217, 436400000, 145970000, "FM", None),
    ("TEVEL2-2", 63219, 436400000, 145970000, "FM", None),
    ("TEVEL2-3", 63218, 436400000, 145970000, "FM", None),
    ("TEVEL2-4", 63213, 436400000, 145970000, "FM", None),
    ("TEVEL2-5", 63214, 436400000, 145970000, "FM", None),
    ("TEVEL2-6", 63215, 436400000, 145970000, "FM", None),
    ("TEVEL2-7", 63238, 436400000, 145970000, "FM", None),
    ("TEVEL2-8", 63239, 436400000, 145970000, "FM", None),
    ("TEVEL2-9", 63237, 436400000, 145970000, "FM", None),
    ("FO-29", 24278, 435800000, 145900000, "SSB", None),
    ("RS-44", 44909, 435640000, 145965000, "SSB", None),
    ("ISS-VOICE", 25544, 437800000, 145990000, "FM", 67.0),
    ("ISS-APRS", 25544, 145825000, 145825000, "APRS", None),
    ("ISS-SSTV", 25544, 145800000, 145800000, "SSTV", None),
    ("ISS-CREW", 25544, 145800000, 144490000, "FM", None),
]
TLE_URL = "https://celestrak.org/NORAD/elements/gp.php?GROUP=amateur&FORMAT=tle"
SATNOGS = "https://db.satnogs.org/api/transmitters/?satellite__norad_cat_id="
C_KMS = 299792.458


def _sky():
    try:
        from skyfield.api import load, wgs84, EarthSatellite
    except ImportError:
        sys.exit("skyfield missing - run: hconsole --only fieldtools")
    return load, wgs84, EarthSatellite


def load_sats():
    load, wgs84, EarthSatellite = _sky()
    ts = load.timescale()
    lines = cached("amateur.tle", TLE_URL, 24).splitlines()
    by_norad = {}
    for i in range(len(lines) - 2):
        l1, l2 = lines[i + 1].strip(), lines[i + 2].strip()
        if l1.startswith("1 ") and l2.startswith("2 "):
            try:
                s = EarthSatellite(l1, l2, lines[i].strip(), ts)
                by_norad[s.model.satnum] = s
            except Exception:
                pass
    return ts, wgs84, {e[0]: by_norad[e[1]] for e in CATALOG if e[1] in by_norad}


def find_bird(name):
    n = name.upper().replace(" ", "-")
    if n == "ISS":
        n = "ISS-VOICE"
    hits = [e for e in CATALOG if e[0] == n] or [e for e in CATALOG if n in e[0]]
    if not hits:
        sys.exit(f"Unknown bird '{name}'. Known: " + ", ".join(e[0] for e in CATALOG))
    return hits[0]


def doppler(dl_hz, ul_hz, range_rate_kms):
    """Corrected (rx, tx) frequencies. Approaching (negative range rate) raises the downlink."""
    rx = dl_hz - dl_hz * range_rate_kms / C_KMS if dl_hz else 0
    tx = ul_hz + ul_hz * range_rate_kms / C_KMS if ul_hz else 0
    return round(rx), round(tx)


def satnogs_alive(norad):
    try:
        txs = json.loads(fetch(SATNOGS + str(norad), timeout=10))
    except Exception:
        return None
    return [t for t in txs if t.get("alive") and t.get("status") == "active"]


def cmd_passes(conf, args):
    lat, lon, alt = where(conf)
    ts, wgs84, sats = load_sats()
    me = wgs84.latlon(lat, lon, elevation_m=alt)
    t0 = ts.now()
    t1 = ts.utc(datetime.now(timezone.utc) + timedelta(hours=args.hours))
    rows, seen = [], set()
    for e in CATALOG:
        sat = sats.get(e[0])
        if not sat or e[1] in seen:
            continue
        seen.add(e[1])
        if e[1] == 25544:
            e = ("ISS", e[1], e[2], e[3], "FM+", e[5])     # voice / APRS / SSTV: see field-sats info ISS
        times, events = sat.find_events(me, t0, t1, altitude_degrees=args.min_el)
        for i in range(len(events) - 2):
            if events[i] == 0 and events[i + 1] == 1 and events[i + 2] == 2:
                el = (sat - me).at(times[i + 1]).altaz()[0].degrees
                aos = times[i].utc_datetime().astimezone()
                los = times[i + 2].utc_datetime().astimezone()
                rows.append((aos, e, el, (los - aos).total_seconds() / 60))
    rows.sort(key=lambda r: r[0])
    today = datetime.now().astimezone().date()
    print(f"{AMBER}{'AOS':>9}  {'BIRD':<11} {'MODE':<5} {'MAX EL':>6} {'MIN':>4}  DOWNLINK   UPLINK    TONE{OFF}")
    for aos, e, el, dur in rows[: args.limit]:
        col = AMBER if el >= 30 else (OFF if el >= 15 else DIM)
        tone = f"{e[5]:.1f}" if e[5] else ""
        day = "   " if aos.date() == today else f"{aos:%a}"
        print(f"{col}{day} {aos:%H:%M}  {e[0]:<11} {e[4]:<5} {el:5.0f}° {dur:4.0f}  "
              f"{e[2] / 1e6:9.3f}  {e[3] / 1e6:8.3f}  {tone}{OFF}")
    if not rows:
        print("No passes above %d° in the next %d h." % (args.min_el, args.hours))
    print(f"{DIM}bright = 30°+ (easy with an HT), dim = low pass. Track one: field-sats track SO-50 --cat{OFF}")


def cmd_track(conf, args):
    e = find_bird(args.bird)
    lat, lon, alt = where(conf)
    ts, wgs84, sats = load_sats()
    if e[0] not in sats:
        sys.exit(f"No current TLE for {e[0]}.")
    alive = satnogs_alive(e[1])
    if alive == []:
        print(f"{RED}SatNOGS lists no active transmitters for {e[0]} - it may be dead or off.{OFF}")
    me, sat = wgs84.latlon(lat, lon, elevation_m=alt), sats[e[0]]
    rig = Rig(conf) if args.cat else None
    if rig and not rig.connect():
        rig = None
    if rig and e[5]:
        rig.ok("C %d" % round(e[5] * 10))
    if rig and e[3] and e[3] != e[2]:
        rig.ok("S 1 VFOB")                  # split: RX on A, TX on B
    last_rx = last_tx = 0
    print(f"{AMBER}{e[0]}  {e[4]}  DL {e[2] / 1e6:.3f}  UL {e[3] / 1e6:.3f}"
          f"{'  tone %.1f' % e[5] if e[5] else ''}   Ctrl+C to stop{OFF}")
    try:
        while True:
            t = ts.now()
            alt_, az, dist = (sat - me).at(t).altaz()
            t2 = ts.utc(datetime.now(timezone.utc) + timedelta(seconds=1))
            rr = (sat - me).at(t2).altaz()[2].km - dist.km
            rx, tx = doppler(e[2], e[3], rr)
            up = alt_.degrees > 0
            pushed = ""
            if rig and (up or args.force):
                step = 50 if e[4] == "SSB" else 500
                if abs(rx - last_rx) >= step:
                    if rig.ok("F %d" % rx)[0]:
                        last_rx, pushed = rx, " >rig"
                if e[3] and e[3] != e[2] and abs(tx - last_tx) >= step:
                    if rig.ok("I %d" % tx)[0]:      # split TX freq
                        last_tx = tx
            col = AMBER if up else DIM
            sys.stdout.write(f"\r{col}az {az.degrees:6.1f}° {compass(az.degrees):<3} el {alt_.degrees:5.1f}°  "
                             f"{dist.km:7.0f} km  RX {rx / 1e6:10.5f}  TX {tx / 1e6:10.5f}{pushed}{OFF}   ")
            sys.stdout.flush()
            time.sleep(1)
    except KeyboardInterrupt:
        print()


def cmd_info(conf, args):
    e = find_bird(args.bird)
    txs = satnogs_alive(e[1])
    if txs is None:
        sys.exit("Can't reach SatNOGS right now.")
    print(f"{AMBER}{e[0]} (NORAD {e[1]}) - {len(txs)} active transmitter(s) on SatNOGS{OFF}")
    if not txs:
        print(f"{RED}None active: treat this bird as dead or switched off.{OFF}")
    for t in txs:
        dl, ul = t.get("downlink_low"), t.get("uplink_low")
        print(f"  {t.get('description', '')[:40]:<40} DL {dl / 1e6 if dl else 0:9.4f}  "
              f"UL {ul / 1e6 if ul else 0:9.4f}  {t.get('mode') or ''}")

# ---------------------------------------------------------------- repeaters
PAPA_CSV = ("https://docs.google.com/spreadsheets/d/e/2PACX-1vTtPrC1lZiVXDDzC0sGm00"
            "icbuowp9OJx5aHCv0B2dOfVCDzmBNjrlc9DIHfl6Le_Z-ZxhNCFzTt4mi/pub?gid=0&single=true&output=csv")
PAPA_SITES = {
    "palomar": (33.3437, -116.8650), "otay": (32.6099, -116.8433), "woodson": (33.0102, -116.9678),
    "san marcos": (33.1520, -117.1800), "santiago": (33.7110, -117.5340),
    "pleasants peak": (33.7710, -117.6230), "elsinore peak": (33.5720, -117.3980),
    "toro peak": (33.5260, -116.4290), "signal peak": (33.3540, -117.5680),
    "sunset ridge": (34.2010, -117.7080), "blue ridge": (34.2600, -117.6700),
    "mount wilson": (34.2225, -118.0625), "verdugo peak": (34.2100, -118.2680),
    "oat mountain": (34.3230, -118.5730), "saddle peak": (34.0780, -118.6480),
    "hollywood hills": (34.1260, -118.3320), "redlands": (34.0770, -117.1010),
    "big bear": (34.2430, -116.9010), "edom hill": (33.8730, -116.4330),
    "santa ynez": (34.5290, -119.9770), "thousand oaks": (34.2160, -118.8760),
    "south mountain": (34.3260, -119.0470),
}


def parse_tone(s):
    """'103.5' -> ('ctcss', 103.5); '073 DPL' / 'D073' / 'DCS 073' -> ('dcs', 73); '' -> (None, None)."""
    s = (s or "").strip().upper()
    if not s:
        return None, None
    digits = "".join(ch for ch in s if ch.isdigit() or ch == ".")
    if any(k in s for k in ("DPL", "DCS")) or s.startswith("D") or (digits.isdigit() and len(digits) == 3 and s.startswith("0")):
        d = "".join(ch for ch in s if ch.isdigit())
        return ("dcs", int(d)) if d else (None, None)
    try:
        return "ctcss", float(digits)
    except ValueError:
        return None, None


def parse_freq(f):
    """'448.540-' -> (448.540, '-'); '146.520 s' -> (146.52, 'simplex')."""
    f = f.strip()
    off = ""
    if f.endswith(("-", "+")):
        off, f = f[-1], f[:-1].strip()
    if f.endswith(" s"):
        off, f = "simplex", f[:-2].strip()
    return float(f), off


def default_offset_hz(mhz):
    if 144 <= mhz < 148:
        return 600_000
    if 222 <= mhz < 225:
        return 1_600_000
    if 420 <= mhz < 450:
        return 5_000_000
    if 1240 <= mhz < 1300:
        return 12_000_000
    return 0


def parse_papa(text):
    out = []
    for row in list(csv.reader(io.StringIO(text)))[1:]:
        if len(row) < 5 or not row[1].strip().startswith("PAPA") or not row[3].strip():
            continue
        try:
            mhz, off = parse_freq(row[3])
        except ValueError:
            continue
        site = row[2].strip()
        out.append({"name": row[1].strip(), "site": site, "mhz": mhz, "offset": off,
                    "tone": row[4].strip(), "status": row[0].strip(),
                    "loc": PAPA_SITES.get(site.lower())})
    return out


def parse_chirp_csv(text):
    """CHIRP / RepeaterBook-style CSV export with Location,Name,Frequency,Duplex,Offset,Tone,rToneFreq,DtcsCode
    plus optional Latitude/Longitude columns."""
    out = []
    for r in csv.DictReader(io.StringIO(text)):
        try:
            mhz = float(r.get("Frequency") or 0)
        except ValueError:
            continue
        if not mhz:
            continue
        tone = ""
        if (r.get("Tone") or "") in ("Tone", "TSQL") and r.get("rToneFreq"):
            tone = r["rToneFreq"]
        elif (r.get("Tone") or "") == "DTCS" and r.get("DtcsCode"):
            tone = "D" + r["DtcsCode"]
        loc = None
        if r.get("Latitude") and r.get("Longitude"):
            try:
                loc = (float(r["Latitude"]), float(r["Longitude"]))
            except ValueError:
                pass
        dup = (r.get("Duplex") or "").strip()
        out.append({"name": r.get("Name") or f"{mhz:.3f}", "site": r.get("Comment") or "",
                    "mhz": mhz, "offset": dup if dup in "+-" else ("simplex" if not dup else dup),
                    "offset_hz": int(float(r.get("Offset") or 0) * 1e6) or None,
                    "tone": tone, "status": "", "loc": loc})
    return out


HEARHAM_URL = "https://hearham.com/api/repeaters/v1"


def parse_hearham(text):
    """HearHam.live open repeater list (free for apps): frequency/offset in Hz, encode = CTCSS or DCS."""
    out = []
    for r in json.loads(text):
        try:
            if str(r.get("operational", 1)) == "0":
                continue
            mhz = float(r["frequency"]) / 1e6
            off = int(float(r.get("offset") or 0))
            loc = (float(r["latitude"]), float(r["longitude"]))
        except (KeyError, TypeError, ValueError):
            continue
        tone = str(r.get("encode") or "").strip()
        if tone in ("0", "0.0", "0.00"):
            tone = ""
        out.append({"name": r.get("callsign") or f"{mhz:.3f}", "site": (r.get("city") or "")[:40],
                    "mhz": mhz, "offset": "+" if off > 0 else ("-" if off < 0 else "simplex"),
                    "offset_hz": abs(off) or None, "tone": tone, "status": "",
                    "mode": (r.get("mode") or "FM").upper(), "group": r.get("group") or "", "loc": loc})
    return out


def load_repeaters(conf):
    """All configured sources merged: HearHam (worldwide), SoCal PAPA, plus your own CSV."""
    srcs = [x.strip() for x in conf.get("repeaters", "sources").split(",") if x.strip()]
    reps = []
    if "hearham" in srcs:
        reps += parse_hearham(cached("hearham.json", HEARHAM_URL, 24 * 7))
    if "papa" in srcs:
        reps += parse_papa(cached("papa.csv", PAPA_CSV, 24))
    for path in [conf.get("repeaters", "csv")] if conf.get("repeaters", "csv") else []:
        with open(os.path.expanduser(path)) as f:
            reps += parse_chirp_csv(f.read())
    # same freq + callsign/name from two sources -> keep the first
    seen, uniq = set(), []
    for r in reps:
        k = (round(r["mhz"], 3), r["name"].upper())
        if k not in seen:
            seen.add(k); uniq.append(r)
    return uniq


def cmd_repeaters(conf, args):
    lat, lon, _ = where(conf)
    reps = load_repeaters(conf)
    for r in reps:
        r["brg"], r["km"] = bearing_km(lat, lon, *r["loc"]) if r["loc"] else (None, None)
    if args.query:
        q = args.query.lower()
        reps = [r for r in reps if q in r["name"].lower() or q in r["site"].lower() or q in f"{r['mhz']:.3f}"]
    radius = args.radius if args.radius is not None else conf.getfloat("repeaters", "radius_km")
    if not args.query:
        reps = [r for r in reps if r["km"] is not None and r["km"] <= radius]
    if args.band:
        lo, hi = {"2m": (144, 148), "70cm": (420, 450), "1.25m": (222, 225), "6m": (50, 54), "10m": (28, 30)}[args.band]
        reps = [r for r in reps if lo <= r["mhz"] <= hi]
    if args.fm:
        reps = [r for r in reps if r.get("mode", "FM").startswith("FM")]
    reps.sort(key=lambda r: r["km"] if r["km"] is not None else 1e9)
    print(f"{AMBER}{'NAME':<10} {'SITE':<16} {'FREQ':>9} {'OFF':<3} {'TONE':<8} {'MODE':<5} {'BRG':>9} {'KM':>6}{OFF}")
    for r in reps[: args.limit]:
        brg = f"{r['brg']:5.0f}° {compass(r['brg']):<3}" if r["brg"] is not None else ""
        km = f"{r['km']:6.0f}" if r["km"] is not None else ""
        print(f"{r['name'][:10]:<10} {r['site'][:16]:<16} {r['mhz']:9.3f} {r['offset'][:3]:<3} {r['tone'][:8]:<8} "
              f"{r.get('mode', 'FM')[:5]:<5} {brg:>9} {km}")
    if not reps:
        print(f"No repeaters within {radius:.0f} km. Widen it: field-repeaters --radius 200")
    else:
        print(f"{DIM}{min(len(reps), args.limit)} of {len(reps)} within {radius:.0f} km. "
              f"tune one: field-repeaters tune <call|number|freq>{OFF}")


def tune_repeater(rig, r):
    """Push freq, shift, offset and CTCSS/DCS to the radio. Returns list of (step, ok)."""
    steps = []
    hz = int(round(r["mhz"] * 1e6))
    steps.append(("freq %.4f" % r["mhz"], rig.ok("F %d" % hz)[0]))
    rig.ok("M FM 0")
    if r["offset"] in ("+", "-"):
        steps.append(("shift " + r["offset"], rig.ok("R " + r["offset"])[0]))
        off = r.get("offset_hz") or default_offset_hz(r["mhz"])
        if off:
            steps.append(("offset %.1f MHz" % (off / 1e6), rig.ok("O %d" % off)[0]))
    else:
        rig.ok("R 0")
    kind, val = parse_tone(r["tone"])
    if kind == "ctcss":
        rig.ok("D 0")
        steps.append(("CTCSS %.1f" % val, rig.ok("C %d" % round(val * 10))[0]))
    elif kind == "dcs":
        rig.ok("C 0")
        steps.append(("DCS %03d" % val, rig.ok("D %d" % val)[0]))
    else:
        rig.ok("C 0"); rig.ok("D 0")
    return steps


def cmd_tune(conf, args):
    reps = load_repeaters(conf)
    q = args.query.lower()
    hits = [r for r in reps if r["name"].lower() == q or r["name"].lower().endswith(" " + q.zfill(2))]
    hits = hits or [r for r in reps if q in r["name"].lower() or q in r["site"].lower() or q in f"{r['mhz']:.3f}"]
    if not hits:
        sys.exit(f"No repeater matches '{args.query}'.")
    if hits and len(hits) > 1:
        try:
            lat, lon, _ = where(conf, quiet=True)
            hits.sort(key=lambda r: bearing_km(lat, lon, *r["loc"])[1] if r["loc"] else 1e9)
        except SystemExit:
            pass
    if len(hits) > 1 and not args.first and len({(round(h["mhz"], 3), h["name"]) for h in hits}) > 1:
        for r in hits[:10]:
            print(f"  {r['name']:<10} {r['site']:<16} {r['mhz']:.3f}{r['offset'][:1]} {r['tone']}")
        sys.exit("More than one match - be more specific (or add --first).")
    r = hits[0]
    rig = Rig(conf)
    if not rig.connect():
        sys.exit(1)
    print(f"{AMBER}Tuning {r['name']} {r['site']}  {r['mhz']:.3f}{r['offset'][:1]} {r['tone']}{OFF}")
    for step, ok in tune_repeater(rig, r):
        print(f"  {GRN + 'ok' if ok else RED + '!!'}{OFF} {step}")



# ---------------------------------------------------------------- POTA self-spotting
POTA_SPOT_URL = "https://api.pota.app/spot"
POTA_PARKS_URL = "https://pota.app/all_parks_ext.csv"
FT8_KHZ = [1840, 3573, 5357, 7074, 10136, 14074, 18100, 21074, 24915, 28074, 50313, 144174]
FT4_KHZ = [3575, 7047.5, 10140, 14080, 18104, 21140, 24919, 28180, 50318]


def rig_state(rig):
    """(freq_hz, hamlib_mode) from rigctld."""
    f = rig.cmd("+f")
    m = rig.cmd("+m")
    hz = next((int(float(l.split(":", 1)[1])) for l in f.splitlines() if l.startswith("Frequency:")), 0)
    mode = next((l.split(":", 1)[1].strip() for l in m.splitlines() if l.startswith("Mode:")), "")
    return hz, mode


def pota_mode(hz, hamlib_mode):
    khz = hz / 1000
    if any(abs(khz - f) <= 3 for f in FT8_KHZ):
        return "FT8"
    if any(abs(khz - f) <= 3 for f in FT4_KHZ):
        return "FT4"
    m = (hamlib_mode or "").upper()
    if m.startswith("CW"):
        return "CW"
    if m in ("USB", "LSB"):
        return "SSB"
    if m in ("FM", "FMN", "WFM"):
        return "FM"
    if m.startswith("PKT") or "DATA" in m:
        return "DATA"
    return m or "SSB"


def parse_parks(text):
    out = []
    for r in csv.DictReader(io.StringIO(text)):
        try:
            if str(r.get("active", "1")) not in ("1", "true", "True"):
                continue
            out.append((r["reference"], r.get("name", ""), float(r["latitude"]), float(r["longitude"])))
        except (KeyError, TypeError, ValueError):
            continue
    return out


def nearest_parks(lat, lon, parks, n=5):
    scored = [(bearing_km(lat, lon, p[2], p[3])[1], p) for p in parks]
    return sorted(scored)[:n]


def session_file():
    return os.path.join(CACHE_DIR, "activation.json")


def remember_park(ref):
    os.makedirs(CACHE_DIR, exist_ok=True)
    with open(session_file(), "w") as f:
        json.dump({"park": ref, "at": time.time()}, f)


def last_park(max_age_h=12):
    try:
        with open(session_file()) as f:
            d = json.load(f)
        return d["park"] if time.time() - d["at"] < max_age_h * 3600 else None
    except (OSError, ValueError, KeyError):
        return None


def post_pota_spot(activator, ref, khz, mode, comment, spotter=None):
    body = json.dumps({"activator": activator, "spotter": spotter or activator, "reference": ref,
                       "frequency": f"{khz:.1f}", "mode": mode, "source": "Web", "comments": comment}).encode()
    req = urllib.request.Request(POTA_SPOT_URL, data=body, method="POST",
                                 headers=dict(UA, **{"Content-Type": "application/json"}))
    with urllib.request.urlopen(req, timeout=15) as r:
        return r.status


def pick_park(conf, args):
    if args.park:
        ref = args.park.upper()
        remember_park(ref)
        return ref
    ref = last_park()
    if ref and not args.new:
        print(f"{DIM}park {ref} (from this activation; --new to pick again){OFF}")
        return ref
    lat, lon, _ = where(conf)
    try:
        parks = parse_parks(cached("pota_parks.csv", POTA_PARKS_URL, 24 * 30))
    except SystemExit:
        parks = []
    near = nearest_parks(lat, lon, parks) if parks else []
    if not near:
        sys.exit("Couldn't look up parks - give it directly: field-spot --park US-1234")
    print(f"{AMBER}Nearest parks:{OFF}")
    for i, (km, p) in enumerate(near, 1):
        print(f"  {i}) {p[0]:<9} {p[1][:44]:<44} {km:5.1f} km")
    choice = input("Which park? [1] ").strip() or "1"
    ref = near[int(choice) - 1][1][0] if choice.isdigit() else choice.upper()
    remember_park(ref)
    return ref


def cmd_spot(conf, args):
    call = conf.get("station", "callsign").upper()
    if call in ("", "N0CALL"):
        sys.exit(f"Set your callsign in {CONF_FILE} first.")
    ref = pick_park(conf, args)
    if args.freq:
        hz, mode = int(float(args.freq) * 1000), (args.mode or "").upper()
        rig = None
    else:
        rig = Rig(conf)
        if not rig.connect():
            sys.exit("No radio - give it by hand: field-spot --freq 14062 --mode CW")
        hz, hmode = rig_state(rig)
        mode = (args.mode or pota_mode(hz, hmode)).upper()
    comment = args.comment or "via hConsole"
    last = None
    while True:
        key = (round(hz / 1000), mode)
        if key != last and hz:
            line = f"{call} @ {ref}  {hz / 1000:.1f} kHz {mode}"
            if args.dry_run:
                print(f"{DIM}[dry-run] would spot {line}{OFF}")
            else:
                try:
                    post_pota_spot(call, ref, hz / 1000, mode, comment)
                    print(f"{GRN}spotted{OFF} {line}  {DIM}{datetime.now():%H:%M}{OFF}")
                except Exception as e:
                    print(f"{RED}spot failed ({e}){OFF} - no internet? Try again when you have a bar, or use APRS/SMS.")
            last = key
        if not args.auto or not rig:
            return
        time.sleep(5)
        # re-spot only after the new frequency has held for ~15 s (not while tuning around)
        new = rig_state(rig)
        if round(new[0] / 1000) != key[0] or pota_mode(*new) != mode:
            time.sleep(15)
            hz2, m2 = rig_state(rig)
            if abs(hz2 - new[0]) < 1000:
                hz, mode = hz2, (args.mode or pota_mode(hz2, m2)).upper()

def cmd_where(conf, args):
    lat, lon, alt = where(conf, quiet=True)
    print(f"{AMBER}{lat:.5f}, {lon:.5f}  grid {latlon_to_grid(lat, lon)}  alt {alt:.0f} m{OFF}")


def main(argv=None):
    prog = os.path.basename(sys.argv[0])
    argv = sys.argv[1:] if argv is None else argv
    if prog in ("field-sats", "field-repeaters", "field-where", "field-spot"):   # symlinked entry points
        argv = [prog[6:]] + argv
    p = argparse.ArgumentParser(prog="zbm2-field", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd")
    s = sub.add_parser("sats", help="satellite passes / tracking")
    ss = s.add_subparsers(dest="sub")
    s.add_argument("--hours", type=int, default=12)
    s.add_argument("--min-el", type=int, default=10)
    s.add_argument("--limit", type=int, default=20)
    t = ss.add_parser("track"); t.add_argument("bird"); t.add_argument("--cat", action="store_true")
    t.add_argument("--force", action="store_true", help="push freqs even below the horizon")
    i = ss.add_parser("info"); i.add_argument("bird")
    r = sub.add_parser("repeaters", help="nearest repeaters, or: repeaters tune <name|number|freq>")
    r.add_argument("words", nargs="*", help="search text, or 'tune <name|number|freq>'")
    r.add_argument("--limit", type=int, default=20)
    r.add_argument("--radius", type=float, help="km around you (default from station.ini, 80)")
    r.add_argument("--band", choices=["10m", "6m", "2m", "1.25m", "70cm"])
    r.add_argument("--fm", action="store_true", help="analog FM only")
    r.add_argument("--first", action="store_true", help="tune the first match")
    sp = sub.add_parser("spot", help="self-spot your POTA activation")
    sp.add_argument("--park", help="park reference, e.g. US-1234 (otherwise picked from GPS)")
    sp.add_argument("--new", action="store_true", help="pick the park again")
    sp.add_argument("--freq", help="kHz, if no radio is connected")
    sp.add_argument("--mode", help="CW / SSB / FT8 ... (otherwise read from the radio)")
    sp.add_argument("--comment")
    sp.add_argument("--auto", action="store_true", help="keep running, re-spot on every QSY")
    sp.add_argument("--dry-run", action="store_true")
    sub.add_parser("where", help="where am I")
    a = p.parse_args(argv)
    conf = load_conf()
    if a.cmd == "sats":
        {"track": cmd_track, "info": cmd_info}.get(a.sub, cmd_passes)(conf, a)
    elif a.cmd == "repeaters":
        if a.words and a.words[0] == "tune":
            if len(a.words) < 2:
                sys.exit("usage: field-repeaters tune <name|number|freq>")
            a.query = " ".join(a.words[1:])
            cmd_tune(conf, a)
        else:
            a.query = " ".join(a.words) or None
            cmd_repeaters(conf, a)
    elif a.cmd == "spot":
        cmd_spot(conf, a)
    elif a.cmd == "where":
        cmd_where(conf, a)
    else:
        p.print_help()


if __name__ == "__main__":
    main()
