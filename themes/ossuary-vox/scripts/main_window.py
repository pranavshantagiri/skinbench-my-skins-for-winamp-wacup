"""Main window of OSSUARY VOX IX, described as relief geometry.

The functional rectangles come from docs/SKIN-FORMAT.md (the classic layout is
fixed); the anatomy is arranged around them:

  spine        title bar: a vertebral column on a sinew cord; processes break the top edge
  spire        the reliquary head's gothic gable rises THROUGH the spine
  reliquary    silver case on the left holding the crystal oculus (time + trace)
  cases        small silver reliquary cases for marquee / bitrate / channels / levels
  struts       bones that hang the cases from the spine, with open air between them
  femur        the seek bar is a hollowed long bone with a tendon running through it
  coccyx       transport keys strung like a second spine on sinew discs
  ribs         hang under the keys with real gaps (region.txt)
  sigil        the Order's halo, bottom right
"""
import numpy as np
from relief import Scene, VOID, BONE, SILVER, GOLD, GLASS, SINEW, IRON, hexc

W, H = 275, 116

RED = hexc('#ff3b2a') * 4.0
RED_DIM = hexc('#ff3b2a') * 0.9
ECTO = hexc('#bff7dc') * 2.2
ECTO_DIM = hexc('#5fd8a8') * 0.5

BTN = {
    'prev': (16, 88, 23, 18), 'play': (39, 88, 23, 18), 'pause': (62, 88, 23, 18),
    'stop': (85, 88, 23, 18), 'next': (108, 88, 22, 18), 'eject': (136, 89, 22, 16),
}
SHUF, REP = (164, 89, 47, 15), (210, 89, 28, 15)
EQB, PLB = (219, 58, 23, 12), (242, 58, 23, 12)
TITLE_BTN = {'options': (6, 3), 'min': (244, 3), 'shade': (254, 3), 'close': (264, 3)}
CLUTTER = {'o': (10, 25, 8, 8), 'a': (10, 33, 8, 7), 'i': (10, 40, 8, 7), 'd': (10, 47, 8, 8), 'v': (10, 55, 8, 7)}
VOL, BAL = (107, 57, 68, 13), (177, 57, 38, 13)
SEEK = (16, 72, 248, 10)
MONO, STEREO = (212, 41, 27, 12), (239, 41, 29, 12)
CRYSTAL = (21, 21, 104, 64)
MARQUEE = (108, 24, 268, 36)
KBPS, KHZ = (108, 40, 129, 52), (153, 40, 169, 52)
PLAQUE = (96, 2, 180, 14)

VERT_LEFT = [20, 31, 42, 66, 77, 88]
VERT_RIGHT = [190, 201, 212, 223, 234]


def glyph_polys(name, x, y, w, h):
    cx, cy = x + w / 2, y + h / 2
    if name == 'play':
        return [[(cx - 3, cy - 4), (cx + 4, cy), (cx - 3, cy + 4)]]
    if name == 'pause':
        return [[(cx - 4, cy - 4), (cx - 1.5, cy - 4), (cx - 1.5, cy + 4), (cx - 4, cy + 4)],
                [(cx + 1.5, cy - 4), (cx + 4, cy - 4), (cx + 4, cy + 4), (cx + 1.5, cy + 4)]]
    if name == 'stop':
        return [[(cx - 3.5, cy - 3.5), (cx + 3.5, cy - 3.5), (cx + 3.5, cy + 3.5), (cx - 3.5, cy + 3.5)]]
    if name == 'prev':
        return [[(cx - 5, cy - 4), (cx - 3, cy - 4), (cx - 3, cy + 4), (cx - 5, cy + 4)],
                [(cx + 4, cy - 4), (cx - 2.5, cy), (cx + 4, cy + 4)]]
    if name == 'next':
        return [[(cx + 3, cy - 4), (cx + 5, cy - 4), (cx + 5, cy + 4), (cx + 3, cy + 4)],
                [(cx - 4, cy - 4), (cx + 2.5, cy), (cx - 4, cy + 4)]]
    if name == 'eject':
        return [[(cx - 4.5, cy + 0.5), (cx, cy - 4.5), (cx + 4.5, cy + 0.5)],
                [(cx - 4.5, cy + 2), (cx + 4.5, cy + 2), (cx + 4.5, cy + 4), (cx - 4.5, cy + 4)]]
    return []


