"""Build OSSUARY VOX IX: render every state, cut sprites, write the skin, package the .wsz.

    python scripts/build.py            full build -> skin/ and dist/OSSUARY_VOX_IX.wsz
    python scripts/build.py --fast     skip the 56 slider frames (re-uses frame 0) for quick looks
"""
import os, sys, json, time, zipfile
import numpy as np
from PIL import Image
sys.path.insert(0, os.path.dirname(__file__))
from relief import Scene, downsample, GLASS, hexc, lin_to_srgb, tonemap, SCALE
import main_window as mw
import font
import regions

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
SKIN = os.path.join(ROOT, 'skin')
DIST = os.path.join(ROOT, 'dist')
PREV = os.path.join(ROOT, 'previews')
FAST = '--fast' in sys.argv
NAME = 'OSSUARY_VOX_IX'

ECTO_FG = (196, 250, 224)
ECTO_SH = (38, 104, 80)
ENGRAVE = (22, 24, 26)
ENGRAVE_HI = (150, 156, 158)

log = []


def t0():
    return time.time()


def say(msg):
    print(msg, flush=True)
    log.append(msg)


def img(lin):
    return Image.fromarray(downsample(lin))


def crop(im, x, y, w, h):
    return im.crop((x, y, x + w, y + h))


def save_bmp(im, name):
    im.convert('RGB').save(os.path.join(SKIN, name), format='BMP')


# ---------------------------------------------------------------- renders
def render_states():
    R = {}
    allpress = set(mw.BTN) | {'options', 'min', 'shade', 'close'} | set(mw.CLUTTER) | {'shuffle', 'repeat', 'eq', 'pl'}
    toggles = {'shuffle', 'repeat', 'eq', 'pl'}
    plan = {
        'norm': {},
        'press': {'pressed': allpress},
        'on': {'on': toggles},
        'onpress': {'on': toggles, 'pressed': toggles},
        'thumb': {'thumbs': {'seek': 100, 'vol': 27, 'bal': 12}},
        'thumbp': {'thumbs': {'seek': 100, 'vol': 27, 'bal': 12}, 'thumb_pressed': {'seek', 'vol', 'bal'}},
    }
    scenes = {}
    for k, st in plan.items():
        t = t0()
        sc = mw.build(st)
        scenes[k] = sc
        R[k] = img(sc.render())
        say(f'render {k}: {time.time() - t:.1f}s')
    t = t0()
    sc = mw.build({'active': False})
    R['inact'] = img(sc.render_crop(0, 0, 275, 14, light_gain=0.72, env_gain=0.7))
    say(f'render inactive title: {time.time() - t:.1f}s')
    return R, scenes


def slider_frames(scene, key, rect):
    x, y, w, h = rect
    frames = []
    n = 28
    for i in range(n):
        if FAST and i > 0:
            frames.append(frames[0])
            continue
        sc = scene.copy()
        frac = i / (n - 1)
        mw.fill_glow(sc, key, frac)
        frames.append(img(sc.render_crop(x, y, x + w, y + h)))
    return frames


# ---------------------------------------------------------------- glyph art
def glass_color(main):
    px = np.asarray(main)[29:32, 140:240].reshape(-1, 3)
    vals, counts = np.unique(px, axis=0, return_counts=True)
    c = tuple(int(v) for v in vals[np.argmax(counts)])
    spread = np.abs(px.astype(int) - np.array(c)).max()
    say(f'glass colour {c} (max deviation in marquee sample: {spread})')
    return c


