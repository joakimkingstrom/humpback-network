"""Generate animated versions of the three Humpback network marks into animated/.

The three whales swim slowly round their circle (one lap every 18 s), the way
humpbacks cruise: no darting or leaping.

- The tail bends up and down in big, slow strokes. The bend grows smoothly
  along the tail stock into the flukes, so the flukes stay part of the body.
- The body rises and falls a little with each stroke.
- The long pectoral flippers sweep slowly forward and back like wings, and the
  flipper on the far side shows a little behind the body, a beat behind.

Every movement repeats a whole number of times per lap, so the loop is
seamless. The SVGs animate with SMIL (it plays in browsers, also as <img>), and
show a still instead when the viewer has turned on reduce motion. The GIF
previews are drawn from the same motion.

Run from the repo root:  python3 branding/animate.py
Needs what generate.py needs, plus rsvg-convert and Pillow for the GIFs.
"""

import math
import runpy
import shutil
import subprocess
import tempfile
from pathlib import Path

HERE = Path(__file__).parent
g = runpy.run_path(str(HERE / 'generate.py'))
f = g['f']; d = g['d']; flatten = g['flatten']
XM, YC = g['XM'], g['YC']
NAVY, TEAL, DEEP, FOAM, WHITE = g['NAVY'], g['TEAL'], g['DEEP'], g['FOAM'], g['WHITE']
RING, DISC, MARK_BOX = g['RING'], g['DISC'], g['MARK_BOX']
OUT = HERE / 'animated'; OUT.mkdir(exist_ok=True)
BOX = dict(MARK_BOX, p1=(0, 0, 200, 200))   # the ring-less pod gets a little room for the whales' rise and fall

LAP = 18.0          # seconds per lap
STROKE = 2.0        # seconds per tail stroke (9 per lap)
SWEEP = 6.0         # seconds per flipper sweep (3 per lap)
KEYS = 16           # keyframes per tail stroke
GAP = 2.4           # the thin gap that keeps the flippers apart from the body

_, _, _, (RX, RY), FROOT = g['humpback_parts']()

def rdp(pts, tol):
    """Fewer points along the same outline (Ramer-Douglas-Peucker)."""
    if len(pts) < 3: return pts
    a, b = pts[0], pts[-1]; L = math.dist(a, b) or 1e-9; best, bi = 0, 0
    for i in range(1, len(pts) - 1):
        p = pts[i]; dd = abs((b[0] - a[0]) * (a[1] - p[1]) - (a[0] - p[0]) * (b[1] - a[1])) / L
        if dd > best: best, bi = dd, i
    if best <= tol: return [a, b]
    return rdp(pts[:bi + 1], tol)[:-1] + rdp(pts[bi:], tol)
def simplify_ring(poly, tol=0.025):
    k = max(range(len(poly)), key=lambda i: poly[i][0])   # split at the tail tip and the snout
    j = min(range(len(poly)), key=lambda i: poly[i][0])
    i0, i1 = sorted((j, k)); a = poly[i0:i1 + 1]; b = poly[i1:] + poly[:i0 + 1]
    return rdp(a, tol)[:-1] + rdp(b, tol)[:-1]

BODY = [simplify_ring(c) for c in flatten(g['BODY'])]       # body and flukes, side view, head left
NEAR = flatten(g['FLIPPER'])                                 # the near flipper (not morphed, only turned)
def turned(polys, a, c, shift=(0, 0)):
    ca, sa = math.cos(math.radians(a)), math.sin(math.radians(a))
    return [[(c[0] + (x - c[0]) * ca - (y - c[1]) * sa + shift[0], c[1] + (x - c[0]) * sa + (y - c[1]) * ca + shift[1]) for x, y in p] for p in polys]
FAR_SHIFT = (11, -3)   # the far flipper: further back, swept back, a little smaller, mostly behind the body
FAR = [[(FROOT[0] + FAR_SHIFT[0] + (x - FROOT[0]) * 0.88, FROOT[1] + FAR_SHIFT[1] + (y - FROOT[1]) * 0.88) for x, y in p] for p in turned(NEAR, -17, FROOT)]
FAR_ROOT = (FROOT[0] + FAR_SHIFT[0], FROOT[1] + FAR_SHIFT[1])

# ---------- the tail stroke: a smooth bend growing along the stock ----------
X0, XE = 92.0, RX + 4      # the bend starts mid-body and is fullest at the fluke root
def tail_bend(pts, D):
    L = XE - X0; yc = RY
    def c(x): return D * ((x - X0) / L) ** 2.4 if x > X0 else 0.0
    def slope(x): return 2.4 * D / L * ((x - X0) / L) ** 1.4 if x > X0 else 0.0
    pe = math.atan(slope(XE)); out = []
    for x, y in pts:
        if x <= X0: out.append((x, y)); continue
        if x <= XE: sx, sy, ph = x, yc + c(x), math.atan(slope(x))
        else: sx, sy, ph = XE + (x - XE) * math.cos(pe), yc + c(XE) + (x - XE) * math.sin(pe), pe
        n = y - yc; out.append((sx - n * math.sin(ph), sy + n * math.cos(ph)))
    return out
