"""VESPERTINE: geometry of the freeform player, built with the OSSUARY relief renderer.

One window, one silhouette: a gothic shield (the body) with a rose window for the
visualizer, flanked by two bat-wing panels. The left wing holds the equalizer and
the right wing holds volume, balance and the window toggles. Everything outside
the silhouette is real transparency (PNG alpha, layout desktopalpha="1").

All coordinates are logical skin pixels.
"""
import os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', '..', 'ossuary-vox', 'scripts'))
from relief import Scene, VOID, BONE, SILVER, GOLD, GLASS, SINEW, IRON, hexc   # noqa: E402

W, H = 470, 282          # canvas, with room for the soft shadow
RED = hexc('#ff2a1c') * 4.0
GOLD_GLOW = hexc('#ffc870')

BODY = [(160, 72), (172, 42), (196, 20), (231, 6), (266, 20), (290, 42), (302, 72),
        (302, 206), (284, 246), (231, 272), (178, 246), (160, 206)]
ROSE_C, ROSE_R = (231, 98), 50
VIS = (195, 78, 72, 40)
TIME = (194, 152, 74, 22)
TITLE = (168, 180, 126, 14)
SEEK = (170, 198, 122, 10)
TRANSPORT = [('prev', 181), ('play', 206), ('pause', 231), ('stop', 256), ('next', 281)]
TRANSPORT_Y, TRANSPORT_R = 222, 10.5

# wings: an arm sweeping up to a clawed wrist, finger bones fanning out to scalloped tips
WRIST = (70, 30)
TIPS = [(4, 40), (6, 192), (58, 214), (110, 220), (152, 212)]


def mirror(pts, left):
    return pts if left else [(462 - x, y) for x, y in pts]


def wing(left=True):
    pts = [(162, 74), (120, 50), WRIST, (50, 12), (42, 22), TIPS[0], (12, 112), TIPS[1], (34, 182),
           TIPS[2], (84, 190), TIPS[3], (130, 194), TIPS[4], (162, 204)]
    return mirror(pts, left)

PANEL_L = (20, 64, 140, 162)          # x0, y0, x1, y1 of the left wing's lacquer panel
PANEL_R = (W - 8 - 140, 64, W - 8 - 20, 162)
EQ_Y0, EQ_H = 74, 78                   # slider track top / height
EQ_X = [28] + [50 + 9 * i for i in range(10)]          # preamp, then bands (w 7)
VOL = (PANEL_R[0] + 10, EQ_Y0, 9, EQ_H)                 # vertical volume
PAN = (PANEL_R[0] + 30, 146, 82, 9)
TOGGLES = [('pl', 0, 0), ('ml', 1, 0), ('shuf', 0, 1), ('rep', 1, 1), ('eject', 0, 2), ('eq', 1, 2)]
TOG_X0, TOG_Y0, TOG_W, TOG_H, TOG_DX, TOG_DY = PANEL_R[0] + 34, 72, 36, 18, 41, 23
WIN_BTN = {'menu': (44, 14), 'min': (402, 22), 'close': (418, 14)}   # gems on the claws


def toggle_rect(c, r):
    return (TOG_X0 + c * TOG_DX, TOG_Y0 + r * TOG_DY, TOG_W, TOG_H)


def filigree(sc, pts, r=0.7):
    sc.tube(pts, r, mat=GOLD, flat=1.0, base=3.2)


def gem(sc, cx, cy, r, color, lit=1.0):
    sc.ellipse(cx, cy, r + 1.4, r + 1.4, mat=GOLD, height=3.0, profile='round', bevel=None, base=2.0)
    g = sc.ellipse(cx, cy, r, r, mat=GLASS, height=2.4, mode='set', profile='round', bevel=None, base=2.6)
    sc.glow(g, color * lit, 1.0, 1.0)
    return g