def make_text_bmp(bg):
    im = Image.new('RGB', (155, 18), bg)
    for r, row in enumerate(font.ROWS):
        for c, ch in enumerate(row):
            if ch is None or ch == ' ':
                continue
            font.draw_text(im, c * 5, r * 6, ch, ECTO_FG, None)
    # phosphor halo: one dim pixel under/right of lit pixels
    a = np.asarray(im).copy()
    lit = np.all(a == ECTO_FG, axis=2)
    halo = np.zeros_like(lit)
    halo[1:, :] |= lit[:-1, :]
    for cx in range(31):                    # keep halos inside their own cell
        halo[:, cx * 5] &= False if cx > 0 else halo[:, cx * 5]
    halo &= ~lit
    for ry in (6, 12):
        halo[ry, :] = False
    a[halo] = (np.array(bg) * 0.4 + np.array(ECTO_SH) * 0.6).astype(np.uint8)
    return Image.fromarray(a)


# relic numerals: segments as tapered blades (a 7-segment skeleton with
# pointed ends, drawn at 8x and lit like phosphor in the crystal)
SEG = {
    'a': [(2.2, 1.2), (6.8, 1.2), (6.0, 2.3), (3.0, 2.3)],
    'b': [(7.0, 1.6), (7.0, 6.0), (6.2, 5.6), (6.0, 2.6)],
    'c': [(7.0, 7.0), (7.0, 11.4), (6.0, 10.4), (6.2, 7.4)],
    'd': [(2.2, 11.8), (6.8, 11.8), (6.0, 10.7), (3.0, 10.7)],
    'e': [(2.0, 7.0), (2.0, 11.4), (3.0, 10.4), (2.8, 7.4)],
    'f': [(2.0, 1.6), (2.0, 6.0), (2.8, 5.6), (3.0, 2.6)],
    'g': [(2.6, 6.5), (3.4, 5.9), (5.6, 5.9), (6.4, 6.5), (5.6, 7.1), (3.4, 7.1)],
}
DIGITS = {0: 'abcdef', 1: 'bc', 2: 'abged', 3: 'abgcd', 4: 'fgbc', 5: 'afgcd', 6: 'afgedc', 7: 'abc', 8: 'abcdefg', 9: 'abcdfg'}


def digit_cell(segs, ghost=True):
    sc = Scene(9, 13, seed=5)
    sc.rect(0, 0, 9, 13, mat=GLASS, height=0, mode='set', profile='flat', base=0.6)
    lit = np.zeros((sc.H, sc.W), bool)
    allm = np.zeros((sc.H, sc.W), bool)
    for k, poly in SEG.items():
        m = sc._mask(lambda d, s, poly=poly: d.polygon([(s(x), s(y)) for x, y in poly], fill=255), 2)
        allm |= m
        if k in segs:
            lit |= m
    if ghost:
        sc.emit += allm[..., None] * (hexc('#5fd8a8') * 0.05)[None, None, :]
    if lit.any():
        sc.glow(lit, hexc('#c9ffe6') * 1.6, 1.0, 0.6)
    return img(sc.render())


def minus_cell():
    sc = Scene(9, 13, seed=5)
    sc.rect(0, 0, 9, 13, mat=GLASS, height=0, mode='set', profile='flat', base=0.6)
    m = sc._mask(lambda d, s: d.polygon([(s(x), s(y)) for x, y in SEG['g']], fill=255), 2)
    sc.glow(m, hexc('#c9ffe6') * 1.6, 1.0, 0.6)
    return img(sc.render())


def icon_cell(kind, w=9, h=9):
    sc = Scene(w, h, seed=5)
    sc.rect(0, 0, w, h, mat=GLASS, height=0, mode='set', profile='flat', base=0.6)
    if kind == 'play':        # the sanctuary lamp, lit
        m = sc._mask(lambda d, s: d.polygon([(s(4.5), s(0.8)), (s(6.6), s(4.6)), (s(6.2), s(7.0)), (s(4.5), s(8.2)),
                                             (s(2.8), s(7.0)), (s(2.4), s(4.6))], fill=255), 2)
        sc.glow(m, hexc('#ff3b2a') * 3.0, 1.0, 0.8)
        core = sc._mask(lambda d, s: d.ellipse([s(3.7), s(4.4), s(5.3), s(7.0)], fill=255), 2)
        sc.glow(core, hexc('#ffd2a0') * 2.0, 1.0, 0.3)
    elif kind == 'pause':
        m = sc._mask(lambda d, s: (d.rectangle([s(2.2), s(1.8), s(3.8), s(7.2)], fill=255), d.rectangle([s(5.2), s(1.8), s(6.8), s(7.2)], fill=255)), 2)
        sc.glow(m, hexc('#c9ffe6') * 1.2, 1.0, 0.5)
    elif kind == 'stop':
        m = sc._mask(lambda d, s: d.rectangle([s(2), s(2), s(7), s(7)], outline=255, width=int(s(1.1))), 2)
        sc.glow(m, hexc('#5fd8a8') * 0.9, 1.0, 0.4)
    return img(sc.render())


