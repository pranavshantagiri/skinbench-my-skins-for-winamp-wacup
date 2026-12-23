"""Resizable windows: playlist, generic plugin windows (gen, genex) and video.

The player builds these from corners and repeating tiles. Each is drawn once as
a whole window whose repeating parts are plain, then cut, so the tiles join.
"""
from pixel import *

LETTERS = 'ABCDEFGHIJKLMNOPQRSTUVWXYZ'
SEPARATOR = (255, 0, 255)
MENU_KEYS = {'ADD': 14, 'REM': 43, 'SEL': 72, 'MISC': 101}
MENUS = [
    (0, [('ADD', 'URL'), ('ADD', 'DIR'), ('ADD', 'FILE')]),
    (54, [('REM', 'ALL'), ('CROP',), ('REM', 'SEL'), ('REM', 'MISC')]),
    (104, [('INV', 'SEL'), ('SEL', 'ZERO'), ('SEL', 'ALL')]),
    (154, [('SORT', 'LIST'), ('FILE', 'INFO'), ('MISC', 'OPTS')]),
    (204, [('NEW', 'LIST'), ('SAVE', 'LIST'), ('LOAD', 'LIST')]),
]
G3.update({'G': '.## #.. #.# #.# .##', 'J': '..# ..# ..# #.# .#.'})


def label(im, x, y, w, h, lines, font=G3):
    y += (h - 5 * len(lines) - 2 * (len(lines) - 1)) // 2
    for i, s in enumerate(lines):
        text_c(im, x, y + 7 * i, w, s, INK, font)


def grip(im, x1, y1):
    for d in (4, 8, 12):
        for i in range(d):
            im.putpixel((x1 - i, y1 - d + 1 + i), BODY_HI)


def shell(w, h, left, right, bottom, name, active, caps):
    """Title band (14 px) plus rim down to y 20, side walls and bottom panel around a black content area."""
    im = new(w, h)
    frame(im, 14)
    fill(im, left, 20, w - left - right, h - 20 - bottom, GLASS)
    hline(im, left - 1, 19, w - left - right + 2, EDGE)
    vline(im, left - 1, 19, h - bottom - 19, EDGE)
    vline(im, w - right, 19, h - bottom - 19, BODY_HI)
    hline(im, left - 1, h - bottom, w - left - right + 2, BODY_HI)
    cap(im, 6, 3, 'menu', active=active)
    grooves(im, 19, w - 24, active)
    if name:
        tw = text_w(name, gap=2)
        tx = (w - tw) // 2
        fill(im, tx - 5, 3, tw + 10, 9, BAR)
        text(im, tx, 5, name, BONE_HI if active else LABEL_OFF, gap=2)
    for x, b in caps:
        cap(im, w - x, 3, b, active=active)
    return im


# ---------------------------------------------------------------- playlist
def playlist_window(active):
    w, h = 450, 145
    im = shell(w, h, 12, 20, 38, 'PLAYLIST', active, [(20, 'shade'), (11, 'close')])
    well(im, w - 15, 20, 8, h - 58)
    y = h - 38
    hline(im, w - 16, y, 10, BODY_HI)
    for s, x in MENU_KEYS.items():
        key(im, x, y + 8, 22, 18)
        label(im, x, y + 8, 22, 18, [s])
    well(im, w - 222, y + 9, 69, 21)                     # mini visualizer, only on wide playlists
    bx = w - 150
    well(im, bx + 5, y + 7, 92, 11)
    for n, x in (('prev', 5), ('play', 15), ('pause', 25), ('stop', 34), ('next', 44), ('eject', 53)):
        stamp_c(im, bx + x, y + 21, 8, 9, MINI[n], LABEL)
    well(im, bx + 63, y + 21, 34, 9)
    key(im, bx + 106, y + 8, 22, 18)
    label(im, bx + 106, y + 8, 22, 18, ['LIST', 'OPTS'])
    grip(im, w - 4, h - 4)
    return im


def playlist_shade(active):
    im = new(275, 14)
    title_band(im, 14)
    well(im, 3, 3, 248, 8)
    cap(im, 255, 3, 'unshade', active=active)
    cap(im, 264, 3, 'close', active=active)
    return im


