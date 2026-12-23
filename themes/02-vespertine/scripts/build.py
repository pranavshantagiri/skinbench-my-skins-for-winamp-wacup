"""Build VESPERTINE, a freeform Winamp 5 / WACUP modern skin, from painted art.

    python scripts/build.py

Source art (art/player_src.png, art/frame_src.png) is painted on flat green.
The build keys out the green, cleans the painted slider knobs and the display
out of the plate, cuts every control's states from it, scales by 1/K and writes
skin/VESPERTINE/ (skin.xml, player.xml, img/) plus dist/VESPERTINE.wal.
Coordinates below are in source-art pixels.
"""
import os, sys, zipfile
import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
NAME = 'VESPERTINE'
OUT = os.path.join(ROOT, 'skin', NAME)
IMG = os.path.join(OUT, 'img')
DIST = os.path.join(ROOT, 'dist')
PREV = os.path.join(ROOT, 'previews')
FONT = 'C:/Windows/Fonts/georgiab.ttf'
K = 3                                   # source px per skin px
GOLD = (226, 190, 118)
LIT = (255, 96, 64)

# ---- control geometry, source px ------------------------------------------------
EQ_X = [250, 283, 316, 349, 382, 415, 448, 481, 514, 546]   # ten band grooves
EQ_Y = (407, 575)
VOL_X, VOL_Y = 1270, (400, 575)
SEEK = (705, 652, 1070, 682)
DISPLAY = (704, 522, 1073, 615)
VIS = (785, 270, 1005, 414)                                  # inside the orb
GEMS = [730, 810, 890, 969, 1049]; GEM_Y, GEM_R = 732, 34
TRANSPORT = ['prev', 'play', 'pause', 'stop', 'next']
TOGGLES = {'pl': (1330, 412), 'ml': (1440, 412), 'shuf': (1330, 470), 'rep': (1440, 470), 'eject': (1330, 528), 'eq': (1440, 528)}
TOG_W, TOG_H = 90, 42
TOG_LABEL = {'pl': 'LIST', 'ml': 'LIB', 'shuf': 'SHUF', 'rep': 'REP', 'eject': 'EJECT', 'eq': 'EQ'}
WIN = {'menu': (887, 88, 16), 'min': (385, 374, 15), 'close': (1390, 372, 15), 'shade': (385, 608, 15)}   # gem centre, radius
SHADE_BOX = (600, 636, 1182, 780)               # the transport deck, which becomes the shaded bar
SHADE_GEMS = {'restore': (645, 750, 12), 'sclose': (1137, 750, 12)}
TRACK = (708, 660, 1066, 680)                    # seek groove interior; in shade it holds the ticker


def key_green(path):
    a = np.asarray(Image.open(path).convert('RGB')).astype(np.float32)
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    k = g - np.maximum(r, b)
    alpha = np.clip((190 - k) / 110, 0, 1)
    a[..., 1] = np.minimum(g, np.maximum(r, b) + 6)           # despill
    return np.dstack([a, alpha * 255]).astype(np.float32)


def copy_rows(a, x0, x1, dst, src):
    """Overwrite rows dst[0]:dst[1] with rows starting at src, columns x0:x1."""
    n = dst[1] - dst[0]
    a[dst[0]:dst[1], x0:x1] = a[src:src + n, x0:x1]


