#!/usr/bin/env python3
"""Generates hConsole's README art in the ZBM2 CW Tool style: amber pixel text on black.

    python3 tools/make_art.py      (needs Pillow; writes docs/*.svg, docs/badges/*.svg, docs/social-preview.png)
"""
import os, sys
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
DOCS = os.path.join(ROOT, 'docs')
VGA = os.path.join(ROOT, 'fonts', 'Px437_IBM_VGA_8x16.ttf')
P2P = os.path.join(ROOT, 'fonts', 'PressStart2P-Regular.ttf')

AMBER, ORANGE, DIM, BLACK = '#ffb000', '#ff8c00', '#8a5a00', '#000'
MORSE = {'A': '.-', 'B': '-...', 'C': '-.-.', 'D': '-..', 'E': '.', 'F': '..-.', 'G': '--.', 'H': '....',
         'I': '..', 'J': '.---', 'K': '-.-', 'L': '.-..', 'M': '--', 'N': '-.', 'O': '---', 'P': '.--.',
         'Q': '--.-', 'R': '.-.', 'S': '...', 'T': '-', 'U': '..-', 'V': '...-', 'W': '.--', 'X': '-..-',
         'Y': '-.--', 'Z': '--..', '0': '-----', '1': '.----', '2': '..---', '3': '...--', '4': '....-',
         '5': '.....', '6': '-....', '7': '--...', '8': '---..', '9': '----.'}


def morse(text):
    return '  '.join(' '.join(MORSE[c] for c in w) for w in text.upper().split())


def glyph_runs(text, font_path, size, scale=1):
    """Render text with a pixel font; return (width, height, [(x, y, w, h)]) in grid units."""
    font = ImageFont.truetype(font_path, size)
    l, t, r, b = font.getbbox(text)
    asc, desc = font.getmetrics()
    w, h = r, asc + desc
    img = Image.new('1', (max(w, 1), h), 0)
    ImageDraw.Draw(img).text((0, 0), text, font=font, fill=1)
    px = img.load()
    runs = []
    for y in range(h):
        x = 0
        while x < w:
            if px[x, y]:
                x0 = x
                while x < w and px[x, y]:
                    x += 1
                runs.append((x0 * scale, y * scale, (x - x0) * scale, scale))
            else:
                x += 1
    return w * scale, h * scale, runs


class Svg:
    def __init__(self, w, h, title=''):
        self.w, self.h, self.title = w, h, title
        self.layers = {}       # color -> [rect strings]
        self.extra = []

    def rect(self, x, y, w, h, color):
        self.layers.setdefault(color, []).append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}"/>')

    def box(self, x, y, w, h, color):           # 1-px outline
        self.rect(x, y, w, 1, color); self.rect(x, y + h - 1, w, 1, color)
        self.rect(x, y + 1, 1, h - 2, color); self.rect(x + w - 1, y + 1, 1, h - 2, color)

    def text(self, x, y, s, color, font=VGA, size=16, scale=1):
        tw, th, runs = glyph_runs(s, font, size, scale)
        for rx, ry, rw, rh in runs:
            self.rect(x + rx, y + ry, rw, rh, color)
        return tw, th

    def render(self, px_scale=4):
        out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {self.w} {self.h}" '
               f'width="{self.w * px_scale}" height="{self.h * px_scale}" shape-rendering="crispEdges">']
        if self.title:
            out.append(f'<title>{self.title}</title>')
        out.append(f'<rect width="{self.w}" height="{self.h}" fill="{BLACK}"/>')
        for color, rects in self.layers.items():
            out.append(f'<g fill="{color}">' + ''.join(rects) + '</g>')
        out += self.extra
        out.append('</svg>')
        return ''.join(out)


def skull(transform='translate(14 17.96) scale(0.09687)'):
    frag = open(os.path.join(HERE, 'skull_group.svgfrag')).read()
    head, rest = frag.split('>', 1)
    return f'<g transform="{transform}" shape-rendering="geometricPrecision">' + rest


def write(path, data):
    with open(os.path.join(DOCS, path), 'w') as f:
        f.write(data)
    print('wrote', path)


