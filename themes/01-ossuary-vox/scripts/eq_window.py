"""Equalizer of OSSUARY VOX IX: the Chorus Ossium.

Ten finger bones stand in calibrated reliquary rails; each band's level is an
ectoplasm column rising in the rail's glass channel, and the knuckle riding the
rail is the thumb. The fingertips hang free below the rails (region.txt), each
engraved with its frequency.

Functional rectangles are the fixed classic layout (docs/SKIN-FORMAT.md).
"""
import numpy as np
from relief import Scene, BONE, SILVER, GOLD, GLASS, SINEW, IRON, hexc
import main_window as mw

W, H = 275, 116
ON_BTN, AUTO_BTN = (14, 18, 26, 12), (40, 18, 32, 12)
PRESETS = (217, 18, 44, 12)
GRAPH = (86, 17, 113, 19)
PREAMP_X = 21
BAND_X = [78 + 18 * i for i in range(10)]
SLIDER_Y, SLIDER_W, SLIDER_H = 38, 14, 63
TITLE_BTN = {'shade': (254, 3), 'close': (264, 3)}
FREQ = ['60', '170', '310', '600', '1K', '3K', '6K', '12K', '14K', '16K']
PLAQUE = (99, 2, 176, 12.5)
TITLE_TEXT = 'CHORUS OSSIUM'

ECTO = hexc('#bff7dc')
ECTO_LOW = hexc('#3fae86')


def thumb_center_y(k):
    """Centre (window y) of the knuckle for slider frame k (0 = -12 dB, 27 = +12 dB)."""
    db = k / 27 * 24 - 12
    ty = round((12 - db) / 24 * 51)
    return SLIDER_Y + ty + 5.5


def rail(sc, x, y=SLIDER_Y):
    """One reliquary rail: a silver plate exactly the slider's 14x63 cell, with an
    iron slot and a glass channel."""
    sc.rect(x + 0.3, y + 0.3, x + SLIDER_W - 0.3, y + SLIDER_H - 0.3, r=3.2, mat=SILVER, height=2.6, mode='set',
            profile='bevel', bevel=1.0, base=0.6)
    sc.rect(x + 4.4, y + 3.0, x + 9.6, y + SLIDER_H - 3.0, r=2.4, mat=IRON, height=1.6, mode='carve', profile='bevel', bevel=0.6)
    sc.rect(x + 5.4, y + 4.0, x + 8.6, y + SLIDER_H - 4.0, r=1.4, mat=GLASS, height=0, mode='set', profile='flat', base=1.0)
    # calibration notches on the plate: +12, 0, -12
    for k in (27, 13.5, 0):
        ty = thumb_center_y(k) - SLIDER_Y + y
        for xa, xb in ((x + 1.6, x + 3.6), (x + 10.4, x + 12.4)):
            sc.stroke([(xa, ty), (xb, ty)], 0.55, mat=IRON, height=0.5, mode='carve', profile='flat')


def fill_column(sc, x, k):
    """Ectoplasm rising in the channel from the floor of the rail to the knuckle."""
    top = thumb_center_y(k)
    bot = SLIDER_Y + SLIDER_H - 4.4
    frac = k / 27
    col = ECTO_LOW * (1 - frac) + ECTO * frac
    sc.glow(sc.mask_rect(x + 5.8, top, x + 8.2, bot), col * (0.35 + 0.5 * frac), 1.0, 0.45)
    if k >= 21:                                    # strong boost: the column's crown turns sanctuary red
        sc.glow(sc.mask_rect(x + 5.8, top, x + 8.2, top + 3), mw.RED * 0.25 * (k - 20) / 7, 1.0, 0.5)