def sprite(orig, clean, box):
    """Knob cut out of the original plate: the pixels the cleanup changed."""
    x0, y0, x1, y1 = box
    o, c = orig[y0:y1, x0:x1], clean[y0:y1, x0:x1]
    m = (np.abs(o[..., :3] - c[..., :3]).max(-1) > 28)
    ys, xs = np.where(m)
    m = Image.fromarray((m * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(3))
    s = o.copy(); s[..., 3] = np.minimum(s[..., 3], np.asarray(m))
    return s[ys.min():ys.max() + 1, xs.min():xs.max() + 1]


def clean_plate(a):
    for cx in EQ_X:                                           # lift the painted knobs off the grooves
        copy_rows(a, cx - 15, cx + 16, (464, 500), 416)
        copy_rows(a, cx - 15, cx + 16, (500, 540), 420)
    copy_rows(a, VOL_X - 23, VOL_X + 24, (466, 506), 418)
    a[648:686, 995:1065] = a[648:686, 905:975]                # seek knob: continue the ribbed track
    x0, y0, x1, y1 = DISPLAY                                  # blank the display glass
    a[y0:y1, x0:x1, :3] = np.median(a[y0 + 8:y1 - 8, x0 + 40:x1 - 40, :3].reshape(-1, 3), 0)
    return a


def to_img(a):
    return Image.fromarray(a.clip(0, 255).astype(np.uint8), 'RGBA')


def down(im, hard=True):
    """Premultiplied 1/K downscale; hard alpha for region-mode windows."""
    a = np.asarray(im).astype(np.float32); al = a[..., 3:] / 255
    pm = Image.fromarray(np.dstack([a[..., :3] * al, al[..., 0] * 255]).astype(np.uint8), 'RGBA')
    w, h = round(im.width / K), round(im.height / K)
    s = np.asarray(pm.resize((w, h), Image.LANCZOS)).astype(np.float32)
    al = s[..., 3:] / 255
    rgb = s[..., :3] / np.maximum(al, 1e-3)
    if hard:
        al = (al > 0.5).astype(np.float32)
    out = to_img(np.dstack([rgb, al[..., 0] * 255]))
    return out.filter(ImageFilter.UnsharpMask(1.2, 60, 2))


def font(size):
    return ImageFont.truetype(FONT, size)


def glyph(d, n, cx, cy, s, fill):
    """Transport symbol, s = half height, drawn on a gem."""
    tri = lambda x, d_: [(x, cy - s), (x, cy + s), (x + d_ * s * 1.5, cy)]
    shapes = {'play': [tri(cx - s * .6, 1)],
              'pause': [[(cx - s * .75, cy - s), (cx - s * .2, cy - s), (cx - s * .2, cy + s), (cx - s * .75, cy + s)],
                        [(cx + s * .2, cy - s), (cx + s * .75, cy - s), (cx + s * .75, cy + s), (cx + s * .2, cy + s)]],
              'stop': [[(cx - s * .8, cy - s * .8), (cx + s * .8, cy - s * .8), (cx + s * .8, cy + s * .8), (cx - s * .8, cy + s * .8)]],
              'next': [tri(cx - s * 1.1, 1), [(cx + s * .5, cy - s), (cx + s * .85, cy - s), (cx + s * .85, cy + s), (cx + s * .5, cy + s)]],
              'prev': [tri(cx + s * 1.1, -1), [(cx - s * .85, cy - s), (cx - s * .5, cy - s), (cx - s * .5, cy + s), (cx - s * .85, cy + s)]]}
    for p in shapes[n]:
        d.polygon(p, fill=(20, 6, 8, 255))                     # dark under-stroke
    for p in shapes[n]:
        d.polygon([(x, y - 2) for x, y in p], fill=fill)


def win_glyph(d, g, cx, cy, r=7):
    c, w = (255, 236, 190, 255), 4
    d.ellipse((cx - r - 4, cy - r - 4, cx + r + 4, cy + r + 4), fill=(30, 6, 10, 150))
    if g == 'close':
        d.line((cx - r, cy - r, cx + r, cy + r), fill=c, width=w); d.line((cx - r, cy + r, cx + r, cy - r), fill=c, width=w)
    elif g == 'min':
        d.line((cx - r, cy + 2, cx + r, cy + 2), fill=c, width=w + 1)
    elif g == 'shade':
        d.polygon([(cx - r, cy + 4), (cx + r, cy + 4), (cx, cy - 6)], fill=c)
    elif g == 'restore':
        d.polygon([(cx - r, cy - 4), (cx + r, cy - 4), (cx, cy + 6)], fill=c)


def decorate(im, lit=()):
    d = ImageDraw.Draw(im)
    for n, cx in zip(TRANSPORT, GEMS):
        glyph(d, n, cx, GEM_Y, 14, (250, 222, 160, 255))
    for n, gl in (('min', 'min'), ('close', 'close'), ('shade', 'shade')):
        cx, cy, r = WIN[n]
        win_glyph(d, gl, cx, cy)
    f = font(21)
    for n, (x, y) in TOGGLES.items():
        col = LIT if n in lit else GOLD
        cx, cy = x + TOG_W / 2, y + TOG_H / 2
        d.text((cx + 2, cy + 2), TOG_LABEL[n], font=f, anchor='mm', fill=(10, 4, 6, 255))
        d.text((cx, cy), TOG_LABEL[n], font=f, anchor='mm', fill=col + (255,))
    return im


def state(im, kind):
    if kind == 'hover':
        im = ImageEnhance.Brightness(im).enhance(1.35)
    elif kind in ('down', 'ondown'):
        im = ImageEnhance.Brightness(im).enhance(0.7)
    return im


def rects():
    R = {}
    for n, cx in zip(TRANSPORT, GEMS):
        R[n] = (cx - GEM_R, GEM_Y - GEM_R, cx + GEM_R, GEM_Y + GEM_R)
    for n, (x, y) in TOGGLES.items():
        R[n] = (x, y, x + TOG_W, y + TOG_H)
    for n, (cx, cy, r) in WIN.items():
        R[n] = (cx - r, cy - r, cx + r, cy + r)
    # snap to the 1/K grid so cut-outs line up with the body pixel-for-pixel
    return {n: tuple(int(v // K * K) for v in b) for n, b in R.items()}


def main():
    os.makedirs(IMG, exist_ok=True); os.makedirs(DIST, exist_ok=True); os.makedirs(PREV, exist_ok=True)
    for f in os.listdir(IMG):
        os.remove(os.path.join(IMG, f))
    orig = key_green(os.path.join(ROOT, 'art', 'player_src.png'))
    orig[..., 3] = np.where(orig[..., 3] < 8, 0, orig[..., 3])
    clean = clean_plate(orig.copy())
    thumbs = {'eq': sprite(orig, clean, (EQ_X[0] - 12, 482, EQ_X[0] + 13, 510)),
              'vol': sprite(orig, clean, (VOL_X - 23, 466, VOL_X + 24, 506)),
              'seek': sprite(orig, clean, (995, 646, 1045, 686))}
    plate = to_img(clean)
    body = decorate(plate.copy())
    lit = decorate(plate.copy(), lit=set(TOGGLES))
    save = lambda im, n: im.save(os.path.join(IMG, n + '.png'))
    B = down(body)
    save(B, 'body')
    R = rects()
    for n, (x0, y0, x1, y1) in R.items():
        crop = lambda src: down(src.crop((x0, y0, x1, y1)), hard=False)
        for k in ('normal', 'hover', 'down'):
            save(state(crop(body), k), f'{n}.{k}')
        if n in ('shuf', 'rep', 'eq'):
            save(crop(lit), f'{n}.on'); save(state(crop(lit), 'ondown'), f'{n}.ondown')
    for n, t in thumbs.items():
        im = down(to_img(t), hard=False)
        save(im, f'thumb.{n}'); save(ImageEnhance.Brightness(im).enhance(1.4), f'thumb.{n}.hi')
    # shaded bar: the transport deck with the groove cleared for the ticker
    sh = body.copy(); dd = ImageDraw.Draw(sh)
    x0, y0, x1, y1 = TRACK
    dd.rectangle((x0, y0, x1, y1), fill=tuple(int(v) for v in np.median(np.asarray(plate)[530:600, 760:1000, :3].reshape(-1, 3), 0)) + (255,))
    for n, (cx, cy, r) in SHADE_GEMS.items():
        win_glyph(dd, 'restore' if n == 'restore' else 'close', cx, cy, 6)
    shade = down(sh.crop(SHADE_BOX))
    w_, h_ = shade.size; c = 9                                # angled ends, like the reliquary's base
    m = Image.new('L', shade.size, 0)
    ImageDraw.Draw(m).polygon([(c, 0), (w_ - 1 - c, 0), (w_ - 1, c), (w_ - 1, h_ - 1 - c), (w_ - 1 - c, h_ - 1), (c, h_ - 1), (0, h_ - 1 - c), (0, c)], fill=255)
    shade.putalpha(Image.fromarray(np.minimum(np.asarray(shade)[..., 3], np.asarray(m))))
    save(shade, 'shade')
    for n, (cx, cy, r) in SHADE_GEMS.items():
        b = tuple(int(v // K * K) for v in (cx - r, cy - r, cx + r, cy + r)); R[n] = b
        for k in ('normal', 'hover', 'down'):
            save(state(down(sh.crop(b), hard=False), k), f'{n}.{k}')
    write_xml(R, B.size, {n: Image.open(os.path.join(IMG, f'thumb.{n}.png')).size for n in thumbs})
    mirror_winamp_modern()
    patch_frame(os.path.join(OUT, 'wm'), frame_kit())
    package()
    preview(B)


CURSORS = {   # id: (hotspot x, y)
    'cur.normal': (2, 2), 'cur.press': (2, 2), 'cur.move': (16, 16), 'cur.seek': (16, 16),
    'cur.vslide': (16, 16), 'cur.close': (16, 16), 'cur.text': (16, 16)}


def make_cursors():
    """32x32 gothic cursors: gold and iron with crimson gems, drawn at 4x."""
    d4 = os.path.join(OUT, 'cursors'); os.makedirs(d4, exist_ok=True)
    s = 4; GOLD_ = (232, 196, 118, 255); DARK = (14, 6, 8, 255); RED = (196, 24, 30, 255); HI = (255, 240, 200, 255)
    def canvas(): return Image.new('RGBA', (32 * s, 32 * s))
    def P(pts): return [(x * s, y * s) for x, y in pts]
    def arrow(d, fill, gem):
        pts = [(2, 2), (2, 24), (8, 19), (12, 28), (16, 26), (12, 17.5), (20, 17.5)]
        d.polygon(P(pts), fill=DARK)
        inner = [(4, 6.5), (4, 19.5), (8.4, 15.8), (12.6, 24.6), (13.8, 24), (9.8, 15.6), (15.2, 15.6)]
        d.polygon(P(inner), fill=fill)
        d.line(P([(4, 6.5), (4, 19.5)]), fill=HI, width=s)
        d.ellipse(P([(4.6, 11.2), (8.0, 14.6)]), fill=gem, outline=DARK, width=s // 2)
    def dbl(d, horiz):
        L = 13
        if horiz:
            a = [(16 - L, 16), (16 - L + 6, 10), (16 - L + 6, 14), (16 + L - 6, 14), (16 + L - 6, 10), (16 + L, 16),
                 (16 + L - 6, 22), (16 + L - 6, 18), (16 - L + 6, 18), (16 - L + 6, 22)]
        else:
            a = [(y, x) for x, y in [(16 - L, 16), (16 - L + 6, 10), (16 - L + 6, 14), (16 + L - 6, 14), (16 + L - 6, 10), (16 + L, 16),
                 (16 + L - 6, 22), (16 + L - 6, 18), (16 - L + 6, 18), (16 - L + 6, 22)]]
        d.polygon(P(a), fill=GOLD_, outline=DARK, width=s * 2 // 2 + 1)
        d.ellipse(P([(13.5, 13.5), (18.5, 18.5)]), fill=RED, outline=DARK, width=s // 2)
    out = {}
    im = canvas(); arrow(ImageDraw.Draw(im), GOLD_, RED); out['cur.normal'] = im
    im = canvas(); arrow(ImageDraw.Draw(im), RED, GOLD_); out['cur.press'] = im
    im = canvas(); d = ImageDraw.Draw(im); dbl(d, True); dbl(d, False); out['cur.move'] = im
    im = canvas(); dbl(ImageDraw.Draw(im), True); out['cur.seek'] = im
    im = canvas(); dbl(ImageDraw.Draw(im), False); out['cur.vslide'] = im
    im = canvas(); d = ImageDraw.Draw(im)
    for w_, c in ((9 * s, DARK), (5 * s, RED)):
        d.line(P([(7, 7), (25, 25)]), fill=c, width=w_); d.line(P([(7, 25), (25, 7)]), fill=c, width=w_)
    d.ellipse(P([(13.5, 13.5), (18.5, 18.5)]), fill=GOLD_, outline=DARK, width=s // 2); out['cur.close'] = im
    im = canvas(); d = ImageDraw.Draw(im)
    for w_, c in ((5 * s, DARK), (2 * s, GOLD_)):
        d.line(P([(16, 5), (16, 27)]), fill=c, width=w_); d.line(P([(11, 5), (21, 5)]), fill=c, width=w_); d.line(P([(11, 27), (21, 27)]), fill=c, width=w_)
    out['cur.text'] = im
    lines = []
    for cid, im in out.items():
        f = cid.split('.')[1] + '.png'
        im.resize((32, 32), Image.LANCZOS).save(os.path.join(d4, f))
        hx, hy = CURSORS[cid]
        lines.append(f'  <cursor id="{cid}" bitmap="cursors/{f}" hotspot_x="{hx}" hotspot_y="{hy}"/>')
    sheet = Image.new('RGBA', (32 * len(out) + 8 * (len(out) - 1), 32))
    for i, im in enumerate(out.values()):
        sheet.alpha_composite(im.resize((32, 32), Image.LANCZOS), (i * 40, 0))
    sheet.save(os.path.join(PREV, 'cursors.png'))
    return lines


def with_cursor(line):
    """Give a widget line the cursor that fits its job."""
    import re
    if 'cursor=' in line or not line.strip().startswith('<'):
        return line
    tag = line.split()[0][1:]
    if tag == 'layer':
        c = 'cur.move'
    elif tag == 'slider':
        c = 'cur.vslide' if 'vertical' in line else 'cur.seek'
    elif tag == 'text':
        c = 'cur.normal'
    elif 'CLOSE' in line:
        c = 'cur.close'
    else:
        c = 'cur.press'
    return re.sub(r'\s*/>\s*$', f' cursor="{c}"/>', line)


def write_xml(R, size, ts):
    W, H = size
    sk = lambda v: round(v / K)
    bm = [f'  <bitmap id="vesp.{f[:-4]}" file="img/{f}"/>' for f in sorted(os.listdir(IMG))]
    bm += make_cursors()
    bm.append('  <color id="vesp.gold" value="236,200,128"/>')
    bm.append('  <color id="vesp.dim" value="200,150,90"/>')
    L = ['    <layer id="body" x="0" y="0" image="vesp.body" move="1" regionop="1" sysregion="1" dblclickaction="SWITCH;shade"/>']
    x0, y0, x1, y1 = map(sk, VIS)
    osc = ['255,236,190', '250,200,130', '236,150,90', '210,90,60', '170,40,40']
    bands = ['255,70,50', '250,95,60', '245,120,70', '240,145,80', '235,165,90', '230,180,100', '225,192,110', '220,200,118',
             '212,196,122', '200,186,120', '185,172,116', '168,156,108', '150,138,98', '130,118,88', '110,98,78', '90,78,68']
    L.append(f'    <vis id="vis" x="{x0}" y="{y0}" w="{x1 - x0}" h="{y1 - y0}" mode="2" ' +
             ' '.join(f'colorband{i + 1}="{c}"' for i, c in enumerate(bands)) + ' ' +
             ' '.join(f'colorosc{i + 1}="{c}"' for i, c in enumerate(osc)) + ' colorbandpeak="255,60,40" tooltip="Visualization (click to change)"/>')
    x0, y0, x1, y1 = map(sk, DISPLAY)
    L.append(f'    <text id="title" display="songname" ticker="1" x="{x0 + 4}" y="{y0 + 2}" w="{x1 - x0 - 8}" h="13" font="Georgia" '
             f'fontsize="13" color="vesp.dim" align="center" valign="center" ghost="1"/>')
    L.append(f'    <text id="time" display="time" x="{x0 + 4}" y="{y0 + 14}" w="{x1 - x0 - 8}" h="{y1 - y0 - 15}" font="Georgia" fontsize="20" bold="1" '
             f'color="vesp.gold" align="center" valign="center" timeroffstyle="2" tooltip="Click for remaining time"/>')
    tw, th = ts['seek']
    x0, y0, x1, y1 = map(sk, SEEK)
    cy = (y0 + y1) // 2
    L.append(f'    <slider id="seek" action="SEEK" x="{x0}" y="{cy - th // 2}" w="{x1 - x0}" h="{th}" thumb="vesp.thumb.seek" '
             f'downThumb="vesp.thumb.seek.hi" hoverThumb="vesp.thumb.seek.hi" tooltip="Seek"/>')
    tw, th = ts['eq']
    for i, ex in enumerate(EQ_X):
        L.append(f'    <slider id="eq{i + 1}" action="EQ_BAND" param="{i + 1}" x="{sk(ex) - tw // 2}" y="{sk(EQ_Y[0])}" w="{tw}" '
                 f'h="{sk(EQ_Y[1] - EQ_Y[0])}" orientation="vertical" thumb="vesp.thumb.eq" downThumb="vesp.thumb.eq.hi" '
                 f'hoverThumb="vesp.thumb.eq.hi" tooltip="EQ band {i + 1}"/>')
    tw, th = ts['vol']
    L.append(f'    <slider id="vol" action="VOLUME" x="{sk(VOL_X) - tw // 2}" y="{sk(VOL_Y[0])}" w="{tw}" h="{sk(VOL_Y[1] - VOL_Y[0])}" '
             f'orientation="vertical" thumb="vesp.thumb.vol" downThumb="vesp.thumb.vol.hi" hoverThumb="vesp.thumb.vol.hi" tooltip="Volume"/>')
    act = {'prev': 'PREV', 'play': 'PLAY', 'pause': 'PAUSE', 'stop': 'STOP', 'next': 'NEXT', 'eject': 'EJECT',
           'menu': 'SYSMENU', 'min': 'MINIMIZE', 'close': 'CLOSE'}
    tips = {'prev': 'Previous', 'play': 'Play', 'pause': 'Pause', 'stop': 'Stop', 'next': 'Next', 'eject': 'Open file',
            'menu': 'Main menu', 'min': 'Minimize', 'close': 'Close', 'pl': 'Playlist', 'ml': 'Media library',
            'shuf': 'Shuffle', 'rep': 'Repeat', 'eq': 'Equalizer on/off', 'shade': 'Shade mode'}
    for n, b in R.items():
        if n in SHADE_GEMS:
            continue
        x, y = sk(b[0]), sk(b[1])
        imgs = f'image="vesp.{n}.normal" hoverImage="vesp.{n}.hover" downImage="vesp.{n}.down"'
        if n == 'shade':
            L.append(f'    <button id="shade" action="SWITCH" param="shade" x="{x}" y="{y}" {imgs} tooltip="Shade mode (double-click the body too)"/>')
        elif n in act:
            L.append(f'    <button id="{n}" action="{act[n]}" x="{x}" y="{y}" {imgs} tooltip="{tips[n]}"/>')
        elif n in ('pl', 'ml'):
            L.append(f'    <button id="{n}" action="TOGGLE" param="guid:{n}" x="{x}" y="{y}" {imgs} tooltip="{tips[n]}"/>')
        elif n == 'eq':
            L.append(f'    <togglebutton id="eq" action="EQ_TOGGLE" x="{x}" y="{y}" {imgs} activeImage="vesp.eq.on" tooltip="{tips[n]}"/>')
        else:
            ns = 2 if n == 'shuf' else 3
            vals = ' cfgvals="0;1"' if n == 'shuf' else ' cfgvals="0;1;-1"'
            cfg = 'Shuffle' if n == 'shuf' else 'Repeat'
            L.append(f'    <NStatesButton id="{n}" x="{x}" y="{y}" image="vesp.{n}.st" downImage="vesp.{n}.std" nstates="{ns}"{vals} '
                     f'cfgattrib="{{45F3F7C1-A6F3-4EE6-A15E-125E92FC3F8D}};{cfg}" tooltip="{tips[n]}"/>')
    # shaded layout: the transport deck alone
    sx0, sy0 = SHADE_BOX[0], SHADE_BOX[1]
    rel = lambda b: (sk(b[0] - sx0), sk(b[1] - sy0))
    sw, sh = Image.open(os.path.join(IMG, 'shade.png')).size
    S = [f'    <layer id="shadebody" x="0" y="0" image="vesp.shade" move="1" regionop="1" sysregion="1" dblclickaction="SWITCH;normal"/>']
    x0, y0, x1, y1 = TRACK
    S.append(f'    <text id="stitle" display="songname" ticker="1" x="{sk(x0 - sx0) + 2}" y="{sk(y0 - sy0) - 1}" w="{sk(x1 - x0) - 36}" '
             f'h="{sk(y1 - y0) + 2}" font="Georgia" fontsize="11" color="vesp.dim" align="left" valign="center"/>')
    S.append(f'    <text id="stime" display="time" x="{sk(x1 - sx0) - 34}" y="{sk(y0 - sy0) - 1}" w="32" h="{sk(y1 - y0) + 2}" '
             f'font="Georgia" fontsize="11" bold="1" color="vesp.gold" align="right" valign="center" timeroffstyle="2"/>')
    for n in TRANSPORT:
        x, y = rel(R[n])
        S.append(f'    <button id="s{n}" action="{act[n]}" x="{x}" y="{y}" image="vesp.{n}.normal" hoverImage="vesp.{n}.hover" '
                 f'downImage="vesp.{n}.down" tooltip="{tips[n]}"/>')
    for n, a, tip in (('restore', 'action="SWITCH" param="normal"', 'Restore'), ('sclose', 'action="CLOSE"', 'Close')):
        x, y = rel(R[n])
        S.append(f'    <button id="{n}" {a} x="{x}" y="{y}" image="vesp.{n}.normal" hoverImage="vesp.{n}.hover" '
                 f'downImage="vesp.{n}.down" tooltip="{tip}"/>')
    L = [with_cursor(l) for l in L]; S = [with_cursor(l) for l in S]
    shade_layout = (f'  <layout id="shade" w="{sw}" h="{sh}" minimum_w="{sw}" minimum_h="{sh}" maximum_w="{sw}" maximum_h="{sh}">\n'
                    + '\n'.join(S) + '\n  </layout>\n')
    for n, ns in (('shuf', 2), ('rep', 3)):           # NStatesButton reads image<state>
        for k in range(ns):
            bm.append(f'  <bitmap id="vesp.{n}.st{k}" file="img/{n}.{"normal" if k == 0 else "on"}.png"/>')
            bm.append(f'  <bitmap id="vesp.{n}.std{k}" file="img/{n}.{"down" if k == 0 else "ondown"}.png"/>')
    wm = 'wm'
    # no color-presets.xml: its 'Text' gamma group inverts custom text colours, and the mirrored frames are already recoloured
    # player-elements.xml only defines bitmaps, but the playlist frame and title-bar buttons live there
    inc = ['xml/system-colors.xml', 'xml/player-elements.xml', 'standardframe/standardframe.xml', 'titlebar/titlebar.xml', None,
           'xml/pledit.xml', 'xml/ml.xml', 'xml/vis.xml', 'xml/video.xml', 'xml/albumart.xml', 'xml/notifier.xml',
           'about/about.xml', 'xml/tooltips.xml']
    skin = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n<WasabiXML version="1.35">\n  <skininfo>\n'
            '    <version>2.0</version>\n    <name>VESPERTINE</name>\n'
            '    <comment>A freeform gothic bat-wing reliquary in black iron, gold and crimson.</comment>\n'
            '    <author>cubert3</author>\n  </skininfo>\n\n' +
            '\n'.join(f'  <include file="{"player.xml" if i is None else wm + "/" + i}"/>' for i in inc) + '\n</WasabiXML>\n')
    # included files are bare fragments: no XML declaration, no WasabiXML wrapper
    player = ('<elements>\n' + '\n'.join(bm) +
              '\n</elements>\n\n<container id="main" name="Player Window" default_x="40" default_y="40" default_visible="1">\n'
              f'  <layout id="normal" w="{W}" h="{H}" minimum_w="{W}" minimum_h="{H}" maximum_w="{W}" maximum_h="{H}">\n' + '\n'.join(L) + '\n  </layout>\n' + shade_layout + '</container>\n')
    open(os.path.join(OUT, 'skin.xml'), 'w', encoding='utf-8').write(skin)
    open(os.path.join(OUT, 'player.xml'), 'w', encoding='utf-8').write(player)


WM_SRC = r'C:\Program Files (x86)\WACUP\Skins\Winamp Modern'
RAMP = [(0.0, (6, 5, 7)), (0.30, (34, 8, 12)), (0.55, (92, 24, 26)), (0.75, (150, 110, 56)), (0.9, (222, 186, 110)), (1.0, (255, 242, 210))]
LIST_COLOURS = {
    'wasabi.list.background': '10,8,10', 'wasabi.list.background.alternate': '18,12,14',
    'wasabi.list.text': '214,178,100', 'wasabi.list.text.alternate': '214,178,100',
    'wasabi.list.text.selected': '255,236,190', 'wasabi.list.text.selected.background': '110,20,24',
    'studio.list.item.selected': '110,20,24', 'studio.list.item.focused': '110,20,24',
    'wasabi.list.text.current': '255,90,70', 'wasabi.list.text.selected.inactive': '230,200,150',
    'wasabi.list.text.selected.background.inactive': '60,16,20', 'wasabi.list.column.background': '24,18,20',
    'wasabi.list.column.text': '222,186,110', 'wasabi.list.column.frame.top': '120,90,50',
    'wasabi.list.column.frame.middle': '60,40,30', 'wasabi.list.column.frame.bottom': '0,0,0',
    'wasabi.list.column.empty': '16,12,14', 'wasabi.window.background': '20,14,16', 'wasabi.window.text': '222,186,110',
    'wasabi.border.sunken': '90,60,40', 'wasabi.scrollbar.foreground': '110,20,24', 'wasabi.scrollbar.background': '6,5,7',
    'wasabi.button.text': '20,12,10', 'wasabi.button.hiliteText': '60,10,10', 'wasabi.button.dimmedText': '120,100,80',
    'font.display': '232,196,120', 'font.display.songticker': '232,196,120', 'font.display.songtickershade': '232,196,120',
    'titlebar.text.color': '232,196,120',
}


def recolour(src, dst, invert=False):
    """Gradient-map an image by luminance onto the VESPERTINE ramp, keeping its alpha."""
    im = Image.open(src).convert('RGBA')
    a = np.asarray(im).astype(np.float32)
    lum = (0.299 * a[..., 0] + 0.587 * a[..., 1] + 0.114 * a[..., 2]) / 255.0
    if invert:                      # menu labels are dark masks: make them gold
        lum = 0.55 + 0.4 * (1 - lum)
    xs = [r[0] for r in RAMP]
    out = np.dstack([np.interp(lum, xs, [r[1][c] for r in RAMP]) for c in range(3)] + [a[..., 3]])
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    im = Image.fromarray(out.clip(0, 255).astype(np.uint8), 'RGBA')
    (im.convert('RGB') if dst.lower().endswith('.jpg') else im).save(dst)


def mirror_winamp_modern():
    """Copy the standard-window XML of WACUP's bundled Winamp Modern skin into wm/,
    pointing its images at recoloured copies (maki scripts stay shared). Generated on
    the build machine from the local install; not committed (see .gitignore)."""
    import re
    dst_root = os.path.join(OUT, 'wm')
    n_img = 0
    for dp, _, fs in os.walk(WM_SRC):
        rel = os.path.relpath(dp, WM_SRC)
        for f in fs:
            src = os.path.join(dp, f)
            dst = os.path.join(dst_root, rel, f)
            ext = f.lower().rsplit('.', 1)[-1]
            if ext in ('png', 'jpg'):
                recolour(src, dst, invert=os.path.normcase(rel).endswith(os.path.normcase(os.path.join('window', 'menu'))))
                n_img += 1
            elif ext == 'xml' and rel != '.':
                txt = open(src, encoding='utf-8', errors='replace').read()
                txt = re.sub(r'(file|image)="\.\./Winamp Modern/(?!scripts)', r'\1="../VESPERTINE/wm/', txt)
                if f.lower() == 'system-colors.xml':
                    for cid, val in LIST_COLOURS.items():
                        txt = re.sub(r'(<color id="%s" value=")[^"]*"' % re.escape(cid), r'\g<1>%s"' % val, txt)
                os.makedirs(os.path.dirname(dst), exist_ok=True)
                open(dst, 'w', encoding='utf-8').write(txt)
    print(f'mirrored Winamp Modern frames: {n_img} images recoloured')


HEAD_H = 30                     # standard-window header height (stock: 18)
HEAD_ROWS = (36, 216)           # frame_src rows that become the header: wing tips .. bottom of the top band
CORNER_X = (64, 304)            # frame_src columns of the top-left corner, starting at the outer rail
TILE_X = (1295, 1335)           # a plain run of the top band
RAIL = (64, 114, 400, 500)      # left rail strip (x0, x1, y0, y1)
BAND = (768, 818)               # bottom band rows
BL_CORNER = (64, 690, 234, 818) # bottom-left corner with its gem
FRAME_BG = (16, 11, 16, 255)
RAIL_W = 6


def _scaled(im, w=None, h=None):
    a = np.asarray(im).astype(np.float32); al = a[..., 3:] / 255
    pm = Image.fromarray(np.dstack([a[..., :3] * al, al[..., 0] * 255]).astype(np.uint8), 'RGBA')
    if w is None: w = max(1, round(im.width * h / im.height))
    if h is None: h = max(1, round(im.height * w / im.width))
    q = np.asarray(pm.resize((w, h), Image.LANCZOS)).astype(np.float32); al = q[..., 3:] / 255
    q = np.dstack([q[..., :3] / np.maximum(al, 1e-3), (al[..., 0] > 0.5) * 255.0])
    return to_img(q).filter(ImageFilter.UnsharpMask(1, 50, 2))


def frame_kit():
    """Every frame piece, cut from the painted frame."""
    src = to_img(key_green(os.path.join(ROOT, 'art', 'frame_src.png')))
    y0, y1 = HEAD_ROWS
    k = {}
    k['corner'] = _scaled(src.crop((CORNER_X[0], y0, CORNER_X[1], y1)), h=HEAD_H)
    k['tile'] = _scaled(src.crop((TILE_X[0], y0, TILE_X[1], y1)), h=HEAD_H)
    x0, x1, r0, r1 = RAIL
    k['rail'] = _scaled(src.crop((x0, r0, x1, r1)), w=RAIL_W)
    bx = 1180
    k['band'] = _scaled(src.crop((bx, BAND[0], bx + 60, BAND[1])), h=RAIL_W)
    c = src.crop(BL_CORNER)
    k['blc'] = _scaled(c, w=round(c.width * RAIL_W / (RAIL[1] - RAIL[0])))
    for n in ('rail', 'band', 'blc'):                      # solid: these sit inside the window rectangle
        k[n] = Image.alpha_composite(Image.new('RGBA', k[n].size, FRAME_BG), k[n])
    return k


def virtual_frame(k, W=220, H=140):
    """A painted window body (below the header) that slot pieces are cut from."""
    vf = Image.new('RGBA', (W, H), FRAME_BG)
    rail = k['rail']; rr = rail.transpose(Image.FLIP_LEFT_RIGHT)
    for y in range(0, H, rail.height):
        vf.paste(rail, (0, y)); vf.paste(rr, (W - RAIL_W, y))
    band = k['band']
    for x in range(0, W, band.width):
        vf.paste(band, (x, H - band.height))
    c = k['blc']
    vf.paste(c, (0, H - c.height)); vf.paste(c.transpose(Image.FLIP_LEFT_RIGHT), (W - c.width, H - c.height))
    return vf


def paint_atlases(wdir, k):
    """Repaint the side and bottom slots of the stock window sheets from the virtual frame."""
    vf = virtual_frame(k); W, H = vf.size
    sheets = {
        'plwindow.png': [((0, 0, 6, 5), 'tl'), ((20, 0, 10, 5), 't'), ((58, 0, 6, 5), 'tr'), ((0, 5, 6, 5), 'l'), ((58, 5, 6, 5), 'r'),
                         ((0, 16, 20, 67), 'bl'), ((44, 16, 20, 67), 'br'), ((30, 58, 10, 25), 'b')],
        'mlwindow.png': [((0, 0, 6, 5), 'tl'), ((20, 0, 10, 5), 't'), ((58, 0, 6, 5), 'tr'), ((0, 5, 6, 5), 'l'), ((58, 5, 6, 5), 'r'),
                         ((0, 16, 20, 52), 'bl'), ((44, 16, 20, 52), 'br'), ((30, 58, 10, 10), 'b')],
        'wasabi_window.png': [((0, 0, 6, 5), 'tl'), ((20, 0, 10, 5), 't'), ((58, 0, 6, 5), 'tr'), ((0, 5, 6, 5), 'l'), ((58, 5, 6, 5), 'r'),
                              ((0, 16, 20, 42), 'bl'), ((44, 16, 20, 42), 'br'), ((30, 33, 10, 25), 'b'),
                              ((80, 16, 20, 27), 'bl'), ((124, 16, 20, 27), 'br'), ((110, 33, 10, 10), 'b')],
    }
    def anchor_cut(w, h, a):
        x = 0 if 'l' in a else (W - w if 'r' in a else 90)
        y = 0 if 't' in a else (H - h if 'b' in a else 40)
        return vf.crop((x, y, x + w, y + h))
    for f, slots in sheets.items():
        p = os.path.join(wdir, f)
        im = Image.open(p).convert('RGBA')
        for (x, y, w, h), a in slots:
            im.paste(anchor_cut(w, h, a), (x, y))
        im.save(p)


def gem_button(glyph, mode):
    """11x10 title-bar button: an iron stud with a gold rim and a glyph."""
    s = 8
    im = Image.new('RGBA', (11 * s, 10 * s)); d = ImageDraw.Draw(im)
    fill = {'normal': (96, 18, 24), 'pressed': (170, 30, 30), 'inactive': (44, 20, 24)}[mode]
    rim = (240, 204, 128) if mode != 'inactive' else (130, 104, 70)
    d.ellipse((4, 0, 11 * s - 5, 10 * s - 1), fill=(8, 5, 8, 255))
    d.ellipse((8, 4, 11 * s - 9, 10 * s - 5), fill=fill + (255,), outline=rim + (255,), width=7)
    g = (250, 226, 170, 255) if mode != 'inactive' else (150, 126, 96, 255)
    cx, cy, r = 11 * s / 2, 10 * s / 2, 14
    if glyph == 'close':
        d.line((cx - r, cy - r, cx + r, cy + r), fill=g, width=8); d.line((cx - r, cy + r, cx + r, cy - r), fill=g, width=8)
    elif glyph == 'min':
        d.line((cx - r, cy + 6, cx + r, cy + 6), fill=g, width=8)
    elif glyph == 'shade':
        d.polygon([(cx - r, cy + 8), (cx + r, cy + 8), (cx, cy - 10)], fill=g)
    else:                                                 # menu
        for dy in (-9, 0, 9):
            d.line((cx - r + 2, cy + dy, cx + r - 2, cy + dy), fill=g, width=5)
    return im.resize((11, 10), Image.LANCZOS)


def paint_titlebar(wdir):
    p = os.path.join(wdir, 'titlebar.png')
    im = Image.open(p).convert('RGBA')
    clear = Image.new('RGBA', (80, 20))
    im.paste(clear.crop((0, 0, 80, 20)), (0, 100))        # stock title strips: the painted band shows instead
    for row, g in ((20, 'menu'), (40, 'min'), (60, 'shade'), (80, 'close'), (140, 'shade')):
        for x, mode in ((0, 'normal'), (40, 'pressed'), (60, 'inactive')):
            im.paste(gem_button(g, mode), (x, row))
    im.save(p)
    ov = os.path.join(wdir, 'titlebar_overlay.png')
    Image.new('RGBA', Image.open(ov).size).save(ov)


def patch_frame(xml_dir, k):
    """Point the standard frame's header at the painted pieces and make room for them."""
    import re
    cw, tw = k['corner'].width, k['tile'].width
    extra = HEAD_H - 18
    wdir = os.path.join(xml_dir, 'window')
    k['corner'].save(os.path.join(wdir, 'vesp_top_left.png'))
    k['corner'].transpose(Image.FLIP_LEFT_RIGHT).save(os.path.join(wdir, 'vesp_top_right.png'))
    k['tile'].save(os.path.join(wdir, 'vesp_top.png'))
    paint_atlases(wdir, k)
    paint_titlebar(wdir)
    fn = os.path.join(xml_dir, 'standardframe', 'standardframe-elements.xml')
    t = open(fn, encoding='utf-8').read()
    for bid, img, w in (('wasabi.frame.top.left', 'vesp_top_left', cw), ('wasabi.frame.top', 'vesp_top', tw),
                        ('wasabi.frame.top.right', 'vesp_top_right', cw), ('wasabi.frame.top.left.region', 'vesp_top_left', cw),
                        ('wasabi.frame.top.right.region', 'vesp_top_right', cw)):
        t = re.sub(r'<bitmap\s+id="%s"[^>]*>' % re.escape(bid),
                   f'<bitmap id="{bid}" file="../VESPERTINE/wm/window/{img}.png" x="0" y="0" w="{w}" h="{HEAD_H}"/>', t)
    open(fn, 'w', encoding='utf-8').write(t)

    by = HEAD_H - 11                                      # title buttons sit on the painted band
    def title_item(m):
        b = m.group(0)
        if not re.search(r'\by="4"', b):
            return b
        if not re.search(r'(image|hoverImage)="wasabi\.button\.', b) and 'wasabi.button.bg.title' not in b:
            return b
        b = re.sub(r'\by="4"', f'y="{by}"', b)
        xm = re.search(r'\bx="(-?\d+)"', b)
        if xm:
            x = int(xm.group(1))
            x = x - (cw - 10) if 'relatx="1"' in b else x + (cw - 10)
            b = b[:xm.start()] + f'x="{x}"' + b[xm.end():]
        return b
    def shift_down(m):
        b = m.group(0)
        if 'relaty="1"' in b or 'image="wasabi.frame.top' in b:
            return b
        ym = re.search(r'\by="(\d+)"', b)
        if ym and int(ym.group(1)) >= 17:
            b = b[:ym.start()] + f'y="{int(ym.group(1)) + extra}"' + b[ym.end():]
            hm = re.search(r'\bh="(-\d+)"', b)
            if hm and 'relath="1"' in b:
                b = b[:hm.start()] + f'h="{int(hm.group(1)) - extra}"' + b[hm.end():]
        return b
    tag = r'<(?:layer|button|group|Wasabi:\w+|component|text|togglebutton)\b[^>]*>'

    fn = os.path.join(xml_dir, 'standardframe', 'standardframe.xml')
    t = open(fn, encoding='utf-8').read()
    def lay(m):
        b = m.group(0)
        if 'image="wasabi.frame.top"' in b:
            b = b.replace('x="10"', f'x="{cw}"').replace('w="-20"', f'w="{-2 * cw}"')
        elif 'top.right' in b:
            b = b.replace('x="-10"', f'x="{-cw}"')
        if '.region"' in b:
            b = b.replace('sysregion="-2"', 'sysregion="0"')
        return b
    t = re.sub(r'<layer\b[^>]*image="wasabi\.frame\.top[^"]*"[^>]*>', lay, t, flags=re.S)
    t = re.sub(r'(<Wasabi:TitleBar\s+id="wasabi\.titlebar"\s+)x="10"\s+y="0"', rf'\1x="{cw}" y="{HEAD_H - 14}"', t)
    t = re.sub(r'w="-29"\s+h="18"', f'w="{-2 * cw}" h="14"', t)
    # everything hung below the old 18px header moves down with it (frame body, menubars, client areas)
    t = re.sub(tag, shift_down, t, flags=re.S)
    t = re.sub(tag, title_item, t, flags=re.S)
    # generic windows (Big Clock and other plugin windows) place their content from the frame
    # script's param "x,y,w,h"; push it below the taller header or it covers the title buttons
    t = re.sub(r'param="6,23,-12,-(\d+),', lambda m: f'param="6,{23 + extra},-12,-{int(m.group(1)) + extra},', t)
    open(fn, 'w', encoding='utf-8').write(t)
    for f, g in (('pledit-normal.xml', 'pl'), ('ml-normal.xml', 'ml')):
        fn = os.path.join(xml_dir, 'xml', f)
        t = open(fn, encoding='utf-8').read()
        t = t.replace(f'<group id="player.content.{g}.dummy.group" x="0" y="17" sysregion="1"/>',
                      f'<group id="player.content.{g}.dummy.group" x="0" y="{17 + extra}" w="0" h="{-extra}" relatw="1" relath="1" sysregion="1"/>')
        t = re.sub(tag, title_item, t, flags=re.S)
        open(fn, 'w', encoding='utf-8').write(t)
    for f in ('vis-normal.xml', 'video-normal.xml'):
        fn = os.path.join(xml_dir, 'xml', f)
        t = re.sub(tag, title_item, open(fn, encoding='utf-8').read(), flags=re.S)
        open(fn, 'w', encoding='utf-8').write(t)
    fn = os.path.join(xml_dir, 'titlebar', 'titlebar.xml')
    t = open(fn, encoding='utf-8').read()
    t = t.replace('font="Arial" fontsize="14"', 'font="Georgia" fontsize="11"').replace('y="1" w="50" h="15"', 'y="1" w="50" h="12"')
    open(fn, 'w', encoding='utf-8').write(t)
    import glob
    def cur(m):
        b = m.group(0)
        if 'cursor=' in b:
            return b
        if b.startswith('<layer'):
            if 'move="1"' not in b and 'id="mousetrap"' not in b:
                return b
            c = 'cur.move'
        else:
            c = 'cur.close' if 'action="CLOSE"' in b else 'cur.press'
        return re.sub(r'\s*/>$', f' cursor="{c}"/>', b) if b.endswith('/>') else b[:-1] + f' cursor="{c}">'
    for fn in glob.glob(os.path.join(xml_dir, '**', '*.xml'), recursive=True):
        t = open(fn, encoding='utf-8').read()
        t2 = re.sub(r'<(?:button|togglebutton|layer)\b[^>]*>', cur, t, flags=re.S)
        if t2 != t:
            open(fn, 'w', encoding='utf-8').write(t2)
    print(f'frame: header {HEAD_H}px, corners {cw}px')


def package():
    path = os.path.join(DIST, NAME + '.wal')
    with zipfile.ZipFile(path, 'w', zipfile.ZIP_DEFLATED) as z:
        for dp, _, fs in os.walk(OUT):
            for f in fs:
                full = os.path.join(dp, f)
                z.write(full, os.path.relpath(full, OUT))
    print(f'packaged {path} ({os.path.getsize(path) // 1024} KB)')


def preview(B):
    W, H = B.size
    g = np.linspace(0, 1, H)[:, None, None]
    sky = (np.array([46, 70, 110]) * (1 - g) + np.array([150, 110, 90]) * g) * np.ones((H, W, 1))
    comp = Image.alpha_composite(Image.fromarray(sky.astype(np.uint8)).convert('RGBA'), B)
    comp.save(os.path.join(PREV, 'player_1x.png'))
    comp.resize((W * 2, H * 2), Image.NEAREST).save(os.path.join(PREV, 'player_2x.png'))


if __name__ == '__main__':
    main()
