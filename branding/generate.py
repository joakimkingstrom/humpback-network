"""Generate the Humpback network logo assets (SVG, PNG, ICO) from one definition.

The mark is a pod: three humpbacks swimming nose to tail round a circle, each with
its long flipper set apart from the body by a thin gap. Three versions:

- P3, pod seal: the pod inside a hand-drawn rim. The main logo.
- P1, pod ring: the pod alone, for next to text and other places a rim is too much.
- P2, pod badge: the pod on a solid disc, the boldest at very small sizes.

The name is "humpback" in Bricolage Grotesque with "NETWORK" in Lexend (both OFL,
bundled in fonts/), converted to outlines. The outlines carry a little seeded
wobble so the whales read as drawn rather than constructed; every run gives the
same shapes.

Run from the repo root:  python3 branding/generate.py
Needs: skia-pathops, uharfbuzz, fonttools (pip), Pillow, and rsvg-convert
(librsvg) for the PNG exports. Without rsvg-convert only the SVGs are written.
"""

import math
import os
import random
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

import pathops
import uharfbuzz as hb
from fontTools.pens.recordingPen import DecomposingRecordingPen, RecordingPen
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont
from fontTools.ttLib.removeOverlaps import removeOverlaps
from fontTools.varLib.instancer import instantiateVariableFont

HERE = Path(__file__).parent
OUT = HERE
for sub in ('svg', 'png'):
    (OUT / sub).mkdir(exist_ok=True)

NAVY, TEAL, DEEP, FOAM, WHITE = '#0B1C2C', '#4FD1C5', '#278681', '#EAF4F4', '#FFFFFF'

# ---------- path helpers ----------
def f(v): return ('%.2f' % v).rstrip('0').rstrip('.')
def to(pts):
    p = pathops.Path(); p.moveTo(*pts[0])
    for q in pts[1:]: p.lineTo(*q)
    p.close(); return p
def d(p):
    pen = SVGPathPen(None); p.draw(pen)
    return re.sub(r'-?\d+\.\d+', lambda m: f(float(m.group())), pen.getCommands())
def union(a, b): return pathops.op(a, b, pathops.PathOp.UNION)
def minus(a, b): return pathops.op(a, b, pathops.PathOp.DIFFERENCE)
def tf(p, m):
    q = pathops.Path(); p.draw(TransformPen(q.getPen(), m)); return q
def contours(p):
    rp = RecordingPen(); p.draw(rp); cs = []; cur = []
    for op, args in rp.value:
        if op == 'moveTo': cur = [args[0]]
        elif op == 'lineTo': cur.extend(args)
        elif op in ('qCurveTo', 'curveTo'): cur.append(args[-1])
        elif op in ('closePath', 'endPath'): cs.append(cur); cur = []
    return cs
def cub(p0, p1, p2, p3, t):
    return tuple((1 - t) ** 3 * a + 3 * (1 - t) ** 2 * t * b + 3 * (1 - t) * t * t * c + t ** 3 * e for a, b, c, e in zip(p0, p1, p2, p3))
def noise(seed, base):
    r = random.Random(seed); c = [(r.uniform(0.8, 2.2) * (k + 1) ** 0.7, r.uniform(0, 6.28), base / (k + 1) ** 1.3) for k in range(3)]
    return lambda u: sum(a * math.sin(fr * u * 2 * math.pi + ph) for fr, ph, a in c)
def tube(spine, width, n=240, wob=0.5, seed=1, bumps=None):
    """Outline round a cubic spine; width(s) gives (upper, lower) half-widths, bumps(s) adds to the upper side."""
    nu = noise(seed, wob); nl = noise(seed + 5, wob); up_ = []; lo_ = []
    for i in range(n + 1):
        s = i / n; p = cub(*spine, s); q = cub(*spine, min(1, s + 1e-3)); r = cub(*spine, max(0, s - 1e-3))
        dx, dy = q[0] - r[0], q[1] - r[1]; ln = math.hypot(dx, dy); nx, ny = dy / ln, -dx / ln
        up, lo = width(s); b = bumps(s) if bumps else 0; fade = min(1, s * 12, (1 - s) * 12)
        up_.append((p[0] + nx * (up + b + nu(s) * fade), p[1] + ny * (up + b + nu(s) * fade)))
        lo_.append((p[0] - nx * (lo + nl(s) * fade), p[1] - ny * (lo + nl(s) * fade)))
    return up_ + list(reversed(lo_))