def knuckle(sc, cx, cy, pressed=False):
    """Slider thumb: the head of a phalanx seen end-on, with a lamp bead in the joint."""
    sc.ellipse(cx, cy, 5.3, 5.1, mat=BONE, height=4.2, mode='set', profile='round', bevel=None, base=1.6)
    sc.tube([(cx - 3.6, cy - 0.2), (cx + 3.6, cy - 0.2)], 0.7, mat=BONE, flat=0.7, mode='carve', tint=0.6)
    bead = sc.ellipse(cx, cy + 1.6, 1.3, 1.1, mat=GLASS, height=0.6, mode='carve')
    sc.glow(bead, mw.RED if pressed else mw.RED_DIM, 1.0, 0.5)


def title_bar(sc, active=True, pressed=()):
    sc.tube([(2, 7.6), (272, 7.6)], 1.5, mat=SINEW, flat=0.9)
    for x in (22, 36, 50, 64, 78):
        mw.vertebra(sc, x, 7.4, lean=1.6, scale=0.84)
    for x in (196, 210, 224, 238):
        mw.vertebra(sc, x, 7.4, lean=-1.6, scale=0.84)
    sc.rect(*PLAQUE, r=2.4, mat=SILVER, height=2.6, bevel=1.0)
    sc.rect(PLAQUE[0] + 2, 4, PLAQUE[2] - 2, 10.5, r=1.4, mat=IRON, height=0.7, mode='carve')
    for gx in (PLAQUE[0] - 4.5, PLAQUE[2] + 4.5):
        sc.ellipse(gx, 7.3, 2.4, 2.4, mat=GOLD, height=2.6, profile='round', bevel=None)
    # the Order's eye, ornamental on this window
    sc.ellipse(10.5, 7.5, 4.4, 4.4, mat=SILVER, height=3.4, profile='round', bevel=None)
    eye = sc.ellipse(10.5, 7.5, 1.7, 1.7, mat=GLASS, height=0.8, mode='carve')
    sc.glow(eye, mw.RED * (0.6 if active else 0.15), 1.0, 1.0)
    for name, (bx, by) in TITLE_BTN.items():
        dn = name in pressed
        sc.rect(bx + 0.2, by + 0.2, bx + 8.8, by + 8.8, r=2, mat=SILVER, height=1.3 if dn else 2.8, bevel=1.1)
        g = cap_glyph(sc, name, bx, by)
        if dn:
            sc.glow(g, mw.RED, 1.0, 0.8)
    if active:
        for x in (22, 36, 50, 64, 78, 196, 210, 224, 238):
            sc.glow(sc.mask_rect(x + 5.2, 7.0, x + 6.4, 8.2), mw.RED * 0.45, 1.0, 1.4)


def cap_glyph(sc, name, bx, by):
    if name == 'min':
        return sc.rect(bx + 2.2, by + 5.4, bx + 6.8, by + 6.8, mat=IRON, height=0.8, mode='carve', profile='flat')
    if name == 'shade':
        m = sc.rect(bx + 2.2, by + 2.2, bx + 6.8, by + 3.6, mat=IRON, height=0.8, mode='carve', profile='flat')
        return m | sc.rect(bx + 2.2, by + 5.4, bx + 6.8, by + 6.8, mat=IRON, height=0.8, mode='carve', profile='flat')
    if name == 'unshade':
        m = sc._mask(lambda d, s: d.rectangle([s(bx + 2.0), s(by + 2.0), s(bx + 7.0), s(by + 7.0)], outline=255, width=int(s(1.4))), 2)
        sc.shape(m, mat=IRON, height=0.8, mode='carve', profile='flat')
        return m
    m = sc.stroke([(bx + 2.4, by + 2.4), (bx + 6.6, by + 6.6)], 1.3, mat=IRON, height=0.8, mode='carve', profile='flat')
    return m | sc.stroke([(bx + 6.6, by + 2.4), (bx + 2.4, by + 6.6)], 1.3, mat=IRON, height=0.8, mode='carve', profile='flat')


