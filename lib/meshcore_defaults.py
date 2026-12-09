#!/usr/bin/env python3
"""hConsole defaults for the MeshCore Console app (meshcore-uconsole) on the uConsole AIO v2.

Run before each launch by hconsole-meshcore. Settings live in the app's SQLite key/value table.
  - hardware: always the HackerGadgets AIO v2 wiring, incl. the LoRa power pin (GPIO 16)
  - radio:    MeshCore US preset (910.525 MHz, 62.5 kHz, SF7, CR5) unless you already picked one
  - name:     "<your callsign> uConsole" while it's still the app's default name
  - autoconnect on launch, unless you turned it off
  --reset-radio puts the radio back on the US preset.
"""
import configparser, os, sqlite3, sys

DB = os.path.expanduser("~/.local/state/meshcore-uconsole/meshcore.db")
HARDWARE = {"hardware_preset": "hg-aiov2", "bus_id": "1", "cs_id": "0", "cs_pin": "-1", "reset_pin": "25",
            "busy_pin": "24", "irq_pin": "26", "txen_pin": "-1", "rxen_pin": "-1", "is_waveshare": "False",
            "use_dio2_rf": "True", "use_dio3_tcxo": "True", "gpio_chip": "0", "en_pins": "16"}
RADIO_US = {"radio_preset": "meshcore-us", "frequency": "910525000", "bandwidth": "62500",
            "spreading_factor": "7", "coding_rate": "5", "preamble_length": "32", "tx_power": "22"}


def callsign():
    c = configparser.ConfigParser()
    c.read(os.path.expanduser("~/.config/hconsole/station.ini"))
    call = c.get("station", "callsign", fallback="").strip().upper()
    return "" if call in ("", "N0CALL") else call


def main():
    if not os.path.exists(DB):        # first launch: the app makes its DB with its own (US) defaults
        return
    con = sqlite3.connect(DB)
    try:
        con.execute("CREATE TABLE IF NOT EXISTS settings (key TEXT PRIMARY KEY, value TEXT NOT NULL)")
        have = dict(con.execute("SELECT key, value FROM settings"))
        put = dict(HARDWARE)
        if "--reset-radio" in sys.argv or "radio_preset" not in have:
            put.update(RADIO_US)
        if have.get("node_name", "uconsole-node") == "uconsole-node" and callsign():
            put["node_name"] = f"{callsign()} uConsole"
        if "autoconnect" not in have:
            put["autoconnect"] = "True"
        con.executemany("INSERT INTO settings(key, value) VALUES(?, ?) "
                        "ON CONFLICT(key) DO UPDATE SET value = excluded.value", put.items())
        con.commit()
    finally:
        con.close()


if __name__ == "__main__":
    main()
