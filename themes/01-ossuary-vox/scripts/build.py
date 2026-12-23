"""Build OSSUARY VOX IX: draw every sprite sheet at native size and package the .wsz.

    python scripts/build.py

Writes skin/, dist/OSSUARY_VOX_IX.wsz and previews/. Takes about a second.
The .cur files in skin/ come from cursors.py and are packaged as they are.
Sprite coordinates follow docs/SKIN-FORMAT.md.
"""
import os
import zipfile
from pixel import *
from windows import build_playlist, build_gen, build_genex, build_video, assemble_playlist, assemble_gen

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
SKIN, DIST, PREV = (os.path.join(ROOT, d) for d in ('skin', 'dist', 'previews'))
NAME = 'OSSUARY_VOX_IX'
W, H = 275, 116

BTN = {'prev': (16, 88, 23, 18), 'play': (39, 88, 23, 18), 'pause': (62, 88, 23, 18),
       'stop': (85, 88, 23, 18), 'next': (108, 88, 22, 18), 'eject': (136, 89, 22, 16)}
BTN_SRC = {'prev': 0, 'play': 23, 'pause': 46, 'stop': 69, 'next': 92, 'eject': 114}
CLUTTER = {'O': (25, 8, 304, 47), 'A': (33, 7, 312, 55), 'I': (40, 7, 320, 62), 'D': (47, 8, 328, 69), 'V': (55, 7, 336, 77)}
SEG = {'a': (1, 0, 6, 2), 'b': (6, 1, 2, 5), 'c': (6, 7, 2, 5), 'd': (1, 11, 6, 2), 'e': (0, 7, 2, 5), 'f': (0, 1, 2, 5), 'g': (1, 5, 6, 2)}
DIGITS = ['abcdef', 'bc', 'abged', 'abgcd', 'fgbc', 'afgcd', 'afgedc', 'abc', 'abcdefg', 'abcdfg']
BAND_X = [78 + 18 * i for i in range(10)]
FREQ = ['60', '170', '310', '600', '1K', '3K', '6K', '12K', '14K', '16K']


def save(im, name):
    im.save(os.path.join(SKIN, name), format='BMP')


def write(name, body):
    with open(os.path.join(SKIN, name), 'w', newline='\r\n', encoding='ascii') as f:
        f.write(body)


def mix(a, b, t):
    return tuple(round(p + (q - p) * t) for p, q in zip(a, b))


def signal(t):
    """Level colour, 0 = quiet green, 1 = hot red."""
    amber = (232, 200, 120)
    return mix(GREEN_MID, amber, t / 0.7) if t < 0.7 else mix(amber, RED, (t - 0.7) / 0.3)


# ---------------------------------------------------------------- main window
def title_bar(name, active, buttons):
    im = new(W, 14)
    title_band(im, 14)
    cap(im, 6, 3, 'menu', active=active)
    x1 = min(x for x, _ in buttons)
    title(im, 19, x1 - 4, name, active)
    for x, b in buttons:
        cap(im, x, 3, b, active=active)
    return im


def main_window():
    im = new(W, H)
    frame(im, 14)
    well(im, 20, 21, 82, 42)
    for y in (30, 35):                                   # the colon between minutes and seconds
        fill(im, 72, y, 2, 2, GREEN)
    clutterbar(im, 10, 22)
    well(im, 109, 24, 158, 12)
    well(im, 109, 40, 18, 11)
    text(im, 131, 43, 'KBPS', LABEL, G3)
    well(im, 154, 40, 13, 11)
    text(im, 171, 43, 'KHZ', LABEL, G3)
    im.paste(volume_frame(0), (107, 57))
    im.paste(balance_frame(0), (177, 57))
    im.paste(seek_track(), (16, 72))
    skull(im, 247, 88)
    return im


