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
# the far flipper is in shade: deep teal on dark, and a darker or paler tone where the body is deep teal, navy or white
SHADE_LIGHT, SHADE_BADGE_DARK, SHADE_BADGE_LIGHT = '#1B5E5B', '#1F5560', '#A8D7D4'

# ---------- path helpers ----------
def f(v): return ('%.2f' % v).rstrip('0').rstrip('.')
def to(pts):
    p = pathops.Path(); p.moveTo(*pts[0])
    for q in pts[1:]: p.lineTo(*q)
    p.close(); return p
def d(p):
    pen = SVGPathPen(None); p.draw(pen)
    return re.sub(r'-?\d+\.\d+', lambda m: f(float(m.group())), pen.getCommands())
def _op(a, b, kind):
    try: return pathops.op(a, b, kind)
    except pathops.PathOpsError:   # Skia occasionally gives up on near-coincident edges: nudge to a 1/64 grid and retry
        def snap(p):
            q = pathops.Path(); p.draw(TransformPen(q.getPen(), (1, 0, 0, 1, 0, 0)))
            rp = RecordingPen(); q.draw(rp); out = pathops.Path(); pen = out.getPen()
            for op, args in rp.value: getattr(pen, op)(*[(round(x * 64) / 64, round(y * 64) / 64) for x, y in args])
            return pathops.simplify(out)
        return pathops.op(snap(a), snap(b), kind)
def union(a, b): return _op(a, b, pathops.PathOp.UNION)
def minus(a, b): return _op(a, b, pathops.PathOp.DIFFERENCE)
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
        h = 20 * math.sin(math.pi / 2 * s / 0.3) ** 0.62 if s < 0.3 else 20 - 18.2 * ((s - 0.3) / 0.7) ** 1.1
        if s > 0.5: h = max(h, 1.8)
        if s > 0.97: h *= math.sqrt(max(0, 1 - ((s - 0.97) / 0.03) ** 2)) * 0.6 + 0.4   # rounds the end of the stock between the flukes
        k = min(1, max(0, (s - 0.32) / 0.25)); k = k * k * (3 - 2 * k)
        return h * (0.78 + 0.12 * k), h * (1.22 - 0.12 * k)
    def hump(s): return 4.5 * math.exp(-((s - 0.64) / 0.03) ** 2)
    body = to(tube(spine, width, wob=0.75, seed=seed, bumps=hump))
    # the long pectoral flipper, swept back and down, knobs along its leading edge
    fp = ((50, 104), (54, 130), (64, 152), (76, 174))
    def fw(s): h = 18 * (1 - 0.4 * s) * ((1 - s) ** 0.42); return h * 0.5, h * 0.5
    def knobs(s): return 3.0 * abs(math.sin(math.pi * 5 * s)) ** 0.6 if 0.12 < s < 0.88 else 0
    flipper = to(tube(fp, fw, n=200, wob=0.45, seed=seed + 2, bumps=knobs))
    ex, ey = cub(*spine, 1)
    # the flukes grow out of the tail stock: each lobe starts as thin as the stock, inside it, and widens smoothly
    def lobe(k, a=1.6):
        def w(s):
            h = a + (k - a) * math.sin(math.pi / 2 * s / 0.32) if s < 0.32 else 0.7 + (k - 0.7) * ((1 - s) / 0.68) ** 0.85
            return h * 0.45, h * 0.55
        return w
    fluke1 = to(tube(((ex - 18, ey - 0.4), (ex - 4, ey - 1.5), (ex + 9, ey - 15), (ex + 18, ey - 32)), lobe(11.5), n=120, wob=0.25, seed=seed + 3))
    fluke2 = to(tube(((ex - 18, ey + 0.4), (ex - 4, ey + 2), (ex + 13, ey + 11), (ex + 26, ey + 22)), lobe(10), n=120, wob=0.25, seed=seed + 4))
    return body, union(fluke1, fluke2), flipper, (ex - 12, ey), fp[0]