def build(state=None):
    st = {'pressed': set(), 'hover': set(), 'on': set()}
    st.update(state or {})
    P, HV, ON = st['pressed'], st['hover'], st['on']
    sc = Scene(W, H, scale=4, seed=71)

    # ---------------- wings (behind the body)
    for left in (True, False):
        pts = wing(left)
        sc.poly(pts, mat=SINEW, height=1.6, profile='bevel', bevel=2.4)          # crimson membrane
        wx, wy = mirror([WRIST], left)[0]
        sc.tube(mirror([(162, 76), (118, 52), WRIST], left), 2.6, 2.0, SILVER, flat=0.95, base=1.4)   # arm
        sc.tube(mirror([WRIST, (56, 18), (48, 10)], left), 2.0, 0.6, SILVER, flat=0.95, base=1.4)      # claw
        for tx, ty in TIPS:                                                                         # fingers
            mx, my = (WRIST[0] + tx) / 2 + 4, (WRIST[1] + ty) / 2 - 4
            sc.tube(mirror([WRIST, (mx, my), (tx, ty)], left), 1.8, 0.5, SILVER, flat=0.95, base=1.6)
        sc.ellipse(wx, wy, 4.2, 4.2, mat=GOLD, height=4.4, profile='round', bevel=None, base=1.4)     # wrist boss
        px0, py0, px1, py1 = PANEL_L if left else PANEL_R
        sc.rect(px0 - 3, py0 - 3, px1 + 3, py1 + 3, r=6, mat=GOLD, height=3.2, mode='set', profile='bevel', bevel=1.2, base=1.6)
        sc.rect(px0, py0, px1, py1, r=4, mat=IRON, height=2.2, mode='set', profile='bevel', bevel=0.8, base=2.6)
        for cx_, cy_ in ((px0 - 1, py0 - 1), (px1 + 1, py0 - 1), (px0 - 1, py1 + 1), (px1 + 1, py1 + 1)):
            sc.ellipse(cx_, cy_, 3.0, 3.0, mat=GOLD, height=4.6, profile='round', bevel=None, base=1.6)
    for name, (cx, cy) in WIN_BTN.items():                                     # gold stalks to the claw gems
        left = cx < 231
        sc.tube(mirror([(48, 12), (46, 14)] if name != 'min' else [(56, 22), (60, 22)], left), 1.2, mat=GOLD, flat=1.0, base=2.0)

    # ---------------- equalizer tracks (left panel)
    for i, x in enumerate(EQ_X):
        sc.rect(x + 1.5, EQ_Y0, x + 5.5, EQ_Y0 + EQ_H, r=2, mat=IRON, height=1.0, mode='carve', profile='bevel', bevel=0.5)
        sc.rect(x + 2.5, EQ_Y0 + 1, x + 4.5, EQ_Y0 + EQ_H - 1, r=1, mat=GLASS, height=0, mode='set', profile='flat', base=1.0)
        if i == 0:
            sc.tube([(x + 9, EQ_Y0 + 2), (x + 9, EQ_Y0 + EQ_H - 2)], 0.5, mat=GOLD, flat=1.0, base=2.4)
    for yy in (EQ_Y0 + 4, EQ_Y0 + EQ_H / 2, EQ_Y0 + EQ_H - 4):        # +12 / 0 / -12 ticks
        sc.stroke([(PANEL_L[0] + 2, yy), (PANEL_L[0] + 5, yy)], 0.6, mat=GOLD, height=0.6, mode='add', profile='flat')
        sc.stroke([(PANEL_L[2] - 5, yy), (PANEL_L[2] - 2, yy)], 0.6, mat=GOLD, height=0.6, mode='add', profile='flat')

    # ---------------- right panel: volume, balance, toggle plates
    x, y, w, h = VOL
    sc.rect(x + 1.5, y, x + w - 1.5, y + h, r=2.4, mat=IRON, height=1.0, mode='carve', profile='bevel', bevel=0.5)
    sc.rect(x + 3, y + 1, x + w - 3, y + h - 1, r=1, mat=GLASS, height=0, mode='set', profile='flat', base=1.0)
    x, y, w, h = PAN
    sc.rect(x, y + 2, x + w, y + h - 2, r=2.4, mat=IRON, height=1.0, mode='carve', profile='bevel', bevel=0.5)
    sc.rect(x + 1, y + 3.5, x + w - 1, y + h - 3.5, r=1, mat=GLASS, height=0, mode='set', profile='flat', base=1.0)
    for name, c, r in TOGGLES:
        tx, ty, tw, th = toggle_rect(c, r)
        dn = name in P
        sc.rect(tx, ty, tx + tw, ty + th, r=3, mat=GOLD, height=2.6, mode='set', profile='bevel', bevel=0.9, base=1.6)
        sc.rect(tx + 1.6, ty + 1.6, tx + tw - 1.6, ty + th - 1.6, r=2.2, mat=IRON, height=(1.4 if dn else 2.8),
                mode='set', profile='bevel', bevel=1.0, base=1.8)
        lamp = sc.ellipse(tx + 6, ty + th / 2 + (0.4 if dn else 0), 1.8, 1.8, mat=GLASS, height=0.8, mode='carve')
        if name in ON or dn:
            sc.glow(lamp, RED * (1.0 if name in ON else 0.35), 1.0, 0.9)
        if name in HV:
            sc.glow(sc.mask_rect(tx + 2, ty + 2, tx + tw - 2, ty + th - 2), GOLD_GLOW * 0.05, 1.0, 0.6)

    # ---------------- window gems on the wing tips: menu (left), minimize + close (right)
    for name, (cx, cy) in WIN_BTN.items():
        dn = name in P
        col = RED if name == 'close' else GOLD_GLOW * 1.6
        gem(sc, cx, cy, 4.0, col, (1.0 if dn else 0.45) + (0.3 if name in HV else 0))

    # ---------------- body: the shield
    sc.poly(BODY, mat=IRON, height=4.2, profile='bevel', bevel=2.2)
    inner = [(x * 0.94 + 231 * 0.06, y * 0.95 + 139 * 0.05) for x, y in BODY]
    sc.poly(inner, mat=IRON, height=0.6, mode='carve', profile='bevel', bevel=0.8)
    filigree(sc, BODY + [BODY[0]], 1.0)
    filigree(sc, inner + [inner[0]], 0.5)
    # gothic arches flanking the rose window, silver
    for sgn in (-1, 1):
        x0 = 231 + sgn * 58
        sc.tube([(x0, 150), (x0, 92), (x0 + sgn * -4, 74), (231 + sgn * 40, 54)], 1.1, mat=SILVER, flat=1.0, base=2.6)
    # crown of three gold spikes around the apex gem, cross finial at the foot
    for dx, ln in ((-8, 8), (0, 12), (8, 8)):
        sc.tube([(231 + dx, 16), (231 + dx * 1.2, 16 - ln)], 1.4, 0.3, GOLD, flat=1.0, base=3.6)
    sc.tube([(231, 252), (231, 270)], 1.3, mat=GOLD, flat=1.0, base=3.8)
    sc.tube([(224, 258), (238, 258)], 1.3, mat=GOLD, flat=1.0, base=3.8)
    # spire crockets along the arch, and the sanctuary gem at the apex
    for (ax, ay), (bx, by) in zip(BODY[1:3], BODY[2:4]):
        for t in (0.35, 0.7):
            px, py = ax + (bx - ax) * t, ay + (by - ay) * t
            sc.tube([(px, py), (px - 2.4, py - 2.6), (px - 1.2, py - 4.6)], 1.0, 0.4, GOLD, flat=1.0, base=3.6)
            qx = 2 * 231 - px
            sc.tube([(qx, py), (qx + 2.4, py - 2.6), (qx + 1.2, py - 4.6)], 1.0, 0.4, GOLD, flat=1.0, base=3.6)
    gem(sc, 231, 24, 4.4, RED, 0.9)

    # rose window: gold tracery ring with twelve lobes around the glass
    cx, cy = ROSE_C
    sc.ellipse(cx, cy, ROSE_R, ROSE_R, mat=GOLD, height=3.6, profile='round', bevel=2.4, base=1.0)
    for k in range(12):
        a = k * np.pi / 6
        sc.ellipse(cx + np.cos(a) * (ROSE_R - 2), cy + np.sin(a) * (ROSE_R - 2), 4.2, 4.2, mat=GOLD, height=4.0, profile='round', bevel=None, base=1.0)
        sc.ellipse(cx + np.cos(a) * (ROSE_R - 2), cy + np.sin(a) * (ROSE_R - 2), 1.6, 1.6, mat=IRON, height=1.0, mode='carve')
    sc.ellipse(cx, cy, ROSE_R - 6, ROSE_R - 6, mat=IRON, height=1.8, mode='carve', profile='bevel', bevel=0.8)
    sc.ellipse(cx, cy, ROSE_R - 7.5, ROSE_R - 7.5, mat=GLASS, height=0, mode='set', profile='flat', base=1.2)

    # time and title plaques, seek groove
    for (x, y, w, h), r in ((TIME, 3), (TITLE, 2)):
        sc.rect(x - 2, y - 2, x + w + 2, y + h + 2, r=r + 1, mat=GOLD, height=2.4, mode='set', profile='bevel', bevel=0.8, base=1.6)
        sc.rect(x, y, x + w, y + h, r=r, mat=GLASS, height=0, mode='set', profile='flat', base=1.2)
    x, y, w, h = SEEK
    sc.rect(x - 1.5, y, x + w + 1.5, y + h, r=4, mat=SILVER, height=2.6, mode='set', profile='bevel', bevel=0.8, base=1.6)
    sc.rect(x + 1, y + 3, x + w - 1, y + h - 3, r=1.5, mat=GLASS, height=0, mode='set', profile='flat', base=1.2)

    # transport: black gems in gold collets
    for name, bx in TRANSPORT:
        dn = name in P
        r = TRANSPORT_R + (1.5 if name == 'play' else 0)
        sc.ellipse(bx, TRANSPORT_Y, r + 1.6, r + 1.6, mat=GOLD, height=3.6, profile='round', bevel=None, base=1.4)
        sc.ellipse(bx, TRANSPORT_Y, r, r, mat=IRON, height=(2.0 if dn else 4.4), mode='set', profile='round', bevel=None, base=2.2)
        g = glyph(sc, name, bx, TRANSPORT_Y + (0.5 if dn else 0))
        if dn:
            sc.glow(g, RED, 1.0, 1.0)
        elif name in HV:
            sc.glow(g, GOLD_GLOW * 0.9, 1.0, 0.8)
        else:
            sc.glow(g, GOLD_GLOW * 0.25, 1.0, 0.4)
    return sc


