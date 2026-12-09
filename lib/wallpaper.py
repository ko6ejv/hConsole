#!/usr/bin/env python3
"""Put the 'ZBM2 uConsole / Field Tools' title on the hConsole zone wallpaper.

Uses the Future Earth font when it is installed on this machine (it's free for personal use, so
hConsole can't ship it), otherwise the bundled Audiowide (SIL Open Font License).
    python3 lib/wallpaper.py OUT.png
"""
import configparser, glob, os, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASE = os.path.join(ROOT, "docs", "wallpaper-base.png")
AUDIOWIDE = os.path.join(ROOT, "docs", "fonts", "Audiowide-Regular.ttf")
TITLE, SUB = "ZBM2 uConsole", "Field Tools"
INK = (0x5a, 0x3c, 0x00)          # same faded amber family as the skull


def future_earth():
    try:
        out = subprocess.run(["fc-list", ":", "file", "family"], capture_output=True, text=True).stdout
        for line in out.splitlines():
            if "future earth" in line.lower():
                return line.split(":")[0].strip()
    except OSError:
        pass
    for p in glob.glob(os.path.expanduser("~/.local/share/fonts/**/*.[ot]tf"), recursive=True) + \
             glob.glob("/usr/share/fonts/**/*.[ot]tf", recursive=True):
        if "future" in os.path.basename(p).lower() and "earth" in os.path.basename(p).lower():
            return p
    return None


def station_call():
    c = configparser.ConfigParser()
    c.read(os.path.expanduser("~/.config/hconsole/station.ini"))
    call = c.get("station", "callsign", fallback="").strip().upper()
    return "" if call in ("", "N0CALL") else call


def render(out, font_path=None, call=None):
    from PIL import Image, ImageDraw, ImageFont
    font_path = font_path or future_earth() or AUDIOWIDE
    call = station_call() if call is None else call
    img = Image.open(BASE).convert("RGB")
    d = ImageDraw.Draw(img)
    W, H = img.size
    big, small = ImageFont.truetype(font_path, 46), ImageFont.truetype(font_path, 24)
    y = int(H * 0.62)
    lines = []
    for text, font in ((TITLE, big), (SUB, small)):
        l, t, r, b = d.textbbox((0, 0), text, font=font)
        lines.append((text, font, (W - (r - l)) // 2 - l, y - t, r - l))
        y += (b - t) + 14
    # black band behind the title so the zone divider doesn't run through the letters
    widest = max(w for *_, w in lines)
    d.rectangle(((W - widest) // 2 - 16, int(H * 0.62) - 10, (W + widest) // 2 + 16, y + 2), fill=(0, 0, 0))
    for text, font, x, ty, _ in lines:
        d.text((x, ty), text, font=font, fill=INK)
    # the owner's callsign, bottom right
    if call:
        f = ImageFont.truetype(font_path, 20)
        text = f"hCONSOLE  {call}"
        l, t, r, b = d.textbbox((0, 0), text, font=f)
        d.text((W - (r - l) - 14 - l, H - (b - t) - 12 - t), text, font=f, fill=(0x3a, 0x26, 0x00))
    img.save(out)
    return font_path


if __name__ == "__main__":
    used = render(sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "docs", "wallpaper-quadrants.png"))
    print("wallpaper font:", os.path.basename(used))