def flatten(p, step=0.6):
    """A path's outlines as polygons (curves sampled about every `step` units)."""
    rp = RecordingPen(); p.draw(rp); polys = []; cur = []
    for op, a in rp.value:
        if op == 'moveTo': cur = [a[0]]
        elif op == 'lineTo': cur.append(a[0])
        elif op == 'qCurveTo':
            pts = list(a); p0 = cur[-1]
            for i in range(len(pts) - 1):   # implied on-curve points between consecutive off-curve ones
                c = pts[i]; e = pts[i + 1] if i == len(pts) - 2 else ((pts[i][0] + pts[i + 1][0]) / 2, (pts[i][1] + pts[i + 1][1]) / 2)
                n = max(2, int(math.dist(p0, e) / step))
                cur += [((1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * c[0] + t * t * e[0], (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * c[1] + t * t * e[1]) for t in (j / n for j in range(1, n + 1))]
                p0 = e
        elif op == 'curveTo':
            p0 = cur[-1]; n = max(2, int(math.dist(p0, a[2]) / step))
            cur += [cub(p0, a[0], a[1], a[2], j / n) for j in range(1, n + 1)]
        elif op in ('closePath', 'endPath'):
            if len(cur) > 2: polys.append(cur)
            cur = []
    return polys
def stroked(p, w):
    s = union(p, pathops.Path()); s.stroke(w, pathops.LineCap.ROUND_CAP, pathops.LineJoin.ROUND_JOIN, 4); s.convertConicsToQuads(); return s
def smooth_join(shape, r, x_from):
    """Round off the inside corners (a morphological closing) where x > x_from: here, where the flukes meet the tail stock."""
    grown = union(shape, stroked(shape, 2 * r))
    closed = minus(grown, stroked(grown, 2 * r))
    b = shape.bounds; box = to([(x_from, b[1] - 9), (b[2] + 9, b[1] - 9), (b[2] + 9, b[3] + 9), (x_from, b[3] + 9)])
    out = pathops.Path()
    for poly in flatten(union(shape, pathops.op(closed, box, pathops.PathOp.INTERSECTION))):
        out = union(out, to(poly))
    return out
def resample(poly, step):
    pts = poly + [poly[0]]; out = [pts[0]]; acc = 0.0
    for a, b in zip(pts, pts[1:]):
        L = math.dist(a, b); t = step - acc
        while t <= L:
            out.append((a[0] + (b[0] - a[0]) * t / L, a[1] + (b[1] - a[1]) * t / L)); t += step
        acc = (acc + L) % step if L else acc
    return out[:-1] if math.dist(out[-1], out[0]) < step / 2 else out
def soften(poly, zone, passes=90):
    """Smooth an outline where zone(x, y) > 0 (repeated neighbour averaging): rounds off hard corners there."""
    pts = resample(poly, 0.4); n = len(pts); w = [zone(*p) for p in pts]
    for _ in range(passes):
        pts = [(p[0] + w[i] * ((pts[i - 1][0] + pts[(i + 1) % n][0]) / 2 - p[0]), p[1] + w[i] * ((pts[i - 1][1] + pts[(i + 1) % n][1]) / 2 - p[1])) for i, p in enumerate(pts)]
    return pts
def humpback(seed=3):
    body, flukes, flipper, (rx, ry), _ = humpback_parts(seed)
    def zone(x, y):   # the join of the flukes and the stock, and the tip of the snout
        j = max(0, 1 - math.hypot((x - rx - 3) / 20, (y - ry) / 10)); n = max(0, 1 - (x - 4) / 8)
        return min(0.9, 1.4 * max(j, n))
    polys = [soften(c, zone) for c in flatten(union(body, flukes))]
    out = pathops.Path()
    for c in polys: out = union(out, to(c))
    return out, flipper
BODY, FLIPPER = humpback()
# the flipper on the far side: further back, swept back and a little smaller, mostly hidden behind the body
FLIPPER_ROOT = humpback_parts()[4]; FAR_SHIFT = (11, -3); FAR_ROOT = (FLIPPER_ROOT[0] + FAR_SHIFT[0], FLIPPER_ROOT[1] + FAR_SHIFT[1])
_a = math.radians(-17); _s = 0.88
FAR_FLIPPER = tf(FLIPPER, (_s * math.cos(_a), _s * math.sin(_a), -_s * math.sin(_a), _s * math.cos(_a),
                           FAR_ROOT[0] - _s * (FLIPPER_ROOT[0] * math.cos(_a) - FLIPPER_ROOT[1] * math.sin(_a)),
                           FAR_ROOT[1] - _s * (FLIPPER_ROOT[0] * math.sin(_a) + FLIPPER_ROOT[1] * math.cos(_a))))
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
    """Three whales nose to tail round (100, 100): returns [(body, near flipper, far flipper)] x 3."""
    m = (scale, 0, 0, scale, XM * (1 - scale), YC * (1 - scale)); out = []
    for k in range(3):
        th = math.radians(-90 + 120 * k)
        b = bend(tf(BODY, m), 100, 100, R, th); fl = gapped(b, bend(tf(FLIPPER, m), 100, 100, R, th))
        far = gapped(union(b, fl), bend(tf(FAR_FLIPPER, m), 100, 100, R, th))
        out.append((b, fl, far))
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
def whales(p, body, flip, far):
    return ''.join(f'<path fill="{far}" d="{d(ff)}"/><path fill="{flip}" d="{d(fl)}"/><path fill="{body}" d="{d(b)}"/>' for b, fl, ff in p)
def solid(p):
    s = pathops.Path()
    for b, fl, ff in p: s = union(union(union(s, b), fl), ff)
    return s
# each version in colour on dark, colour on light, and one colour (navy or white)
MARKS = {
    'p3': {'dark': f'<path fill="{TEAL}" d="{d(RING)}"/>' + whales(POD3, TEAL, FOAM, DEEP),
           'light': f'<path fill="{TEAL}" d="{d(RING)}"/>' + whales(POD3, DEEP, TEAL, SHADE_LIGHT),
           'mono': lambda c: f'<path fill="{c}" d="{d(union(RING, solid(POD3)))}"/>'},
    'p1': {'dark': whales(POD1, TEAL, FOAM, DEEP), 'light': whales(POD1, DEEP, TEAL, SHADE_LIGHT),
           'mono': lambda c: f'<path fill="{c}" d="{d(solid(POD1))}"/>'},
    'p2': {'dark': f'<path fill="{TEAL}" d="{d(DISC)}"/>' + whales(POD2, NAVY, NAVY, SHADE_BADGE_DARK),
           'light': f'<path fill="{DEEP}" d="{d(DISC)}"/>' + whales(POD2, WHITE, WHITE, SHADE_BADGE_LIGHT),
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
