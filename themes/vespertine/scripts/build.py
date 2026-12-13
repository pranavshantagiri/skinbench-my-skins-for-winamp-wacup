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
WIN = {'menu': (887, 88, 16), 'min': (385, 374, 15), 'close': (1390, 372, 15)}   # gem centre, radius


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


def decorate(im, lit=()):
    d = ImageDraw.Draw(im)
    for n, cx in zip(TRANSPORT, GEMS):
        glyph(d, n, cx, GEM_Y, 14, (250, 222, 160, 255))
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
    write_xml(R, B.size, {n: Image.open(os.path.join(IMG, f'thumb.{n}.png')).size for n in thumbs})
    mirror_winamp_modern()
    patch_frame(os.path.join(OUT, 'wm'), *frame_top_pieces(os.path.join(OUT, 'wm', 'window')))
    package()
    preview(B)


def write_xml(R, size, ts):
    W, H = size
    sk = lambda v: round(v / K)
    bm = [f'  <bitmap id="vesp.{f[:-4]}" file="img/{f}"/>' for f in sorted(os.listdir(IMG))]
    bm.append('  <color id="vesp.gold" value="236,200,128"/>')
    bm.append('  <color id="vesp.dim" value="200,150,90"/>')
    L = ['    <layer id="body" x="0" y="0" image="vesp.body" move="1" regionop="1" sysregion="1"/>']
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
            'shuf': 'Shuffle', 'rep': 'Repeat', 'eq': 'Equalizer on/off'}
    for n, b in R.items():
        x, y = sk(b[0]), sk(b[1])
        imgs = f'image="vesp.{n}.normal" hoverImage="vesp.{n}.hover" downImage="vesp.{n}.down"'
        if n in act:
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
    for n, ns in (('shuf', 2), ('rep', 3)):           # NStatesButton reads image<state>
        for k in range(ns):
            bm.append(f'  <bitmap id="vesp.{n}.st{k}" file="img/{n}.{"normal" if k == 0 else "on"}.png"/>')
            bm.append(f'  <bitmap id="vesp.{n}.std{k}" file="img/{n}.{"down" if k == 0 else "ondown"}.png"/>')
    wm = 'wm'
    # no color-presets.xml: its 'Text' gamma group inverts custom text colours, and the mirrored frames are already recoloured
    inc = ['xml/system-colors.xml', 'standardframe/standardframe.xml', 'titlebar/titlebar.xml', None,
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
              f'  <layout id="normal" w="{W}" h="{H}" minimum_w="{W}" minimum_h="{H}" maximum_w="{W}" maximum_h="{H}">\n' + '\n'.join(L) + '\n  </layout>\n</container>\n')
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


def recolour(src, dst):
    """Gradient-map an image by luminance onto the VESPERTINE ramp, keeping its alpha."""
    im = Image.open(src).convert('RGBA')
    a = np.asarray(im).astype(np.float32)
    lum = (0.299 * a[..., 0] + 0.587 * a[..., 1] + 0.114 * a[..., 2]) / 255.0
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
                recolour(src, dst if ext == 'png' else dst)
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
TOP_SRC = (36, 216)             # frame_src rows that become the header (wing tips .. bottom of top band)
CORNER_SRC = 300                # frame_src columns per corner (bat wing + spur)
TILE_SRC = (1295, 1335)         # a plain run of the top band, tiled across