def stroke_D(u): return 5.5 * math.sin(2 * math.pi * u)                 # u = phase of the stroke, 0..1
def rise(u): return 1.2 * math.sin(2 * math.pi * u - 1.3)               # the body follows a little behind the tail
def sweep(v): return 10 * math.sin(2 * math.pi * v)                     # v = phase of the flipper sweep
def sweep_far(v): return 10 * math.sin(2 * math.pi * v - 0.9)

# ---------- onto the circle ----------
PODS = {'p3': (63, 0.57), 'p1': (71, 0.64), 'p2': (66, 0.6)}
def placer(R, scale, k):
    th = math.radians(-90 + 120 * k)
    def to_circle(x, y):
        x = x * scale + XM * (1 - scale); y = y * scale + YC * (1 - scale)
        a = th + (x - XM) / R; r = R + (YC - y)
        return 100 + r * math.cos(a), 100 + r * math.sin(a)
    return to_circle, (math.cos(th), math.sin(th))
def poly_d(polys, fn):
    return ''.join('M' + 'L'.join(f'{f(px)} {f(py)}' for px, py in (fn(x, y) for x, y in p)) + 'Z' for p in polys)

def whale(key, k, cols, uid, t=None):
    """One whale: defs and drawing. t=None animates (SMIL); a number draws that moment (seconds)."""
    R, sc = PODS[key]; put, (ox, oy) = placer(R, sc, k)
    body_c, near_c, far_c = cols
    off_s = k * STROKE / 3; off_f = k * SWEEP / 3           # the three whales are a third of a beat apart
    nroot = put(*FROOT); froot = put(*FAR_ROOT)
    near_d = poly_d(NEAR, put); far_d = poly_d(FAR, put)
    B, N, F, MN, MF = (f'{uid}{s}{k}' for s in ('b', 'n', 'f', 'mn', 'mf'))
    if t is None:
        vals = ';'.join(poly_d([tail_bend(p, stroke_D(i / KEYS)) for p in BODY], put) for i in range(KEYS + 1))
        body = f'<path id="{B}" d="{poly_d(BODY, put)}"><animate attributeName="d" dur="{f(STROKE)}s" begin="{f(-off_s)}s" repeatCount="indefinite" values="{vals}"/></path>'
        def spin(fn, root, off):
            v = ';'.join(f'{f(fn(i / 24))} {f(root[0])} {f(root[1])}' for i in range(25))
            return f'<animateTransform attributeName="transform" type="rotate" dur="{f(SWEEP)}s" begin="{f(-off)}s" repeatCount="indefinite" values="{v}"/>'
        near = f'<path id="{N}" d="{near_d}">{spin(sweep, nroot, off_f)}</path>'
        far = f'<path id="{F}" d="{far_d}">{spin(sweep_far, froot, off_f)}</path>'
        rv = ';'.join(f'{f(ox * rise(i / KEYS))} {f(oy * rise(i / KEYS))}' for i in range(KEYS + 1))
        bob = f'<animateTransform attributeName="transform" type="translate" dur="{f(STROKE)}s" begin="{f(-off_s)}s" repeatCount="indefinite" values="{rv}"/>'
        gattr = ''
    else:
        u = (t + off_s) / STROKE % 1; v = (t + off_f) / SWEEP % 1
        body = f'<path id="{B}" d="{poly_d([tail_bend(p, stroke_D(u)) for p in BODY], put)}"/>'
        near = f'<path id="{N}" d="{near_d}" transform="rotate({f(sweep(v))} {f(nroot[0])} {f(nroot[1])})"/>'
        far = f'<path id="{F}" d="{far_d}" transform="rotate({f(sweep_far(v))} {f(froot[0])} {f(froot[1])})"/>'
        bob = ''; gattr = f' transform="translate({f(ox * rise(u))} {f(oy * rise(u))})"'
    cut = f'stroke="black" stroke-width="{f(GAP * 2)}" stroke-linejoin="round"'
    defs = (f'{body}{near}{far}'
            f'<mask id="{MN}" maskUnits="userSpaceOnUse" x="-50" y="-50" width="300" height="300"><rect x="-50" y="-50" width="300" height="300" fill="white"/><use href="#{B}" fill="black" {cut}/></mask>'
            f'<mask id="{MF}" maskUnits="userSpaceOnUse" x="-50" y="-50" width="300" height="300"><rect x="-50" y="-50" width="300" height="300" fill="white"/><use href="#{B}" fill="black" {cut}/><use href="#{N}" fill="black" {cut}/></mask>')
    draw = (f'<g{gattr}>{bob}<g mask="url(#{MF})"><use href="#{F}" fill="{far_c}"/></g>'
            f'<use href="#{B}" fill="{body_c}"/><g mask="url(#{MN})"><use href="#{N}" fill="{near_c}"/></g></g>')
    return defs, draw