def build_playlist():
    act, ina = playlist_window(True), playlist_window(False)
    w, h = act.size
    pl = new(280, 186, EDGE)
    for row, im in ((0, act), (21, ina)):
        for dst, src, pw in ((0, 0, 25), (26, 175, 100), (127, 75, 25), (153, w - 25, 25)):
            pl.paste(cut(im, src, 0, pw, 20), (dst, row))
    pl.paste(cut(act, 0, 49, 12, 29), (0, 42))
    pl.paste(cut(act, w - 20, 49, 20, 29), (31, 42))
    cap(pl, 52, 42, 'close', True)
    cap(pl, 62, 42, 'shade', True)
    for x, dn in ((52, False), (61, True)):
        key(pl, x, 53, 8, 18, dn, back=GLASS)
        for y in (59, 61, 63):
            hline(pl, x + 2, y, 4, RED if dn else BONE_LO)
    sa, si = playlist_shade(True), playlist_shade(False)
    pl.paste(cut(sa, 0, 0, 25, 14), (72, 42))
    pl.paste(cut(sa, 100, 0, 25, 14), (72, 57))
    pl.paste(cut(sa, 225, 0, 50, 14), (99, 42))
    pl.paste(cut(si, 225, 0, 50, 14), (99, 57))
    cap(pl, 150, 42, 'unshade', True)
    pl.paste(cut(act, 0, h - 38, 125, 38), (0, 72))
    pl.paste(cut(act, w - 150, h - 38, 150, 38), (126, 72))
    pl.paste(cut(act, 150, h - 38, 25, 38), (179, 0))
    pl.paste(cut(act, w - 225, h - 38, 75, 38), (205, 0))
    for x, items in MENUS:
        for i, lines in enumerate(items):
            for dx, dn in ((0, False), (23, True)):
                y = 111 + 19 * i
                key(pl, x + dx, y, 22, 18, dn)
                if dn:                                   # hovered: red key, bone lettering
                    fill(pl, x + dx + 1, y + 1, 20, 16, (150, 40, 28))
                    for j, s in enumerate(lines):
                        text_c(pl, x + dx, y + (3 if len(lines) == 2 else 6) + 7 * j, 22, s, BONE_HI, G3)
                else:
                    label(pl, x, y, 22, 18, lines)
        for j, c in enumerate((BODY_HI, BONE_LO, EDGE)):
            vline(pl, x + 48 + j, 111, 19 * len(items) - 1, c)
    return pl


# ---------------------------------------------------------------- plugin windows
def build_gen():
    g = new(194, 109, EDGE)
    for row, active in ((0, True), (21, False)):
        im = shell(325, 145, 11, 8, 14, '', active, [(11, 'close')])
        fill(im, 320 - 6, 3, 9, 9, BAR)
        cap(im, 314, 3, 'close', active=active)
        fill(im, 120, 3, 85, 9, BAR)                     # clear band the title letters sit on
        for dst, src in ((0, 0), (26, 100), (52, 150), (78, 200), (104, 50), (130, 300)):
            g.paste(cut(im, src, 0, 25, 20), (dst, row))
        if active:
            act = im
    grip(act, 321, 141)
    g.paste(cut(act, 0, 131, 125, 14), (0, 42))
    g.paste(cut(act, 200, 131, 125, 14), (0, 57))
    g.paste(cut(act, 150, 131, 25, 14), (127, 72))
    for x, w, a, b in ((0, 11, 127, 158), (317, 8, 139, 170)):
        g.paste(cut(act, x, 49, w, 29), (a, 42))
        g.paste(cut(act, x, 49, w, 24), (b, 42))
    cap(g, 148, 42, 'close', True)
    for y, col in ((88, BONE_HI), (96, LABEL_OFF)):      # letters; the player finds widths by the separators
        x = 0
        for ch in LETTERS:
            vline(g, x, y, 7, SEPARATOR)
            w = text_w(ch) + 2
            fill(g, x + 1, y, w, 7, BAR)
            text(g, x + 1, y + 1, ch, col)
            x += w + 1
        vline(g, x, y, 7, SEPARATOR)
    return g


def build_genex():
    im = new(130, 75)
    for y, dn in ((0, False), (16, True)):
        key(im, 0, y, 47, 15, dn)
    up = ['...#...', '..###..', '.#####.', '#######']
    left = [''.join(r[c] for r in up) for c in range(7)]
    for y, pair in ((31, (up, up[::-1])), (45, (left, [r[::-1] for r in left]))):
        for i in range(4):
            key(im, 14 * i, y, 14, 14, i > 1)
            stamp_c(im, 14 * i, y, 14, 14, pair[i % 2], INK)
    for i in (0, 1):
        key(im, 56 + 14 * i, 31, 14, 28, i)
        key(im, 84, 31 + 14 * i, 28, 14, i)
        for d in (-3, 0, 3):
            hline(im, 60 + 14 * i, 45 + d, 6, BONE_LO)
            vline(im, 98 + d, 35 + 14 * i, 6, BONE_LO)
    sel, sel_off = (110, 36, 27), (62, 40, 36)
    colours = [GLASS, GREEN, BODY, INK, LABEL, BODY_HI, sel, BAR, LABEL, BODY_HI, EDGE, BODY_HI,
               BODY, BODY_HI, BAR, sel, sel_off, EDGE, BONE_HI, sel, BONE_HI, sel_off, LABEL, BAR]
    for i, c in enumerate(colours):
        im.putpixel((48 + 2 * i, 0), c)
    return im


