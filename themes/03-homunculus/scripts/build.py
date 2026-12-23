"""Build HOMUNCULUS, a freeform Winamp 5 / WACUP modern skin: a synthetic head
whose playlist and equalizer unfold from its ears as mechanical arms.

    python scripts/build.py

Source art lives in art/ (transparent webp). The build composes the head and both
arms on one canvas at source scale, draws the control glyphs, scales everything by
1/K and cuts every control's states from the result, so sprites line up with the
body pixel for pixel. It writes skin/HOMUNCULUS/ (skin.xml, player.xml, img/,
cursors/) and dist/HOMUNCULUS.wal.

Coordinates are source pixels: head coordinates for face_*.webp, panel coordinates
for the arm kits. Every layout is the same size, so the head never moves when an arm
opens or closes; the window region follows whatever is drawn.
"""
import math, os, re, zipfile
import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont, ImageChops

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
ART = os.path.join(ROOT, 'art')
NAME = 'HOMUNCULUS'
OUT = os.path.join(ROOT, 'skin', NAME)
IMG = os.path.join(OUT, 'img')
DIST = os.path.join(ROOT, 'dist')
PREV = os.path.join(ROOT, 'previews')
FONT = 'C:/Windows/Fonts/bahnschrift.ttf'
K = 2.5                                  # source px per skin px
F = 3 / K                                 # skin-px sizes below were tuned at K = 3
PAD = 6

LIME = (200, 255, 60)
UV = (168, 84, 255)                      # ultraviolet accent
INK = (18, 22, 14)                       # engraved glyphs

# ---- head (face_*.webp coordinates) -----------------------------------------------
PILLS = [(445, 115, 525, 168), (534, 104, 616, 157), (630, 100, 714, 152), (728, 104, 810, 157), (818, 115, 897, 168)]
TRANSPORT = ['prev', 'play', 'pause', 'stop', 'next']
TOP_PILL = (569, 27, 773, 85)            # glass window on the crown: visualizer
SCREEN = (372, 196, 956, 548)            # cranium display glass
COVER = (503, 212, 823, 532)             # album art, centred in the screen
SEEK = (430, 566, 908, 588)              # thin slot under the screen
INFO = (489, 603, 850, 644)              # dark strip: title ticker + time
SOCKET = (1052, 456, 52)                 # temple socket: centre, knob radius
EARS = {'earl': (262, 532, 336, 682), 'earr': (996, 562, 1062, 664)}
JAW = {'min': (513, 995, 564, 1077), 'close': (779, 994, 827, 1077), 'menu': (608, 1078, 738, 1138)}
FACE = (370, 636, 972, 1100)             # the part that changes between expressions
EYEBOX = (398, 652, 944, 752)            # eyes and lids: the scripted eye frames cover this
GAZE = (10, 5)                           # iris shift per gaze step
NOSE = (622, 782, 722, 850)              # bridge of the nose: the easter-egg hotspot
EYES = [(456, 688, 569, 728), (793, 689, 883, 728)]   # sclera openings in face_sclera
EAR_Y, HEAD_L, HEAD_R, HEAD_TOP, HEAD_BOT = 600, 272, 1056, 27, 1147

# ---- arms (kit coordinates) ---------------------------------------------------------
EQP = (15, 167, 838, 820); EQP_CONN = 223                     # panel crop, connector centre y in the crop
EQS = (845, 102, 1413, 321); EQS_RING = 108                   # segment with its ring on the left
EQ_SLOTS = [117, 197.5, 255, 313, 370.5, 429, 487, 545.5, 603.5, 661.5]   # preamp + 10 bands
EQ_Y = (375, 646)
EQ_PILLS = {'eqon': (355, 218, 450, 276), 'eqauto': (464, 218, 557, 277)}
PLP = (1046, 11, 1768, 871); PLP_CONN = 195
PLS = (385, 92, 988, 320); PLS_MID = 121                     # segment with its ring on the right
PL_SCREEN = (1234, 84, 1638, 726)
PL_PILLS = {'pladd': (1266, 771, 1346, 820), 'plrem': (1363, 773, 1446, 822), 'plsel': (1465, 772, 1546, 821), 'plmisc': (1565, 767, 1642, 817)}
OVER, UNDER = 60, 280                    # ring over connector; segment hidden under the head

# ---- canvas placement -----------------------------------------------------------------
EQP_X = PAD
EQS_X = EQP_X + (EQP[2] - EQP[0]) - OVER
HX = EQS_X + (EQS[2] - EQS[0]) - UNDER - HEAD_L
HY = PAD - HEAD_TOP
PLS_X = HX + HEAD_R + UNDER - (PLS[2] - PLS[0])
PLP_X = PLS_X + (PLS[2] - PLS[0]) - OVER
EQP_Y = HY + EAR_Y - EQP_CONN
EQS_Y = HY + EAR_Y - EQS_RING
PLS_Y = HY + EAR_Y - PLS_MID
PLP_Y = HY + EAR_Y - PLP_CONN
SW = math.ceil((PLP_X + (PLP[2] - PLP[0]) + PAD) / K / 2) * 2      # skin size, even so the canvas is a whole number of px
SH = math.ceil((max(HY + HEAD_BOT, PLP_Y + PLP[3] - PLP[1]) + PAD) / K / 2) * 2
CW, CH = round(SW * K), round(SH * K)

LAYOUTS = {'normal': ('eq', 'pl'), 'head': (), 'eq': ('eq',), 'pl': ('pl',)}
# what each ear does in each layout: left ear folds the EQ arm, right ear the playlist arm
EAR_TO = {'normal': ('pl', 'eq'), 'head': ('eq', 'pl'), 'eq': ('head', 'normal'), 'pl': ('normal', 'head')}


def hc(b):
    """Head box -> canvas box."""
    return (b[0] + HX, b[1] + HY, b[2] + HX, b[3] + HY)


def eqc(b):
    return (b[0] - EQP[0] + EQP_X, b[1] - EQP[1] + EQP_Y, b[2] - EQP[0] + EQP_X, b[3] - EQP[1] + EQP_Y)


