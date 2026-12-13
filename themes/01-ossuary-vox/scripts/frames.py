"""Tiled frames of OSSUARY VOX IX: playlist (pledit.bmp), generic plugin windows
(gen.bmp, genex.bmp) and the video window (video.bmp).

These windows are assembled by the player from corner pieces and repeating tiles,
so each is rendered as one *virtual window* whose repeating parts are exactly
periodic (geometry and noise; see Scene.tileable). Every sprite is then cut from
the virtual window, so corners, tiles and fillers join without seams.

The frame language follows the main window: a vertebral spine on a sinew cord
for the top bar, bone pillars down the sides, a silver reliquary case along the
bottom, glass wherever the player draws text.
"""
import numpy as np
from relief import Scene, BONE, SILVER, GOLD, GLASS, SINEW, IRON, hexc
import main_window as mw
from eq_window import cap_glyph

# ------------------------------------------------------------------ shared parts

def top_bar(sc, x0, x1, y_cord=9.5, period=25, active=True, skip=()):
    """Sinew cord with one vertebra per tile, and the silver lip under it."""
    sc.tube([(x0, y_cord), (x1, y_cord)], 1.5, mat=SINEW, flat=0.9)
    for cx in np.arange(x0 + period / 2, x1, period):
        if any(a <= cx <= b for a, b in skip):
            continue
        mw.vertebra(sc, cx, y_cord - 0.2, lean=-1.4, scale=0.86)
        for dx in (-5.6, 5.6):
            sc.ellipse(cx + dx, y_cord, 1.2, 2.4, mat=SINEW, height=1.9, profile='round', bevel=None)
        if active:
            sc.glow(sc.mask_rect(cx + 7.6, y_cord - 0.6, cx + 8.8, y_cord + 0.6), mw.RED * 0.45, 1.0, 1.4)


def lip(sc, x0, y0, x1, y1):
    sc.rect(x0, y0, x1, y1, r=0.6, mat=SILVER, height=2.0, profile='bevel', bevel=0.7)


def pillar(sc, x, y0, y1, period=29, r=2.6):
    """Vertical bone pillar with a carved joint every `period` px (tileable)."""
    sc.tube([(x, y0), (x, y1)], r, mat=BONE, flat=0.95)
    for yy in np.arange(y0 + period / 2, y1, period):
        sc.tube([(x - r - 0.4, yy), (x + r + 0.4, yy + 0.8)], 0.6, mat=BONE, flat=0.6, mode='carve', tint=0.55)
        sc.ellipse(x, yy + 0.4, r + 0.9, 1.4, mat=BONE, height=r * 0.9 + 0.6, profile='round', bevel=None)


def plaque(sc, x0, x1, y0=3.0, y1=16.0):
    sc.rect(x0, y0, x1, y1, r=2.4, mat=SILVER, height=2.8, bevel=1.0)
    sc.rect(x0 + 2.2, y0 + 2.2, x1 - 2.2, y1 - 2.2, r=1.4, mat=IRON, height=0.7, mode='carve')
    for gx in (x0 - 4.0, x1 + 4.0):
        sc.ellipse(gx, (y0 + y1) / 2, 2.4, 2.4, mat=GOLD, height=2.6, profile='round', bevel=None)


def eye_boss(sc, cx, cy, active=True):
    sc.ellipse(cx, cy, 4.4, 4.4, mat=SILVER, height=3.4, profile='round', bevel=None)
    e = sc.ellipse(cx, cy, 1.7, 1.7, mat=GLASS, height=0.8, mode='carve')
    sc.glow(e, mw.RED * (0.6 if active else 0.15), 1.0, 1.0)


def caps(sc, buttons, pressed=(), shaded=False):
    for name, (bx, by) in buttons.items():
        dn = name in pressed
        sc.rect(bx + 0.2, by + 0.2, bx + 8.8, by + 8.8, r=2, mat=SILVER, height=1.3 if dn else 2.8, bevel=1.1)
        g = cap_glyph(sc, ('unshade' if shaded else 'shade') if name == 'shade' else name, bx, by)
        if dn:
            sc.glow(g, mw.RED, 1.0, 0.8)


def glass_box(sc, x, y, w, h, r=1.0, bezel=0.7):
    sc.rect(x - bezel, y - bezel, x + w + bezel, y + h + bezel, r=r + 0.6, mat=IRON, height=1.3, mode='carve', profile='bevel', bevel=0.5)
    sc.rect(x, y, x + w, y + h, r=r, mat=GLASS, height=0, mode='set', profile='flat', base=1.0)