def banner():
    s = Svg(480, 120, 'hCONSOLE - The uConsole for hams')
    s.box(2, 2, 476, 116, DIM)
    s.extra.append(skull())
    tw, th = 232, 28
    s.rect(166, 22, tw, th, ORANGE)
    w, _ = glyph_runs('hCONSOLE', P2P, 8, 2)[:2]
    s.text(166 + (tw - w) // 2, 22 + 6, 'hCONSOLE', BLACK, P2P, 8, 2)
    s.text(166, 57, 'The uConsole for hams.', AMBER)
    s.text(166, 75, 'One line. Full field station.', DIM)
    s.text(166, 93, morse('CQ DE ZBM2'), DIM)
    write('banner.svg', s.render())


def badge(name, left, right):
    lw = len(left) * 8 + 12
    rw = len(right) * 8 + 12
    s = Svg(lw + rw, 22, f'{left} {right}')
    s.box(0, 0, lw, 22, DIM)
    s.text(6, 3, left, AMBER)
    s.rect(lw, 0, rw, 22, AMBER)
    s.text(lw + 6, 3, right, BLACK)
    write(f'badges/{name}.svg', s.render(2))


GROUPS = [
    ('DIGITAL', 'WSJT-X  JS8Call  FreeDV  fldigi  QSSTV'),
    ('CW', 'ZBM2 CW Tool  (neural decoder, CAT)'),
    ('APRS', 'Direwolf  YAAC  Xastir'),
    ('WINLINK', 'Pat  ARDOP  LinBPQ'),
    ('MESH', 'Meshtastic  MeshCore  Reticulum'),
    ('SDR / AIO', 'SDR++  Gqrx  rtl_433  dump1090  GPS'),
    ('RIG', 'Hamlib  flrig  CHIRP  GridTracker'),
    ('FIELD', 'ZBM2 Field Tools: spot sats rptrs'),
    ('REMOTE', 'Tailscale  Raspberry Pi Connect'),
    ('LOGGING', 'QLog  KLog  Gpredict  xnec2c'),
]


def panel():
    rowh = 20
    h = 36 + rowh * len(GROUPS) + 10
    s = Svg(480, h, "What's inside hConsole")
    s.box(2, 2, 476, h - 4, DIM)
    s.rect(2, 2, 476, 22, ORANGE)
    s.text(12, 5, "WHAT'S INSIDE", BLACK)
    s.text(300, 5, 'tick > enter > done', BLACK)
    for i, (g, tools) in enumerate(GROUPS):
        y = 32 + i * rowh
        s.text(12, y, '[x]', AMBER)
        s.text(44, y, g, AMBER)
        s.text(140, y, tools, DIM if i % 2 else AMBER)
    write('inside.svg', s.render())


def menu_mock():
    """A picture of the installer checklist, as it looks on the uConsole."""
    rows = [('x', 'system', 'SD card + WiFi tweaks'), ('x', 'wsjtx', 'FT8 / FT4 / WSPR / Q65'),
            ('x', 'js8call', 'JS8 keyboard messaging'), ('x', 'cwtool', 'ZBM2 CW Tool'),
            ('x', 'direwolf', 'APRS / packet TNC'), ('x', 'pat', 'Winlink email client'),
            ('x', 'meshtastic', 'Meshtastic on the AIO LoRa'), ('x', 'meshcore', 'MeshCore + pyMC'),
            (' ', 'sdrpp', 'SDR++ receiver'), (' ', 'gpredict', 'Satellite passes')]
    h = 40 + 18 * len(rows) + 34
    s = Svg(400, h, 'hConsole installer checklist')
    s.box(2, 2, 396, h - 4, DIM)
    s.text(12, 8, 'hCONSOLE 0.1', AMBER)
    s.text(200, 8, 'space=select enter=go', DIM)
    for i, (mark, mid, desc) in enumerate(rows):
        y = 34 + i * 18
        sel = i == 3
        if sel:
            s.rect(8, y - 1, 384, 18, ORANGE)
        col = BLACK if sel else (AMBER if mark == 'x' else DIM)
        s.text(14, y, f'[{mark}]', col)
        s.text(46, y, mid, col)
        s.text(150, y, desc, col)
    y = 34 + len(rows) * 18 + 8
    s.rect(140, y, 52, 18, AMBER); s.text(150, y + 1, '<Ok>', BLACK)
    s.text(212, y + 1, '<Cancel>', DIM)
    write('menu.svg', s.render(3))


def social():
    try:
        import cairosvg
    except ImportError:
        print('skip social-preview.png (pip install cairosvg)')
        return
    s = Svg(480, 240, 'hConsole')
    s.box(2, 2, 476, 236, DIM)
    s.extra.append(skull('translate(14 60) scale(0.09687)'))
    s.rect(166, 56, 232, 28, ORANGE)
    w = glyph_runs('hCONSOLE', P2P, 8, 2)[0]
    s.text(166 + (232 - w) // 2, 62, 'hCONSOLE', BLACK, P2P, 8, 2)
    s.text(166, 94, 'The uConsole for hams.', AMBER)
    s.text(166, 114, 'FT8 JS8 CW APRS Winlink', DIM)
    s.text(166, 132, 'Meshtastic MeshCore SDR', DIM)
    s.text(166, 160, morse('CQ DE ZBM2'), DIM)
    cairosvg.svg2png(bytestring=s.render().encode(), write_to=os.path.join(DOCS, 'social-preview.png'),
                     output_width=1280, output_height=640)
    print('wrote social-preview.png')


def quadrant_wallpaper():
    """1280x720 desktop for the uConsole: four labelled zones that the icons are sorted into."""
    try:
        import cairosvg
    except ImportError:
        print('skip wallpaper-quadrants.png (pip install cairosvg)')
        return
    W, H, TOP = 640, 360, 18          # half-scale grid, rendered x2 -> 1280x720; TOP = panel height
    s = Svg(W, H, 'hConsole quadrants')
    midx, midy = W // 2, TOP + (H - TOP) // 2
    s.extra.append(skull(f'translate({midx - 76} {midy - 88}) scale(0.106)').replace('fill="#ff8c00"', 'fill="#3a2600"'))
    for x in range(0, W, 2):
        s.rect(x, midy, 1, 1, DIM)
    for y in range(TOP, H, 2):
        s.rect(midx, y, 1, 1, DIM)
    def right(t):
        return W - 8 - (len(t) * 8 + 8)
    labels = [(8, TOP + 4, 'VHF / UHF'), (8, midy + 5, 'HF'),
              (right('DIGITAL'), TOP + 4, 'DIGITAL'), (right('ISM MESH'), midy + 5, 'ISM MESH')]
    for x, y, t in labels:
        w = len(t) * 8 + 8
        s.rect(x, y, w, 16, ORANGE)
        s.text(x + 4, y, t, BLACK)
    s.text(W - 8 - 8 * 18, H - 17, 'hCONSOLE de KO6EJV', '#3a2600')
    cairosvg.svg2png(bytestring=s.render().encode(), write_to=os.path.join(DOCS, 'wallpaper-base.png'),
                     output_width=1280, output_height=720)
    sys.path.insert(0, os.path.join(os.path.dirname(DOCS), 'lib'))
    import wallpaper
    wallpaper.render(os.path.join(DOCS, 'wallpaper-quadrants.png'), wallpaper.AUDIOWIDE)
    print('wrote wallpaper-base.png + wallpaper-quadrants.png')


if __name__ == '__main__':
    os.makedirs(os.path.join(DOCS, 'badges'), exist_ok=True)
    banner()
    panel()
    menu_mock()
    badge('install', 'INSTALL', 'ONE LINE')
    badge('license', 'LICENSE', 'MIT')
    badge('uconsole', 'uCONSOLE', 'CM4 | CM5')
    badge('modes', 'MODES', 'FT8 JS8 CW APRS SSTV')
    badge('mesh', 'MESH', 'MESHTASTIC + MESHCORE')
    badge('free', 'PRICE', 'FREE FOREVER')
    social()
    quadrant_wallpaper()