def vertebra(sc, x, y, lean, scale=1.0):
    k = scale
    sc.tube([(x, y - 1.5), (x + lean * 0.5, y - 4.5), (x + lean, y - 8.0 * k)], 1.7 * k, 0.8 * k, BONE, flat=0.9)   # spinous process
    sc.tube([(x - 2, y + 1), (x - 5.2 * k, y + 2.8), (x - 6.4 * k, y + 4.4)], 1.2 * k, 0.5 * k, BONE, flat=0.9)      # transverse
    sc.tube([(x + 2, y + 1), (x + 5.2 * k, y + 2.8), (x + 6.4 * k, y + 4.4)], 1.2 * k, 0.5 * k, BONE, flat=0.9)
    # centrum: a short drum, wider than tall, with flared end plates
    sc.rect(x - 4.4 * k, y - 3.6 * k, x + 4.4 * k, y + 3.8 * k, r=2.6 * k, mat=BONE, height=3.2 * k, profile='round', bevel=2.6 * k, base=0.4)
    sc.tube([(x - 4.2 * k, y - 3.2 * k), (x + 4.2 * k, y - 3.2 * k)], 0.9 * k, mat=BONE, flat=0.8, base=1.6)
    sc.tube([(x - 4.2 * k, y + 3.4 * k), (x + 4.2 * k, y + 3.4 * k)], 0.9 * k, mat=BONE, flat=0.8, base=1.6)


