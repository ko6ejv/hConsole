"""Offline tests for ZBM2 Field Tools.  Run: python3 -m pytest -q apps/zbm2-field-tools"""
import os, socket, sys, threading
sys.path.insert(0, os.path.dirname(__file__))
import zbm2_field as zf

# A real (old-epoch) ISS TLE: enough to exercise Skyfield end to end offline.
ISS_TLE = """ISS (ZARYA)
1 25544U 98067A   24001.50000000  .00016717  00000+0  30287-3 0  9993
2 25544  51.6416 247.4627 0006703 130.5360 325.0288 15.50377579432665
"""


def test_grid_roundtrip():
    lat, lon = zf.grid_to_latlon("DM12ls")
    assert 32.7 < lat < 32.8 and -117.1 < lon < -117.0      # La Mesa
    assert zf.latlon_to_grid(lat, lon) == "DM12ls"
    assert zf.grid_to_latlon("DM12") == (32.5, -117.0)


def test_bearing_la_mesa_to_santiago():
    brg, km = zf.bearing_km(32.7708, -117.0625, 33.7110, -117.5340)
    assert 333 <= brg <= 339 and 110 <= km <= 120           # matches the CLARA path (~336°, ~116 km)
    assert zf.compass(brg) == "NNW"


def test_parse_tone():
    assert zf.parse_tone("103.5") == ("ctcss", 103.5)
    assert zf.parse_tone("073 DPL") == ("dcs", 73)
    assert zf.parse_tone("D023") == ("dcs", 23)
    assert zf.parse_tone("DCS 754") == ("dcs", 754)
    assert zf.parse_tone("") == (None, None)


def test_parse_freq():
    assert zf.parse_freq("448.540-") == (448.54, "-")
    assert zf.parse_freq("146.520 s") == (146.52, "simplex")
    assert zf.default_offset_hz(145.22) == 600_000 and zf.default_offset_hz(446.76) == 5_000_000


def test_parse_papa():
    csv = ("Status,Name,Site,Freq,Encode\n"
           "On,PAPA 03,Santiago,446.760-,073 DPL\n"
           "On,PAPA 01,Palomar,447.000-,107.2\n"
           "On,Other,Nowhere,146.520,\n")
    reps = zf.parse_papa(csv)
    assert [r["name"] for r in reps] == ["PAPA 03", "PAPA 01"]
    assert reps[0]["loc"] == zf.PAPA_SITES["santiago"] and reps[0]["offset"] == "-"


def test_parse_chirp_csv():
    csv = ("Location,Name,Frequency,Duplex,Offset,Tone,rToneFreq,cToneFreq,DtcsCode,Mode,Latitude,Longitude\n"
           "1,CLARA,145.220000,-,0.600000,Tone,103.5,88.5,023,FM,33.711,-117.534\n"
           "2,DCSRPT,447.100000,-,5.000000,DTCS,88.5,88.5,073,FM,,\n")
    reps = zf.parse_chirp_csv(csv)
    assert reps[0]["tone"] == "103.5" and reps[0]["offset_hz"] == 600000 and reps[0]["loc"]
    assert zf.parse_tone(reps[1]["tone"]) == ("dcs", 73)


def test_doppler_sign():
    rx, tx = zf.doppler(437_800_000, 145_990_000, -5.0)    # approaching
    assert rx > 437_800_000 and tx < 145_990_000
    rx, tx = zf.doppler(437_800_000, 145_990_000, 5.0)     # receding
    assert rx < 437_800_000 and tx > 145_990_000
    assert abs(zf.doppler(437_800_000, 0, -7.0)[0] - 437_800_000 - 10_222) < 5   # ~10 kHz at 70cm


class FakeRigctld:
    """Minimal rigctld: records commands, answers RPRT 0."""
    def __init__(self):
        self.srv = socket.socket(); self.srv.bind(("127.0.0.1", 0)); self.srv.listen(1)
        self.port, self.cmds = self.srv.getsockname()[1], []
        self.freq, self.mode = 14062000, "CW"
        threading.Thread(target=self.run, daemon=True).start()

    def run(self):
        c, _ = self.srv.accept()
        buf = b""
        while True:
            d = c.recv(1024)
            if not d:
                return
            buf += d
            while b"\n" in buf:
                line, buf = buf.split(b"\n", 1)
                cmd = line.decode().lstrip("+")
                self.cmds.append(cmd)
                if cmd == "f":
                    c.sendall(b"get_freq:\nFrequency: %d\nRPRT 0\n" % self.freq)
                elif cmd == "m":
                    c.sendall(b"get_mode:\nMode: %s\nPassband: 500\nRPRT 0\n" % self.mode.encode())
                else:
                    c.sendall(b"RPRT 0\n")


def _rig(fake):
    conf = zf.load_conf()
    conf.set("rig", "port", str(fake.port))
    rig = zf.Rig(conf)
    assert rig.connect()
    return rig