# ---------- one humpback, side view, head to the left ----------
def humpback_parts(seed=3):
    """Body, flukes and flipper as separate shapes (the animations move them separately)."""
    spine = ((8, 98), (70, 92), (140, 94), (190, 100))
    def width(s):   # tapered snout, deep throat and chest, long thin tail stock
        h = 20 * math.sin(math.pi / 2 * s / 0.3) ** 0.75 if s < 0.3 else 20 - 18.2 * ((s - 0.3) / 0.7) ** 1.1
        h = max(h, 1.8); k = min(1, max(0, (s - 0.32) / 0.25)); k = k * k * (3 - 2 * k)
        return h * (0.78 + 0.12 * k), h * (1.22 - 0.12 * k)
    def hump(s): return 4.5 * math.exp(-((s - 0.64) / 0.03) ** 2)
    body = to(tube(spine, width, wob=0.75, seed=seed, bumps=hump))
    # the long pectoral flipper, swept back and down, knobs along its leading edge
    fp = ((50, 104), (54, 130), (64, 152), (76, 174))
    def fw(s): h = 18 * (1 - 0.4 * s) * ((1 - s) ** 0.42); return h * 0.5, h * 0.5
    def knobs(s): return 3.0 * abs(math.sin(math.pi * 5 * s)) ** 0.6 if 0.12 < s < 0.88 else 0
    flipper = to(tube(fp, fw, n=200, wob=0.45, seed=seed + 2, bumps=knobs))
    ex, ey = cub(*spine, 1)
    def lobe(k): return lambda s: ((k * (1 - s) ** 0.75 + 0.8) * 0.5, (k * (1 - s) ** 0.75 + 0.8) * 0.6)
    fluke1 = to(tube(((ex - 6, ey), (ex + 4, ey - 6), (ex + 12, ey - 18), (ex + 18, ey - 32)), lobe(14), n=80, wob=0.25, seed=seed + 3))
    fluke2 = to(tube(((ex - 6, ey), (ex + 5, ey + 4), (ex + 16, ey + 12), (ex + 26, ey + 22)), lobe(12), n=80, wob=0.25, seed=seed + 4))
    return body, union(fluke1, fluke2), flipper, (ex - 6, ey), fp[0]
def humpback(seed=3):
    body, flukes, flipper, _, _ = humpback_parts(seed)
    return union(body, flukes), flipper
BODY, FLIPPER = humpback()
_b = BODY.bounds; XM = (_b[0] + _b[2]) / 2; YC = (_b[1] + _b[3]) / 2

def bend(p, cx, cy, R, theta0):
    """Bend the side view onto a circle: its length runs along the circle, belly inwards."""
    out = pathops.Path()
    for c in contours(p):
        out = union(out, to([(cx + (R + (YC - y)) * math.cos(theta0 + (x - XM) / R), cy + (R + (YC - y)) * math.sin(theta0 + (x - XM) / R)) for x, y in c]))
    return out
def gapped(body, flipper, gap=2.4):
    """The flipper minus a thin band round the body, so it reads as its own shape in any colour."""
    band = union(body, pathops.Path()); band.stroke(gap * 2, pathops.LineCap.ROUND_CAP, pathops.LineJoin.ROUND_JOIN, 4)
    band.convertConicsToQuads()
    return minus(flipper, union(body, band))
def pod(R, scale):
    """Three whales nose to tail round (100, 100): returns [(body, flipper)] x 3."""
    m = (scale, 0, 0, scale, XM * (1 - scale), YC * (1 - scale)); out = []
    for k in range(3):
        th = math.radians(-90 + 120 * k)
        b = bend(tf(BODY, m), 100, 100, R, th); fl = bend(tf(FLIPPER, m), 100, 100, R, th)
        out.append((b, gapped(b, fl)))
    return out
