"""Build VESPERTINE, a freeform Winamp 5 / WACUP modern skin.

    python scripts/build.py

Writes skin/VESPERTINE/ (the skin folder: skin.xml, xml/, img/) and dist/VESPERTINE.wal.
The playlist, library and other standard windows reuse WACUP's bundled
"Winamp Modern" skin (referenced as ../Winamp Modern/...), the same way the
bundled Bento skins share files, so install the *folder* next to it in WACUP's Skins.
"""
import os, sys, shutil, zipfile, time
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import art
from art import W, H
from relief import tonemap, lin_to_srgb

S = 4                                   # supersampling (4x keeps memory low; edges stay smooth)
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
NAME = 'VESPERTINE'
OUT = os.path.join(ROOT, 'skin', NAME)
IMG = os.path.join(OUT, 'img')
DIST = os.path.join(ROOT, 'dist')
PREV = os.path.join(ROOT, 'previews')
GOLD_TXT = (232, 196, 120)
FONT = 'C:/Windows/Fonts/georgiab.ttf'


def scene(state=None):
    sc = art.build(state)
    return sc


def to_rgba(lin, mat, s=S):
    """Coverage-weighted downsample: colour averaged over covered sub-pixels only,
    alpha = coverage, so silhouettes are anti-aliased with no dark fringe."""
    h, w = lin.shape[0] // s, lin.shape[1] // s
    m = (mat != 0).astype(np.float32)
    cov = m.reshape(h, s, w, s).mean(axis=(1, 3))
    col = (lin * m[..., None]).reshape(h, s, w, s, 3).sum(axis=(1, 3)) / np.maximum(m.reshape(h, s, w, s).sum(axis=(1, 3)), 1e-6)[..., None]
    col = tonemap(col)
    blur = ndimage.gaussian_filter(col, (0.6, 0.6, 0))
    col = col + (col - blur) * 0.3
    rgb = (lin_to_srgb(col) * 255 + 0.5).clip(0, 255)
    return np.dstack([rgb, cov * 255]).astype(np.float32)


DESKTOP_ALPHA = '--desktop-alpha' in sys.argv     # soft shadow + per-pixel alpha window; default: region from alpha


def with_shadow(rgba, shadow):
    """Composite the object over its soft drop shadow (black, partial alpha). In the
    default region mode there is no shadow and faint edge pixels are dropped, because
    the engine cuts the window shape from the alpha channel."""
    if not DESKTOP_ALPHA:
        a = rgba[..., 3]
        out = rgba.copy()
        out[..., 3] = np.where(a < 90, 0, np.where(a > 200, 255, a))
        return Image.fromarray(out.clip(0, 255).astype(np.uint8), 'RGBA')
    a = rgba[..., 3:] / 255.0
    sa = shadow[..., None]
    out_a = a + sa * (1 - a)
    rgb = rgba[..., :3] * a / np.maximum(out_a, 1e-6)
    return Image.fromarray(np.dstack([rgb, out_a * 255]).clip(0, 255).astype(np.uint8), 'RGBA')


def render_full(sc):
    return to_rgba(sc.render(), sc.mat)


def render_rect(sc, rect):
    x, y, w, h = rect
    lin = sc.render_crop(x, y, x + w, y + h)
    mat = sc.mat[y * S:(y + h) * S, x * S:(x + w) * S]
    return to_rgba(lin, mat)


def label(im, text, x, y, size=9, fill=GOLD_TXT):
    d = ImageDraw.Draw(im)
    f = ImageFont.truetype(FONT, size)
    d.text((x + 1, y + 1), text, font=f, fill=(0, 0, 0, 200))
    d.text((x, y), text, font=f, fill=fill + (255,))