def build(state=None):
    st = {'pressed': set(), 'on': set(), 'lit': set(), 'active': True, 'thumbs': {}, 'thumb_pressed': set()}
    st.update(state or {})
    P, ON = st['pressed'], st['on']
    sc = Scene(W, H, seed=11)

    # ======================= SPINE =======================
    sc.tube([(2, 8.8), (272, 8.8)], 1.5, mat=SINEW, flat=0.9)
    for x in VERT_LEFT:
        vertebra(sc, x, 8.6, lean=+1.8 if x < 54 else -1.8)
    for x in VERT_RIGHT:
        vertebra(sc, x, 8.6, lean=-1.8)
    for x in VERT_LEFT + VERT_RIGHT:                     # intervertebral discs
        for dx in (-5.6, 5.6):
            sc.ellipse(x + dx, 8.8, 1.3, 2.6, mat=SINEW, height=2.0, profile='round', bevel=None)
    # title plaque, gold rivets
    sc.rect(*PLAQUE, r=2.5, mat=SILVER, height=2.8, bevel=1.0)
    sc.rect(98, 4, 178, 12, r=1.5, mat=IRON, height=0.7, mode='carve')
    for gx in (92.5, 183.5):
        sc.ellipse(gx, 8.5, 2.6, 2.6, mat=GOLD, height=2.8, profile='round', bevel=None)
    # options boss: the Order's eye
    ox, oy = TITLE_BTN['options']
    down = 'options' in P
    sc.ellipse(ox + 4.5, oy + 4.5, 4.4, 4.4, mat=SILVER, height=1.6 if down else 3.4, profile='round', bevel=None)
    eye = sc.ellipse(ox + 4.5, oy + 4.5, 1.7, 1.7, mat=GLASS, height=0.8, mode='carve')
    if st['active'] or down:
        sc.glow(eye, RED if down else RED * 0.6, 1.0, 1.0)
    # minimize / shade / close caps
    for name in ('min', 'shade', 'close'):
        bx, by = TITLE_BTN[name]
        dn = name in P
        sc.rect(bx + 0.2, by + 0.2, bx + 8.8, by + 8.8, r=2, mat=SILVER, height=1.3 if dn else 2.8, bevel=1.1)
        if name == 'min':
            m = sc.rect(bx + 2.2, by + 5.4, bx + 6.8, by + 6.8, mat=IRON, height=0.8, mode='carve', profile='flat')
        elif name == 'shade':
            m = sc.rect(bx + 2.2, by + 2.2, bx + 6.8, by + 3.6, mat=IRON, height=0.8, mode='carve', profile='flat')
            m = m | sc.rect(bx + 2.2, by + 5.4, bx + 6.8, by + 6.8, mat=IRON, height=0.8, mode='carve', profile='flat')
        else:
            m = sc.stroke([(bx + 2.4, by + 2.4), (bx + 6.6, by + 6.6)], 1.3, mat=IRON, height=0.8, mode='carve', profile='flat')
            m = m | sc.stroke([(bx + 6.6, by + 2.4), (bx + 2.4, by + 6.6)], 1.3, mat=IRON, height=0.8, mode='carve', profile='flat')
        if dn:
            sc.glow(m, RED, 1.0, 0.8)
    if st['active']:   # a slow red pulse living in the cord between vertebrae
        for x in VERT_LEFT + VERT_RIGHT:
            sc.glow(sc.mask_rect(x + 5.0, 8.2, x + 6.2, 9.4), RED * 0.45, 1.0, 1.4)

    # ======================= RELIQUARY + SPIRE =======================
    head = [(1, 73), (1, 22), (8, 17), (44, 17), (49, 12), (54, 0.2), (59, 12), (64, 17), (102, 17), (108, 22), (108, 70)]
    sc.poly(head, mat=SILVER, height=3.2, profile='bevel', bevel=1.5)
    # crockets: little curled bone leaves climbing the spire
    for t in np.linspace(0.18, 0.86, 5):
        for (ax, ay, bx_, by_) in ((44, 17, 54, 0.2), (64, 17, 54, 0.2)):
            px, py = ax + (bx_ - ax) * t, ay + (by_ - ay) * t
            sgn = -1 if ax < 54 else 1
            sc.tube([(px, py), (px + sgn * 1.9, py - 0.6), (px + sgn * 2.2, py - 1.9)], 1.0, 0.45, BONE, flat=0.9, base=2.2)
    # spire tracery: lancet slit with the sanctuary lamp
    sc.poly([(52.2, 15.5), (52.2, 9.5), (54, 6.0), (55.8, 9.5), (55.8, 15.5)], mat=IRON, height=1.4, mode='carve', profile='bevel', bevel=0.5)
    lamp = sc.ellipse(54, 11.2, 1.3, 1.9, mat=GLASS, height=0.4, mode='add')
    sc.glow(lamp, RED * (0.9 if st['active'] else 0.25), 1.0, 1.4)
    # molding + gold filigree + crystal
    sc.rect(16, 18.5, 107, 67.5, r=3, mat=SILVER, height=0.9, mode='carve', profile='bevel', bevel=0.8)
    sc.tube([(19.2, 19.4), (105.8, 19.4)], 0.55, mat=GOLD, flat=1.0, base=2.3)
    sc.tube([(19.2, 65.6), (105.8, 65.6)], 0.55, mat=GOLD, flat=1.0, base=2.3)
    x0, y0, x1, y1 = CRYSTAL
    sc.rect(x0 - 0.7, y0 - 0.7, x1 + 0.7, y1 + 0.7, r=2.2, mat=IRON, height=1.6, mode='carve', profile='bevel', bevel=0.6)
    sc.rect(x0, y0, x1, y1, r=2, mat=GLASS, height=0.0, mode='set', profile='flat', base=0.6)
    # left pillar: a column of small vertebrae carrying the clutterbar
    sc.tube([(4.5, 21), (4.6, 74), (3.6, 114.5)], 3.0, 2.0, BONE, flat=0.95)
    for yy in range(26, 112, 7):
        sc.tube([(2.0, yy), (7.4, yy + 0.8)], 0.55, mat=BONE, flat=0.6, mode='carve', tint=0.55)
    sc.rect(9.5, 21.5, 18.5, 65.5, r=1.5, mat=IRON, height=1.0, mode='carve', profile='bevel', bevel=0.5)
    for k, (cx_, cy_, cw, ch) in CLUTTER.items():
        dn = k in P
        m = sc.ellipse(cx_ + cw / 2, cy_ + ch / 2, 3.1, 2.9, mat=SILVER, height=0.9 if dn else 2.3, profile='round', bevel=None)
        if dn:
            core = sc.ellipse(cx_ + cw / 2, cy_ + ch / 2, 1.1, 1.0, mat=GLASS, height=0.4, mode='carve')
            sc.glow(core, RED * 0.9, 1.0, 0.25)

    # ======================= STRUTS (open air between them) =======================
    for x, top in ((112, 13.5), (140, 13.5), (168, 13.5), (196, 12), (224, 12), (250, 11), (267, 10)):
        sc.tube([(x, top), (x + 0.6, 18), (x + 1.2, 23.5)], 1.6, 2.1, BONE, flat=0.95)

    # ======================= CASES =======================
    def case(a, b, c, d, glass=None, r=2.2):
        sc.rect(a, b, c, d, r=r, mat=SILVER, height=2.6, profile='bevel', bevel=1.0)
        # engraved border line just inside the edge
        sc.rect(a + 1.3, b + 1.3, c - 1.3, d - 1.3, r=max(r - 1, 0.5), mat=SILVER, height=0.25, mode='carve', profile='flat')
        sc.rect(a + 1.8, b + 1.8, c - 1.8, d - 1.8, r=max(r - 1.4, 0.5), mat=SILVER, height=0.25, mode='add', profile='flat')
        if glass:
            ga, gb, gc, gd = glass
            sc.rect(ga - 0.6, gb - 0.6, gc + 0.6, gd + 0.6, r=1.4, mat=IRON, height=1.2, mode='carve', profile='bevel', bevel=0.5)
            sc.rect(ga, gb, gc, gd, r=1.2, mat=GLASS, height=0, mode='set', profile='flat', base=1.0)

    def ticks(x0_, x1_, y, n, major=4):
        for i in range(n):
            tx = x0_ + (x1_ - x0_) * i / (n - 1)
            ln = 2.2 if i % major == 0 else 1.2
            sc.stroke([(tx, y), (tx, y + ln)], 0.55, mat=IRON, height=0.5, mode='carve', profile='flat')

    case(106, 22, 271, 38, glass=MARQUEE)
    case(106, 38.6, 150, 54, glass=KBPS)
    case(151, 38.6, 186, 54, glass=KHZ)
    case(210, 38.6, 271, 55)
    for key, (a, b, c, d) in (('mono', MONO), ('stereo', STEREO)):
        sc.rect(a + 1.4, b + 1.4, a + c - 1.4, b + d - 1.4, r=1, mat=IRON, height=1.0, mode='carve', profile='bevel', bevel=0.5)
        sc.rect(a + 2.2, b + 2.2, a + c - 2.2, b + d - 2.2, r=0.8, mat=GLASS, height=0, mode='set', profile='flat', base=1.6)
    # rib arching through the open window between the bitrate and channel cases
    sc.tube([(186, 40.5), (198, 45.5), (210, 52)], 1.7, 1.3, BONE, flat=0.95)
    sc.tube([(186, 50), (196, 52.5), (210, 54.5)], 1.3, 1.0, BONE, flat=0.95)
    # level rail: volume + balance channels, then EQ / PL
    case(105, 55, 217.5, 71.5)
    for (a, b, c, d) in (VOL, BAL):
        sc.rect(a + 1.0, b + 2.6, a + c - 1.0, b + d - 2.6, r=2.4, mat=IRON, height=1.4, mode='carve', profile='bevel', bevel=0.6)
        sc.rect(a + 2.0, b + 4.0, a + c - 2.0, b + d - 4.0, r=1.5, mat=GLASS, height=0, mode='set', profile='flat', base=1.4)
    ticks(109, 173, 55.9, 17)            # calibration ticks above the level channels
    ticks(179, 213, 55.9, 9)
    case(217.5, 55, 271, 71.5)
    for key, (a, b, c, d) in (('eq', EQB), ('pl', PLB)):
        dn = key in P
        sc.rect(a + 0.6, b + 0.6, a + c - 0.6, b + d - 0.6, r=2, mat=SILVER, height=(1.2 if dn else 2.4), mode='add', profile='bevel', bevel=0.8)
        lamp = sc.rect(a + 2.4, b + 3.2, a + 5.4, b + d - 3.2, r=1, mat=GLASS, height=0.7, mode='carve')
        if key in ON:
            sc.glow(lamp, RED, 1.0, 0.8)
        elif dn:
            sc.glow(lamp, RED * 0.35, 1.0, 0.5)

    # ======================= FEMUR (seek) =======================
    a, b, c, d = SEEK
    sc.tube([(13, 77.2), (267, 77.2)], 6.3, mat=BONE, flat=0.75)
    for ex in (11.5, 268.0):                                                       # epiphyses
        sc.ellipse(ex, 77.0, 6.0, 7.6, mat=BONE, height=5.2, profile='round', bevel=None)
        sc.ellipse(ex, 77.0, 1.7, 2.4, mat=BONE, height=1.3, mode='carve', tint=0.55)
    sc.rect(a - 1, b - 0.6, a + c + 1, b + d + 0.6, r=3.4, mat=SILVER, height=1.8, mode='carve', profile='bevel', bevel=0.7)
    sc.rect(a, b + 0.9, a + c, b + d - 0.9, r=3, mat=GLASS, height=1.1, mode='carve', profile='bevel', bevel=0.5)
    sc.tube([(a + 3, b + 5), (a + c - 3, b + 5)], 1.5, mat=SINEW, flat=0.9, base=0.6)

    # ======================= COCCYX: transport keys on sinew =======================
    sc.tube([(9, 97.5), (160, 97.5)], 1.4, mat=SINEW, flat=0.9)
    for xx in (39, 62, 85, 108, 130, 158):                                          # discs between keys
        sc.ellipse(xx + (3 if xx in (130, 158) else 0), 97.5, 2.2, 5.0, mat=SINEW, height=2.4, profile='round', bevel=None)
    for name, (x, y, w, h) in BTN.items():
        dn = name in P
        sc.rect(x + 0.6, y + 0.4, x + w - 0.6, y + h - 0.4, r=3.4, mat=SILVER, height=3.2, profile='bevel', bevel=1.1)
        sc.rect(x + 2.3, y + 2.2, x + w - 2.3, y + h - 2.2, r=2.4, mat=BONE, height=(1.5 if dn else 3.6),
                mode='set', profile='round', bevel=2.3, base=1.3)
        mm = None
        for poly in glyph_polys(name, x, y, w, h):
            m = sc.poly(poly, mat=IRON, height=0.9, mode='carve', profile='flat')
            mm = m if mm is None else (mm | m)
        if dn and mm is not None:
            sc.glow(mm, RED, 1.0, 1.0)
    for key, (x, y, w, h), x0_, x1_ in (('shuffle', SHUF, 165, 209), ('repeat', REP, 212, 237)):
        dn = key in P
        sc.rect(x0_ - 0.4, y + 0.5, x1_ + 0.4, y + h - 0.5, r=3.2, mat=SILVER, height=3.2, profile='bevel', bevel=1.0)
        sc.rect(x0_ + 1.6, y + 2.2, x1_ - 1.6, y + h - 2.2, r=2.2, mat=BONE, height=(1.5 if dn else 3.4),
                mode='set', profile='round', bevel=2.1, base=1.3)
        cy = y + h / 2
        if key == 'shuffle':
            g = sc.stroke([(172, cy + 3), (180, cy - 3), (188, cy - 3)], 1.3, mat=IRON, height=0.9, mode='carve', profile='flat')
            g = g | sc.stroke([(172, cy - 3), (180, cy + 3), (188, cy + 3)], 1.3, mat=IRON, height=0.9, mode='carve', profile='flat')
            g = g | sc.poly([(187, cy - 5), (191, cy - 3), (187, cy - 1)], mat=IRON, height=0.9, mode='carve', profile='flat')
            g = g | sc.poly([(187, cy + 1), (191, cy + 3), (187, cy + 5)], mat=IRON, height=0.9, mode='carve', profile='flat')
            lamp = sc.ellipse(201, cy, 2.2, 2.2, mat=GLASS, height=0.8, mode='carve')
        else:
            ring = sc._mask(lambda d, s: d.arc([s(215), s(cy - 4), s(225), s(cy + 4)], 40, 340, fill=255, width=int(s(1.4))), 2)
            sc.shape(ring, mat=IRON, height=0.9, mode='carve', profile='flat')
            g = ring | sc.poly([(224.2, cy - 2.6), (226.8, cy - 0.8), (223.4, cy - 0.2)], mat=IRON, height=0.9, mode='carve', profile='flat')
            lamp = sc.ellipse(231, cy, 2.0, 2.0, mat=GLASS, height=0.8, mode='carve')
        if key in ON:
            sc.glow(lamp, RED, 1.0, 0.9)
        if dn:
            sc.glow(g, RED * 0.6, 1.0, 0.8)
    # ligaments tying the key row to the femur (open slits between them)
    for xx in (27, 73, 119, 147, 187, 224):
        sc.tube([(xx, 83), (xx, 89.5)], 1.2, 1.4, SINEW, flat=0.9)

    # ======================= RIBS =======================
    # ribs: fewer and heavier, sweeping back toward the reliquary (left-heavy asymmetry)
    ribs = [(24, 11.0, 7.5), (44, 11.0, 7.0), (64, 11.0, 6.5), (84, 10.5, 6.0), (104, 10.0, 5.5),
            (124, 9.5, 5.0), (146, 9.0, 4.5), (172, 8.5, 4.0), (194, 7.5, 3.5), (216, 6.5, 3.0)]
    for x, ln, sweep in ribs:
        tip_y = min(115.2, 104.5 + ln)
        sc.tube([(x + 2, 103.5), (x - sweep * 0.25, 104.5 + ln * 0.55), (x - sweep, tip_y)], 2.1, 0.55, BONE, flat=0.95)
    sc.tube([(4.6, 84), (9, 89), (14, 90)], 1.6, 1.0, BONE, flat=0.9)                  # claw of the pillar

    # ======================= SIGIL =======================
    cx, cy = 258, 99
    sc.tube([(268, 82), (266, 86)], 1.5, 1.2, SINEW, flat=0.9)
    sc.ellipse(cx, cy, 15.5, 15.5, mat=GOLD, height=2.6, profile='round', bevel=2.2)
    sc.ellipse(cx, cy, 12.2, 12.2, mat=IRON, height=0.7, mode='carve', profile='bevel', bevel=0.6)
    for k in range(8):
        a = k * np.pi / 4 + np.pi / 8
        sc.tube([(cx + np.cos(a) * 4.6, cy + np.sin(a) * 4.6), (cx + np.cos(a) * 11.2, cy + np.sin(a) * 11.2)],
                0.9, 0.5, SILVER, flat=1.0, base=1.8)
    sc.ellipse(cx, cy, 5.0, 5.0, mat=SILVER, height=2.8, profile='round', bevel=None, base=0.8)
    oc = sc.ellipse(cx, cy, 2.4, 2.4, mat=GLASS, height=1.2, mode='carve')
    sc.glow(oc, ECTO_DIM, 1.0, 1.2)

    # ======================= THUMBS =======================
    th = st['thumbs']
    if th.get('seek') is not None:
        tx = SEEK[0] + th['seek']
        dn = 'seek' in st['thumb_pressed']
        sc.rect(tx + 0.5, 72.2, tx + 28.5, 81.8, r=4, mat=SILVER, height=3.6, mode='set', profile='round', bevel=4.4, base=1.0)
        sc.rect(tx + 4, 74.6, tx + 25, 79.4, r=2.2, mat=BONE, height=1.0, mode='add', profile='round', bevel=2.2)
        gm = sc.stroke([(tx + 8, 77), (tx + 21, 77)], 1.2, mat=GLASS, height=0.5, mode='carve', profile='flat')
        sc.glow(gm, RED if dn else RED_DIM, 1.0, 0.8)
    for key, (a, b, c, d) in (('vol', VOL), ('bal', BAL)):
        if th.get(key) is not None:
            tx = a + th[key]
            dn = key in st['thumb_pressed']
            sc.ellipse(tx + 7, b + 6.5, 6.6, 5.2, mat=SILVER, height=3.8, mode='set', profile='round', bevel=None, base=1.0)
            gm = sc.ellipse(tx + 7, b + 6.5, 2.0, 1.6, mat=GLASS, height=0.6, mode='carve')
            sc.glow(gm, RED if dn else RED_DIM, 1.0, 0.7)
    return sc


def fill_glow(sc, key, frac):
    """Volume/balance level: an ectoplasm charge creeping along the channel glass."""
    a, b, c, d = VOL if key == 'vol' else BAL
    gx0, gx1 = a + 2.4, a + c - 2.4
    gy0, gy1 = b + 4.4, b + d - 4.4
    if key == 'vol':
        if frac > 0:
            sc.glow(sc.mask_rect(gx0, gy0, gx0 + (gx1 - gx0) * frac, gy1), ECTO * 0.5, 1.0, 0.5)
    else:
        mid = (gx0 + gx1) / 2
        half = (gx1 - gx0) / 2 * frac
        sc.glow(sc.mask_rect(mid - 0.5, gy0, mid + 0.5, gy1), ECTO * 0.4, 1.0, 0.3)
        if frac > 0:
            sc.glow(sc.mask_rect(mid - half, gy0, mid + half, gy1), ECTO * 0.45, 1.0, 0.5)