def drawn_ring(R, th, seed=7, n=360):
    """A hand-drawn rim: shape and thickness wobble a little and join up without a step."""
    rr = random.Random(seed)
    wav = [(k, rr.uniform(0, 6.28), 0.45 / k) for k in (2, 3, 5)]; tw = [(k, rr.uniform(0, 6.28), 0.09 / k ** 0.5) for k in (2, 3, 4)]
    nz = lambda u: sum(a * math.sin(2 * math.pi * k * u + p) for k, p, a in wav)
    tz = lambda u: sum(a * math.sin(2 * math.pi * k * u + p) for k, p, a in tw)
    outer = []; inner = []
    for i in range(n):
        a = 2 * math.pi * i / n; u = i / n; r = R + nz(u); t = th * (1 + tz(u))
        outer.append((100 + (r + t / 2) * math.cos(a), 100 + (r + t / 2) * math.sin(a)))
        inner.append((100 + (r - t / 2) * math.cos(a), 100 + (r - t / 2) * math.sin(a)))
    return minus(to(outer), to(inner))
def disc(r):
    return to([(100 + r * math.cos(2 * math.pi * i / 360), 100 + r * math.sin(2 * math.pi * i / 360)) for i in range(360)])

POD3 = pod(63, 0.57); POD1 = pod(71, 0.64); POD2 = pod(66, 0.6)
RING = drawn_ring(92, 7.5); DISC = disc(96)
def whales(p, body, flip):
    return ''.join(f'<path fill="{flip}" d="{d(fl)}"/><path fill="{body}" d="{d(b)}"/>' for b, fl in p)
def solid(p):
    s = pathops.Path()
    for b, fl in p: s = union(union(s, b), fl)
    return s
# each version in colour on dark, colour on light, and one colour (navy or white)
MARKS = {
    'p3': {'dark': f'<path fill="{TEAL}" d="{d(RING)}"/>' + whales(POD3, TEAL, FOAM),
           'light': f'<path fill="{TEAL}" d="{d(RING)}"/>' + whales(POD3, DEEP, TEAL),
           'mono': lambda c: f'<path fill="{c}" d="{d(union(RING, solid(POD3)))}"/>'},
    'p1': {'dark': whales(POD1, TEAL, FOAM), 'light': whales(POD1, DEEP, TEAL),
           'mono': lambda c: f'<path fill="{c}" d="{d(solid(POD1))}"/>'},
    'p2': {'dark': f'<path fill="{TEAL}" d="{d(DISC)}"/>' + whales(POD2, NAVY, NAVY),
           'light': f'<path fill="{DEEP}" d="{d(DISC)}"/>' + whales(POD2, WHITE, WHITE),
           'mono': lambda c: f'<path fill="{c}" d="{d(minus(DISC, solid(POD2)))}"/>'},   # whales cut out of the disc
}
def mark(key, variant):
    m = MARKS[key]
    return m['mono'](NAVY if variant == 'navy' else WHITE) if variant in ('navy', 'white') else m[variant]
MARK_BOX = {'p3': (4, 4, 192, 192), 'p1': (4, 4, 192, 192), 'p2': (4, 4, 192, 192)}
for key in MARK_BOX:   # crop each mark to what it draws, with a little room
    sh = solid(POD3 if key == 'p3' else POD1 if key == 'p1' else POD2)
    if key == 'p3': sh = union(sh, RING)
    if key == 'p2': sh = union(sh, DISC)
    b = sh.bounds; MARK_BOX[key] = (b[0] - 2, b[1] - 2, b[2] - b[0] + 4, b[3] - b[1] + 4)

def svg(vb, body, title='Humpback network'):
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{" ".join(f(v) for v in vb)}" role="img" aria-labelledby="t"><title id="t">{title}</title>{body}</svg>\n'

# ---------- the name, outlined ----------
_fonts = {}
def font(file, axes):
    key = (file, tuple(sorted(axes.items())))
    if key not in _fonts:
        vf = TTFont(HERE / 'fonts' / file); inst = instantiateVariableFont(vf, axes); removeOverlaps(inst)
        tmp = tempfile.NamedTemporaryFile(suffix='.ttf', delete=False); inst.save(tmp.name)
        _fonts[key] = (inst, hb.Font(hb.Face(hb.Blob.from_file_path(tmp.name))))
    return _fonts[key]