def clutterbar(im, ox, oy, lit=True):
    for ch, (y, h, _, _) in CLUTTER.items():
        text_c(im, ox, oy + y - 22 + (h - 5) // 2, 8, ch, LABEL if lit else LABEL_OFF)


def titlebar_sheet():
    tb = new(344, 87, EDGE)
    btn = [(244, 'min'), (254, 'shade'), (264, 'close')]
    act, ina = (title_bar('OSSUARY VOX', a, btn) for a in (True, False))
    for y, im in ((0, act), (15, ina), (57, act), (72, ina)):
        tb.paste(im, (27, y))
    for x, y, n, dn in ((0, 0, 'menu', 0), (0, 9, 'menu', 1), (9, 0, 'min', 0), (9, 9, 'min', 1), (18, 0, 'close', 0),
                        (18, 9, 'close', 1), (0, 18, 'shade', 0), (9, 18, 'shade', 1), (0, 27, 'unshade', 0), (9, 27, 'unshade', 1)):
        cap(tb, x, y, n, dn)
    for y, a in ((29, True), (42, False)):
        tb.paste(main_shade(a), (27, y))
    tb.paste(cut(main_shade(True), 226, 4, 17, 7), (0, 36))
    for x in (17, 20, 23):
        fill(tb, x, 36, 3, 7, BONE)
        hline(tb, x, 36, 3, BONE_HI)
        hline(tb, x, 42, 3, BONE_LO)
    for x, lit in ((304, True), (312, False)):
        fill(tb, x, 0, 8, 43, BODY)
        clutterbar(tb, x, 0, lit)
    for ch, (_, h, sx, sy) in CLUTTER.items():
        fill(tb, sx, sy, 8, h, BODY)
        text_c(tb, sx, sy + (h - 5) // 2, 8, ch, RED)
    return tb


def main_shade(active):
    im = new(W, 14)
    title_band(im, 14)
    hline(im, 1, 13, W - 2, BODY_LO)
    cap(im, 6, 3, 'menu', active=active)
    text(im, 19, 5, 'OSSUARY VOX', BONE_HI if active else LABEL_OFF)
    well(im, 78, 4, 40, 7)
    well(im, 124, 3, 38, 8)
    for y in (5, 7):
        fill(im, 142, y, 1, 1, GREEN)
    for n, x, w in (('prev', 169, 8), ('play', 177, 10), ('pause', 187, 10), ('stop', 197, 9), ('next', 206, 8), ('eject', 215, 10)):
        stamp_c(im, x, 3, w, 9, MINI[n], LABEL if active else LABEL_OFF)
    well(im, 227, 5, 15, 5)
    for x, b in ((244, 'min'), (254, 'unshade'), (264, 'close')):
        cap(im, x, 3, b, active=active)
    return im


def volume_frame(i):
    """A wedge that fills from the left: longer and hotter means louder."""
    im = new(68, 13)
    for x in range(1, 67):
        h = 2 + round(6 * x / 66)
        lit = i and x <= 2 + i / 27 * 64
        vline(im, x, 10 - h, h, signal(x / 66) if lit else BODY_LO)
    hline(im, 1, 10, 66, BODY_HI)
    return im


def balance_frame(i):
    """A plain groove. The centre mark lights when the sound is centred."""
    im = new(38, 13)
    well(im, 2, 5, 34, 3)
    fill(im, 18, 2, 2, 9, GREEN if i == 0 else BODY_HI)
    return im


def slider_sheet(frames, x):
    sheet = new(68, 433)
    for i, f in enumerate(frames):
        sheet.paste(f, (x, 15 * i))
    for tx, dn in ((15, False), (0, True)):
        key(sheet, tx, 422, 14, 11, dn)
        for g in (5, 8):
            vline(sheet, tx + g, 425, 5, RED if dn else BONE_LO)
    return sheet


def seek_track():
    im = new(248, 10)
    well(im, 2, 3, 244, 4)
    return im


def posbar_sheet():
    pb = new(307, 10)
    pb.paste(seek_track(), (0, 0))
    for x, dn in ((248, False), (278, True)):
        key(pb, x, 0, 29, 10, dn)
        for g in (11, 14, 17):
            vline(pb, x + g, 3, 4, RED if dn else BONE_LO)
    return pb


def cbuttons_sheet():
    cb = new(136, 36)
    for n, (_, _, w, h) in BTN.items():
        for dn in (0, 1):
            y = (16 if n == 'eject' else 18) * dn
            key(cb, BTN_SRC[n], y, w, h, dn)
            stamp_c(cb, BTN_SRC[n] + dn, y + dn, w, h, ICONS[n], INK)
    return cb


def toggle(im, x, y, w, h, word, on, down, font=G4):
    """A key with a lamp on the left that is red while the function is on."""
    key(im, x, y, w, h, down)
    tw = 3 + 3 + text_w(word, font)
    lx = x + (w - tw) // 2 + down
    ly = y + (h - 5) // 2 + down
    lamp(im, lx, ly, on)
    text(im, lx + 6, ly, word, INK, font)


def shufrep_sheet():
    sr = new(92, 85)
    for i in range(4):
        dn, on = i % 2, i > 1
        toggle(sr, 0, 15 * i, 28, 15, 'REP', on, dn)
        toggle(sr, 28, 15 * i, 47, 15, 'SHUFFLE', on, dn)
    for y, on in ((61, False), (73, True)):
        for x, dn in ((0, 0), (46, 1)):
            toggle(sr, x, y, 23, 12, 'EQ', on, dn)
            toggle(sr, x + 23, y, 23, 12, 'PL', on, dn)
    return sr


def monoster_sheet():
    ms = new(58, 24)
    for y, col in ((0, GREEN), (12, LABEL_OFF)):
        text_c(ms, 0, y + 2, 29, 'STEREO', col, G3)
        text_c(ms, 29, y + 2, 27, 'MONO', col, G3)
    return ms


def playpaus_sheet():
    pp = new(42, 9, GLASS)
    stamp(pp, 1, 0, ICONS['play'], RED)
    stamp_c(pp, 9, 0, 9, 9, ['##.##'] * 7, GREEN)
    stamp_c(pp, 18, 0, 9, 9, ['######'] * 6, GREEN_MID)
    return pp


def digits_sheet(w):
    im = new(w, 13, GLASS)
    for d, segs in enumerate(DIGITS):
        for s in segs:
            x, y, sw, sh = SEG[s]
            fill(im, 9 * d + x, y, sw, sh, GREEN)
    if w == 108:
        fill(im, 100, 5, 6, 2, GREEN)
    return im


def text_sheet():
    rows = ['ABCDEFGHIJKLMNOPQRSTUVWXYZ"@', "0123456789….:()-'!_+\\/[]^&%,=$#", 'ÅÖÄ?*']
    im = new(155, 18, GLASS)
    for r, row in enumerate(rows):
        for c, ch in enumerate(row):
            glyph = G4[ch].split()
            stamp(im, 5 * c + (len(glyph[0]) < 3), 6 * r, glyph, GREEN)
    return im


# ---------------------------------------------------------------- equalizer
EQ_LINES = (5, 31, 56)                                   # +12 / 0 / -12 dB inside a slider cell


def eq_slider(k):
    """Slot filled from the 0 dB line to the thumb, so boost and cut read at a glance."""
    im = new(14, 63)
    for y in EQ_LINES:
        hline(im, 0, y, 14, BODY_HI)
    well(im, 5, 2, 3, 59)
    ty = round((12 - (k / 27 * 24 - 12)) / 24 * 51) + 5
    if ty < 31:
        fill(im, 5, ty, 3, 31 - ty, GREEN)
    elif ty > 31:
        fill(im, 5, 32, 3, ty - 31, GREEN_MID)
    hline(im, 5, 31, 3, BONE)
    return im


def eq_sheet():
    sheet = new(275, 315, EDGE)
    btn = [(254, 'shade'), (264, 'close')]
    bg = new(W, H)
    frame(bg, 14)
    well(bg, 86, 17, 113, 19)
    for y, s in zip(EQ_LINES, ('+12', '0', '-12')):
        text(bg, 62 - text_w(s), 38 + y - 2, s, LABEL)
        hline(bg, 66, 38 + y, BAND_X[-1] + 14 - 66, BODY_HI)
    for x, s in [(21, 'PRE')] + list(zip(BAND_X, FREQ)):
        bg.paste(eq_slider(13), (x, 38))
        text_c(bg, x - 2, 105, 17, s, LABEL)
    sheet.paste(bg, (0, 0))
    sheet.paste(title_bar('EQUALIZER', True, btn), (0, 134))
    sheet.paste(title_bar('EQUALIZER', False, btn), (0, 149))
    cap(sheet, 0, 116, 'close', True)
    cap(sheet, 0, 125, 'shade', True)
    for x, on, dn in ((10, 0, 0), (69, 1, 0), (128, 0, 1), (187, 1, 1)):
        toggle(sheet, x, 119, 26, 12, 'ON', on, dn)
        toggle(sheet, x + 26, 119, 32, 12, 'AUTO', on, dn)
    for y, dn in ((164, 0), (176, 1)):
        key(sheet, 224, y, 44, 12, dn)
        text_c(sheet, 224 + dn, y + 3 + dn, 44, 'PRESETS', INK)
        key(sheet, 0, y, 11, 11, dn)
        hline(sheet, 3, y + 5, 5, RED if dn else INK)
    for k in range(28):
        sheet.paste(eq_slider(k), (13 + (k % 14) * 15, 164 + (k // 14) * 65))
    fill(sheet, 0, 294, 113, 19, GLASS)
    hline(sheet, 0, 303, 113, GREEN_DIM)
    for y in range(19):
        sheet.putpixel((115, 294 + y), signal(1 - y / 18))
    hline(sheet, 0, 314, 113, GREEN_DIM)
    return sheet


def eq_shade(active):
    im = new(W, 14)
    title_band(im, 14)
    cap(im, 6, 3, 'menu', active=active)
    text(im, 19, 5, 'EQ', BONE_HI if active else LABEL_OFF)
    text(im, 43, 5, 'VOL', LABEL if active else LABEL_OFF, G3)
    well(im, 61, 5, 97, 5)
    well(im, 164, 5, 43, 5)
    text(im, 211, 5, 'BAL', LABEL if active else LABEL_OFF, G3)
    cap(im, 254, 3, 'unshade', active=active)
    cap(im, 264, 3, 'close', active=active)
    return im


def eq_ex_sheet():
    ex = new(275, 56, EDGE)
    ex.paste(eq_shade(True), (0, 0))
    ex.paste(eq_shade(False), (0, 15))
    for x in (1, 4, 7, 11, 14, 17):
        fill(ex, x, 30, 3, 7, BONE)
        hline(ex, x, 30, 3, BONE_HI)
        hline(ex, x, 36, 3, BONE_LO)
    cap(ex, 1, 38, 'unshade', True)
    cap(ex, 1, 47, 'shade', True)
    cap(ex, 11, 38, 'close')
    cap(ex, 11, 47, 'close', True)
    return ex


# ---------------------------------------------------------------- text files
def text_files():
    vis = [GLASS, (20, 34, 29)] + [signal(1 - i / 15) for i in range(16)]
    vis += [GREEN, mix(GREEN, GREEN_MID, .5), GREEN_MID, mix(GREEN_MID, GREEN_DIM, .5), GREEN_DIM, BONE_HI]
    names = ['background', 'grid dots'] + [f'spectrum row {i}' for i in range(16)] + [f'trace {i}' for i in range(1, 6)] + ['peaks']
    write('viscolor.txt', ''.join('%d,%d,%d, // %s\n' % (*c, n) for c, n in zip(vis, names)))
    hx = lambda c: '#%02X%02X%02X' % c
    write('pledit.txt', f'[Text]\nNormal={hx(GREEN)}\nCurrent={hx(BONE_HI)}\nNormalBG={hx(GLASS)}\nSelectedBG=#6E241B\n'
                        f'Font=Arial\nmbBG={hx(GLASS)}\nmbFG={hx(GREEN)}\n')
    region = '; Ordinary windows with slightly rounded corners.\n'
    for name, h in (('Normal', 116), ('WindowShade', 14), ('Equalizer', 116), ('EqualizerWS', 14)):
        region += f'[{name}]\nNumPoints=8\nPointList=2,0, 273,0, 275,2, 275,{h - 2}, 273,{h}, 2,{h}, 0,{h - 2}, 0,2\n'
    write('region.txt', region)
    write('readme.txt', 'OSSUARY VOX IX\nBone keys on dark iron, green for the signal, red for anything switched on.\n\n'
                        'Classic skin for WACUP / Winamp 2.x.\n')


# ---------------------------------------------------------------- previews
def previews(S):
    m = S['main.bmp'].copy()
    m.paste(cut(S['titlebar.bmp'], 27, 0, 275, 14), (0, 0))
    for n, (x, y, w, h) in BTN.items():
        m.paste(cut(S['cbuttons.bmp'], BTN_SRC[n], 0, w, h), (x, y))
    sr, num, tx = S['shufrep.bmp'], S['nums_ex.bmp'], S['text.bmp']
    for src, at in (((28, 30, 47, 15), (164, 89)), ((0, 0, 28, 15), (210, 89)), ((0, 73, 23, 12), (219, 58)), ((23, 73, 23, 12), (242, 58))):
        m.paste(cut(sr, *src), at)
    m.paste(cut(S['volume.bmp'], 0, 15 * 20, 68, 13), (107, 57))
    m.paste(cut(S['volume.bmp'], 15, 422, 14, 11), (147, 58))
    m.paste(cut(S['balance.bmp'], 15, 422, 14, 11), (189, 58))
    m.paste(cut(S['posbar.bmp'], 248, 0, 29, 10), (90, 72))
    m.paste(cut(S['monoster.bmp'], 29, 12, 27, 12), (212, 41))
    m.paste(cut(S['monoster.bmp'], 0, 0, 29, 12), (239, 41))
    m.paste(cut(S['playpaus.bmp'], 0, 0, 9, 9), (26, 28))
    for d, x in zip((0, 1, 2, 3), (48, 60, 78, 90)):
        m.paste(cut(num, 9 * d, 0, 9, 13), (x, 26))
    text(m, 111, 27, '1. ARTIST - SONG TITLE (3:45)', GREEN)
    text(m, 111, 43, '320', GREEN)
    text(m, 156, 43, '44', GREEN)
    eq = S['eqmain.bmp']
    e = cut(eq, 0, 0, W, H)
    e.paste(cut(eq, 0, 134, W, 14), (0, 0))
    e.paste(cut(eq, 69, 119, 26, 12), (14, 18))
    e.paste(cut(eq, 36, 119, 32, 12), (40, 18))
    e.paste(cut(eq, 224, 164, 44, 12), (217, 18))
    e.paste(cut(eq, 0, 294, 113, 19), (86, 17))
    for x, k in zip([21] + BAND_X, (14, 22, 19, 16, 13, 9, 7, 10, 15, 18, 20)):
        e.paste(cut(eq, 13 + (k % 14) * 15, 164 + (k // 14) * 65, 14, 63), (x, 38))
        e.paste(cut(eq, 0, 164, 11, 11), (x + 1, 38 + round((27 - k) / 27 * 51)))
    out = new(560, 464, (70, 74, 82))
    for im, at in ((m, (0, 0)), (e, (0, 116)), (assemble_playlist(S['pledit.bmp'], 275, 232), (0, 232)),
                   (assemble_gen(S['gen.bmp'], 275, 116, 'MEDIA LIBRARY'), (285, 0)),
                   (assemble_playlist(S['pledit.bmp'], 275, 145, active=False), (285, 126)),
                   (cut(S['titlebar.bmp'], 27, 29, 275, 14), (285, 281)), (cut(S['eq_ex.bmp'], 0, 0, 275, 14), (285, 301))):
        out.paste(im, at)
    big = lambda im, k: im.resize((im.width * k, im.height * k), Image.NEAREST)
    big(m, 3).save(os.path.join(PREV, 'main_composite_3x.png'))
    out.save(os.path.join(PREV, 'windows_1x.png'))
    big(out, 2).save(os.path.join(PREV, 'windows_2x.png'))
    for n in ('eqmain', 'eq_ex', 'pledit', 'gen'):
        big(S[n + '.bmp'], 3).save(os.path.join(PREV, n + '_3x.png'))


def build():
    S = {
        'main.bmp': main_window(), 'titlebar.bmp': titlebar_sheet(), 'cbuttons.bmp': cbuttons_sheet(),
        'shufrep.bmp': shufrep_sheet(), 'posbar.bmp': posbar_sheet(),
        'volume.bmp': slider_sheet([volume_frame(i) for i in range(28)], 0),
        'balance.bmp': slider_sheet([balance_frame(i) for i in range(28)], 9),
        'monoster.bmp': monoster_sheet(), 'playpaus.bmp': playpaus_sheet(),
        'nums_ex.bmp': digits_sheet(108), 'numbers.bmp': digits_sheet(99), 'text.bmp': text_sheet(),
        'eqmain.bmp': eq_sheet(), 'eq_ex.bmp': eq_ex_sheet(), 'pledit.bmp': build_playlist(),
        'gen.bmp': build_gen(), 'genex.bmp': build_genex(), 'video.bmp': build_video(),
    }
    for name, im in S.items():
        save(im, name)
    text_files()
    previews(S)
    path = os.path.join(DIST, NAME + '.wsz')
    with zipfile.ZipFile(path, 'w', zipfile.ZIP_DEFLATED) as z:
        for fn in sorted(os.listdir(SKIN)):
            z.write(os.path.join(SKIN, fn), fn)
    print(f'{path}: {len(os.listdir(SKIN))} files, {os.path.getsize(path) // 1024} KB')


if __name__ == '__main__':
    build()