def frame_top_pieces(dst):
    """Header pieces cut from the painted frame: two bat-wing corners and a tile."""
    a = key_green(os.path.join(ROOT, 'art', 'frame_src.png'))
    y0, y1 = TOP_SRC
    f = (y1 - y0) / HEAD_H
    im = to_img(a[y0:y1])
    def piece(x0, x1):
        c = im.crop((x0, 0, x1, y1 - y0))
        w = max(1, round((x1 - x0) / f))
        pm = np.asarray(c).astype(np.float32); al = pm[..., 3:] / 255
        c = Image.fromarray(np.dstack([pm[..., :3] * al, al[..., 0] * 255]).astype(np.uint8), 'RGBA').resize((w, HEAD_H), Image.LANCZOS)
        q = np.asarray(c).astype(np.float32); al = q[..., 3:] / 255
        q = np.dstack([q[..., :3] / np.maximum(al, 1e-3), (al[..., 0] > 0.5) * 255.0])
        return to_img(q).filter(ImageFilter.UnsharpMask(1, 50, 2))
    W = im.width
    parts = {'vesp_top_left': piece(0, CORNER_SRC), 'vesp_top': piece(*TILE_SRC), 'vesp_top_right': piece(W - CORNER_SRC, W)}
    # the tile carries the title text and buttons, so it gets a solid dark backing
    back = Image.new('RGBA', parts['vesp_top'].size, (14, 9, 12, 255))
    parts['vesp_top'] = Image.alpha_composite(back, parts['vesp_top'])
    for n, p in parts.items():
        p.save(os.path.join(dst, n + '.png'))
    Image.new('RGBA', parts['vesp_top_left'].size).save(os.path.join(dst, 'vesp_blank.png'))
    return parts['vesp_top_left'].width, parts['vesp_top'].width


def patch_frame(xml_dir, cw, tw):
    """Point the standard frame's header at the painted pieces and make room for them."""
    import re
    extra = HEAD_H - 18
    fn = os.path.join(xml_dir, 'standardframe', 'standardframe-elements.xml')
    t = open(fn, encoding='utf-8').read()
    for bid, img, w in (('wasabi.frame.top.left', 'vesp_top_left', cw), ('wasabi.frame.top', 'vesp_top', tw),
                        ('wasabi.frame.top.right', 'vesp_top_right', cw), ('wasabi.frame.top.left.region', 'vesp_top_left', cw),
                        ('wasabi.frame.top.right.region', 'vesp_top_right', cw)):
        t = re.sub(r'<bitmap\s+id="%s"[^>]*>' % re.escape(bid),
                   f'<bitmap id="{bid}" file="../VESPERTINE/wm/window/{img}.png" x="0" y="0" w="{w}" h="{HEAD_H}"/>', t)
    open(fn, 'w', encoding='utf-8').write(t)
    fn = os.path.join(xml_dir, 'standardframe', 'standardframe.xml')
    t = open(fn, encoding='utf-8').read()
    def lay(m):
        b = m.group(0)
        if 'image="wasabi.frame.top"' in b:
            b = b.replace('x="10"', f'x="{cw}"').replace('w="-20"', f'w="{-2 * cw}"')
        elif 'top.right' in b:
            b = b.replace('x="-10"', f'x="{-cw}"')
        return b
    t = re.sub(r'<layer\b[^>]*image="wasabi\.frame\.top[^"]*"[^>]*>', lay, t, flags=re.S)
    t = re.sub(r'(image="wasabi\.frame\.top\.(?:left|right)\.region"\s+)sysregion="-2"', r'\1sysregion="0"', t)
    t = re.sub(r'(<group id="wasabi\.menubar[^"]*" x="0" )y="18"', rf'\1y="{18 + extra}"', t)
    t = re.sub(r'(<Wasabi:TitleBar\s+id="wasabi\.titlebar"\s+)x="10"', rf'\1x="{cw}"', t)
    t = t.replace('w="-29" h="18"', f'w="{-2 * cw}" h="{HEAD_H - 4}"')
    open(fn, 'w', encoding='utf-8').write(t)
    for f, g in (('pledit-normal.xml', 'pl'), ('ml-normal.xml', 'ml')):
        fn = os.path.join(xml_dir, 'xml', f)
        t = open(fn, encoding='utf-8').read()
        t = t.replace(f'<group id="player.content.{g}.dummy.group" x="0" y="17" sysregion="1"/>',
                      f'<group id="player.content.{g}.dummy.group" x="0" y="{17 + extra}" w="0" h="{-extra}" relatw="1" relath="1" sysregion="1"/>')
        open(fn, 'w', encoding='utf-8').write(t)
    print(f'frame header: {HEAD_H}px, corners {cw}px')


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