def key(sc, rect, pressed=False, lamp_on=None):
    """A bone key in a silver bezel (ON / AUTO / PRESETS). Engraved words are added at 1x."""
    x, y, w, h = rect
    sc.rect(x + 0.3, y + 0.3, x + w - 0.3, y + h - 0.3, r=2.6, mat=SILVER, height=2.6, mode='set', profile='bevel', bevel=0.9)
    sc.rect(x + 1.6, y + 1.6, x + w - 1.6, y + h - 1.6, r=2.0, mat=BONE, height=(1.3 if pressed else 3.0),
            mode='set', profile='round', bevel=1.8, base=1.2)
    if lamp_on is not None:
        lamp = sc.ellipse(x + 5.0, y + h / 2 + (0.5 if pressed else 0), 1.6, 1.6, mat=GLASS, height=0.8, mode='carve')
        if lamp_on:
            sc.glow(lamp, mw.RED, 1.0, 0.9)
        elif pressed:
            sc.glow(lamp, mw.RED * 0.3, 1.0, 0.5)


def build(state=None):
    st = {'pressed': set(), 'on': set(), 'active': True}
    st.update(state or {})
    P, ON = st['pressed'], st['on']
    sc = Scene(W, H, seed=23)
    title_bar(sc, st['active'], P)

    # ---- body: a reliquary case hung from the spine
    body = [(1, 108), (1, 19), (5, 15), (270, 15), (274, 19), (274, 104), (268, 108)]
    sc.poly(body, mat=SILVER, height=3.0, profile='bevel', bevel=1.4)
    for x, top in ((30, 11), (120, 11.5), (182, 11.5), (262, 11)):          # struts from the spine
        sc.tube([(x, top), (x + 0.4, 14), (x + 0.8, 17.5)], 1.4, 1.8, BONE, flat=0.95)
    # control strip
    sc.rect(4, 16.2, 271, 32.4, r=2.0, mat=SILVER, height=0.7, mode='carve', profile='bevel', bevel=0.6)
    sc.tube([(6, 33.4), (269, 33.4)], 0.55, mat=GOLD, flat=1.0, base=2.4)
    key(sc, ON_BTN, 'on' in P, lamp_on=('on' in ON))
    key(sc, AUTO_BTN, 'auto' in P, lamp_on=('auto' in ON))
    key(sc, PRESETS, 'presets' in P)
    gx, gy, gw, gh = GRAPH
    sc.rect(gx - 1.0, gy - 0.6, gx + gw + 1.0, gy + gh + 0.6, r=1.6, mat=IRON, height=1.4, mode='carve', profile='bevel', bevel=0.5)
    sc.rect(gx, gy, gx + gw, gy + gh, r=1.0, mat=GLASS, height=0, mode='set', profile='flat', base=1.0)
    for x in (gx - 5.5, gx + gw + 5.5):
        sc.ellipse(x, gy + gh / 2, 2.2, 2.2, mat=GOLD, height=2.4, profile='round', bevel=None)
    sc.ellipse(208.5, 24, 3.6, 3.6, mat=BONE, height=2.6, profile='round', bevel=None)   # the knot of the chorus
    sc.ellipse(208.5, 24, 1.2, 1.2, mat=IRON, height=0.6, mode='carve')

    # choir stall: the dark recess the rails stand in
    sc.rect(4, 35.2, 271, 103.2, r=2.6, mat=IRON, height=1.8, mode='carve', profile='bevel', bevel=0.8)
    # calibration lines across the stall at +12 / 0 / -12, engraved in the iron floor
    for k in (27, 13.5, 0):
        ty = thumb_center_y(k)
        sc.stroke([(57, ty), (74, ty)], 0.5, mat=SILVER, height=0.15, mode='add', profile='flat')
        for xx in BAND_X[:-1]:
            sc.stroke([(xx + 14.6, ty), (xx + 17.4, ty)], 0.5, mat=SILVER, height=0.15, mode='add', profile='flat')
    rail(sc, PREAMP_X)
    for x in BAND_X:
        rail(sc, x)

    # ---- fingertips hanging below the rails (frequency labels engraved at 1x)
    for x in [PREAMP_X] + BAND_X:
        cx = x + SLIDER_W / 2
        sc.rect(cx - 7.0, 100.5, cx + 7.0, 113.8, r=3.4, mat=BONE, height=3.4, mode='max', profile='round', bevel=3.0, base=0.6)
        sc.tube([(cx - 5.0, 101.2), (cx + 5.0, 101.2)], 0.9, mat=BONE, flat=0.7, mode='carve', tint=0.6)   # the joint line
    # the left pillar continues from the main window
    sc.tube([(4.5, 15), (4.6, 70), (3.6, 114.5)], 3.0, 2.0, BONE, flat=0.95)
    for yy in range(20, 112, 7):
        sc.tube([(2.0, yy), (7.4, yy + 0.8)], 0.55, mat=BONE, flat=0.6, mode='carve', tint=0.55)
    # right: a short reliquary foot with the Order's halo in miniature
    sc.ellipse(264, 108, 6.5, 6.5, mat=GOLD, height=2.4, profile='round', bevel=1.8)
    sc.ellipse(264, 108, 2.4, 2.4, mat=SILVER, height=2.6, profile='round', bevel=None, base=0.6)
    oc = sc.ellipse(264, 108, 1.1, 1.1, mat=GLASS, height=0.8, mode='carve')
    sc.glow(oc, mw.ECTO_DIM, 1.0, 1.0)
    return sc


