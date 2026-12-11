"""Generate animated versions of the three Humpback network marks into animated/.

The three whales swim slowly round their circle (one lap every 18 s), the way
humpbacks cruise: no darting or leaping. Each tail beats up and down in big, slow
strokes from the tail stock (seen from the side, as here, that's a rocking of the
flukes), the body rises and falls a little with each stroke, and the long
flippers are held out like wings, only sweeping slightly. Every movement repeats
a whole number of times per lap, so the loop is seamless.

Animated SVGs (colour on dark, colour on light, navy, white) use CSS keyframes
sampled from the same motion as the GIF previews, and stand still when the
viewer has reduce motion turned on.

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
f = g['f']; d = g['d']; tf = g['tf']; union = g['union']; minus = g['minus']
bend = g['bend']; gapped = g['gapped']; XM = g['XM']; YC = g['YC']
NAVY, TEAL, DEEP, FOAM, WHITE = g['NAVY'], g['TEAL'], g['DEEP'], g['FOAM'], g['WHITE']
RING, DISC, MARK_BOX = g['RING'], g['DISC'], g['MARK_BOX']
OUT = HERE / 'animated'; OUT.mkdir(exist_ok=True)
BOX = dict(MARK_BOX, p1=(0, 0, 200, 200))   # the ring-less pod gets a little room for the whales' rise and fall

BODY, FLUKES, FLIPPER, FLUKE_ROOT, FLIPPER_ROOT = g['humpback_parts']()
LAP = 18.0                 # seconds per lap round the circle
STROKES, SWEEPS = 9, 3     # tail strokes and flipper sweeps per lap (2 s and 6 s each)

def bend_pt(pt, R, th):
    x, y = pt; a = th + (x - XM) / R; r = R + (YC - y)
    return 100 + r * math.cos(a), 100 + r * math.sin(a)

def pod_parts(R, scale):
    """For each whale: body, flukes, flipper (gapped from body + flukes), and the pivots in place."""
    m = (scale, 0, 0, scale, XM * (1 - scale), YC * (1 - scale))
    sc = lambda p: (p[0] * scale + XM * (1 - scale), p[1] * scale + YC * (1 - scale))
    out = []
    for k in range(3):
        th = math.radians(-90 + 120 * k)
        body = bend(tf(BODY, m), 100, 100, R, th); flukes = bend(tf(FLUKES, m), 100, 100, R, th)
        flip = gapped(union(body, flukes), bend(tf(FLIPPER, m), 100, 100, R, th))
        mid = th   # the body's middle sits at theta0: its outward direction, for the rise and fall
        out.append(dict(body=body, flukes=flukes, flip=flip, fluke_root=bend_pt(sc(FLUKE_ROOT), R, th),
                        flip_root=bend_pt(sc(FLIPPER_ROOT), R, th), out=(math.cos(mid), math.sin(mid)), k=k))
    return out
PODS = {'p3': pod_parts(63, 0.57), 'p1': pod_parts(71, 0.64), 'p2': pod_parts(66, 0.6)}

# ---------- motion, t = 0..1 over one lap ----------
def lap(t): return -360 * t                                 # anticlockwise, heads first
def tail(t, k): return 11 * math.sin(2 * math.pi * (STROKES * t + k / 3))
def rise(t, k): return 1.3 * math.sin(2 * math.pi * (STROKES * t + k / 3) - 1.2)   # a little behind the tail
def sweep(t, k): return 4 * math.sin(2 * math.pi * (SWEEPS * t + k / 3))

def rot(a, c, px=''):
    u = 'deg' if px else ''; s = ',' if px else ' '
    return f'translate({f(c[0])}{px}{s}{f(c[1])}{px}) rotate({f(a)}{u}) translate({f(-c[0])}{px}{s}{f(-c[1])}{px})'
def tr(x, y, px=''): return f'translate({f(x)}{px}{"," if px else " "}{f(y)}{px})'

STYLE = {   # body, flipper, and what sits behind the whales
    'p3': {'dark': (TEAL, FOAM), 'light': (DEEP, TEAL)},
    'p1': {'dark': (TEAL, FOAM), 'light': (DEEP, TEAL)},
    'p2': {'dark': (NAVY, NAVY), 'light': (WHITE, WHITE)},
}
def backdrop(key, variant):
    if key == 'p3': return f'<path fill="{TEAL if variant in ("dark", "light") else (NAVY if variant == "navy" else WHITE)}" d="{d(RING)}"/>'
    if key == 'p2' and variant in ('dark', 'light'): return f'<path fill="{TEAL if variant == "dark" else DEEP}" d="{d(DISC)}"/>'
    return ''
def colours(key, variant):
    if variant in ('navy', 'white'):
        c = NAVY if variant == 'navy' else WHITE; return c, c
    return STYLE[key][variant]

def whale_svg(w, body, flip, t=None, cls=True):
    """One whale. With t: drawn at that moment (for GIF frames); without: classes for the CSS."""
    k = w['k']
    if t is None:
        return (f'<g class="a r{k}"><g class="a s{k}"><path fill="{flip}" d="{d(w["flip"])}"/></g>'
                f'<path fill="{body}" d="{d(w["body"])}"/><g class="a t{k}"><path fill="{body}" d="{d(w["flukes"])}"/></g></g>')
    ox, oy = w['out']; h = rise(t, k)
    return (f'<g transform="{tr(ox * h, oy * h)}"><g transform="{rot(sweep(t, k), w["flip_root"])}"><path fill="{flip}" d="{d(w["flip"])}"/></g>'
            f'<path fill="{body}" d="{d(w["body"])}"/><g transform="{rot(tail(t, k), w["fluke_root"])}"><path fill="{body}" d="{d(w["flukes"])}"/></g></g>')

def frame(key, variant, t, bg):
    body, flip = colours(key, variant); bx = BOX[key]
    whales = ''.join(whale_svg(w, body, flip, t) for w in PODS[key])
    pod = f'<g transform="{rot(lap(t), (100, 100))}">{whales}</g>'
    if key == 'p2' and variant in ('navy', 'white'):
        c = NAVY if variant == 'navy' else WHITE
        pod = (f'<defs><mask id="m" maskUnits="userSpaceOnUse" x="0" y="0" width="200" height="200"><rect width="200" height="200" fill="white"/>'
               f'<g transform="{rot(lap(t), (100, 100))}">{"".join(whale_svg(w, "black", "black", t) for w in PODS[key])}</g></mask></defs>'
               f'<path fill="{c}" mask="url(#m)" d="{d(DISC)}"/>')
    r = f'<rect x="{f(bx[0])}" y="{f(bx[1])}" width="{f(bx[2])}" height="{f(bx[3])}" fill="{bg}"/>' if bg else ''
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{" ".join(f(v) for v in bx)}">{r}{backdrop(key, variant)}{pod}</svg>'

def animated(key, variant):
    body, flip = colours(key, variant); bx = BOX[key]; n = 72
    def kf(name, fn, steps=n):
        return f'@keyframes {name}{{' + ''.join(f'{f(i / steps * 100)}%{{transform:{fn(i / steps)}}}' for i in range(steps + 1)) + '}'
    css = ['.a{transform-box:view-box;transform-origin:0 0;animation-duration:%ss;animation-iteration-count:infinite;animation-timing-function:linear}' % f(LAP),
           kf(f'{key}lap', lambda t: rot(lap(t), (100, 100), 'px'), 8) + f'.lap{{animation-name:{key}lap}}']
    for w in PODS[key]:
        k = w['k']; ox, oy = w['out']
        css.append(kf(f'{key}r{k}', lambda t, k=k, ox=ox, oy=oy: tr(ox * rise(t, k), oy * rise(t, k), 'px')) + f'.r{k}{{animation-name:{key}r{k}}}')
        css.append(kf(f'{key}t{k}', lambda t, k=k, w=w: rot(tail(t, k), w['fluke_root'], 'px')) + f'.t{k}{{animation-name:{key}t{k}}}')
        css.append(kf(f'{key}s{k}', lambda t, k=k, w=w: rot(sweep(t, k), w['flip_root'], 'px')) + f'.s{k}{{animation-name:{key}s{k}}}')
    css.append('@media (prefers-reduced-motion:reduce){.a{animation:none}}')
    whales = ''.join(whale_svg(w, body, flip) for w in PODS[key])
    pod = f'<g class="a lap">{whales}</g>'
    if key == 'p2' and variant in ('navy', 'white'):   # one colour: the whales are cut out of the disc, so they swim through a mask
        c = NAVY if variant == 'navy' else WHITE; mid = f'hbm-{key}-{variant}'
        pod = (f'<defs><mask id="{mid}" maskUnits="userSpaceOnUse" x="0" y="0" width="200" height="200"><rect width="200" height="200" fill="white"/>'
               f'<g class="a lap">{"".join(whale_svg(w, "black", "black") for w in PODS[key])}</g></mask></defs>'
               f'<path fill="{c}" mask="url(#{mid})" d="{d(DISC)}"/>')
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{" ".join(f(v) for v in bx)}" role="img" aria-labelledby="t"><title id="t">Humpback network</title>'
            f'<style>{"".join(css)}</style>{backdrop(key, variant)}{pod}</svg>\n')

for key in ('p3', 'p1', 'p2'):
    for variant in ('dark', 'light', 'navy', 'white'):
        (OUT / f'humpback-network-{key}-{variant}.svg').write_text(animated(key, variant))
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
                    open(sp, 'w').write(frame(key, variant, i / nf, bg))
                    subprocess.run(['rsvg-convert', '--keep-aspect-ratio', '-h', '512', sp, '-o', pp], check=True)
                    frames.append(Image.open(pp).convert('RGB'))
                for size in (256,):
                    sm = [x.resize((round(x.width * size / x.height), size), Image.LANCZOS) for x in frames]
                    sheet = Image.new('RGB', (sm[0].width, sm[0].height * 4))
                    for j in range(4): sheet.paste(sm[j * nf // 4], (0, sm[0].height * j))
                    pal = sheet.quantize(colors=255, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE)
                    q = [x.quantize(palette=pal, dither=Image.Dither.NONE) for x in sm]
                    q[0].save(OUT / f'humpback-network-{key}-{variant}-{size}.gif', save_all=True, append_images=q[1:], duration=round(1000 / fps), loop=0, optimize=True, disposal=1)
    print('wrote GIF previews')
else:
    print('rsvg-convert not found: skipped GIF previews')