# ---------------------------------------------------------------- video
def video_icon(im, i, x, y):
    icon = [['###.###', '#.....#', '.......', '#.....#', '###.###'], None, None,
            ['#######', '#.....#', '#.....#', '#######', '.#####.'], ['#######', '.#####.', '..###..', '...#...']][i]
    if icon:
        stamp_c(im, x, y, 15, 18, icon, INK)
    else:
        text_c(im, x, y + 6, 15, f'{i}X', INK, G3)


def build_video():
    v = new(234, 119, EDGE)
    for row, active in ((0, True), (21, False)):
        im = shell(350, 145, 11, 8, 38, 'VIDEO', active, [(11, 'close')])
        for dst, src, pw in ((0, 0, 25), (26, 125, 100), (127, 50, 25), (153, 325, 25)):
            v.paste(cut(im, src, 0, pw, 20), (dst, row))
        if active:
            act = im
    y = 107
    well(act, 88, y + 9, 239, 18)                        # the player prints the video info here
    for i in range(5):
        key(act, 8 + 15 * i, y + 7, 15, 18)
        video_icon(act, i, 8 + 15 * i, y + 7)
        key(v, 158 + 15 * i, 42, 15, 18, True)
        video_icon(v, i, 159 + 15 * i, 43)
    grip(act, 346, 141)
    v.paste(cut(act, 0, y, 125, 38), (0, 42))
    v.paste(cut(act, 225, y, 125, 38), (0, 81))
    v.paste(cut(act, 150, y, 25, 38), (127, 81))
    v.paste(cut(act, 0, 49, 11, 29), (127, 42))
    v.paste(cut(act, 342, 49, 8, 29), (139, 42))
    cap(v, 148, 42, 'close', True)
    return v


# ---------------------------------------------------------------- assembly, for previews
def assemble_playlist(pl, w, h, active=True):
    out, r = new(w, h, GLASS), 0 if active else 21
    for x in range(25, w - 25, 25):
        out.paste(cut(pl, 127, r, 25, 20), (x, 0))
    out.paste(cut(pl, 0, r, 25, 20), (0, 0))
    out.paste(cut(pl, 26, r, 100, 20), ((w - 100) // 2, 0))
    out.paste(cut(pl, 153, r, 25, 20), (w - 25, 0))
    for y in range(20, h - 38, 29):
        out.paste(cut(pl, 0, 42, 12, 29), (0, y))
        out.paste(cut(pl, 31, 42, 20, 29), (w - 20, y))
    out.paste(cut(pl, 0, 72, 125, 38), (0, h - 38))
    out.paste(cut(pl, 126, 72, 150, 38), (w - 150, h - 38))
    out.paste(cut(pl, 52, 53, 8, 18), (w - 15, 20))
    return out


def assemble_gen(g, w, h, name):
    out, widths, x = new(w, h, GLASS), {}, 1
    for ch in LETTERS:
        n = 0
        while g.getpixel((x + n, 88)) != SEPARATOR:
            n += 1
        widths[ch] = (x, n)
        x += n + 1
    tw = sum(widths[c][1] if c in widths else 5 for c in name)
    cx = (w - tw) // 2
    for x in range(25, w - 25, 25):
        out.paste(cut(g, 104, 0, 25, 20), (x, 0))
    for x in range(cx - 5, cx + tw + 5, 25):
        out.paste(cut(g, 52, 0, 25, 20), (x, 0))
    out.paste(cut(g, 26, 0, 25, 20), (cx - 30, 0))
    out.paste(cut(g, 78, 0, 25, 20), (cx + tw + 5, 0))
    out.paste(cut(g, 0, 0, 25, 20), (0, 0))
    out.paste(cut(g, 130, 0, 25, 20), (w - 25, 0))
    for c in name:
        if c in widths:
            out.paste(cut(g, widths[c][0], 88, widths[c][1], 7), (cx, 4))
        cx += widths[c][1] if c in widths else 5
    for y in range(20, h - 38, 29):
        out.paste(cut(g, 127, 42, 11, 29), (0, y))
        out.paste(cut(g, 139, 42, 8, 29), (w - 8, y))
    out.paste(cut(g, 158, 42, 11, 24), (0, h - 38))
    out.paste(cut(g, 170, 42, 8, 24), (w - 8, h - 38))
    for x in range(125, w - 125, 25):
        out.paste(cut(g, 127, 72, 25, 14), (x, h - 14))
    out.paste(cut(g, 0, 42, 125, 14), (0, h - 14))
    out.paste(cut(g, 0, 57, 125, 14), (w - 125, h - 14))
    return out