def plc(b):
    return (b[0] - PLP[0] + PLP_X, b[1] - PLP[1] + PLP_Y, b[2] - PLP[0] + PLP_X, b[3] - PLP[1] + PLP_Y)


def lg(b):
    """Canvas box -> skin box, grown outward to the 1/K grid."""
    return (int(b[0] // K), int(b[1] // K), int(-(-b[2] // K)), int(-(-b[3] // K)))


def load(name):
    return Image.open(os.path.join(ART, name + '.webp')).convert('RGBA')


def to_img(a):
    return Image.fromarray(a.clip(0, 255).astype(np.uint8), 'RGBA')


def down(im, hard=True, k=K, size=None, box=None):
    """Premultiplied downscale (of box, if given); hard alpha for region-mode windows."""
    a = np.asarray(im).astype(np.float32); al = a[..., 3:] / 255
    pm = Image.fromarray(np.dstack([a[..., :3] * al, al[..., 0] * 255]).astype(np.uint8), 'RGBA')
    w, h = size or (round(im.width / k), round(im.height / k))
    s = np.asarray(pm.resize((w, h), Image.LANCZOS, box=box)).astype(np.float32)
    al = s[..., 3:] / 255
    rgb = s[..., :3] / np.maximum(al, 1e-3)
    if hard:
        al = (al > 0.5).astype(np.float32)
    out = to_img(np.dstack([rgb, al[..., 0] * 255]))
    return out.filter(ImageFilter.UnsharpMask(1.0, 50, 2))


def font(size):
    return ImageFont.truetype(FONT, size)


# ---- faces ------------------------------------------------------------------------------
@__import__('functools').lru_cache(None)
def eye_mask():
    """Soft mask of the two eye openings, from the sclera-only face."""
    a = np.asarray(load('face_sclera')).astype(np.int32)
    rgb = a[..., :3]
    m = (rgb.min(2) > 140) & (rgb.max(2) - rgb.min(2) < 45)
    keep = np.zeros_like(m)
    for x0, y0, x1, y1 in EYES:
        keep[y0 - 6:y1 + 6, x0 - 6:x1 + 6] = True
    from scipy import ndimage as nd
    m = nd.binary_fill_holes(nd.binary_closing(m & keep, iterations=3))
    im = Image.fromarray((m * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(3)).filter(ImageFilter.GaussianBlur(1.2))
    return im


def iris_cell(row=0, col=0):
    sheet = load('irises')
    x0, y0 = [40, 388, 735, 1082][col], [37, 382, 732][row]
    return sheet.crop((x0, y0, x0 + 322, y0 + 322))


def face_play(gaze=(0, 0), row=0):
    """The awake face: sclera-only face with the green irises set into it."""
    base = load('face_sclera')
    mask = eye_mask()
    D = 58
    iris = iris_cell(row).resize((D, D), Image.LANCZOS)
    layer = Image.new('RGBA', base.size)
    for x0, y0, x1, y1 in EYES:
        cx, cy = (x0 + x1) / 2 + gaze[0], (y0 + y1) / 2 + 2 + gaze[1]
        layer.alpha_composite(iris, (int(cx - D / 2), int(cy - D / 2)))
    a = np.asarray(layer).astype(np.float32)
    a[..., 3] *= np.asarray(mask).astype(np.float32) / 255
    # the upper lid shades the top of the iris
    yy = np.arange(base.height)[:, None].astype(np.float32)
    y0 = min(e[1] for e in EYES); y1 = max(e[3] for e in EYES)
    t = np.clip((yy - y0) / (y1 - y0), 0, 1)
    shade = np.where((yy >= y0 - 4) & (yy <= y1 + 4), 0.55 + 0.45 * np.sqrt(t), 1).astype(np.float32)
    a[..., :3] *= shade[..., None]
    out = base.copy(); out.alpha_composite(to_img(a))
    return out


def tint_irises(im):
    """Recolour the grey-blue irises of a painted face to the skin's acid green."""
    a = np.asarray(im).astype(np.float32)
    rgb = a[..., :3]; lum = rgb.mean(2); sat = rgb.max(2) - rgb.min(2)
    m = np.zeros(lum.shape, bool)
    for x0, y0, x1, y1 in ((395, 655, 576, 747), (773, 654, 940, 747)):
        m[y0:y1, x0:x1] = True
    # iris pixels are grey-blue: blue at least level with green; skin and lids are lime (green >> blue)
    w = m & (sat < 50) & (lum > 30) & (lum < 170) & (rgb[..., 2] >= rgb[..., 1] - 6)
    w = np.asarray(Image.fromarray((w * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.8))).astype(np.float32) / 255
    g = (lum / 160)[..., None] * np.array([140, 200, 50], np.float32)
    a[..., :3] = rgb * (1 - 0.85 * w[..., None]) + g * 0.85 * w[..., None]
    return to_img(a)


FACES = {'play': lambda: face_play(), 'pause': lambda: tint_irises(load('face_paused')),
         'stop': lambda: load('face_dormant'), 'grin': lambda: load('face_grin')}


# ---- glyphs -------------------------------------------------------------------------------
def engrave(d, polys, dy=2):
    """Glyph pressed into chrome: light lower lip, dark body."""
    for p in polys:
        d.polygon([(x, y + dy) for x, y in p], fill=(235, 240, 230, 200))
    for p in polys:
        d.polygon(p, fill=INK + (255,))


def transport_glyph(n, cx, cy, s):
    tri = lambda x, d_: [(x, cy - s), (x, cy + s), (x + d_ * s * 1.5, cy)]
    bar = lambda x0, x1: [(x0, cy - s), (x1, cy - s), (x1, cy + s), (x0, cy + s)]
    return {'play': [tri(cx - s * .6, 1)],
            'pause': [bar(cx - s * .8, cx - s * .2), bar(cx + s * .2, cx + s * .8)],
            'stop': [[(cx - s * .8, cy - s * .8), (cx + s * .8, cy - s * .8), (cx + s * .8, cy + s * .8), (cx - s * .8, cy + s * .8)]],
            'next': [tri(cx - s * 1.0, 1), bar(cx + s * .55, cx + s * .9)],
            'prev': [tri(cx + s * 1.0, -1), bar(cx - s * .9, cx - s * .55)],
            'plus': [bar(cx - s * .22, cx + s * .22), [(cx - s, cy - s * .22), (cx + s, cy - s * .22), (cx + s, cy + s * .22), (cx - s, cy + s * .22)]],
            'minus': [[(cx - s, cy - s * .22), (cx + s, cy - s * .22), (cx + s, cy + s * .22), (cx - s, cy + s * .22)]],
            'check': [[(cx - s, cy), (cx - s * .6, cy - s * .4), (cx - s * .25, cy + s * .05), (cx + s * .65, cy - s * .9),
                       (cx + s, cy - s * .5), (cx - s * .25, cy + s * .9)]],
            'lines': [[(cx - s, y - s * .16), (cx + s, y - s * .16), (cx + s, y + s * .16), (cx - s, y + s * .16)] for y in (cy - s * .65, cy, cy + s * .65)],
            'eq': [[(x - s * .17, cy + s), (x - s * .17, cy + s - h), (x + s * .17, cy + s - h), (x + s * .17, cy + s)]
                   for x, h in ((cx - s * .7, s * 1.2), (cx, s * 2), (cx + s * .7, s * 1.5))],
            'auto': [tri(cx - s * .9, 1), tri(cx + s * .1, 1)]}[n]


def lamp(d, cx, cy, r, on):
    """A small ultraviolet indicator: dim when off, glowing when on."""
    if on:
        for i, a in ((3.2, 40), (2.2, 80), (1.5, 140)):
            d.ellipse((cx - r * i, cy - r * i, cx + r * i, cy + r * i), fill=UV + (a,))
        d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=(235, 210, 255, 255))
    else:
        d.ellipse((cx - r - 2, cy - r - 2, cx + r + 2, cy + r + 2), fill=(10, 8, 14, 255))
        d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=(70, 40, 110, 255))


def knob(angle=0.0, R=None):
    R = R or SOCKET[2]
    k = load('parts_controls').crop((64, 29, 600, 566))
    k = k.rotate(-angle, Image.BICUBIC)
    return k.resize((2 * R, 2 * R), Image.LANCZOS)


# ---- composition -------------------------------------------------------------------------------
def compose(arms, face, lit=()):
    """The full canvas for one layout, at source scale."""
    c = Image.new('RGBA', (CW, CH))
    if 'eq' in arms:
        c.alpha_composite(load('arm_eq_kit').crop(EQP), (EQP_X, EQP_Y))
        c.alpha_composite(load('arm_eq_kit').crop(EQS), (EQS_X, EQS_Y))
    if 'pl' in arms:
        c.alpha_composite(load('arm_playlist_kit').crop(PLP), (PLP_X, PLP_Y))
        c.alpha_composite(load('arm_playlist_kit').crop(PLS), (PLS_X, PLS_Y))
    c.alpha_composite(face, (HX, HY))
    # the knob is an animated layer turned by the script; the plate keeps the empty socket
    ov = Image.new('RGBA', c.size)              # glyphs and lamps blend over the plate, never punch through it
    d = ImageDraw.Draw(ov)
    for n, b in zip(TRANSPORT, PILLS):
        x0, y0, x1, y1 = hc(b)
        engrave(d, transport_glyph(n, (x0 + x1) / 2, (y0 + y1) / 2 - 1, 10))
    # ear lamps: lit while that arm is out
    for n, side in (('earl', 'eq'), ('earr', 'pl')):
        x0, y0, x1, y1 = hc(EARS[n])
        lamp(d, (x0 + x1) / 2, (y0 + y1) / 2, 9, side in arms)
    # jaw: minimise, close; chin: menu (faint ultraviolet marks)
    g = UV + (230,)
    x0, y0, x1, y1 = hc(JAW['min']); cx_, cy_ = (x0 + x1) / 2, (y0 + y1) / 2
    d.line((cx_ - 8, cy_, cx_ + 8, cy_), fill=g, width=5)
    x0, y0, x1, y1 = hc(JAW['close']); cx_, cy_ = (x0 + x1) / 2, (y0 + y1) / 2
    d.line((cx_ - 7, cy_ - 7, cx_ + 7, cy_ + 7), fill=g, width=5); d.line((cx_ - 7, cy_ + 7, cx_ + 7, cy_ - 7), fill=g, width=5)
    if 'eq' in arms:
        for n, b in EQ_PILLS.items():
            x0, y0, x1, y1 = eqc(b)
            engrave(d, transport_glyph('eq' if n == 'eqon' else 'auto', (x0 + x1) / 2, (y0 + y1) / 2 - 1, 11))
    if 'pl' in arms:
        for (n, b), gl in zip(PL_PILLS.items(), ('plus', 'minus', 'check', 'lines')):
            x0, y0, x1, y1 = plc(b)
            engrave(d, transport_glyph(gl, (x0 + x1) / 2, (y0 + y1) / 2 - 1, 10))
    c.alpha_composite(ov)
    return c


def state(im, kind):
    """Button states from a crop of the body."""
    if kind == 'hover':
        im = ImageEnhance.Brightness(im).enhance(1.18)
        return glow(im, 0.22)
    if kind == 'down':
        return ImageEnhance.Brightness(im).enhance(0.68)
    if kind == 'on':
        return glow(im, 0.5)
    if kind == 'ondown':
        return ImageEnhance.Brightness(glow(im, 0.5)).enhance(0.75)
    return im


def glow(im, amt):
    """Wash a sprite in ultraviolet light (screen blend), keeping its alpha."""
    a = np.asarray(im).astype(np.float32)
    uv = np.array(UV, np.float32)
    a[..., :3] = 255 - (255 - a[..., :3]) * (255 - uv * amt) / 255
    return to_img(a)


def cover_overlay(w, h):
    """CRT glass over the album art: scanlines, corner shading and the painted glare."""
    s = 4
    im = Image.new('RGBA', (w * s, h * s)); d = ImageDraw.Draw(im)
    for y in range(0, h * s, 2 * s):
        d.rectangle((0, y + s, w * s, y + 2 * s - 1), fill=(0, 0, 0, 46))
    a = np.asarray(im).astype(np.float32)
    yy, xx = np.mgrid[0:h * s, 0:w * s].astype(np.float32)
    r = np.sqrt(((xx / (w * s) - .5) * 2) ** 2 + ((yy / (h * s) - .5) * 2) ** 2)
    vig = np.clip((r - 0.95) / 0.5, 0, 1) * 150
    a[..., 3] = np.maximum(a[..., 3], vig)
    g = np.exp(-(((yy / (h * s)) - 0.08) / 0.05) ** 2) * np.exp(-(((xx / (w * s)) - .5) / 0.28) ** 4)
    a[..., :3] = np.where(g[..., None] > 0.05, 255, a[..., :3])
    a[..., 3] = np.maximum(a[..., 3], g * 70)
    return to_img(a).resize((w, h), Image.LANCZOS)


def no_signal(w, h):
    rng = np.random.default_rng(3)
    n = rng.integers(0, 60, (h, w)).astype(np.float32)
    a = np.dstack([n * .5, n * .9 + 6, n * .3 + 4, np.full((h, w), 255.0)])
    im = to_img(a); d = ImageDraw.Draw(im)
    f = font(max(9, w // 9))
    d.text((w / 2 + 1, h / 2 + 1), 'NO SIGNAL', font=f, anchor='mm', fill=(0, 0, 0, 255))
    d.text((w / 2, h / 2), 'NO SIGNAL', font=f, anchor='mm', fill=UV + (255,))
    for y in range(0, h, 2):
        d.line((0, y, w, y), fill=(0, 0, 0, 70))
    return im


def head_crop(face, lbox, m=4):
    """Skin-px box of a head image, scaled with a margin so the edges match the body."""
    x0, y0, x1, y1 = [(v - m) * K for v in lbox[:2]] + [(v + m) * K for v in lbox[2:]]
    s = down(face, hard=False, size=(lbox[2] - lbox[0] + 2 * m, lbox[3] - lbox[1] + 2 * m), box=(x0 - HX, y0 - HY, x1 - HX, y1 - HY))
    return s.crop((m, m, s.width - m, s.height - m))


def filmstrip(frames):
    w, h = frames[0].size
    s = Image.new('RGBA', (w, h * len(frames)))
    for i, f in enumerate(frames):
        s.alpha_composite(f, (0, i * h))
    return s


def crt_frames(w, h, n=8):
    """Channel change over the album art: static, collapse to a line, then the picture opens."""
    rng = np.random.default_rng(7)
    out = []
    for i in range(n):
        noise = rng.integers(0, 255, (h, w)).astype(np.float32)
        a = np.dstack([noise * .55, noise * .9, noise * .4, np.full((h, w), 255.0)])
        if i == 0:
            pass
        else:
            t = (i - 1) / (n - 2)                      # 0 .. 1
            half = t * h / 2
            yy = np.abs(np.arange(h) - h / 2)[:, None] * np.ones((1, w))
            a[..., :3] *= 0.25
            a[..., 3] = np.where(yy < half, 0, 255 - 120 * t)
            edge = np.abs(yy - half) < 1.2
            a[edge] = [214, 180, 255, 255]
        im = to_img(a); d = ImageDraw.Draw(im)
        for y in range(0, h, 2):
            d.line((0, y, w, y), fill=(0, 0, 0, 60))
        out.append(im)
    return out


def main():
    for p in (IMG, DIST, PREV):
        os.makedirs(p, exist_ok=True)
    for f in os.listdir(IMG):
        os.remove(os.path.join(IMG, f))
    save = lambda im, n: im.save(os.path.join(IMG, n + '.png'))
    faces = {k: f() for k, f in FACES.items()}
    W, H = SW, SH
    R = {}                                  # control boxes, skin px
    for n, b in zip(TRANSPORT, PILLS):
        R[n] = lg(hc(b))
    for n, b in list(EARS.items()) + list(JAW.items()):
        R[n] = lg(hc(b))
    for n, b in EQ_PILLS.items():
        R[n] = lg(eqc(b))
    for n, b in PL_PILLS.items():
        R[n] = lg(plc(b))
    bodies = {}
    for lay, arms in LAYOUTS.items():
        full = compose(arms, faces['play'])
        B = down(full); bodies[lay] = B
        save(B, f'body.{lay}')
        soft = down(full, hard=False)
        for n in R:
            if n in EQ_PILLS and 'eq' not in arms or n in PL_PILLS and 'pl' not in arms:
                continue
            crop = soft.crop(R[n])
            if n in ('earl', 'earr'):
                save(crop, f'{n}.{lay}.normal')
                for k in ('hover', 'down'):
                    save(state(crop, k), f'{n}.{lay}.{k}')
                continue
            if lay != 'normal':
                continue
            for k in ('normal', 'hover', 'down'):
                save(state(crop, k), f'{n}.{k}')
            if n in EQ_PILLS:
                save(state(crop, 'on'), f'{n}.on'); save(state(crop, 'ondown'), f'{n}.ondown')
    # expressions: the face region of the composed head, per play state
    fb = lg(hc(FACE)); R['face'] = fb
    for k, f in faces.items():
        save(down(compose((), f), hard=False).crop(fb), f'face.{k}')
    # sliders
    vt = load('parts_controls').crop((708, 75, 922, 507))
    tw = round(26 / K)
    save(down(vt, hard=False, size=(tw, round(vt.height * tw / vt.width))), 'thumb.eq')
    save(glow(Image.open(os.path.join(IMG, 'thumb.eq.png')).convert('RGBA'), 0.45), 'thumb.eq.hi')
    hp = load('parts_controls').crop((1027, 207, 1646, 397))
    sh = round((SEEK[3] - SEEK[1]) / K) + 2
    save(down(hp, hard=False, size=(round(sh * 2.2), sh)), 'thumb.seek')
    save(glow(Image.open(os.path.join(IMG, 'thumb.seek.png')).convert('RGBA'), 0.45), 'thumb.seek.hi')
    kx, ky, kr = SOCKET
    kb = lg(hc((kx - kr, ky - kr, kx + kr, ky + kr))); R['vol'] = kb
    Image.new('RGBA', (kb[2] - kb[0], 3)).save(os.path.join(IMG, 'thumb.none.png'))
    # knob filmstrip for the scripted rotary volume: 33 frames, -135..+135 degrees
    n = 33; kw = kb[2] - kb[0]
    strip = Image.new('RGBA', (kw, kw * n))
    for i in range(n):
        strip.alpha_composite(down(knob(-135 + 270 * i / (n - 1)), hard=False, size=(kw, kw)), (0, i * kw))
    save(strip, 'knob.strip')
    cb = lg(hc(COVER)); R['cover'] = cb
    save(cover_overlay(cb[2] - cb[0], cb[3] - cb[1]), 'cover.glass')
    save(no_signal(cb[2] - cb[0], cb[3] - cb[1]), 'cover.none')
    # eyes for the script: 5x3 gaze positions x 3 pupil sizes, then half-closed and closed (blinks)
    eb = lg(hc(EYEBOX)); R['eyes'] = eb
    frames = [head_crop(face_play((gx * GAZE[0], gy * GAZE[1]), row=pupil), eb)
              for pupil in range(3) for gy in (-1, 0, 1) for gx in (-2, -1, 0, 1, 2)]
    frames += [head_crop(faces['pause'], eb), head_crop(faces['stop'], eb)]
    save(filmstrip(frames), 'eyes.strip')
    nb = lg(hc(NOSE)); R['nose'] = nb
    save(head_crop(faces['play'], nb), 'nose')
    save(filmstrip(crt_frames(cb[2] - cb[0], cb[3] - cb[1])), 'crt.strip')
    os.makedirs(os.path.join(OUT, 'scripts'), exist_ok=True)
    import brain
    open(os.path.join(OUT, 'scripts', 'homunculus.maki'), 'wb').write(brain.build(len(frames)))
    write_xml(R, (W, H))
    mirror_winamp_modern()
    package()
    preview(bodies)


# ---- cursors ------------------------------------------------------------------------------------
CURSORS = {'cur.normal': (2, 2), 'cur.press': (2, 2), 'cur.move': (16, 16), 'cur.seek': (16, 16),
           'cur.vslide': (16, 16), 'cur.close': (16, 16), 'cur.text': (16, 16)}


def make_cursors():
    """32x32 cursors in chrome, acid green and ultraviolet, drawn at 4x."""
    d4 = os.path.join(OUT, 'cursors'); os.makedirs(d4, exist_ok=True)
    s = 4; CHR = (214, 218, 222, 255); DARK = (12, 14, 10, 255); G = LIME + (255,); V = UV + (255,); HI = (255, 255, 255, 255)
    canvas = lambda: Image.new('RGBA', (32 * s, 32 * s))
    P = lambda pts: [(x * s, y * s) for x, y in pts]

    def arrow(d, fill, gem):
        pts = [(2, 2), (2, 24), (8, 19), (12, 28), (16, 26), (12, 17.5), (20, 17.5)]
        d.polygon(P(pts), fill=DARK)
        inner = [(4, 6.5), (4, 19.5), (8.4, 15.8), (12.6, 24.6), (13.8, 24), (9.8, 15.6), (15.2, 15.6)]
        d.polygon(P(inner), fill=fill)
        d.line(P([(4, 6.5), (4, 19.5)]), fill=HI, width=s)
        d.ellipse(P([(4.6, 11.2), (8.0, 14.6)]), fill=gem, outline=DARK, width=s // 2)

    def dbl(d, horiz):
        L = 13
        a = [(16 - L, 16), (16 - L + 6, 10), (16 - L + 6, 14), (16 + L - 6, 14), (16 + L - 6, 10), (16 + L, 16),
             (16 + L - 6, 22), (16 + L - 6, 18), (16 - L + 6, 18), (16 - L + 6, 22)]
        if not horiz:
            a = [(y, x) for x, y in a]
        d.polygon(P(a), fill=CHR, outline=DARK, width=s)
        d.ellipse(P([(13.5, 13.5), (18.5, 18.5)]), fill=G, outline=DARK, width=s // 2)

    out = {}
    im = canvas(); arrow(ImageDraw.Draw(im), G, V); out['cur.normal'] = im
    im = canvas(); arrow(ImageDraw.Draw(im), V, G); out['cur.press'] = im
    im = canvas(); d = ImageDraw.Draw(im); dbl(d, True); dbl(d, False); out['cur.move'] = im
    im = canvas(); dbl(ImageDraw.Draw(im), True); out['cur.seek'] = im
    im = canvas(); dbl(ImageDraw.Draw(im), False); out['cur.vslide'] = im
    im = canvas(); d = ImageDraw.Draw(im)
    for w_, c in ((9 * s, DARK), (5 * s, V)):
        d.line(P([(7, 7), (25, 25)]), fill=c, width=w_); d.line(P([(7, 25), (25, 7)]), fill=c, width=w_)
    d.ellipse(P([(13.5, 13.5), (18.5, 18.5)]), fill=G, outline=DARK, width=s // 2); out['cur.close'] = im
    im = canvas(); d = ImageDraw.Draw(im)
    for w_, c in ((5 * s, DARK), (2 * s, G)):
        d.line(P([(16, 5), (16, 27)]), fill=c, width=w_); d.line(P([(11, 5), (21, 5)]), fill=c, width=w_); d.line(P([(11, 27), (21, 27)]), fill=c, width=w_)
    out['cur.text'] = im
    lines = []
    for cid, im in out.items():
        f = cid.split('.')[1] + '.png'
        im.resize((32, 32), Image.LANCZOS).save(os.path.join(d4, f))
        hx, hy = CURSORS[cid]
        lines.append(f'  <cursor id="{cid}" bitmap="cursors/{f}" hotspot_x="{hx}" hotspot_y="{hy}"/>')
    sheet = Image.new('RGBA', (40 * len(out) - 8, 32))
    for i, im in enumerate(out.values()):
        sheet.alpha_composite(im.resize((32, 32), Image.LANCZOS), (i * 40, 0))
    sheet.save(os.path.join(PREV, 'cursors.png'))
    return lines


def with_cursor(line):
    if 'cursor=' in line or not line.strip().startswith('<') or line.strip().startswith('<script'):
        return line
    tag = line.split()[0][1:]
    if tag in ('layer', 'status', 'animatedlayer'):
        c = 'cur.move'
    elif tag == 'slider':
        c = 'cur.vslide' if 'vertical' in line else 'cur.seek'
    elif tag in ('text', 'vis', 'AlbumArt', 'windowholder'):
        c = 'cur.normal'
    elif 'CLOSE' in line:
        c = 'cur.close'
    else:
        c = 'cur.press'
    return re.sub(r'\s*/>\s*$', f' cursor="{c}"/>', line)


# ---- XML ----------------------------------------------------------------------------------------
def write_xml(R, size):
    W, H = size
    bm = [f'  <bitmap id="hom.{f[:-4]}" file="img/{f}"/>' for f in sorted(os.listdir(IMG))]
    bm += make_cursors()
    bm += ['  <color id="hom.lime" value="206,255,84"/>', '  <color id="hom.uv" value="214,180,255"/>']
    tips = {'prev': 'Previous', 'play': 'Play', 'pause': 'Pause', 'stop': 'Stop', 'next': 'Next', 'menu': 'Main menu',
            'min': 'Minimize', 'close': 'Close', 'eqon': 'Equalizer on/off', 'eqauto': 'Auto-load EQ presets',
            'pladd': 'Add files', 'plrem': 'Remove', 'plsel': 'Select', 'plmisc': 'Playlist options'}
    act = {'prev': 'PREV', 'play': 'PLAY', 'pause': 'PAUSE', 'stop': 'STOP', 'next': 'NEXT', 'menu': 'SYSMENU',
           'min': 'MINIMIZE', 'close': 'CLOSE', 'pladd': 'PE_Add', 'plrem': 'PE_Rem', 'plsel': 'PE_Sel', 'plmisc': 'PE_Misc'}

    def btn(n, extra=''):
        x, y = R[n][0], R[n][1]
        return (f'    <button id="{n}" action="{act[n]}" x="{x}" y="{y}" image="hom.{n}.normal" hoverImage="hom.{n}.hover" '
                f'downImage="hom.{n}.down" tooltip="{tips[n]}"{extra}/>')

    layouts = []
    for lay, arms in LAYOUTS.items():
        L = [f'    <layer id="body" x="0" y="0" image="hom.body.{lay}" move="1" regionop="1" sysregion="1"/>']
        x0, y0, x1, y1 = R['cover']
        L.append(f'    <AlbumArt id="cover" x="{x0}" y="{y0}" w="{x1 - x0}" h="{y1 - y0}" move="1" notfoundImage="hom.cover.none"/>')
        L.append(f'    <layer id="glass" x="{x0}" y="{y0}" image="hom.cover.glass" ghost="1"/>')
        fx0, fy0, fx1, fy1 = R['face']
        L.append(f'    <status id="face" x="{fx0}" y="{fy0}" w="{fx1 - fx0}" h="{fy1 - fy0}" playBitmap="hom.face.play" '
                 f'pauseBitmap="hom.face.pause" stopBitmap="hom.face.stop" ghost="1"/>')
        x0, y0, x1, y1 = R['eyes']
        L.append(f'    <animatedlayer id="eyes" x="{x0}" y="{y0}" w="{x1 - x0}" h="{y1 - y0}" image="hom.eyes.strip" '
                 f'frameheight="{y1 - y0}" autoplay="0" autoreplay="0" ghost="1" visible="0"/>')
        x0, y0, x1, y1 = R['nose']
        L.append(f'    <layer id="nose" x="{x0}" y="{y0}" image="hom.nose"/>')
        L.append(f'    <layer id="grin" x="{fx0}" y="{fy0}" image="hom.face.grin" ghost="1" visible="0"/>')
        x0, y0, x1, y1 = R['cover']
        L.append(f'    <animatedlayer id="crt" x="{x0}" y="{y0}" w="{x1 - x0}" h="{y1 - y0}" image="hom.crt.strip" '
                 f'frameheight="{y1 - y0}" autoplay="0" autoreplay="0" ghost="1" visible="0"/>')
        x0, y0, x1, y1 = R['vol']
        L.append(f'    <animatedlayer id="knob" x="{x0}" y="{y0}" w="{x1 - x0}" h="{y1 - y0}" image="hom.knob.strip" '
                 f'frameheight="{y1 - y0}" autoplay="0" autoreplay="0" ghost="1"/>')
        x0, y0, x1, y1 = lg(hc(TOP_PILL))
        bands = ['214,180,255', '200,160,255', '184,140,255', '168,120,250', '150,110,240', '140,130,220', '150,170,190', '165,200,150',
                 '180,225,110', '195,240,80', '206,255,64', '206,255,64', '206,255,64', '206,255,64', '206,255,64', '206,255,64']
        L.append(f'    <vis id="vis" x="{x0 + round(6 * F)}" y="{y0 + round(4 * F)}" w="{x1 - x0 - round(12 * F)}" h="{y1 - y0 - round(8 * F)}" mode="1" '
                 + ' '.join(f'colorband{i + 1}="{c}"' for i, c in enumerate(bands)) +
                 ' colorbandpeak="255,255,255" colorosc1="214,180,255" tooltip="Visualization (click to change)"/>')
        x0, y0, x1, y1 = lg(hc(INFO))
        L.append(f'    <text id="title" display="songname" ticker="1" x="{x0 + round(5 * F)}" y="{y0 + 1}" w="{x1 - x0 - round(46 * F)}" h="{y1 - y0 - 2}" '
                 f'font="Bahnschrift" fontsize="{round(11 * F)}" color="hom.lime" align="left" valign="center"/>')
        L.append(f'    <text id="time" display="time" x="{x1 - round(40 * F)}" y="{y0 + 1}" w="{round(35 * F)}" h="{y1 - y0 - 2}" font="Bahnschrift" '
                 f'fontsize="{round(11 * F)}" bold="1" color="hom.uv" align="right" valign="center" timeroffstyle="2" tooltip="Click for remaining time"/>')
        th = Image.open(os.path.join(IMG, 'thumb.seek.png')).size[1]
        x0, y0, x1, y1 = lg(hc(SEEK)); cy = (y0 + y1) // 2
        L.append(f'    <slider id="seek" action="SEEK" x="{x0}" y="{cy - th // 2}" w="{x1 - x0}" h="{th}" thumb="hom.thumb.seek" '
                 f'downThumb="hom.thumb.seek.hi" hoverThumb="hom.thumb.seek.hi" tooltip="Seek"/>')
        x0, y0, x1, y1 = R['vol']
        L.append(f'    <slider id="vol" action="VOLUME" x="{x0}" y="{y0}" w="{x1 - x0}" h="{y1 - y0}" orientation="vertical" '
                 f'thumb="hom.thumb.none" tooltip="Volume (drag up or down)"/>')
        for n in TRANSPORT + ['menu', 'min', 'close']:
            L.append(btn(n))
        for i, n in enumerate(('earl', 'earr')):
            x, y = R[n][0], R[n][1]
            to = EAR_TO[lay][i]
            tip = ('Fold the equalizer arm' if 'eq' in arms else 'Unfold the equalizer arm') if i == 0 else \
                  ('Fold the playlist arm' if 'pl' in arms else 'Unfold the playlist arm')
            L.append(f'    <button id="{n}" action="SWITCH" param="{to}" x="{x}" y="{y}" image="hom.{n}.{lay}.normal" '
                     f'hoverImage="hom.{n}.{lay}.hover" downImage="hom.{n}.{lay}.down" tooltip="{tip}"/>')
        if 'eq' in arms:
            tw, th = Image.open(os.path.join(IMG, 'thumb.eq.png')).size
            ys = lg(eqc((0, EQ_Y[0], 0, EQ_Y[1])))
            for i, sx in enumerate(EQ_SLOTS):
                cx = round((sx - EQP[0] + EQP_X) / K)
                param = 'preamp' if i == 0 else str(i)
                tip = 'Preamp' if i == 0 else f'EQ band {i}'
                L.append(f'    <slider id="eq{i}" action="EQ_BAND" param="{param}" x="{cx - tw // 2}" y="{ys[1]}" w="{tw}" '
                         f'h="{ys[3] - ys[1]}" orientation="vertical" thumb="hom.thumb.eq" downThumb="hom.thumb.eq.hi" '
                         f'hoverThumb="hom.thumb.eq.hi" tooltip="{tip}"/>')
            x, y = R['eqon'][:2]
            L.append(f'    <togglebutton id="eqon" action="EQ_TOGGLE" x="{x}" y="{y}" image="hom.eqon.normal" hoverImage="hom.eqon.hover" '
                     f'downImage="hom.eqon.down" activeImage="hom.eqon.on" tooltip="{tips["eqon"]}"/>')
            x, y = R['eqauto'][:2]
            L.append(f'    <togglebutton id="eqauto" action="EQ_AUTO" x="{x}" y="{y}" image="hom.eqauto.normal" hoverImage="hom.eqauto.hover" '
                     f'downImage="hom.eqauto.down" activeImage="hom.eqauto.on" tooltip="{tips["eqauto"]}"/>')
        if 'pl' in arms:
            x0, y0, x1, y1 = lg(plc(PL_SCREEN))
            L.append(f'    <windowholder id="plholder" x="{x0 + 1}" y="{y0 + 1}" w="{x1 - x0 - 2}" h="{y1 - y0 - 2}" autofocus="0" wantfocus="0" '
                     f'autoclose="1" autoopen="1" autoavailable="1" visible="1" hold="guid:{{45f3f7c1-a6f3-4ee6-a15e-125e92fc3f8d}}"/>')
            for n in PL_PILLS:
                L.append(btn(n))
        L.append('    <script id="brain" file="scripts/homunculus.maki"/>')
        L = [with_cursor(l) for l in L]
        layouts.append(f'  <layout id="{lay}" w="{W}" h="{H}" minimum_w="{W}" minimum_h="{H}" maximum_w="{W}" maximum_h="{H}">\n'
                       + '\n'.join(L) + '\n  </layout>\n')
    wm = 'wm'
    inc = ['xml/system-colors.xml', 'xml/player-elements.xml', 'standardframe/standardframe.xml', 'titlebar/titlebar.xml', None,
           'xml/pledit.xml', 'xml/ml.xml', 'xml/vis.xml', 'xml/video.xml', 'xml/albumart.xml', 'xml/notifier.xml',
           'about/about.xml', 'xml/tooltips.xml']
    skin = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n<WasabiXML version="1.35">\n  <skininfo>\n'
            f'    <version>1.0</version>\n    <name>{NAME}</name>\n'
            '    <comment>A synthetic head in acid green, chrome and translucent plastic. Its arms hold the equalizer and the playlist.</comment>\n'
            '    <author>cubert3</author>\n  </skininfo>\n\n' +
            '\n'.join(f'  <include file="{"player.xml" if i is None else wm + "/" + i}"/>' for i in inc) + '\n</WasabiXML>\n')
    player = ('<elements>\n' + '\n'.join(bm) + '\n</elements>\n\n'
              '<container id="main" name="Player Window" default_x="40" default_y="40" default_visible="1">\n'
              + ''.join(layouts) + '</container>\n')
    open(os.path.join(OUT, 'skin.xml'), 'w', encoding='utf-8').write(skin)
    open(os.path.join(OUT, 'player.xml'), 'w', encoding='utf-8').write(player)


# ---- standard windows: WACUP's Winamp Modern, recoloured ----------------------------------------
WM_SRC = r'C:\Program Files (x86)\WACUP\Skins\Winamp Modern'
RAMP = [(0.0, (5, 6, 5)), (0.30, (18, 26, 12)), (0.55, (52, 78, 20)), (0.75, (128, 176, 36)), (0.9, (198, 240, 84)), (1.0, (240, 255, 210))]
LIST_COLOURS = {
    'wasabi.list.background': '8,10,8', 'wasabi.list.background.alternate': '14,18,12',
    'wasabi.list.text': '190,236,80', 'wasabi.list.text.alternate': '190,236,80',
    'wasabi.list.text.selected': '240,230,255', 'wasabi.list.text.selected.background': '70,36,120',
    'studio.list.item.selected': '70,36,120', 'studio.list.item.focused': '70,36,120',
    'wasabi.list.text.current': '214,180,255', 'wasabi.list.text.selected.inactive': '220,210,240',
    'wasabi.list.text.selected.background.inactive': '40,26,64', 'wasabi.list.column.background': '18,22,16',
    'wasabi.list.column.text': '200,245,90', 'wasabi.list.column.frame.top': '100,140,40',
    'wasabi.list.column.frame.middle': '40,56,20', 'wasabi.list.column.frame.bottom': '0,0,0',
    'wasabi.list.column.empty': '12,14,10', 'wasabi.window.background': '14,18,12', 'wasabi.window.text': '200,245,90',
    'wasabi.border.sunken': '60,80,30', 'wasabi.scrollbar.foreground': '70,36,120', 'wasabi.scrollbar.background': '5,6,5',
    'wasabi.button.text': '12,16,8', 'wasabi.button.hiliteText': '40,20,70', 'wasabi.button.dimmedText': '90,110,70',
    'font.display': '206,255,84', 'font.display.songticker': '206,255,84', 'font.display.songtickershade': '206,255,84',
    'titlebar.text.color': '206,255,84',
}


def recolour(src, dst, invert=False):
    im = Image.open(src).convert('RGBA')
    a = np.asarray(im).astype(np.float32)
    lum = (0.299 * a[..., 0] + 0.587 * a[..., 1] + 0.114 * a[..., 2]) / 255.0
    if invert:
        lum = 0.55 + 0.4 * (1 - lum)
    xs = [r[0] for r in RAMP]
    out = np.dstack([np.interp(lum, xs, [r[1][c] for r in RAMP]) for c in range(3)] + [a[..., 3]])
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    im = Image.fromarray(out.clip(0, 255).astype(np.uint8), 'RGBA')
    (im.convert('RGB') if dst.lower().endswith('.jpg') else im).save(dst)


def mirror_winamp_modern():
    """Copy the standard-window XML of WACUP's bundled Winamp Modern into wm/ with recoloured
    images. Generated locally from the install; not committed (see .gitignore)."""
    dst_root = os.path.join(OUT, 'wm')
    n_img = 0
    for dp, _, fs in os.walk(WM_SRC):
        rel = os.path.relpath(dp, WM_SRC)
        for f in fs:
            src = os.path.join(dp, f); dst = os.path.join(dst_root, rel, f)
            ext = f.lower().rsplit('.', 1)[-1]
            if ext in ('png', 'jpg'):
                recolour(src, dst, invert=os.path.normcase(rel).endswith(os.path.normcase(os.path.join('window', 'menu'))))
                n_img += 1
            elif ext == 'xml' and rel != '.':
                txt = open(src, encoding='utf-8', errors='replace').read()
                txt = re.sub(r'(file|image)="\.\./Winamp Modern/(?!scripts)', rf'\1="../{NAME}/wm/', txt)
                if f.lower() == 'system-colors.xml':
                    for cid, val in LIST_COLOURS.items():
                        txt = re.sub(r'(<color id="%s" value=")[^"]*"' % re.escape(cid), r'\g<1>%s"' % val, txt)
                txt = re.sub(r'<(?:button|togglebutton|layer)\b[^>]*>', _wm_cursor, txt, flags=re.S)
                os.makedirs(os.path.dirname(dst), exist_ok=True)
                open(dst, 'w', encoding='utf-8').write(txt)
    print(f'mirrored Winamp Modern frames: {n_img} images recoloured')


def _wm_cursor(m):
    b = m.group(0)
    if 'cursor=' in b:
        return b
    if b.startswith('<layer'):
        if 'move="1"' not in b:
            return b
        c = 'cur.move'
    else:
        c = 'cur.close' if 'action="CLOSE"' in b else 'cur.press'
    return re.sub(r'\s*/>$', f' cursor="{c}"/>', b) if b.endswith('/>') else b[:-1] + f' cursor="{c}">'


def package():
    path = os.path.join(DIST, NAME + '.wal')
    with zipfile.ZipFile(path, 'w', zipfile.ZIP_DEFLATED) as z:
        for dp, _, fs in os.walk(OUT):
            for f in fs:
                full = os.path.join(dp, f)
                z.write(full, os.path.relpath(full, OUT))
    print(f'packaged {path} ({os.path.getsize(path) // 1024} KB)')


def preview(bodies):
    B = bodies['normal']; W, H = B.size
    g = np.linspace(0, 1, H)[:, None, None]
    sky = (np.array([24, 20, 38]) * (1 - g) + np.array([70, 60, 96]) * g) * np.ones((H, W, 1))
    bg = Image.fromarray(sky.astype(np.uint8)).convert('RGBA')
    for lay, b in bodies.items():
        comp = Image.alpha_composite(bg, b)
        comp.save(os.path.join(PREV, f'player_{lay}_1x.png'))
    comp = Image.alpha_composite(bg, B)
    comp.resize((W * 2, H * 2), Image.NEAREST).save(os.path.join(PREV, 'player_2x.png'))
    faces = [Image.open(os.path.join(IMG, f'face.{k}.png')) for k in ('play', 'pause', 'stop', 'grin')]
    fw, fh = faces[0].size
    sheet = Image.new('RGBA', (fw * 4 + 24, fh), (24, 20, 38, 255))
    for i, f in enumerate(faces):
        sheet.alpha_composite(f, (i * (fw + 8), 0))
    sheet.resize((sheet.width * 2, sheet.height * 2), Image.NEAREST).save(os.path.join(PREV, 'faces_2x.png'))


if __name__ == '__main__':
    main()