def bone_key(sc, x, y, w, h, pressed=False, lit=False):
    sc.rect(x + 0.2, y + 0.2, x + w - 0.2, y + h - 0.2, r=2.6, mat=SILVER, height=2.6, mode='set', profile='bevel', bevel=0.9)
    face = sc.rect(x + 1.5, y + 1.5, x + w - 1.5, y + h - 1.5, r=2.0, mat=BONE, height=(1.3 if pressed else 3.0),
                   mode='set', profile='round', bevel=1.8, base=1.2)
    if lit:
        sc.glow(face, mw.RED * 0.035, 1.0, 0.3)
    return face


def bottom_case(sc, x0, x1, y0, y1):
    sc.rect(x0, y0, x1, y1, r=1.2, mat=SILVER, height=3.0, profile='bevel', bevel=1.2)
    sc.tube([(x0 + 1, y0 + 1.6), (x1 - 1, y0 + 1.6)], 0.55, mat=GOLD, flat=1.0, base=3.0)


def rivets(sc, x0, x1, y, period=25):
    for cx in np.arange(x0 + period / 2, x1, period):
        sc.ellipse(cx, y, 1.6, 1.6, mat=GOLD, height=2.2, mode='add', profile='round', bevel=None)


def grip(sc, x, y):
    """Resize grip: three carved diagonal grooves in the case corner."""
    for i in range(4):
        d = 4 + i * 3.6
        sc.stroke([(x + 16 - d, y + 14), (x + 16, y + 14 - d)], 0.8, mat=IRON, height=0.7, mode='carve', profile='flat')


# ------------------------------------------------------------------ playlist
PL_W, PL_H = 450, 145
PL_TITLE = 175                    # (450-100)/2, aligned to the 25 px tile phase
PL_TOP_FILL_AT, PL_BOT_FILL_AT = 75, 150
PL_SIDE_AT = 49                   # 20 + 29
PL_VIS = PL_W - 225
PL_BR = PL_W - 150
PL_BTN = {'shade': (PL_W - 20, 3), 'close': (PL_W - 11, 3)}
PL_MENU_BTNS = {'add': (14, 8), 'rem': (43, 8), 'sel': (72, 8), 'misc': (101, 8)}
PL_LIST_OPTS = (106, 8)          # local to the bottom-right piece
PL_INFO = (5, 7, 92, 11)          # local to bottom-right: running time (drawn with text.bmp)
PL_MINITIME = (63, 21, 34, 9)
PL_MINI_ICONS = [('prev', 6), ('play', 15), ('pause', 25), ('stop', 35), ('next', 44), ('eject', 53)]


def mini_icon(sc, kind, x, y):
    """Tiny engraved transport glyph (about 6x6) at x,y (top-left)."""
    P = {
        'prev': [[(x, y), (x + 1.2, y), (x + 1.2, y + 6), (x, y + 6)], [(x + 6, y), (x + 1.8, y + 3), (x + 6, y + 6)]],
        'play': [[(x + 1, y), (x + 6, y + 3), (x + 1, y + 6)]],
        'pause': [[(x + 1, y), (x + 2.6, y), (x + 2.6, y + 6), (x + 1, y + 6)], [(x + 4, y), (x + 5.6, y), (x + 5.6, y + 6), (x + 4, y + 6)]],
        'stop': [[(x + 0.5, y + 0.5), (x + 5.5, y + 0.5), (x + 5.5, y + 5.5), (x + 0.5, y + 5.5)]],
        'next': [[(x + 4.8, y), (x + 6, y), (x + 6, y + 6), (x + 4.8, y + 6)], [(x, y), (x + 4.2, y + 3), (x, y + 6)]],
        'eject': [[(x, y + 3.4), (x + 3, y), (x + 6, y + 3.4)], [(x, y + 4.6), (x + 6, y + 4.6), (x + 6, y + 6), (x, y + 6)]],
    }[kind]
    for poly in P:
        sc.poly(poly, mat=IRON, height=0.7, mode='carve', profile='flat')