def text(file, axes, s, size, tracking=0.0):
    """Outline of s at baseline y=0, starting at x=0, `size` units tall per em; tracking in em."""
    tt, hf = font(file, axes); upm = tt['head'].unitsPerEm; gs = tt.getGlyphSet(); order = tt.getGlyphOrder(); k = size / upm
    buf = hb.Buffer(); buf.add_str(s); buf.guess_segment_properties(); hb.shape(hf, buf, {'kern': True, 'liga': True})
    out = pathops.Path(); x = 0
    for info, pos in zip(buf.glyph_infos, buf.glyph_positions):
        rp = DecomposingRecordingPen(gs); gs[order[info.codepoint]].draw(rp)
        g = pathops.Path(); rp.replay(TransformPen(g.getPen(), (k, 0, 0, -k, x + pos.x_offset * k, -pos.y_offset * k)))
        out = union(out, g); x += pos.x_advance * k + tracking * size
    return out
BRICOLAGE = ('BricolageGrotesque[opsz,wdth,wght].ttf', {'wght': 800, 'opsz': 96, 'wdth': 100})
def lexend(w): return ('Lexend[wght].ttf', {'wght': w})
NAME = text(*BRICOLAGE, 'humpback', 56, -0.02)
SUB = text(*lexend(500), 'NETWORK', 21, 0.34)
NAME_S = text(*BRICOLAGE, 'humpback', 44, -0.02)
SUB_S = text(*lexend(500), 'NETWORK', 16, 0.4)
ONE_A = text(*lexend(600), 'humpback', 40, -0.01)
ONE_B = text(*lexend(300), 'network', 40, -0.01)

def place(p, x, y): return tf(p, (1, 0, 0, 1, x, y))
def mark_at(key, variant, x, y, size):
    bx = MARK_BOX[key]; k = size / max(bx[2], bx[3])
    return f'<g transform="translate({f(x - bx[0] * k)} {f(y - bx[1] * k)}) scale({f(k)})">{mark(key, variant)}</g>', bx[2] * k, bx[3] * k
INK = {'dark': (FOAM, TEAL), 'light': (NAVY, DEEP), 'navy': (NAVY, NAVY), 'white': (WHITE, WHITE)}

def lockup(variant):
    """Mark P3 with the name beside it: 'humpback' over spaced-out 'NETWORK'."""
    g, mw, mh = mark_at('p3', variant, 0, 0, 128)
    nb = NAME.bounds; sb = SUB.bounds; gap = 9
    block = (nb[3] - nb[1]) + gap + (sb[3] - sb[1]); top = mh / 2 - block / 2; x = mw + 24
    name = place(NAME, x - nb[0], top - nb[1]); sub = place(SUB, x - sb[0] + 2, top + (nb[3] - nb[1]) + gap - sb[1])
    c1, c2 = INK[variant]
    right = max(name.bounds[2], sub.bounds[2])
    return svg((-6, -6, right + 12, mh + 12), g + f'<path fill="{c1}" d="{d(name)}"/><path fill="{c2}" d="{d(sub)}"/>')
def stacked(variant):
    nb = NAME_S.bounds; sb = SUB_S.bounds; w = max(nb[2] - nb[0], sb[2] - sb[0], 150)
    g, mw, mh = mark_at('p3', variant, (w - 150) / 2, 0, 150)
    y = mh + 14; name = place(NAME_S, (w - (nb[2] - nb[0])) / 2 - nb[0], y - nb[1])
    y2 = name.bounds[3] + 9; sub = place(SUB_S, (w - (sb[2] - sb[0])) / 2 - sb[0], y2 - sb[1])
    c1, c2 = INK[variant]
    return svg((-8, -8, w + 16, sub.bounds[3] + 16), g + f'<path fill="{c1}" d="{d(name)}"/><path fill="{c2}" d="{d(sub)}"/>')