def glyph(sc, name, cx, cy):
    P = {
        'play': [[(cx - 3, cy - 4.5), (cx + 4.5, cy), (cx - 3, cy + 4.5)]],
        'pause': [[(cx - 3.8, cy - 4), (cx - 1.2, cy - 4), (cx - 1.2, cy + 4), (cx - 3.8, cy + 4)],
                  [(cx + 1.2, cy - 4), (cx + 3.8, cy - 4), (cx + 3.8, cy + 4), (cx + 1.2, cy + 4)]],
        'stop': [[(cx - 3.4, cy - 3.4), (cx + 3.4, cy - 3.4), (cx + 3.4, cy + 3.4), (cx - 3.4, cy + 3.4)]],
        'prev': [[(cx - 4.5, cy - 4), (cx - 2.8, cy - 4), (cx - 2.8, cy + 4), (cx - 4.5, cy + 4)], [(cx + 4, cy - 4), (cx - 2.2, cy), (cx + 4, cy + 4)]],
        'next': [[(cx + 2.8, cy - 4), (cx + 4.5, cy - 4), (cx + 4.5, cy + 4), (cx + 2.8, cy + 4)], [(cx - 4, cy - 4), (cx + 2.2, cy), (cx - 4, cy + 4)]],
    }[name]
    m = None
    for poly in P:
        mm = sc.poly(poly, mat=GOLD, height=0.8, mode='add', profile='flat')
        m = mm if m is None else (m | mm)
    return m


def eq_thumb(pressed=False):
    """Slider knob for EQ / volume: a small gold coffin-cut gem, 11 x 7."""
    sc = Scene(11, 7, scale=4, seed=73)
    sc.rect(0.4, 0.4, 10.6, 6.6, r=2.2, mat=GOLD, height=2.6, profile='bevel', bevel=1.0)
    g = sc.rect(3.0, 2.2, 8.0, 4.8, r=1.2, mat=GLASS, height=0.8, mode='carve')
    sc.glow(g, RED * (1.0 if pressed else 0.45), 1.0, 0.5)
    return sc


def seek_thumb(pressed=False):
    sc = Scene(12, 12, scale=4, seed=79)
    gem(sc, 6, 6, 3.8, RED, 1.0 if pressed else 0.6)
    return sc
