"""Sprite sheets for the equalizer, playlist, generic, genex and video windows.

Called from build.py. Each function renders its window(s), cuts the sprites at
the classic coordinates (docs/SKIN-FORMAT.md) and returns the finished sheets
plus whatever the region and preview steps need.
"""
import time
import numpy as np
from PIL import Image
from relief import downsample, SCALE
import eq_window as eq
import frames as fr
import font

BONE_TXT = (206, 200, 182)
BONE_TXT_DIM = (104, 106, 102)
ENGRAVE = (22, 24, 26)
ENGRAVE_HI = (150, 156, 158)
ENGRAVE_ON_BONE = (74, 60, 40)
ENGRAVE_ON_BONE_HI = (246, 240, 222)
LABEL = (176, 172, 156)
LABEL_SH = (8, 9, 10)


def img(lin):
    return Image.fromarray(downsample(lin))


def crop(im, x, y, w, h):
    return im.crop((x, y, x + w, y + h))


def text_w(s):
    return len(s) * 5 - 1


def engrave_bone(im, x, y, s):
    """Letters cut into bone: dark stroke with a light lower lip."""
    font.draw_text(im, x, y + 1, s, ENGRAVE_ON_BONE_HI)
    font.draw_text(im, x, y, s, ENGRAVE_ON_BONE)


def centered(im, cx, y, s, fn):
    fn(im, int(round(cx - text_w(s) / 2)), y, s)


def timed(say, label, fn):
    t = time.time()
    out = fn()
    say(f'{label}: {time.time() - t:.1f}s')
    return out


def mat_mask(sc):
    s = SCALE
    return (sc.mat != 0).reshape(sc.h, s, sc.w, s).mean(axis=(1, 3))


