#!/usr/bin/env python3
"""Screenshots of the ZBM2 Field Tools for the README.

Runs the real commands against fixture data (no network, no radio) and saves each
terminal as an SVG in docs/shots/. On a uConsole with live data, just run the
commands yourself and screenshot.
"""
import contextlib, io, os, sys, tempfile
from datetime import datetime, timezone

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "apps", "zbm2-field-tools"))
os.environ["HOME"] = tempfile.mkdtemp()
import zbm2_field as zf                                       # noqa: E402
from rich.console import Console                              # noqa: E402
from rich.text import Text                                    # noqa: E402

zf.AMBER, zf.DIM, zf.RED, zf.GRN, zf.OFF = "\033[1;33m", "\033[2;33m", "\033[1;31m", "\033[1;32m", "\033[0m"
LA_MESA = (32.7678, -117.0231, 160.0)
zf.gps_fix = lambda timeout=4.0: LA_MESA

SAMPLE_REPEATERS = """[
 {"callsign":"HELIX","latitude":"32.84","longitude":"-116.94","city":"Mt Helix, CA","mode":"FM","encode":"103.5","frequency":"147090000","offset":"600000","operational":"1"},
 {"callsign":"LEMONGRV","latitude":"32.70","longitude":"-117.06","city":"Lemon Grove, CA","mode":"FM","encode":"107.2","frequency":"146175000","offset":"600000","operational":"1"},
 {"callsign":"MIGUEL","latitude":"32.72","longitude":"-116.92","city":"Mt San Miguel","mode":"FM","encode":"D023","frequency":"447640000","offset":"-5000000","operational":"1"},
 {"callsign":"KEARNY","latitude":"32.83","longitude":"-117.13","city":"Kearny Mesa, CA","mode":"FM","encode":"107.2","frequency":"146640000","offset":"-600000","operational":"1"},
 {"callsign":"MIRAMESA","latitude":"32.90","longitude":"-117.18","city":"Mira Mesa, CA","mode":"DMR","encode":"","frequency":"449200000","offset":"-5000000","operational":"1"},
 {"callsign":"OTAY","latitude":"32.62","longitude":"-116.98","city":"Otay Mtn, CA","mode":"FM","encode":"88.5","frequency":"145340000","offset":"-600000","operational":"1"}
]"""
PAPA = "Status,Name,Site,Freq,Encode\nOn,PAPA 06,Otay,447.020-,107.2\nOn,PAPA 03,Palomar,446.160-,107.2\n"
TLE = open(os.path.join(ROOT, "tools", "fixtures", "amateur-2026-03.tle")).read()
FIXTURES = {"hearham.json": SAMPLE_REPEATERS, "papa.csv": PAPA, "amateur.tle": TLE}
zf.cached = lambda name, url, h, binary=False: FIXTURES[name]


def freeze(when):
    """Run the satellite maths at the date the fixture TLEs are good for."""
    from skyfield.api import load
    ts = load.timescale()
    t = ts.from_datetime(when)
    load.timescale = lambda *a, **k: type("TS", (), {**{k: getattr(ts, k) for k in dir(ts) if not k.startswith("__")},
                                                   "now": lambda self: t})()
    real = zf.datetime

    class FrozenDT(real):
        @classmethod
        def now(cls, tz=None):
            return when.astimezone(tz) if tz else when.astimezone().replace(tzinfo=None)
    zf.datetime = FrozenDT


def run(argv):
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        try:
            zf.main(argv)
        except SystemExit:
            pass
    return buf.getvalue()


def shot(name, title, prompt, out):
    con = Console(record=True, width=92, file=io.StringIO(), color_system="truecolor")
    con.print(Text("zbm2@uconsole:~$ ", style="bold green") + Text(prompt, style="bold white"))
    import re
    nbsp = lambda m: m.group(0).replace(" ", "\u00a0")
    con.print(Text.from_ansi(re.sub(r"(?m)^((?:\x1b\[[0-9;]*m)*) +", nbsp, out.rstrip("\n"))))
    os.makedirs(os.path.join(ROOT, "docs", "shots"), exist_ok=True)
    con.save_svg(os.path.join(ROOT, "docs", "shots", name + ".svg"), title=title)
    print(out)


if __name__ == "__main__":
    conf_dir = os.path.join(os.environ["HOME"], ".config", "hconsole")
    os.makedirs(conf_dir, exist_ok=True)
    with open(os.path.join(conf_dir, "station.ini"), "w") as f:
        f.write("[station]\ncallsign = KO6EJV\ngrid = DM12ls\n")
    shot("where", "field-where", "field-where", run(["where"]))
    shot("repeaters", "field-repeaters  (sample data)", "field-repeaters", run(["repeaters"]))
    freeze(datetime(2026, 3, 4, 1, 0, tzinfo=timezone.utc))
    shot("sats", "field-sats", "field-sats --hours 24", run(["sats", "--hours", "24", "--limit", "12"]))
    shot("spot", "field-spot", "field-spot --park US-1234 --freq 14062 --mode CW --dry-run",
         run(["spot", "--park", "US-1234", "--freq", "14062", "--mode", "CW", "--dry-run"]))