def btn_rects():
    R = {}
    for name, bx in art.TRANSPORT:
        r = art.TRANSPORT_R + (1.5 if name == 'play' else 0) + 2.5
        R[name] = (int(bx - r), int(art.TRANSPORT_Y - r), int(2 * r) + 1, int(2 * r) + 1)
    for name, c, r in art.TOGGLES:
        R[name] = art.toggle_rect(c, r)
    for name, (cx, cy) in art.WIN_BTN.items():
        R[name] = (int(cx - 7), int(cy - 7), 14, 14)
    return R


TOG_LABEL = {'pl': 'LIST', 'ml': 'LIB', 'shuf': 'SHUF', 'rep': 'REP', 'eject': 'EJECT', 'eq': 'EQ'}


def main():
    t0 = time.time()
    if os.path.isdir(OUT):
        shutil.rmtree(OUT)
    os.makedirs(IMG); os.makedirs(DIST, exist_ok=True); os.makedirs(PREV, exist_ok=True)
    R = btn_rects()
    names = list(R)

    base = scene()
    bg = render_full(base)
    print(f'body render {time.time() - t0:.1f}s', flush=True)
    cov = bg[..., 3] / 255.0
    shadow = ndimage.shift(ndimage.gaussian_filter(cov, 3.0), (5, 3), order=1) * 0.55
    bg_im = with_shadow(bg, shadow)
    for name, c, r in art.TOGGLES:
        x, y, w, h = art.toggle_rect(c, r)
        label(bg_im, TOG_LABEL[name], x + 11, y + 3)
    bg_im.save(os.path.join(IMG, 'body.png'))

    def states_for(state, tag):
        sc = scene(state)
        for n in names:
            x, y, w, h = R[n]
            im = with_shadow(render_rect(sc, R[n]), shadow[y:y + h, x:x + w])
            if n in TOG_LABEL:
                label(im, TOG_LABEL[n], 11, 3 + (1 if tag in ('down', 'ondown') else 0))
            im.save(os.path.join(IMG, f'{n}.{tag}.png'))
    for tag, st in (('normal', {}), ('hover', {'hover': set(names)}), ('down', {'pressed': set(names)}),
                    ('on', {'on': {'shuf', 'rep', 'eq'}}), ('ondown', {'on': {'shuf', 'rep', 'eq'}, 'pressed': set(names)})):
        t = time.time()
        states_for(st, tag)
        print(f'states {tag} {time.time() - t:.1f}s', flush=True)

    for tag, dn in (('normal', False), ('down', True)):
        sc = art.eq_thumb(dn)
        Image.fromarray(to_rgba(sc.render(), sc.mat).astype(np.uint8), 'RGBA').save(os.path.join(IMG, f'thumb.{tag}.png'))
        sc = art.seek_thumb(dn)
        Image.fromarray(to_rgba(sc.render(), sc.mat).astype(np.uint8), 'RGBA').save(os.path.join(IMG, f'gem.{tag}.png'))

    write_xml(R)
    mirror_winamp_modern()
    package()
    preview(bg_im, R)
    print(f'total {time.time() - t0:.1f}s')