def shade_bar(active=True, pressed=()):
    """EQ window-shade bar (275x14): spine, volume and balance channels, caps."""
    sc = Scene(275, 14, seed=29)
    sc.tube([(2, 7.5), (272, 7.5)], 1.5, mat=SINEW, flat=0.9)
    for x in (20, 33, 46):
        mw.vertebra(sc, x, 7.4, lean=1.4, scale=0.8)
    sc.ellipse(8.5, 7.5, 4.2, 4.2, mat=SILVER, height=3.4, profile='round', bevel=None)
    eye = sc.ellipse(8.5, 7.5, 1.6, 1.6, mat=GLASS, height=0.8, mode='carve')
    sc.glow(eye, mw.RED * (0.6 if active else 0.15), 1.0, 1.0)
    for a, b in ((58, 161), (161.5, 210)):
        sc.rect(a, 1.6, b, 12.6, r=2.2, mat=SILVER, height=2.4, bevel=0.9)
    sc.rect(60.4, 3.2, 158.6, 11.0, r=1.2, mat=IRON, height=1.0, mode='carve', profile='bevel', bevel=0.5)
    sc.rect(61, 3.6, 158, 10.6, r=1, mat=GLASS, height=0, mode='set', profile='flat', base=1.0)
    sc.rect(163.4, 3.2, 207.6, 11.0, r=1.2, mat=IRON, height=1.0, mode='carve', profile='bevel', bevel=0.5)
    sc.rect(164, 3.6, 207, 10.6, r=1, mat=GLASS, height=0, mode='set', profile='flat', base=1.0)
    for x in (222, 236):
        mw.vertebra(sc, x, 7.4, lean=-1.4, scale=0.8)
    for name, (bx, by) in TITLE_BTN.items():
        dn = name in pressed
        sc.rect(bx + 0.2, by + 0.2, bx + 8.8, by + 8.8, r=2, mat=SILVER, height=1.3 if dn else 2.8, bevel=1.1)
        g = cap_glyph(sc, 'unshade' if name == 'shade' else name, bx, by)
        if dn:
            sc.glow(g, mw.RED, 1.0, 0.8)
    return sc


THUMB_CY = 26.5


def thumb_scene():
    """A rail with two knuckles (normal, pressed) to cut the 11x11 thumb sprites from."""
    sc = Scene(32, 80, seed=23)
    sc.rect(0, 0, 32, 80, mat=IRON, height=0.2, mode='set', profile='flat')
    rail(sc, 2, 8)
    rail(sc, 17, 8)
    knuckle(sc, 2 + 7, THUMB_CY, False)        # crop rows 21..32 hold no calibration notch
    knuckle(sc, 17 + 7, THUMB_CY, True)
    return sc