def playlist(active=True, pressed=()):
    sc = Scene(PL_W, PL_H, seed=31).tileable(px=25, py=29)
    W, H = PL_W, PL_H
    # ---- top bar
    top_bar(sc, 0, W, active=active, skip=((0, 25), (PL_TITLE - 4, PL_TITLE + 104), (W - 25, W)))
    eye_boss(sc, 10.0, 9.5, active)
    plaque(sc, PL_TITLE + 7, PL_TITLE + 93)
    caps(sc, PL_BTN, pressed)
    lip(sc, 0.5, 16.8, W - 0.5, 20.0)
    # ---- sides
    lip(sc, 8.6, 19.0, 12.0, H - 37.0)
    pillar(sc, 4.6, 16.5, H - 30)
    rx = W - 20
    lip(sc, rx, 19.0, rx + 3.2, H - 37.0)
    sc.rect(rx + 3.6, 19.0, rx + 14.4, H - 37.0, r=1.0, mat=SILVER, height=2.4, profile='bevel', bevel=0.8)
    sc.rect(rx + 5.0, 19.0, rx + 13.0, H - 37.0, mat=IRON, height=1.4, mode='carve', profile='bevel', bevel=0.5)
    sc.rect(rx + 5.0, 19.0, rx + 13.0, H - 37.0, mat=GLASS, height=0, mode='set', profile='flat', base=1.0)
    pillar(sc, rx + 17.2, 16.5, H - 30, r=2.0)
    # ---- bottom case
    y0 = H - 38
    bottom_case(sc, 0.5, W - 0.5, y0 + 0.5, H - 0.5)
    pillar(sc, 4.6, H - 38, H - 1, r=2.2)
    for name, (bx, by) in PL_MENU_BTNS.items():
        bone_key(sc, bx, y0 + by, 22, 18)
    rivets(sc, 125, PL_VIS, y0 + 29)
    # mini visualizer window
    glass_box(sc, PL_VIS + 3, y0 + 9, 69, 21)
    # bottom-right
    bx0 = PL_BR
    glass_box(sc, bx0 + PL_INFO[0], y0 + PL_INFO[1], PL_INFO[2], PL_INFO[3])
    sc.rect(bx0 + 2, y0 + 20.2, bx0 + 61, y0 + 31.8, r=2.2, mat=BONE, height=2.6, mode='set', profile='round', bevel=1.6, base=1.0)
    for kind, ix in PL_MINI_ICONS:
        mini_icon(sc, kind, bx0 + ix, y0 + 23)
    glass_box(sc, bx0 + PL_MINITIME[0], y0 + PL_MINITIME[1], PL_MINITIME[2], PL_MINITIME[3])
    bone_key(sc, bx0 + PL_LIST_OPTS[0], y0 + PL_LIST_OPTS[1], 22, 18)
    sc.ellipse(bx0 + 139.5, y0 + 9, 3.6, 3.6, mat=GOLD, height=2.4, profile='round', bevel=None)
    grip(sc, bx0 + 131, y0 + 22)
    return sc


def playlist_shade(active=True, pressed=()):
    """Shaded playlist strip (275x14). Left piece 0..25, filler tiles, right piece W-50..W."""
    W = 275
    sc = Scene(W, 14, seed=37).tileable(px=25)
    sc.tube([(2, 7.5), (W - 2, 7.5)], 1.5, mat=SINEW, flat=0.9)
    # glass strip where the player prints the current title (from x 5) with text.bmp
    sc.rect(0.5, 1.2, W - 22.5, 12.8, r=1.8, mat=SILVER, height=2.2, profile='bevel', bevel=0.8)
    sc.rect(2.2, 2.6, W - 24.2, 11.4, r=0.8, mat=GLASS, height=0, mode='set', profile='flat', base=1.0)
    if active:
        sc.glow(sc.mask_rect(W - 24.0, 7.0, W - 23.0, 8.0), mw.RED * 0.5, 1.0, 1.2)
    caps(sc, {'shade': (W - 20, 3), 'close': (W - 11, 3)}, pressed, shaded=True)
    return sc


def menu_keys(pressed):
    """One row of 22x18 bone keys for the playlist pop-up menus (labels engraved at 1x)."""
    sc = Scene(5 * 24 + 4, 22, seed=41)
    for i in range(5):
        bone_key(sc, 2 + 24 * i, 2, 22, 18, pressed=pressed, lit=pressed)
    return sc


def scroll_thumbs():
    sc = Scene(24, 22, seed=43)
    sc.rect(0, 0, 24, 22, mat=GLASS, height=0, mode='set', profile='flat', base=1.0)
    for i, dn in enumerate((False, True)):
        x = 2 + 11 * i
        sc.rect(x + 0.3, 2.3, x + 7.7, 19.7, r=3.4, mat=BONE, height=2.8 if not dn else 1.8, mode='set', profile='round', bevel=2.6, base=0.6)
        bead = sc.ellipse(x + 4, 11, 1.2, 1.6, mat=GLASS, height=0.6, mode='carve')
        sc.glow(bead, mw.RED if dn else mw.RED_DIM, 1.0, 0.5)
    return sc