# ---------------------------------------------------------------- assembly
def build():
    os.makedirs(SKIN, exist_ok=True)
    os.makedirs(DIST, exist_ok=True)
    T = t0()
    R, scenes = render_states()
    main = R['norm'].copy()
    glass = glass_color(main)

    # engraved labels on the silver (native-size lettering)
    def engrave(im, x, y, text):
        font.draw_text(im, x + 0, y + 1, text, ENGRAVE_HI)
        font.draw_text(im, x, y, text, ENGRAVE)
    for im in (main,):
        engrave(im, 132, 43, 'KBPS')
        engrave(im, 171, 43, 'KHZ')
    save_bmp(main, 'main.bmp')

    # ---- titlebar.bmp
    tb = Image.new('RGB', (344, 87), (0, 0, 0))
    act = crop(R['norm'], 0, 0, 275, 14)
    ina = R['inact']
    for im in (act, ina):
        font.draw_text(im, 103, 5, 'OSSUARY VOX IX', (186, 190, 188) if im is act else (96, 100, 100), (10, 10, 12))
    tb.paste(act, (27, 0)); tb.paste(ina, (27, 15))
    tb.paste(act, (27, 57)); tb.paste(ina, (27, 72))          # easter-egg bars mirror the normal ones
    for (sx, sy), name in (((0, 0), 'options'), ((9, 0), 'min'), ((18, 0), 'close'), ((0, 18), 'shade')):
        x, y = mw.TITLE_BTN[name]
        tb.paste(crop(R['norm'], x, y, 9, 9), (sx, sy))
        psx, psy = {'options': (0, 9), 'min': (9, 9), 'close': (18, 9), 'shade': (9, 18)}[name]
        tb.paste(crop(R['press'], x, y, 9, 9), (psx, psy))
    shade_bar(tb, glass)
    clut = crop(R['norm'], 10, 22, 8, 43)
    tb.paste(clut, (304, 0)); tb.paste(clut, (312, 0))
    for k, (dx, dy) in {'o': (304, 47), 'a': (312, 55), 'i': (320, 62), 'd': (328, 69), 'v': (336, 77)}.items():
        x, y, w, h = mw.CLUTTER[k]
        tb.paste(crop(R['press'], x, y, w, h), (dx, dy))
    save_bmp(tb, 'titlebar.bmp')

    # ---- cbuttons.bmp
    cb = Image.new('RGB', (136, 36), (0, 0, 0))
    srcx = {'prev': 0, 'play': 23, 'pause': 46, 'stop': 69, 'next': 92, 'eject': 114}
    for name, (x, y, w, h) in mw.BTN.items():
        cb.paste(crop(R['norm'], x, y, w, h), (srcx[name], 0))
        cb.paste(crop(R['press'], x, y, w, h), (srcx[name], 16 if name == 'eject' else 18))
    save_bmp(cb, 'cbuttons.bmp')

    # ---- shufrep.bmp
    sr = Image.new('RGB', (92, 85), (0, 0, 0))
    states = [R['norm'], R['press'], R['on'], R['onpress']]           # off, off+pressed, on, on+pressed
    for i, im in enumerate(states):
        sr.paste(crop(im, *mw.REP), (0, 15 * i))
        sr.paste(crop(im, *mw.SHUF), (28, 15 * i))
    for (sx, sy), im in (((0, 61), R['norm']), ((0, 73), R['on']), ((46, 61), R['press']), ((46, 73), R['onpress'])):
        pressed = sx == 46
        for dx, rect, word in ((0, mw.EQB, 'EQ'), (23, mw.PLB, 'PL')):
            plate = crop(im, *rect)
            oy = 4 if pressed else 3          # engraved letters sink with the pressed plate
            font.draw_text(plate, 9 + 0, oy + 1, word, ENGRAVE_HI)
            font.draw_text(plate, 9, oy, word, ENGRAVE)
            sr.paste(plate, (sx + dx, sy))
    save_bmp(sr, 'shufrep.bmp')

    # ---- posbar.bmp
    pb = Image.new('RGB', (307, 10), (0, 0, 0))
    pb.paste(crop(R['norm'], *mw.SEEK), (0, 0))
    pb.paste(crop(R['thumb'], mw.SEEK[0] + 100, 72, 29, 10), (248, 0))
    pb.paste(crop(R['thumbp'], mw.SEEK[0] + 100, 72, 29, 10), (278, 0))
    save_bmp(pb, 'posbar.bmp')

    # ---- volume.bmp / balance.bmp
    t = t0()
    vf = slider_frames(scenes['norm'], 'vol', mw.VOL)
    bf = slider_frames(scenes['norm'], 'bal', mw.BAL)
    say(f'slider frames: {time.time() - t:.1f}s')
    vthumb = crop(R['thumb'], mw.VOL[0] + 27, 58, 14, 11)
    vthumbp = crop(R['thumbp'], mw.VOL[0] + 27, 58, 14, 11)
    bthumb = crop(R['thumb'], mw.BAL[0] + 12, 58, 14, 11)
    bthumbp = crop(R['thumbp'], mw.BAL[0] + 12, 58, 14, 11)
    vb = Image.new('RGB', (68, 433), (0, 0, 0))
    for i, f in enumerate(vf):
        vb.paste(f, (0, 15 * i)); vb.paste(f.crop((0, 11, 68, 13)), (0, 15 * i + 13))
    vb.paste(vthumb, (15, 422)); vb.paste(vthumbp, (0, 422))
    save_bmp(vb, 'volume.bmp')
    bb = Image.new('RGB', (68, 433), (0, 0, 0))
    for i, f in enumerate(bf):
        bb.paste(f, (9, 15 * i)); bb.paste(f.crop((0, 11, 38, 13)), (9, 15 * i + 13))
    bb.paste(bthumb, (15, 422)); bb.paste(bthumbp, (0, 422))
    save_bmp(bb, 'balance.bmp')

    # ---- monoster.bmp
    ms = Image.new('RGB', (58, 24), (0, 0, 0))
    for (key, rect, sx, word, tx) in (('stereo', mw.STEREO, 0, 'STEREO', 0), ('mono', mw.MONO, 29, 'MONO', 0)):
        x, y, w, h = rect
        base = crop(R['norm'], x, y, w, h)
        for row, lit in ((0, True), (12, False)):
            im = base.copy()
            tw = len(word) * 5 - 1
            font.draw_text(im, (w - tw) // 2, 3, word, ECTO_FG if lit else (34, 70, 58), ECTO_SH if lit else None)
            ms.paste(im, (sx, row))
    save_bmp(ms, 'monoster.bmp')

    # ---- playpaus.bmp
    pp = Image.new('RGB', (42, 9), glass)
    pp.paste(icon_cell('play'), (0, 0)); pp.paste(icon_cell('pause'), (9, 0)); pp.paste(icon_cell('stop'), (18, 0))
    save_bmp(pp, 'playpaus.bmp')

    # ---- digits
    cells = [digit_cell(DIGITS[d]) for d in range(10)] + [digit_cell('')]
    ne = Image.new('RGB', (108, 13), glass)
    nb = Image.new('RGB', (99, 13), glass)
    for i, c in enumerate(cells):
        ne.paste(c, (9 * i, 0)); nb.paste(c, (9 * i, 0))
    ne.paste(minus_cell(), (99, 0))
    save_bmp(ne, 'nums_ex.bmp')
    save_bmp(nb, 'numbers.bmp')

    # ---- text.bmp
    save_bmp(make_text_bmp(glass), 'text.bmp')

    # ---- viscolor.txt : black crystal, ectoplasm trace, a red peak
    vis = [glass, (14, 34, 28)]
    top, bot = np.array([232, 255, 244]), np.array([15, 76, 59])
    for i in range(16):
        c = top + (bot - top) * (i / 15) ** 0.8
        vis.append(tuple(int(v) for v in c))
    vis += [(214, 255, 236), (150, 236, 200), (95, 216, 168), (52, 150, 116), (28, 92, 72)]
    vis.append((255, 59, 42))
    names = ['background', 'grid dots'] + [f'spectrum row {i}' for i in range(16)] + [f'trace {i}' for i in range(1, 6)] + ['peaks']
    with open(os.path.join(SKIN, 'viscolor.txt'), 'w', newline='\r\n') as f:
        for c, n_ in zip(vis, names):
            f.write(f'{c[0]},{c[1]},{c[2]}, // {n_}\n')

    # ---- pledit.txt (colours used by the playlist; its bitmap comes in a later milestone)
    with open(os.path.join(SKIN, 'pledit.txt'), 'w', newline='\r\n') as f:
        f.write('[Text]\nNormal=#8FD9B6\nCurrent=#FF5A48\nNormalBG=#07090A\nSelectedBG=#2A1012\nFont=Lucida Console\n')

    # ---- region.txt
    region_txt, rmask = make_regions(scenes['norm'], tb)
    with open(os.path.join(SKIN, 'region.txt'), 'w', newline='\r\n') as f:
        f.write(region_txt)

    # ---- readme inside the skin
    with open(os.path.join(SKIN, 'readme.txt'), 'w', newline='\r\n') as f:
        f.write('OSSUARY VOX IX\nReliquary receiver of the Ordo Telemetriae, 1974.\n'
                'Built for listening to the voices in the static. It also plays your music.\n\n'
                'Classic skin for WACUP / Winamp 2.x. Best with the oscilloscope visualizer in Lines mode.\n')

    import cursors
    say(f'cursors: {cursors.build_cursors(SKIN, PREV)} written')
    package()
    previews(R, main, rmask, tb, cb)
    say(f'total {time.time() - T:.1f}s')


def cap_glyph(sc, name, bx, by, pressed):
    """Engraved mark on a 9x9 title cap: min = low bar, shade = two bars, unshade = one
    open frame, close = cross. Returns the mask so it can glow when pressed."""
    if name == 'min':
        return sc.rect(bx + 2.2, by + 5.4, bx + 6.8, by + 6.8, mat=mw.IRON, height=0.8, mode='carve', profile='flat')
    if name == 'shade':
        m = sc.rect(bx + 2.2, by + 2.2, bx + 6.8, by + 3.6, mat=mw.IRON, height=0.8, mode='carve', profile='flat')
        return m | sc.rect(bx + 2.2, by + 5.4, bx + 6.8, by + 6.8, mat=mw.IRON, height=0.8, mode='carve', profile='flat')
    if name == 'unshade':
        return sc._mask(lambda d, s: d.rectangle([s(bx + 2.2), s(by + 2.2), s(bx + 6.8), s(by + 6.8)], outline=255, width=int(s(1.2))), 2)
    m = sc.stroke([(bx + 2.4, by + 2.4), (bx + 6.6, by + 6.6)], 1.3, mat=mw.IRON, height=0.8, mode='carve', profile='flat')
    return m | sc.stroke([(bx + 6.6, by + 2.4), (bx + 2.4, by + 6.6)], 1.3, mat=mw.IRON, height=0.8, mode='carve', profile='flat')


def shade_bar(tb, glass):
    """Window-shade title bars (active / inactive), the unshade button (normal + pressed),
    the mini seek track and its thumbs."""
    for row, active, pressed in ((29, True, False), (42, False, False), (None, True, True)):
        sc = Scene(275, 14, seed=11)
        sc.tube([(2, 7.5), (272, 7.5)], 1.5, mat=mw.SINEW, flat=0.9)
        for x in (20, 31, 42, 53, 64):
            mw.vertebra(sc, x, 7.4, lean=1.4, scale=0.82)
        sc.rect(76, 2, 166, 12.5, r=2.2, mat=mw.SILVER, height=2.4, bevel=0.9)
        sc.rect(78.5, 4.2, 118.5, 10.4, r=1, mat=GLASS, height=0, mode='set', profile='flat', base=1.0)
        sc.rect(125, 3.6, 162, 11, r=1, mat=GLASS, height=0, mode='set', profile='flat', base=1.0)
        sc.rect(166, 2, 242, 12.5, r=2.2, mat=mw.SILVER, height=2.4, bevel=0.9)
        for i, gx in enumerate((171, 179, 187, 197, 205, 213)):   # mini transport studs
            sc.ellipse(gx, 7.2, 2.6, 3.0, mat=mw.BONE, height=2.0, profile='round', bevel=None)
        sc.rect(225, 3.2, 244, 11.4, r=1.2, mat=GLASS, height=0, mode='set', profile='flat', base=1.0)
        ox, oy = 6, 3
        sc.ellipse(ox + 4.5, oy + 4.5, 4.4, 4.4, mat=mw.SILVER, height=3.4, profile='round', bevel=None)
        eye = sc.ellipse(ox + 4.5, oy + 4.5, 1.7, 1.7, mat=GLASS, height=0.8, mode='carve')
        if active:
            sc.glow(eye, mw.RED * 0.6, 1.0, 1.0)
        for name in ('min', 'shade', 'close'):
            bx, by = mw.TITLE_BTN[name]
            sc.rect(bx + 0.2, by + 0.2, bx + 8.8, by + 8.8, r=2, mat=mw.SILVER, height=1.3 if pressed else 2.8, bevel=1.1)
            g = cap_glyph(sc, 'unshade' if name == 'shade' else name, bx, by, pressed)
            if name == 'shade' and pressed:
                sc.glow(g, mw.RED, 1.0, 0.8)
        im = img(sc.render(light_gain=1.0 if active else 0.72, env_gain=1.0 if active else 0.7))
        if pressed:
            tb.paste(im.crop((254, 3, 263, 12)), (9, 27))       # unshade, pressed
            continue
        tb.paste(im, (27, row))
        if active:
            tb.paste(im.crop((254, 3, 263, 12)), (0, 27))       # unshade, normal
            # mini seek: the glass slot, and three lamp-bead thumbs (left / middle / right of travel)
            tb.paste(im.crop((226, 4, 243, 11)), (0, 36))
            for sx in (17, 20, 23):
                th = Image.new('RGB', (3, 7), glass)
                p = th.load()
                for yy in range(1, 6):
                    p[1, yy] = (255, 84, 60) if 2 <= yy <= 4 else (150, 40, 30)
                    p[0, yy] = p[2, yy] = (110, 30, 24) if 2 <= yy <= 4 else glass
                tb.paste(th, (sx, 36))


def make_regions(scene, tb):
    s = SCALE
    cov = (scene.mat != 0).reshape(116, s, 275, s).mean(axis=(1, 3))
    mask = cov >= 0.5
    from scipy import ndimage
    mask = ndimage.binary_closing(mask, structure=np.ones((3, 3))) | mask
    mask = ndimage.binary_opening(mask, structure=np.ones((2, 2))) | (cov >= 0.85)
    # every functional rect must be fully visible and clickable
    fr = [(6, 3, 9, 9), (244, 3, 29, 9), (10, 22, 8, 43), (24, 43, 76, 16), (36, 26, 64, 13), (26, 28, 9, 9),
          (111, 27, 154, 6), (111, 43, 15, 6), (156, 43, 10, 6), mw.MONO, mw.STEREO, mw.VOL, mw.BAL, mw.EQB, mw.PLB,
          mw.SEEK, mw.SHUF, mw.REP] + list(mw.BTN.values())
    for x, y, w, h in fr:
        mask[y:y + h, x:x + w] = True
    # drop specks
    lab, n = ndimage.label(mask)
    sizes = ndimage.sum(mask, lab, range(1, n + 1))
    for i, sz in enumerate(sizes, 1):
        if sz < 12:
            mask[lab == i] = False
    exact = regions.region_polys(mask)
    polys = regions.region_polys(mask, eps=0.9)
    e_alt = int((regions.rasterize(exact, mask.shape) != mask).sum())
    back = regions.rasterize(polys, mask.shape)
    diff = int((back != mask).sum())
    diff_w = int((regions.rasterize(polys, mask.shape, 'winding') != back).sum())
    npts = sum(len(p) for p in polys)
    say(f'region [Normal]: exact trace {sum(len(p) for p in exact)} pts / {e_alt} px off; '
        f'simplified {len(polys)} polygons, {npts} points, {diff} px off the mask, '
        f'alternate-vs-winding difference {diff_w} px, {int((~back).sum())} transparent px')
    lost = [r for r in fr if not back[r[1]:r[1] + r[3], r[0]:r[0] + r[2]].all()]
    if lost:
        say(f'WARNING simplified region clips functional rects {lost}; using exact trace')
        polys, back = exact, regions.rasterize(exact, mask.shape)
    else:
        say('region check: every functional rect is fully inside the region')
    mask = back   # preview exactly what the polygons produce
    Image.fromarray((mask * 255).astype(np.uint8)).resize((275 * 3, 116 * 3), Image.NEAREST).save(os.path.join(PREV, 'region_mask_3x.png'))
    shade = [(0, 0, 275, 14)]
    txt = ('; OSSUARY VOX IX window shapes, generated by scripts/build.py from the rendered geometry.\n'
           '; Polygons never overlap (holes are split along vertical seams).\n')
    txt += regions.section('Normal', polys)
    return txt, mask


def package():
    path = os.path.join(DIST, NAME + '.wsz')
    with zipfile.ZipFile(path, 'w', zipfile.ZIP_DEFLATED) as z:
        for fn in sorted(os.listdir(SKIN)):
            z.write(os.path.join(SKIN, fn), fn)
    say(f'packaged {path} ({os.path.getsize(path) // 1024} KB)')


def previews(R, main, rmask, tb, cb):
    """Composite the window the way the player draws it (main.bmp + title bar + buttons),
    clipped by the region, over a desktop-like background."""
    os.makedirs(PREV, exist_ok=True)
    comp = main.copy()
    comp.paste(tb.crop((27, 0, 302, 14)), (0, 0))
    for name, (x, y, w, h) in mw.BTN.items():
        sx = {'prev': 0, 'play': 23, 'pause': 46, 'stop': 69, 'next': 92, 'eject': 114}[name]
        comp.paste(cb.crop((sx, 0, sx + w, h)), (x, y))
    bg = Image.new('RGB', (275, 116), (58, 110, 165))
    bgp = bg.load()
    for y in range(116):
        for x in range(275):
            if ((x // 8) + (y // 8)) % 2:
                bgp[x, y] = (48, 96, 150)
    alpha = Image.fromarray((rmask * 255).astype(np.uint8))
    out = Image.composite(comp, bg, alpha)
    out.save(os.path.join(PREV, 'main_composite_1x.png'))
    out.resize((275 * 3, 116 * 3), Image.NEAREST).save(os.path.join(PREV, 'main_composite_3x.png'))
    main.resize((275 * 3, 116 * 3), Image.NEAREST).save(os.path.join(PREV, 'main_bmp_3x.png'))


if __name__ == '__main__':
    build()