def test_tune_dpl_repeater():
    fake = FakeRigctld()
    steps = zf.tune_repeater(_rig(fake), {"mhz": 446.76, "offset": "-", "tone": "073 DPL"})
    assert all(ok for _, ok in steps)
    assert "F 446760000" in fake.cmds and "R -" in fake.cmds and "O 5000000" in fake.cmds
    assert "D 73" in fake.cmds and "C 0" in fake.cmds          # DCS set, CTCSS cleared


def test_tune_ctcss_repeater():
    fake = FakeRigctld()
    zf.tune_repeater(_rig(fake), {"mhz": 145.22, "offset": "-", "tone": "103.5"})
    assert "C 1035" in fake.cmds and "O 600000" in fake.cmds and "D 0" in fake.cmds


def test_passes_offline(tmp_path, monkeypatch):
    from skyfield.api import load, wgs84, EarthSatellite
    ts = load.timescale()
    l = ISS_TLE.splitlines()
    sat = EarthSatellite(l[1], l[2], l[0], ts)
    me = wgs84.latlon(32.7708, -117.0625)
    t0 = ts.utc(2024, 1, 1, 12); t1 = ts.utc(2024, 1, 2, 12)
    _, events = sat.find_events(me, t0, t1, altitude_degrees=10)
    assert list(events).count(1) >= 2                          # ISS passes La Mesa several times a day


HEARHAM = """[
 {"id":1,"callsign":"W6NWG","latitude":"32.83","longitude":"-117.13","city":"San Diego, CA","group":"","mode":"FM",
  "encode":"107.2","decode":"107.2","frequency":"146640000","offset":"-600000","operational":"1"},
 {"id":2,"callsign":"KF6ZZZ","latitude":"33.71","longitude":"-117.53","city":"Santiago Peak, CA","group":"","mode":"FM",
  "encode":"D023","decode":"","frequency":"447100000","offset":"-5000000","operational":"1"},
 {"id":3,"callsign":"DEAD","latitude":"32.8","longitude":"-117.1","city":"Gone","mode":"FM","encode":"0.00",
  "frequency":"147000000","offset":"600000","operational":"0"}
]"""


def test_parse_hearham():
    reps = zf.parse_hearham(HEARHAM)
    assert [r["name"] for r in reps] == ["W6NWG", "KF6ZZZ"]              # non-operational dropped
    assert reps[0]["offset"] == "-" and reps[0]["offset_hz"] == 600000 and reps[0]["tone"] == "107.2"
    assert zf.parse_tone(reps[1]["tone"]) == ("dcs", 23)


def test_merged_sources_radius(monkeypatch, capsys):
    monkeypatch.setattr(zf, "cached", lambda name, url, h: HEARHAM if name == "hearham.json"
                        else "Status,Name,Site,Freq,Encode\nOn,PAPA 06,Otay,447.020-,107.2\n")
    monkeypatch.setattr(zf, "gps_fix", lambda timeout=4.0: (32.7708, -117.0417, 120.0))
    conf = zf.load_conf()
    class A: query=None; limit=20; radius=50.0; band=None; fm=False
    zf.cmd_repeaters(conf, A())
    out = capsys.readouterr().out
    assert "W6NWG" in out and "PAPA 06" in out and "KF6ZZZ" not in out      # Santiago is 114 km out
    assert "GPS" in out


def test_pota_mode():
    assert zf.pota_mode(14074000, "PKTUSB") == "FT8"
    assert zf.pota_mode(7047500, "PKTUSB") == "FT4"
    assert zf.pota_mode(14062000, "CW") == "CW"
    assert zf.pota_mode(14250000, "USB") == "SSB"
    assert zf.pota_mode(146520000, "FM") == "FM"


def test_rig_state_reads_radio():
    fake = FakeRigctld(); fake.freq, fake.mode = 7074000, "PKTUSB"
    hz, mode = zf.rig_state(_rig(fake))
    assert hz == 7074000 and zf.pota_mode(hz, mode) == "FT8"


def test_nearest_park():
    parks = zf.parse_parks("reference,name,active,latitude,longitude\n"
                           "US-0001,Far Park,1,40.0,-100.0\nUS-5678,Mission Trails,1,32.83,-117.05\n"
                           "US-9999,Closed Park,0,32.77,-117.04\n")
    near = zf.nearest_parks(32.7708, -117.0417, parks)
    assert near[0][1][0] == "US-5678" and all(p[1][0] != "US-9999" for p in near)


def test_spot_posts_from_radio(monkeypatch, tmp_path):
    monkeypatch.setattr(zf, "CACHE_DIR", str(tmp_path))
    fake = FakeRigctld()
    sent = []
    monkeypatch.setattr(zf, "post_pota_spot", lambda *a, **k: sent.append(a) or 200)
    conf = zf.load_conf(); conf.set("station", "callsign", "KO6EJV"); conf.set("rig", "port", str(fake.port))
    class A: park="us-5678"; new=False; freq=None; mode=None; comment=None; auto=False; dry_run=False
    zf.cmd_spot(conf, A())
    assert sent == [("KO6EJV", "US-5678", 14062.0, "CW", "via hConsole")]
    assert zf.last_park() == "US-5678"                     # next spot reuses the park