# ------------------------------------------------------------------ generic windows (gen.bmp)
GEN_W, GEN_H = 325, 145
GEN_FILL_AT, GEN_CENTER_AT = 50, 150
GEN_TLEND, GEN_TREND = 100, 200
GEN_SIDE_AT = 49
GEN_SIDE_BOTTOM = 20 + 29 * 3      # 107: the 24 px side-bottom pieces start here
GEN_CLOSE = (GEN_W - 11, 3)
GEN_TEXT_BAND = (3.0, 13.0)        # glass band the title letters sit on


def gen_window(active=True, pressed=()):
    sc = Scene(GEN_W, GEN_H, seed=47).tileable(px=25, py=29)
    W, H = GEN_W, GEN_H
    top_bar(sc, 0, W, active=active, skip=((0, 25), (GEN_TLEND, GEN_TREND + 25), (W - 25, W)))
    eye_boss(sc, 10.0, 9.5, active)
    # title band: glass across the center fills, closed by silver ends
    sc.rect(GEN_TLEND + 8, 1.5, GEN_TREND + 17, 16.0, r=2.6, mat=SILVER, height=2.8, bevel=1.0)
    sc.rect(GEN_TLEND + 10.5, GEN_TEXT_BAND[0], GEN_TREND + 14.5, GEN_TEXT_BAND[1], r=1.2, mat=GLASS, height=0, mode='set', profile='flat', base=1.0)
    for gx in (GEN_TLEND + 4, GEN_TREND + 21):
        sc.ellipse(gx, 8.8, 2.4, 2.4, mat=GOLD, height=2.6, profile='round', bevel=None)
    caps(sc, {'close': GEN_CLOSE}, pressed)
    lip(sc, 0.5, 16.8, W - 0.5, 20.0)
    # sides: left 11 wide, right 8 wide
    lip(sc, 8.0, 19.0, 11.0, H - 13.0)
    pillar(sc, 4.2, 16.5, H - 8, r=2.4)
    lip(sc, W - 8, 19.0, W - 5.4, H - 13.0)
    pillar(sc, W - 2.8, 16.5, H - 8, r=1.8)
    # bottom: thin silver case with the grip in the right corner
    bottom_case(sc, 0.5, W - 0.5, H - 13.5, H - 0.5)
    rivets(sc, 125, W - 125, H - 6.5)
    grip(sc, W - 20, H - 15.5)
    return sc


# ------------------------------------------------------------------ video window (video.bmp)
VID_W, VID_H = 350, 145
VID_TITLE = 125
VID_TOP_FILL_AT, VID_BOT_FILL_AT = 50, 150
VID_SIDE_AT = 49
VID_BR = VID_W - 125
VID_STRIP = (8, 7, 75, 18)         # local to bottom-left: the five buttons
VID_CLOSE = (VID_W - 11, 3)


def video_icon(sc, i, x, y):
    """Glyphs for fullscreen, 1x, 2x, TV, menu inside a 14x16 key at x,y."""
    cx, cy = x + 7, y + 8
    if i == 0:
        for dx, dy in ((-1, -1), (1, -1), (-1, 1), (1, 1)):
            sc.poly([(cx + dx * 4.5, cy + dy * 4.5), (cx + dx * 1.5, cy + dy * 4.5), (cx + dx * 4.5, cy + dy * 1.5)],
                    mat=IRON, height=0.7, mode='carve', profile='flat')
    elif i in (1, 2):
        pass                                   # numerals engraved at 1x
    elif i == 3:
        sc.rect(cx - 4.5, cy - 3, cx + 4.5, cy + 3.5, r=1, mat=IRON, height=0.7, mode='carve', profile='flat')
        sc.stroke([(cx - 2, cy - 6), (cx, cy - 3.4), (cx + 2, cy - 6)], 0.7, mat=IRON, height=0.7, mode='carve', profile='flat')
    else:
        sc.poly([(cx - 4, cy - 2), (cx + 4, cy - 2), (cx, cy + 2.5)], mat=IRON, height=0.7, mode='carve', profile='flat')