def write_xml(R):
    bm = []
    imgs = sorted(os.listdir(IMG))
    for f in imgs:
        bm.append(f'  <bitmap id="vesp.{f[:-4]}" file="img/{f}"/>')
    L = []
    L.append('    <layer id="body" x="0" y="0" image="vesp.body" move="1" regionop="1" sysregion="1"/>')
    vx, vy, vw, vh = art.VIS
    osc = ['255,240,200', '255,214,140', '236,170,90', '200,110,60', '160,40,30']
    bands = ['255,70,50', '250,100,60', '245,130,70', '240,155,80', '235,175,90', '230,190,100', '225,200,110', '220,205,120',
             '210,200,125', '200,190,125', '185,175,120', '170,160,110', '150,140,100', '130,120,90', '110,100,80', '90,80,70']
    L.append(f'    <vis id="vis" x="{vx}" y="{vy}" w="{vw}" h="{vh}" mode="2" ' +
             ' '.join(f'colorband{i + 1}="{c}"' for i, c in enumerate(bands)) + ' ' +
             ' '.join(f'colorosc{i + 1}="{c}"' for i, c in enumerate(osc)) + ' colorbandpeak="255,60,40" tooltip="Visualization (click to change)"/>')
    x, y, w, h = art.TIME
    L.append(f'    <text id="time" display="time" x="{x}" y="{y}" w="{w}" h="{h}" font="Georgia" fontsize="19" bold="1" '
             f'color="240,210,150" align="center" valign="center" timeroffstyle="2" tooltip="Click for remaining time"/>')
    x, y, w, h = art.TITLE
    L.append(f'    <text id="title" display="songname" ticker="1" x="{x + 3}" y="{y}" w="{w - 6}" h="{h}" font="Georgia" '
             f'fontsize="12" color="214,178,100" align="center" valign="center"/>')
    x, y, w, h = art.SEEK
    L.append(f'    <slider id="seek" action="SEEK" x="{x}" y="{y - 1}" w="{w}" h="12" thumb="vesp.gem.normal" '
             f'downThumb="vesp.gem.down" hoverThumb="vesp.gem.down" tooltip="Seek"/>')
    for i, ex in enumerate(art.EQ_X):
        p = 'preamp' if i == 0 else str(i)
        tip = 'Preamp' if i == 0 else f'EQ band {i}'
        L.append(f'    <slider id="eq{p}" action="EQ_BAND" param="{p}" x="{ex - 2}" y="{art.EQ_Y0}" w="11" h="{art.EQ_H}" '
                 f'orientation="vertical" thumb="vesp.thumb.normal" downThumb="vesp.thumb.down" hoverThumb="vesp.thumb.down" tooltip="{tip}"/>')
    x, y, w, h = art.VOL
    L.append(f'    <slider id="vol" action="VOLUME" x="{x - 1}" y="{y}" w="11" h="{h}" orientation="vertical" '
             f'thumb="vesp.thumb.normal" downThumb="vesp.thumb.down" hoverThumb="vesp.thumb.down" tooltip="Volume"/>')
    x, y, w, h = art.PAN
    L.append(f'    <slider id="pan" action="PAN" x="{x}" y="{y - 1}" w="{w}" h="12" thumb="vesp.gem.normal" '
             f'downThumb="vesp.gem.down" hoverThumb="vesp.gem.down" tooltip="Balance"/>')
    act = {'prev': 'PREV', 'play': 'PLAY', 'pause': 'PAUSE', 'stop': 'STOP', 'next': 'NEXT', 'eject': 'EJECT',
           'menu': 'SYSMENU', 'min': 'MINIMIZE', 'close': 'CLOSE'}
    tips = {'prev': 'Previous', 'play': 'Play', 'pause': 'Pause', 'stop': 'Stop', 'next': 'Next', 'eject': 'Open file',
            'menu': 'Main menu', 'min': 'Minimize', 'close': 'Close', 'pl': 'Playlist', 'ml': 'Media library',
            'shuf': 'Shuffle', 'rep': 'Repeat', 'eq': 'Equalizer on/off'}
    for n, (x, y, w, h) in R.items():
        imgs = f'image="vesp.{n}.normal" hoverImage="vesp.{n}.hover" downImage="vesp.{n}.down"'
        if n in act:
            L.append(f'    <button id="{n}" action="{act[n]}" x="{x}" y="{y}" {imgs} tooltip="{tips[n]}"/>')
        elif n in ('pl', 'ml'):
            L.append(f'    <button id="{n}" action="TOGGLE" param="guid:{n}" x="{x}" y="{y}" {imgs} tooltip="{tips[n]}"/>')
        elif n == 'eq':
            L.append(f'    <togglebutton id="eq" action="EQ_TOGGLE" x="{x}" y="{y}" {imgs} activeImage="vesp.eq.on" tooltip="{tips[n]}"/>')
        else:
            vals = ' cfgvals="0;1"' if n == 'shuf' else ' cfgvals="0;1;-1"'
            ns = 2 if n == 'shuf' else 3
            cfg = 'Shuffle' if n == 'shuf' else 'Repeat'
            L.append(f'    <NStatesButton id="{n}" x="{x}" y="{y}" image="vesp.{n}.st" downImage="vesp.{n}.std" nstates="{ns}"{vals} '
                     f'cfgattrib="{{45F3F7C1-A6F3-4EE6-A15E-125E92FC3F8D}};{cfg}" tooltip="{tips[n]}"/>')
    # NStatesButton reads image<state>: 0 = off, 1 = on, 2 = repeat track (shown lit as well)
    for n, ns in (('shuf', 2), ('rep', 3)):
        for k in range(ns):
            bm.append(f'  <bitmap id="vesp.{n}.st{k}" file="img/{n}.{"normal" if k == 0 else "on"}.png"/>')
            bm.append(f'  <bitmap id="vesp.{n}.std{k}" file="img/{n}.{"down" if k == 0 else "ondown"}.png"/>')

    wm = 'wm'
    skin = f'''<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<WasabiXML version="1.35">
  <skininfo>
    <version>1.0</version>
    <name>VESPERTINE</name>
    <comment>A freeform gothic reliquary in black lacquer, gold and silver. The playlist and library windows use WACUP's bundled Winamp Modern frames.</comment>
    <author>cubert3</author>
  </skininfo>

  <include file="{wm}/xml/color-presets.xml"/>
  <include file="{wm}/xml/system-colors.xml"/>
  <include file="{wm}/standardframe/standardframe.xml"/>
  <include file="{wm}/titlebar/titlebar.xml"/>
  <include file="player.xml"/>
  <include file="{wm}/xml/pledit.xml"/>
  <include file="{wm}/xml/ml.xml"/>
  <include file="{wm}/xml/vis.xml"/>
  <include file="{wm}/xml/video.xml"/>
  <include file="{wm}/xml/albumart.xml"/>
  <include file="{wm}/xml/notifier.xml"/>
  <include file="{wm}/about/about.xml"/>
  <include file="{wm}/xml/tooltips.xml"/>
</WasabiXML>
'''
    # included files are bare fragments: no XML declaration, no WasabiXML wrapper
    player = ('<elements>\n' + '\n'.join(bm) +
              '\n</elements>\n\n<container id="main" name="Player Window" default_x="40" default_y="40" default_visible="1">\n'
              f'  <layout id="normal" w="{W}" h="{H}"{' desktopalpha="1"' if DESKTOP_ALPHA else ''}>\n' + '\n'.join(L) + '\n  </layout>\n</container>\n')
    # player.xml sits next to skin.xml: image paths then resolve the same whether the
    # engine reads them relative to the skin folder or to the including file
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


def package():
    path = os.path.join(DIST, NAME + '.wal')
    with zipfile.ZipFile(path, 'w', zipfile.ZIP_DEFLATED) as z:
        for dp, _, fs in os.walk(OUT):
            for f in fs:
                full = os.path.join(dp, f)
                z.write(full, os.path.relpath(full, OUT))
    print(f'packaged {path} ({os.path.getsize(path) // 1024} KB)')


def preview(bg_im, R):
    """The player over a desktop-ish gradient, at 1x and 2x."""
    g = np.linspace(0, 1, H)[:, None, None]
    sky = (np.array([46, 70, 110]) * (1 - g) + np.array([150, 110, 90]) * g) * np.ones((H, W, 1))
    back = Image.fromarray(sky.astype(np.uint8)).convert('RGBA')
    comp = Image.alpha_composite(back, bg_im)
    comp.save(os.path.join(PREV, 'player_1x.png'))
    comp.resize((W * 2, H * 2), Image.LANCZOS).save(os.path.join(PREV, 'player_2x.png'))


if __name__ == '__main__':
    main()