def oneline(variant):
    """Mark P1 with 'humpback network' on one line in Lexend: for headers and rows of text."""
    g, mw, mh = mark_at('p1', 'dark' if variant == 'dark' else variant, 0, 0, 84)
    ab = ONE_A.bounds; space = 40 * 0.28
    a = place(ONE_A, mw + 18 - ab[0], 0); b_ = place(ONE_B, a.bounds[2] + space, 0)
    both = union(a, b_).bounds; dy = mh / 2 - (both[1] + both[3]) / 2
    a = place(a, 0, dy); b_ = place(b_, 0, dy)
    c1, c2 = INK[variant]
    return svg((-6, -6, b_.bounds[2] + 12, mh + 12), g + f'<path fill="{c1}" d="{d(a)}"/><path fill="{c2}" d="{d(b_)}"/>')
def icon(bg, variant, radius, size=1024, fill=0.8, key='p3'):
    bx = MARK_BOX[key]; k = size * fill / max(bx[2], bx[3])
    tx = size / 2 - (bx[0] + bx[2] / 2) * k; ty = size / 2 - (bx[1] + bx[3] / 2) * k
    rect = f'<rect width="{size}" height="{size}" rx="{radius}" fill="{bg}"/>' if bg else ''
    return svg((0, 0, size, size), rect + f'<g transform="translate({f(tx)} {f(ty)}) scale({f(k)})">{mark(key, variant)}</g>')

files = {}
for key in ('p3', 'p1', 'p2'):
    for variant in ('dark', 'light', 'navy', 'white'):
        files[f'humpback-network-{key}-{variant}.svg'] = svg(MARK_BOX[key], mark(key, variant))
for variant in ('dark', 'light', 'navy', 'white'):
    files[f'humpback-network-lockup-{variant}.svg'] = lockup(variant)
    files[f'humpback-network-stacked-{variant}.svg'] = stacked(variant)
    files[f'humpback-network-oneline-{variant}.svg'] = oneline(variant)
files['humpback-network-app-icon.svg'] = icon(NAVY, 'dark', 0)
files['humpback-network-app-icon-rounded.svg'] = icon(NAVY, 'dark', 230)
files['humpback-network-app-icon-light.svg'] = icon(WHITE, 'light', 0)
files['favicon.svg'] = icon(None, 'dark', 0, 32, 1.0, 'p2')   # the badge: the boldest when tiny
if __name__ == '__main__':   # animate.py imports this file for its shapes without writing anything
    for n, c in files.items():
        (OUT / 'svg' / n).write_text(c)
    print('wrote', len(files), 'SVGs')

# ---------- PNG + ICO exports ----------
def png(svg_name, out_name, w=None, h=None):
    args = ['rsvg-convert', '--keep-aspect-ratio'] + (['-w', str(w)] if w else []) + (['-h', str(h)] if h else [])
    subprocess.run(args + [str(OUT / 'svg' / svg_name), '-o', str(OUT / 'png' / out_name)], check=True)
if __name__ != '__main__':
    pass
elif shutil.which('rsvg-convert'):
    for key in ('p3', 'p1', 'p2'):
        for variant in ('dark', 'light', 'navy', 'white'):
            png(f'humpback-network-{key}-{variant}.svg', f'{key}-{variant}-1024.png', 1024, 1024)
    for variant in ('dark', 'light', 'navy', 'white'):
        png(f'humpback-network-lockup-{variant}.svg', f'lockup-{variant}-2000.png', w=2000)
        png(f'humpback-network-stacked-{variant}.svg', f'stacked-{variant}-1000.png', w=1000)
        png(f'humpback-network-oneline-{variant}.svg', f'oneline-{variant}-1600.png', w=1600)
    for n in (32, 64, 180, 192, 512, 1024):
        png('humpback-network-app-icon.svg', f'app-icon-{n}.png', n, n)
    for n in (180, 512, 1024):
        png('humpback-network-app-icon-rounded.svg', f'app-icon-rounded-{n}.png', n, n)
    png('humpback-network-app-icon-light.svg', 'app-icon-light-1024.png', 1024, 1024)
    from PIL import Image
    png('favicon.svg', 'favicon-48.png', 48, 48)
    Image.open(OUT / 'png' / 'favicon-48.png').save(OUT / 'favicon.ico', sizes=[(16, 16), (32, 32), (48, 48)])
    os.remove(OUT / 'png' / 'favicon-48.png')
    print('wrote PNGs and favicon.ico')
else:
    print('rsvg-convert not found: skipped PNG and ICO exports')