# ======================================================================= EQUALIZER
def build_eq(say, fast=False):
    R, S = {}, {}
    plan = {
        'norm': {},
        'press': {'pressed': {'on', 'auto', 'presets', 'close', 'shade'}},
        'on': {'on': {'on', 'auto'}},
        'onpress': {'on': {'on', 'auto'}, 'pressed': {'on', 'auto'}},
    }
    for k, st in plan.items():
        sc = eq.build(st)
        S[k] = sc
        R[k] = timed(say, f'eq render {k}', lambda: img(sc.render()))
    ina = timed(say, 'eq inactive title', lambda: img(eq.build({'active': False}).render_crop(0, 0, 275, 14, light_gain=0.72, env_gain=0.7)))

    sheet = Image.new('RGB', (275, 315), (0, 0, 0))
    bg = R['norm'].copy()
    # labels: dB scale, preamp, frequencies on the fingertips
    for k, lab in ((27, '+12'), (13.5, '0'), (0, '-12')):
        y = int(round(eq.thumb_center_y(k) - 2.5))
        x = 55 - text_w(lab)
        font.draw_text(bg, x, y, lab, LABEL, LABEL_SH)
    for x, lab in [(eq.PREAMP_X, 'PRE')] + list(zip(eq.BAND_X, eq.FREQ)):
        centered(bg, x + 7, 106, lab, engrave_bone)
    sheet.paste(bg, (0, 0))

    # title bars with the plaque text
    act = crop(R['norm'], 0, 0, 275, 14)
    tx = int(round((eq.PLAQUE[0] + eq.PLAQUE[2]) / 2 - text_w(eq.TITLE_TEXT) / 2))
    font.draw_text(act, tx, 5, eq.TITLE_TEXT, (186, 190, 188), (10, 10, 12))
    font.draw_text(ina, tx, 5, eq.TITLE_TEXT, (96, 100, 100), (10, 10, 12))
    sheet.paste(act, (0, 134))
    sheet.paste(ina, (0, 149))
    sheet.paste(crop(R['press'], 264, 3, 9, 9), (0, 116))      # close, pressed
    sheet.paste(crop(R['press'], 254, 3, 9, 9), (0, 125))      # shade, pressed

    # ON / AUTO in four states: off, on, off+pressed, on+pressed
    for (sx, im, dn) in ((10, R['norm'], 0), (69, R['on'], 0), (128, R['press'], 1), (187, R['onpress'], 1)):
        on = crop(im, *eq.ON_BTN)
        engrave_bone(on, 11, 3 + dn, 'ON')
        auto = crop(im, *eq.AUTO_BTN)
        engrave_bone(auto, 10, 3 + dn, 'AUTO')
        sheet.paste(on, (sx, 119))
        sheet.paste(auto, (sx + 26, 119))
    for y, im, dn in ((164, R['norm'], 0), (176, R['press'], 1)):
        p = crop(im, *eq.PRESETS)
        centered(p, 22, 3 + dn, 'PRESETS', engrave_bone)
        sheet.paste(p, (224, y))

    # 28 slider frames (the ectoplasm column at each level)
    t = time.time()
    x0 = eq.BAND_X[0]
    first = None
    for k in range(28):
        if fast and k not in (0, 13, 27):
            f = first
        else:
            sc = S['norm'].copy()
            eq.fill_column(sc, x0, k)
            f = img(sc.render_crop(x0, eq.SLIDER_Y, x0 + 14, eq.SLIDER_Y + 63))
            first = first or f
        sheet.paste(f, (13 + (k % 14) * 15, 164 + (k // 14) * 65))
    say(f'eq slider frames: {time.time() - t:.1f}s')

    # knuckle thumbs
    th = timed(say, 'eq thumbs', lambda: img(eq.thumb_scene().render()))
    top = int(eq.THUMB_CY - 5.5)
    sheet.paste(crop(th, 3, top, 11, 11), (0, 164))
    sheet.paste(crop(th, 18, top, 11, 11), (0, 176))

    # graph: glass with a dotted 0 dB line; colour strip; preamp line
    gx, gy, gw, gh = eq.GRAPH
    graph = crop(R['norm'], gx, gy, gw, gh)
    gp = graph.load()
    for x in range(1, gw - 1, 3):
        gp[x, gh // 2] = (24, 52, 44)
    sheet.paste(graph, (0, 294))
    top_c, mid_c, bot_c = np.array([255, 90, 72]), np.array([200, 255, 228]), np.array([46, 150, 112])
    for y in range(19):
        t_ = y / 18
        c = top_c + (mid_c - top_c) * (t_ / 0.5) if t_ < 0.5 else mid_c + (bot_c - mid_c) * ((t_ - 0.5) / 0.5)
        sheet.putpixel((115, 294 + y), tuple(int(v) for v in c))
    for x in range(113):
        sheet.putpixel((x, 314), (70, 120, 104) if x % 2 == 0 else (36, 60, 52))

    ex, sh_act_sc, sh_act = build_eq_ex(say, crop(R['press'], 254, 3, 9, 9))
    return {'eqmain': sheet, 'eq_ex': ex, 'scene': S['norm'], 'shade_scene': sh_act_sc,
            'bg': bg, 'title': act, 'shade': sh_act}


def build_eq_ex(say, shade_pressed_full):
    """eq_ex.bmp: shade-mode bars, slider beads and caps. `shade_pressed_full` is the
    pressed shade cap of the full equalizer window (it lives in this sheet at 1,47)."""
    ex = Image.new('RGB', (275, 56), (0, 0, 0))
    sh_act_sc = eq.shade_bar(True)
    sh_act = timed(say, 'eq shade bar', lambda: img(sh_act_sc.render()))
    sh_ina = img(eq.shade_bar(False).render(light_gain=0.72, env_gain=0.7))
    sh_prs = img(eq.shade_bar(True, pressed={'shade', 'close'}).render())
    ex.paste(sh_act, (0, 0))
    ex.paste(sh_ina, (0, 15))
    glass = np.asarray(sh_act)[7, 100]
    for i, sx in enumerate((1, 4, 7)):
        ex.paste(bead(tuple(int(v) for v in glass)), (sx, 30))
        ex.paste(bead(tuple(int(v) for v in glass)), (sx + 10, 30))
    ex.paste(crop(sh_prs, 254, 3, 9, 9), (1, 38))           # unshade, pressed (shade mode)
    ex.paste(shade_pressed_full, (1, 47))       # shade, pressed (full window)
    ex.paste(crop(sh_act, 264, 3, 9, 9), (11, 38))          # close (shade mode)
    ex.paste(crop(sh_prs, 264, 3, 9, 9), (11, 47))          # close, pressed (shade mode)
    return ex, sh_act_sc, sh_act


def bead(glass):
    th = Image.new('RGB', (3, 7), glass)
    p = th.load()
    for yy in range(0, 7):
        core = 2 <= yy <= 4
        p[1, yy] = (255, 84, 60) if core else (150, 40, 30)
        p[0, yy] = p[2, yy] = (110, 30, 24) if core else glass
    return th


# ======================================================================= PLAYLIST
MENUS = [  # x, items (two-line labels), bar height
    (0, [('ADD', 'URL'), ('ADD', 'DIR'), ('ADD', 'FILE')]),
    (54, [('REM', 'ALL'), ('', 'CROP'), ('REM', 'SEL'), ('REM', 'MISC')]),
    (104, [('INV', 'SEL'), ('SEL', 'ZERO'), ('SEL', 'ALL')]),
    (154, [('SORT', 'LIST'), ('FILE', 'INFO'), ('MISC', 'OPTS')]),
    (204, [('NEW', 'LIST'), ('SAVE', 'LIST'), ('LOAD', 'LIST')]),
]


def key_label(im, l1, l2, dn=0):
    if l1:
        centered(im, 11, 3 + dn, l1, engrave_bone)
        centered(im, 11, 10 + dn, l2, engrave_bone)
    else:
        centered(im, 11, 6 + dn, l2, engrave_bone)


def playlist_shade_pieces(say, pl):
    """Shaded-playlist strip pieces, pasted into the pledit sheet in place."""
    sh_act = timed(say, 'playlist shade', lambda: img(fr.playlist_shade(True).render()))
    sh_ina = img(fr.playlist_shade(False).render(light_gain=0.72, env_gain=0.7))
    sh_prs = img(fr.playlist_shade(True, pressed={'shade', 'close'}).render_crop(250, 0, 275, 14))
    pl.paste(crop(sh_act, 0, 0, 25, 14), (72, 42))
    pl.paste(crop(sh_act, 100, 0, 25, 14), (72, 57))
    pl.paste(crop(sh_act, 225, 0, 50, 14), (99, 42))
    pl.paste(crop(sh_ina, 225, 0, 50, 14), (99, 57))
    pl.paste(crop(sh_prs, 5, 3, 9, 9), (150, 42))      # unshade, pressed (shade mode)


def build_playlist(say):
    W, H = fr.PL_W, fr.PL_H
    act_sc = fr.playlist(True)
    act = timed(say, 'playlist render', lambda: img(act_sc.render()))
    ina = timed(say, 'playlist inactive top', lambda: img(fr.playlist(False).render_crop(0, 0, W, 20, light_gain=0.72, env_gain=0.7)))
    prs = img(fr.playlist(True, pressed={'shade', 'close'}).render_crop(W - 25, 0, W, 20))
    keys = [img(fr.menu_keys(False).render()), img(fr.menu_keys(True).render())]
    thumbs = img(fr.scroll_thumbs().render())

    pl = Image.new('RGB', (280, 186), (0, 0, 0))
    y0 = H - 38
    for row, top in ((0, act), (21, ina)):
        title = crop(top, fr.PL_TITLE, 0, 100, 20)
        tcol = (186, 190, 188) if row == 0 else (96, 100, 100)
        centered(title, 50, 7, 'CATALOGUS', lambda im, x, y, s: font.draw_text(im, x, y, s, tcol, (10, 10, 12)))
        pl.paste(crop(top, 0, 0, 25, 20), (0, row))
        pl.paste(title, (26, row))
        pl.paste(crop(top, fr.PL_TOP_FILL_AT, 0, 25, 20), (127, row))
        pl.paste(crop(top, W - 25, 0, 25, 20), (153, row))
    pl.paste(crop(act, 0, fr.PL_SIDE_AT, 12, 29), (0, 42))
    pl.paste(crop(act, W - 20, fr.PL_SIDE_AT, 20, 29), (31, 42))
    pl.paste(crop(prs, 14, 3, 9, 9), (52, 42))         # close, pressed
    pl.paste(crop(prs, 5, 3, 9, 9), (62, 42))          # shade, pressed
    pl.paste(crop(thumbs, 2, 2, 8, 18), (52, 53))
    pl.paste(crop(thumbs, 13, 2, 8, 18), (61, 53))
    playlist_shade_pieces(say, pl)

    bl = crop(act, 0, y0, 125, 38)
    for (name, (bx, by)), word in zip(fr.PL_MENU_BTNS.items(), ('ADD', 'REM', 'SEL', 'MISC')):
        centered(bl, bx + 11, by + 6, word, engrave_bone)
    br = crop(act, fr.PL_BR, y0, 150, 38)
    lx, ly = fr.PL_LIST_OPTS
    centered(br, lx + 11, ly + 3, 'LIST', engrave_bone)
    centered(br, lx + 11, ly + 10, 'OPTS', engrave_bone)
    pl.paste(bl, (0, 72))
    pl.paste(br, (126, 72))
    pl.paste(crop(act, fr.PL_BOT_FILL_AT, y0, 25, 38), (179, 0))
    pl.paste(crop(act, fr.PL_VIS, y0, 75, 38), (205, 0))

    # pop-up menus: normal at x, hovered at x+23, a 3 px bar after them
    bar = [(70, 74, 76), (176, 180, 182), (40, 42, 44)]
    for x, items in MENUS:
        for i, (l1, l2) in enumerate(items):
            for dx, k in ((0, 0), (23, 1)):
                cell = crop(keys[k], 2 + 24 * (i % 5), 2, 22, 18)
                key_label(cell, l1, l2, k)
                pl.paste(cell, (x + dx, 111 + 19 * i))
        for yy in range(111, 111 + 18 * len(items) + (len(items) - 1)):
            for j, c in enumerate(bar):
                pl.putpixel((x + 48 + j, yy), c)
    glass = tuple(int(v) for v in np.asarray(br)[fr.PL_INFO[1] + 5, fr.PL_INFO[0] + 40])
    return {'pledit': pl, 'glass': glass}


# ======================================================================= GENERIC WINDOWS
LETTERS = 'ABCDEFGHIJKLMNOPQRSTUVWXYZ'
SEPARATOR = (255, 0, 255)


def gen_letters(sheet, y, fg, bg):
    """Variable-width title letters. Each letter's width is found by the player by
    scanning row y for the separator colour taken from pixel (0, y)."""
    x = 0
    for col in range(7):
        sheet.putpixel((x, y + col), SEPARATOR)
    x = 1
    for ch in LETTERS:
        rows = font.G[ch]
        w = len(rows[0]) + 1                     # glyph + one column of spacing
        cell = Image.new('RGB', (w, 7), bg)
        font.draw_text(cell, 0, 1, ch, fg)
        sheet.paste(cell, (x, y))
        x += w
        for col in range(7):
            sheet.putpixel((x, y + col), SEPARATOR)
        x += 1
    return x


def build_gen(say):
    W, H = fr.GEN_W, fr.GEN_H
    act_sc = fr.gen_window(True)
    act = timed(say, 'gen render', lambda: img(act_sc.render()))
    ina = timed(say, 'gen inactive top', lambda: img(fr.gen_window(False).render_crop(0, 0, W, 20, light_gain=0.72, env_gain=0.7)))
    prs = img(fr.gen_window(True, pressed={'close'}).render_crop(W - 25, 0, W, 20))
    g = Image.new('RGB', (194, 109), (0, 0, 0))
    for row, top in ((0, act), (21, ina)):
        for dst, src in ((0, 0), (26, fr.GEN_TLEND), (52, fr.GEN_CENTER_AT), (78, fr.GEN_TREND), (104, fr.GEN_FILL_AT), (130, W - 25)):
            g.paste(crop(top, src, 0, 25, 20), (dst, row))
    by = H - 14
    g.paste(crop(act, 0, by, 125, 14), (0, 42))
    g.paste(crop(act, W - 125, by, 125, 14), (0, 57))
    g.paste(crop(act, 150, by, 25, 14), (127, 72))
    g.paste(crop(act, 0, fr.GEN_SIDE_AT, 11, 29), (127, 42))
    g.paste(crop(act, W - 8, fr.GEN_SIDE_AT, 8, 29), (139, 42))
    g.paste(crop(act, 0, fr.GEN_SIDE_BOTTOM, 11, 24), (158, 42))
    g.paste(crop(act, W - 8, fr.GEN_SIDE_BOTTOM, 8, 24), (170, 42))
    g.paste(crop(prs, 14, 3, 9, 9), (148, 42))
    glass = tuple(int(v) for v in np.asarray(act)[8, fr.GEN_CENTER_AT + 12])
    glass_i = tuple(int(v) for v in np.asarray(ina)[8, fr.GEN_CENTER_AT + 12])
    end = gen_letters(g, 88, BONE_TXT, glass)
    gen_letters(g, 96, BONE_TXT_DIM, glass_i)
    say(f'gen letters: {end} px wide, glass {glass} / {glass_i}')
    return {'gen': g, 'act': act}


def build_genex(say, list_bg, list_fg):
    sc = fr.genex_controls()
    gx = timed(say, 'genex render', lambda: img(sc.render()))
    out = Image.new('RGB', (130, 75), (0, 0, 0))
    out.paste(gx.crop((0, 0, 112, 59)), (0, 0))
    colours = [
        list_bg, list_fg, (18, 20, 21), ENGRAVE_ON_BONE, (200, 196, 180), (42, 46, 48),
        (42, 16, 18), (26, 28, 31), (200, 196, 180), (90, 94, 96), (10, 11, 12), (58, 62, 64),
        (18, 20, 21), (58, 62, 64), (26, 28, 31), (90, 29, 23), (42, 16, 18), (10, 11, 12),
        (255, 90, 72), (42, 16, 18), (200, 255, 230), (26, 58, 48), (106, 138, 122), (26, 28, 31),
    ]
    for i, c in enumerate(colours):
        out.putpixel((48 + 2 * i, 0), c)
    return out


# ======================================================================= VIDEO
def build_video(say):
    W, H = fr.VID_W, fr.VID_H
    act = timed(say, 'video render', lambda: img(fr.video_window(True).render()))
    ina = img(fr.video_window(False).render_crop(0, 0, W, 20, light_gain=0.72, env_gain=0.7))
    prs = img(fr.video_window(True, pressed={'close'}).render_crop(W - 25, 0, W, 20))
    y0 = H - 38
    sx, sy, sw, sh = fr.VID_STRIP
    keys = img(fr.video_window(True, keys_pressed=True).render_crop(sx, y0 + sy, sx + sw, y0 + sy + sh))
    v = Image.new('RGB', (234, 119), (0, 0, 0))
    for row, top in ((0, act), (21, ina)):
        title = crop(top, fr.VID_TITLE, 0, 100, 20)
        tcol = (186, 190, 188) if row == 0 else (96, 100, 100)
        centered(title, 50, 7, 'SPECULUM', lambda im, x, y, s: font.draw_text(im, x, y, s, tcol, (10, 10, 12)))
        v.paste(crop(top, 0, 0, 25, 20), (0, row))
        v.paste(title, (26, row))
        v.paste(crop(top, fr.VID_TOP_FILL_AT, 0, 25, 20), (127, row))
        v.paste(crop(top, W - 25, 0, 25, 20), (153, row))

    def numerals(im, ox, oy, dn):
        for i, s in ((1, '1X'), (2, '2X')):
            centered(im, ox + 15 * i + 7.5, oy + 6 + dn, s, engrave_bone)
    bl = crop(act, 0, y0, 125, 38)
    numerals(bl, sx, sy, 0)
    numerals(keys, 0, 0, 1)
    v.paste(bl, (0, 42))
    v.paste(crop(act, fr.VID_BR, y0, 125, 38), (0, 81))
    v.paste(crop(act, fr.VID_BOT_FILL_AT, y0, 25, 38), (127, 81))
    v.paste(crop(act, 0, fr.VID_SIDE_AT, 11, 29), (127, 42))
    v.paste(crop(act, W - 8, fr.VID_SIDE_AT, 8, 29), (139, 42))
    v.paste(crop(prs, 14, 3, 9, 9), (148, 42))
    v.paste(keys, (158, 42))
    return v


# ======================================================================= assembly for previews
def assemble_playlist(pl, W=275, H=232, active=True):
    """Tile pledit.bmp the way the player does, for previews."""
    out = Image.new('RGB', (W, H), (7, 9, 10))
    r = 0 if active else 21
    s = lambda x, y, w, h: pl.crop((x, y, x + w, y + h))
    for x in range(25, W - 25, 25):
        out.paste(s(127, r, 25, 20), (x, 0))
    out.paste(s(0, r, 25, 20), (0, 0))
    out.paste(s(26, r, 100, 20), ((W - 100) // 2, 0))
    out.paste(s(153, r, 25, 20), (W - 25, 0))
    for y in range(20, H - 38, 29):
        out.paste(s(0, 42, 12, 29), (0, y))
        out.paste(s(31, 42, 20, 29), (W - 20, y))
    for x in range(125, W - 150, 25):
        out.paste(s(179, 0, 25, 38), (x, H - 38))
    if W >= 350:
        out.paste(s(205, 0, 75, 38), (W - 225, H - 38))
    out.paste(s(0, 72, 125, 38), (0, H - 38))
    out.paste(s(126, 72, 150, 38), (W - 150, H - 38))
    out.paste(s(52, 53, 8, 18), (W - 15, 20))
    return out


def assemble_gen(g, W=275, H=116, title='BIG CLOCK'):
    out = Image.new('RGB', (W, H), (0, 0, 0))
    s = lambda x, y, w, h: g.crop((x, y, x + w, y + h))
    # letter sprites
    widths, x = {}, 1
    for ch in LETTERS:
        w = 0
        while g.getpixel((x + w, 88)) != SEPARATOR:
            w += 1
        widths[ch] = (x, w)
        x += w + 1
    tw = sum(widths[c][1] if c in widths else 5 for c in title)
    for x in range(25, W - 25, 25):
        out.paste(s(104, 0, 25, 20), (x, 0))
    cx0 = (W - tw) // 2
    for x in range(cx0 - 12, cx0 + tw + 12, 25):
        out.paste(s(52, 0, 25, 20), (x, 0))
    out.paste(s(26, 0, 25, 20), (cx0 - 37, 0))
    out.paste(s(78, 0, 25, 20), (cx0 + tw + 12, 0))
    out.paste(s(0, 0, 25, 20), (0, 0))
    out.paste(s(130, 0, 25, 20), (W - 25, 0))
    xx = cx0
    for c in title:
        if c in widths:
            lx, lw = widths[c]
            out.paste(s(lx, 88, lw, 7), (xx, 4))
            xx += lw
        else:
            xx += 5
    for y in range(20, H - 14 - 24, 29):
        out.paste(s(127, 42, 11, 29), (0, y))
        out.paste(s(139, 42, 8, 29), (W - 8, y))
    out.paste(s(158, 42, 11, 24), (0, H - 38))
    out.paste(s(170, 42, 8, 24), (W - 8, H - 38))
    for x in range(125, W - 125, 25):
        out.paste(s(127, 72, 25, 14), (x, H - 14))
    out.paste(s(0, 42, 125, 14), (0, H - 14))
    out.paste(s(0, 57, 125, 14), (W - 125, H - 14))
    return out