COLS = {   # body, near flipper, far flipper (in shade, so a touch darker or paler)
    ('p3', 'dark'): (TEAL, FOAM, DEEP), ('p1', 'dark'): (TEAL, FOAM, DEEP),
    ('p3', 'light'): (DEEP, TEAL, '#1B5E5B'), ('p1', 'light'): (DEEP, TEAL, '#1B5E5B'),
    ('p2', 'dark'): (NAVY, NAVY, '#1F5560'), ('p2', 'light'): (WHITE, WHITE, '#A8D7D4'),
}
def backdrop(key, variant):
    if key == 'p3': return f'<path fill="{TEAL if variant in ("dark", "light") else (NAVY if variant == "navy" else WHITE)}" d="{d(RING)}"/>'
    if key == 'p2' and variant in ('dark', 'light'): return f'<path fill="{TEAL if variant == "dark" else DEEP}" d="{d(DISC)}"/>'
    return ''

def pod(key, variant, uid, t=None):
    """The whole pod at time t (or animated), with its backdrop."""
    mono = variant in ('navy', 'white'); ink = NAVY if variant == 'navy' else WHITE
    knock = key == 'p2' and mono                                   # one-colour badge: whales cut out of the disc
    cols = ('black',) * 3 if knock else (ink,) * 3 if mono else COLS[(key, variant)]
    defs = draws = ''
    for k in range(3):
        a, b = whale(key, k, cols, uid, t); defs += a; draws += b
    if t is None:
        lap = f'<animateTransform attributeName="transform" type="rotate" from="0 100 100" to="-360 100 100" dur="{f(LAP)}s" repeatCount="indefinite"/>'
        group = f'<g>{lap}{draws}</g>'
    else:
        group = f'<g transform="rotate({f(-360 * t / LAP)} 100 100)">{draws}</g>'
    if knock:
        return (f'<defs>{defs}<mask id="{uid}k" maskUnits="userSpaceOnUse" x="0" y="0" width="200" height="200">'
                f'<rect width="200" height="200" fill="white"/>{group}</mask></defs><path fill="{ink}" mask="url(#{uid}k)" d="{d(DISC)}"/>')
    return f'<defs>{defs}</defs>{backdrop(key, variant)}{group}'

def svg_animated(key, variant):
    bx = BOX[key]; uid = f'hb{key}{variant[0]}'
    style = '<style>.still{display:none}@media (prefers-reduced-motion:reduce){.moving{display:none}.still{display:inline}}</style>'
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{" ".join(f(v) for v in bx)}" role="img" aria-labelledby="t"><title id="t">Humpback network</title>{style}'
            f'<g class="moving">{pod(key, variant, uid)}</g><g class="still">{pod(key, variant, uid + "s", 0.0)}</g></svg>\n')

def svg_frame(key, variant, t, bg):
    bx = BOX[key]
    r = f'<rect x="{f(bx[0])}" y="{f(bx[1])}" width="{f(bx[2])}" height="{f(bx[3])}" fill="{bg}"/>'
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{" ".join(f(v) for v in bx)}">{r}{pod(key, variant, "fr", t)}</svg>'

if __name__ == '__main__':
    for key in ('p3', 'p1', 'p2'):
        for variant in ('dark', 'light', 'navy', 'white'):
            (OUT / f'humpback-network-{key}-{variant}.svg').write_text(svg_animated(key, variant))
    print('wrote animated SVGs')

    if shutil.which('rsvg-convert'):
        from PIL import Image
        fps = 12; nf = int(LAP * fps)
        with tempfile.TemporaryDirectory() as tmp:
            for key in ('p3', 'p1', 'p2'):
                for variant, bg in (('dark', NAVY), ('light', WHITE)):
                    frames = []
                    for i in range(nf):
                        sp = f'{tmp}/{i:03d}.svg'; pp = f'{tmp}/{i:03d}.png'
                        open(sp, 'w').write(svg_frame(key, variant, i * LAP / nf, bg))
                        subprocess.run(['rsvg-convert', '--keep-aspect-ratio', '-h', '256', sp, '-o', pp], check=True)
                        frames.append(Image.open(pp).convert('RGB'))
                    sheet = Image.new('RGB', (frames[0].width, frames[0].height * 4))
                    for j in range(4): sheet.paste(frames[j * nf // 4], (0, frames[0].height * j))
                    pal = sheet.quantize(colors=255, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE)
                    q = [x.quantize(palette=pal, dither=Image.Dither.NONE) for x in frames]
                    q[0].save(OUT / f'humpback-network-{key}-{variant}-256.gif', save_all=True, append_images=q[1:],
                              duration=round(1000 / fps), loop=0, optimize=True, disposal=1)
        print('wrote GIF previews')
    else:
        print('rsvg-convert not found: skipped GIF previews')
