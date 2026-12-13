"""OSSUARY VOX cursors: 32x32, 32-bit alpha Windows .cur files rendered with the relief engine.

    stylus   bone stylus with a silver ferrule (general pointer), hotspot at the tip
    lamp     stylus carrying a lit red bead (close / minimise / shade buttons)
    h-bone   horizontal double-ended bone (seek, volume, balance)
    v-bone   vertical double-ended bone (EQ sliders, playlist scrollbar)
    d-bone   diagonal double-ended bone (playlist resize)
"""
import os, struct, sys
import numpy as np
sys.path.insert(0, os.path.dirname(__file__))
from relief import Scene, BONE, SILVER, GLASS, SINEW, hexc, lin_to_srgb, tonemap

S = 32


def _render(kind):
    sc = Scene(S, S, seed=4)
    if kind in ('stylus', 'lamp'):
        # tip at (1,1); the shaft runs down-right
        sc.tube([(1.6, 1.6), (7.5, 7.5)], 0.6, 2.2, BONE, flat=1.0)
        sc.tube([(7.5, 7.5), (16, 16)], 2.2, 2.0, BONE, flat=1.0)
        sc.tube([(9.5, 9.5), (11.5, 11.5)], 2.6, mat=SILVER, flat=1.0)        # ferrule
        sc.tube([(16, 16), (21, 21)], 2.0, 2.6, BONE, flat=1.0)
        sc.ellipse(22, 22, 3.2, 3.2, mat=BONE, height=3.0, profile='round', bevel=None)   # knuckle end
        hot = (1, 1)
        if kind == 'lamp':
            m = sc.ellipse(13.6, 13.6, 1.4, 1.4, mat=GLASS, height=0.5, mode='add')
            sc.glow(m, hexc('#ff3b2a') * 3.5, 1.0, 0.7)
    elif kind == 'h':
        sc.tube([(3, 16), (29, 16)], 1.8, mat=BONE, flat=1.0)
        for x in (3.5, 28.5):
            sc.ellipse(x, 16, 2.6, 3.6, mat=BONE, height=2.6, profile='round', bevel=None)
        sc.tube([(15, 16), (17, 16)], 2.4, mat=SILVER, flat=1.0)
        hot = (16, 16)
    elif kind == 'v':
        sc.tube([(16, 3), (16, 29)], 1.8, mat=BONE, flat=1.0)
        for y in (3.5, 28.5):
            sc.ellipse(16, y, 3.6, 2.6, mat=BONE, height=2.6, profile='round', bevel=None)
        sc.tube([(16, 15), (16, 17)], 2.4, mat=SILVER, flat=1.0)
        hot = (16, 16)
    else:  # diagonal
        sc.tube([(5, 5), (27, 27)], 1.8, mat=BONE, flat=1.0)
        for p in (5, 27):
            sc.ellipse(p, p, 3.0, 3.0, mat=BONE, height=2.6, profile='round', bevel=None)
        sc.tube([(15, 15), (17, 17)], 2.4, mat=SILVER, flat=1.0)
        hot = (16, 16)
    lin = sc.render(light=(-0.6, -0.7, 0.6))
    s = sc.s
    cov = (sc.mat != 0).reshape(S, s, S, s, 1).mean(axis=(1, 3))
    col = lin.reshape(S, s, S, s, 3)
    m = (sc.mat != 0).reshape(S, s, S, s, 1)
    col = (col * m).sum(axis=(1, 3)) / np.maximum(m.sum(axis=(1, 3)), 1)
    # glow counts as coverage too (the red bead halo)
    rgb = (lin_to_srgb(tonemap(col)) * 255 + 0.5).clip(0, 255).astype(np.uint8)
    a = (cov[..., 0] * 255 + 0.5).astype(np.uint8)
    # a 1 px dark rim so the bone pointer stays visible on light backgrounds
    from scipy import ndimage
    rim = ndimage.binary_dilation(a > 40) & ~(a > 40)
    rgb[rim] = (14, 10, 8)
    a = np.where(rim, 150, a).astype(np.uint8)
    return rgb, a, hot


def write_cur(path, rgb, a, hot):
    h, w = a.shape
    bih = struct.pack('<IiiHHIIiiII', 40, w, h * 2, 1, 32, 0, 0, 0, 0, 0, 0)
    bgra = np.dstack([rgb[..., 2], rgb[..., 1], rgb[..., 0], a])[::-1].tobytes()   # bottom-up
    row = ((w + 31) // 32) * 4
    andmask = bytearray(row * h)
    for y in range(h):
        for x in range(w):
            if a[h - 1 - y, x] == 0:
                andmask[y * row + x // 8] |= 0x80 >> (x % 8)
    img = bih + bgra + bytes(andmask)
    header = struct.pack('<HHH', 0, 2, 1)
    entry = struct.pack('<BBBBHHII', w, h, 0, 0, hot[0], hot[1], len(img), 6 + 16)
    with open(path, 'wb') as f:
        f.write(header + entry + img)


MAP = {
    'stylus': ['normal', 'titlebar', 'mainmenu', 'songname', 'wsnormal', 'mmenu', 'eqnormal', 'eqtitle',
               'pnormal', 'ptbar', 'pwsnorm'],
    'lamp': ['close', 'min', 'winbut', 'wsclose', 'wsmin', 'wswinbut', 'eqclose', 'pclose', 'pwinbut'],
    'h': ['posbar', 'volbal', 'wsposbar'],
    'v': ['eqslid', 'pvscroll'],
    'd': ['psize', 'pwssize'],
}


def build_cursors(skin_dir, preview_dir=None):
    from PIL import Image
    sheet = []
    for kind, names in MAP.items():
        rgb, a, hot = _render(kind)
        for n in names:
            write_cur(os.path.join(skin_dir, n + '.cur'), rgb, a, hot)
        sheet.append(Image.fromarray(np.dstack([rgb, a]), 'RGBA'))
    if preview_dir:
        out = Image.new('RGBA', (len(sheet) * 40 * 4, 40 * 4), (60, 110, 160, 255))
        for i, im in enumerate(sheet):
            big = im.resize((128, 128), Image.NEAREST)
            out.alpha_composite(big, (i * 160 + 16, 16))
        out.save(os.path.join(preview_dir, 'cursors_4x.png'))
    return sum(len(v) for v in MAP.values())


if __name__ == '__main__':
    root = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
    print(build_cursors(os.path.join(root, 'skin'), os.path.join(root, 'previews')), 'cursors written')