def video_window(active=True, pressed=(), keys_pressed=False):
    sc = Scene(VID_W, VID_H, seed=53).tileable(px=25, py=29)
    W, H = VID_W, VID_H
    top_bar(sc, 0, W, active=active, skip=((0, 25), (VID_TITLE - 4, VID_TITLE + 104), (W - 25, W)))
    eye_boss(sc, 10.0, 9.5, active)
    plaque(sc, VID_TITLE + 14, VID_TITLE + 86)
    caps(sc, {'close': VID_CLOSE}, pressed)
    lip(sc, 0.5, 16.8, W - 0.5, 20.0)
    lip(sc, 8.0, 19.0, 11.0, H - 37.0)
    pillar(sc, 4.2, 16.5, H - 30, r=2.4)
    lip(sc, W - 8, 19.0, W - 5.4, H - 37.0)
    pillar(sc, W - 2.8, 16.5, H - 30, r=1.8)
    y0 = H - 38
    bottom_case(sc, 0.5, W - 0.5, y0 + 0.5, H - 0.5)
    pillar(sc, 4.2, y0, H - 1, r=2.0)
    # info band (the player prints video info here), continuous across the bottom row
    sc.rect(9.4, y0 + 8.4, W - 21.6, y0 + 27.6, r=1.4, mat=IRON, height=1.3, mode='carve', profile='bevel', bevel=0.5)
    sc.rect(10, y0 + 9, W - 22, y0 + 27, r=1, mat=GLASS, height=0, mode='set', profile='flat', base=1.0)
    sx, sy, _, _ = VID_STRIP
    for i in range(5):
        kx, ky = sx + 15 * i + 0.5, y0 + sy + 1
        bone_key(sc, kx, ky, 14, 16, pressed=keys_pressed, lit=keys_pressed)
        video_icon(sc, i, kx, ky + (0.5 if keys_pressed else 0))
    grip(sc, W - 20, H - 18)
    return sc


# ------------------------------------------------------------------ genex.bmp controls
def genex_controls():
    """Buttons, scroll arrows and thumbs used by WACUP's own windows (media library etc.)."""
    sc = Scene(130, 75, seed=59)
    # 47x15 buttons, normal at y0, pressed at y16
    bone_key(sc, 0, 0, 47, 15)
    bone_key(sc, 0, 16, 47, 15, pressed=True, lit=True)
    # scroll arrows 14x14: up, down (normal) at y31 x0/14, pressed at x28/42; left/right at y45
    arrows = {'up': [(7, 4), (11, 9.5), (3, 9.5)], 'down': [(3, 4.5), (11, 4.5), (7, 10)],
              'left': [(4, 7), (9.5, 3), (9.5, 11)], 'right': [(4.5, 3), (4.5, 11), (10, 7)]}
    for (name, x, y, dn) in (('up', 0, 31, 0), ('down', 14, 31, 0), ('up', 28, 31, 1), ('down', 42, 31, 1),
                             ('left', 0, 45, 0), ('right', 14, 45, 0), ('left', 28, 45, 1), ('right', 42, 45, 1)):
        sc.rect(x + 0.3, y + 0.3, x + 13.7, y + 13.7, r=2.4, mat=SILVER, height=1.4 if dn else 2.8, mode='set', profile='bevel', bevel=1.0)
        g = sc.poly([(x + px, y + py + (0.4 if dn else 0)) for px, py in arrows[name]], mat=IRON, height=0.8, mode='carve', profile='flat')
        if dn:
            sc.glow(g, mw.RED, 1.0, 0.6)
    # vertical thumb 14x28 at x56 (normal) / x70 (pressed); horizontal 28x14 at y31 / y45, x84
    for x, dn in ((56, 0), (70, 1)):
        sc.rect(x + 0.5, 31.5, x + 13.5, 58.5, r=4.5, mat=BONE, height=1.8 if dn else 3.0, mode='set', profile='round', bevel=3.4, base=0.6)
        for yy in (41, 45, 49):
            sc.stroke([(x + 4, yy), (x + 10, yy)], 0.7, mat=BONE, height=0.6, mode='carve', profile='flat', tint=0.6)
        if dn:
            sc.glow(sc.mask_rect(x + 5, 44.4, x + 9, 45.6), mw.RED, 1.0, 0.5)
    for y, dn in ((31, 0), (45, 1)):
        sc.rect(84.5, y + 0.5, 111.5, y + 13.5, r=4.5, mat=BONE, height=1.8 if dn else 3.0, mode='set', profile='round', bevel=3.4, base=0.6)
        for xx in (94, 98, 102):
            sc.stroke([(xx, y + 4), (xx, y + 10)], 0.7, mat=BONE, height=0.6, mode='carve', profile='flat', tint=0.6)
        if dn:
            sc.glow(sc.mask_rect(97.4, y + 5, 98.6, y + 9), mw.RED, 1.0, 0.5)
    return sc
