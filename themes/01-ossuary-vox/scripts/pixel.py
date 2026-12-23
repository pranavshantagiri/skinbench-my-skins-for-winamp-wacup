"""Palette, lettering and drawing primitives for OSSUARY VOX.

Everything is drawn directly at native size (1 px = 1 skin pixel). Nothing is
rendered large and scaled down, so every edge and every letter stays sharp.
"""
from PIL import Image, ImageDraw

# ---- palette: charcoal iron, bone, green for signals, red for "on"
BODY = (50, 48, 47)
BODY_HI = (92, 88, 83)
BODY_LO = (24, 23, 23)
EDGE = (10, 10, 10)
BAR = (27, 25, 25)                 # title bars
BAR_LINE = (128, 118, 98)
BAR_LINE_OFF = (62, 59, 55)
GLASS = (9, 15, 13)                # every surface the player prints on
BONE = (218, 208, 182)
BONE_HI = (246, 240, 222)
BONE_LO = (156, 144, 118)
BONE_DOWN = (176, 164, 138)
INK = (34, 28, 22)
LABEL = (204, 196, 174)
LABEL_OFF = (112, 107, 98)
GREEN = (160, 244, 200)
GREEN_MID = (74, 178, 130)
GREEN_DIM = (30, 62, 50)
RED = (240, 66, 46)
RED_OFF = (92, 58, 50)

# ---- 4x5 capitals (also text.bmp). At most 4 px wide, so 5 px cells never touch.
G4 = {
 'A': '.##. #..# #### #..# #..#', 'B': '###. #..# ###. #..# ###.', 'C': '.### #... #... #... .###',
 'D': '###. #..# #..# #..# ###.', 'E': '#### #... ###. #... ####', 'F': '#### #... ###. #... #...',
 'G': '.### #... #.## #..# .###', 'H': '#..# #..# #### #..# #..#', 'I': '### .#. .#. .#. ###',
 'J': '..## ...# ...# #..# .##.', 'K': '#..# #.#. ##.. #.#. #..#', 'L': '#... #... #... #... ####',
 'M': '#..# #### #### #..# #..#', 'N': '#..# ##.# #.## #..# #..#', 'O': '.##. #..# #..# #..# .##.',
 'P': '###. #..# ###. #... #...', 'Q': '.##. #..# #..# #.#. .#.#', 'R': '###. #..# ###. #.#. #..#',
 'S': '.### #... .##. ...# ###.', 'T': '### .#. .#. .#. .#.', 'U': '#..# #..# #..# #..# .##.',
 'V': '#..# #..# #..# .##. .##.', 'W': '#..# #..# #### #### #..#', 'X': '#..# #..# .##. #..# #..#',
 'Y': '#.# #.# .#. .#. .#.', 'Z': '#### ..#. .#.. #... ####',
 '0': '.##. #..# #..# #..# .##.', '1': '.#. ##. .#. .#. ###', '2': '###. ...# .##. #... ####',
 '3': '###. ...# .##. ...# ###.', '4': '#..# #..# #### ...# ...#', '5': '#### #... ###. ...# ###.',
 '6': '.##. #... ###. #..# .##.', '7': '#### ...# ..#. .#.. .#..', '8': '.##. #..# .##. #..# .##.',
 '9': '.##. #..# .### ...# .##.',
 '"': '#.# #.# ... ... ...', '@': '.##. #.## #.## #... .##.', '…': '..... ..... ..... ..... #.#.#',
 '.': '. . . . #', ':': '. # . # .', '(': '.# #. #. #. .#', ')': '#. .# .# .# #.', '-': '... ... ### ... ...',
 "'": '# # . . .', '!': '# # # . #', '_': '.... .... .... .... ####', '+': '... .#. ### .#. ...',
 '\\': '#.. #.. .#. ..# ..#', '/': '..# ..# .#. #.. #..', '[': '## #. #. #. ##', ']': '## .# .# .# ##',
 '^': '.#. #.# ... ... ...', '&': '.#.. #.#. .#.. #.#. .#.#', '%': '#..# ..#. .#.. #... #..#',
 ',': '.. .. .. .# #.', '=': '... ### ... ### ...', '$': '.### ##.. .##. ..## ###.', '#': '.#.# #### .#.# #### .#.#',
 'Å': '.#.. .##. #..# #### #..#', 'Ö': '#..# .##. #..# #..# .##.', 'Ä': '#..# .##. #..# #### #..#',
 '?': '###. ...# .##. .... .#..', '*': '... #.# .#. #.# ...',
}
# ---- 3x5 capitals for tight keys
G3 = {
 'A': '.#. #.# ### #.# #.#', 'B': '##. #.# ##. #.# ##.', 'C': '.## #.. #.. #.. .##', 'D': '##. #.# #.# #.# ##.',
 'E': '### #.. ##. #.. ###', 'F': '### #.. ##. #.. #..', 'H': '#.# #.# ### #.# #.#', 'I': '# # # # #',
 'K': '#.# #.# ##. #.# #.#', 'L': '#.. #.. #.. #.. ###', 'M': '#...# ##.## #.#.# #...# #...#',
 'N': '#..# ##.# #.## #..# #..#', 'O': '### #.# #.# #.# ###', 'P': '### #.# ### #.. #..', 'R': '##. #.# ##. #.# #.#',
 'S': '.## #.. .#. ..# ##.', 'T': '### .#. .#. .#. .#.', 'U': '#.# #.# #.# #.# ###', 'V': '#.# #.# #.# #.# .#.',
 'W': '#...# #...# #.#.# ##.## #...#', 'X': '#.# #.# .#. #.# #.#', 'Z': '### ..# .#. #.. ###',
 '1': '## .# .# .# .#', '2': '##. ..# .#. #.. ###',
}


def text_w(s, font=G4, gap=1):
    return sum((3 if c == ' ' else len(font[c].split()[0])) + gap for c in s) - gap


def text(im, x, y, s, col, font=G4, gap=1):
    for ch in s:
        if ch == ' ':
            x += 3 + gap
            continue
        rows = font[ch].split()
        stamp(im, x, y, rows, col)
        x += len(rows[0]) + gap


def text_c(im, x, y, w, s, col, font=G4, gap=1):
    """Text centred in the span x..x+w."""
    text(im, x + (w - text_w(s, font, gap)) // 2, y, s, col, font, gap)


def stamp(im, x, y, rows, col):
    for r, row in enumerate(rows):
        for c, v in enumerate(row):
            if v == '#' and 0 <= x + c < im.width and 0 <= y + r < im.height:
                im.putpixel((x + c, y + r), col)


def stamp_c(im, x, y, w, h, rows, col):
    stamp(im, x + (w - len(rows[0])) // 2, y + (h - len(rows)) // 2, rows, col)


# ---- surfaces
def fill(im, x, y, w, h, col):
    ImageDraw.Draw(im).rectangle([x, y, x + w - 1, y + h - 1], fill=col)


def hline(im, x, y, w, col):
    fill(im, x, y, w, 1, col)


def vline(im, x, y, h, col):
    fill(im, x, y, 1, h, col)


def well(im, x, y, w, h, col=GLASS):
    """A recessed display whose inside is exactly x,y,w,h."""
    fill(im, x - 1, y - 1, w + 2, h + 2, EDGE)
    hline(im, x - 1, y + h, w + 2, BODY_HI)
    vline(im, x + w, y - 1, h + 2, BODY_HI)
    fill(im, x, y, w, h, col)


def key(im, x, y, w, h, down=False, back=BODY):
    """A bone key. Corner pixels show the surface behind, so keys look rounded."""
    fill(im, x, y, w, h, EDGE)
    face = BONE_DOWN if down else BONE
    fill(im, x + 1, y + 1, w - 2, h - 2, face)
    if down:
        hline(im, x + 1, y + 1, w - 2, BONE_LO)
        vline(im, x + 1, y + 1, h - 2, BONE_LO)
    else:
        hline(im, x + 1, y + 1, w - 2, BONE_HI)
        vline(im, x + 1, y + 1, h - 2, BONE_HI)
        hline(im, x + 1, y + h - 2, w - 2, BONE_LO)
        vline(im, x + w - 2, y + 1, h - 2, BONE_LO)
    for cx, cy in ((x, y), (x + w - 1, y), (x, y + h - 1), (x + w - 1, y + h - 1)):
        im.putpixel((cx, cy), back)


def lamp(im, x, y, on):
    """3x5 indicator lamp set into a bone key."""
    fill(im, x, y, 3, 5, RED if on else RED_OFF)
    if on:
        im.putpixel((x + 1, y + 1), (255, 190, 170))


# ---- glyphs
SKULL = ['..#####..', '.#######.', '#########', '#..###..#', '#..###..#', '####.####', '.#######.', '..#.#.#..', '..#.#.#..']
SKULL_BIG = [
    '.....#######.....', '...###########...', '..#############..', '.###############.', '.###############.',
    '#################', '#################', '##....#####....##', '#......###......#', '#......###......#',
    '##....#####....##', '#######.#.#######', '.#####..#..#####.', '..#############..', '....#########....',
    '....#.##.##.#....', '....#.##.##.#....', '.....#######.....']
ICONS = {
    'prev': ['##....#', '##...##', '##..###', '##.####', '#######', '##.####', '##..###', '##...##', '##....#'],
    'play': ['##....', '###...', '####..', '#####.', '######', '#####.', '####..', '###...', '##....'],
    'pause': ['##..##'] * 8,
    'stop': ['########'] * 8,
    'eject': ['....#....', '...###...', '..#####..', '.#######.', '#########', '.........', '#########', '#########'],
}
ICONS['next'] = [r[::-1] for r in ICONS['prev']]
MINI = {
    'prev': ['#..#', '#.##', '####', '#.##', '#..#'], 'next': ['#..#', '##.#', '####', '##.#', '#..#'],
    'play': ['#..', '##.', '###', '##.', '#..'], 'pause': ['#.#'] * 5, 'stop': ['####'] * 4,
    'eject': ['..#..', '.###.', '#####', '.....', '#####'],
}
CAPS = {
    'min': ['.....', '.....', '.....', '#####', '#####'], 'shade': ['#####', '#####', '.....', '.....', '.....'],
    'unshade': ['#####', '#####', '#...#', '#...#', '#####'], 'close': ['#...#', '.#.#.', '..#..', '.#.#.', '#...#'],
}


def cap(im, x, y, name, down=False, active=True):
    """9x9 title-bar button."""
    fill(im, x, y, 9, 9, RED if down else BAR)
    col = BONE_HI if down else (LABEL if active else LABEL_OFF)
    if name == 'menu':
        stamp(im, x, y, SKULL, col)
    else:
        stamp(im, x + 2, y + 2, CAPS[name], col)


def skull(im, x, y):
    stamp(im, x, y, SKULL_BIG, BONE)
    for c in range(17):                                 # light from the top, shade underneath
        col = [r for r in range(18) if SKULL_BIG[r][c] == '#']
        im.putpixel((x + c, y + col[0]), BONE_HI)
        im.putpixel((x + c, y + col[-1]), BONE_LO)


# ---- windows
def new(w, h, col=BODY):
    return Image.new('RGB', (w, h), col)


def cut(im, x, y, w, h):
    return im.crop((x, y, x + w, y + h))


def frame(im, bar_h):
    """Window body: dark outline, one lit bevel, title band on top."""
    w, h = im.size
    fill(im, 0, 0, w, h, EDGE)
    fill(im, 1, 1, w - 2, h - 2, BODY_HI)
    fill(im, 2, 2, w - 3, h - 3, BODY_LO)
    fill(im, 2, 2, w - 4, h - 4, BODY)
    title_band(im, bar_h)


def title_band(im, bar_h):
    w = im.width
    fill(im, 0, 0, w, bar_h, BAR)
    hline(im, 0, 0, w, EDGE)
    hline(im, 1, 1, w - 2, BODY_HI)
    vline(im, 0, 0, bar_h, EDGE)
    vline(im, w - 1, 0, bar_h, EDGE)
    hline(im, 1, bar_h - 1, w - 2, EDGE)


def grooves(im, x0, x1, active, y=5):
    """The two title-bar lines."""
    for yy in (y, y + 3):
        hline(im, x0, yy, x1 - x0, BAR_LINE if active else BAR_LINE_OFF)


def title(im, x0, x1, s, active, y=5):
    """Lines from x0 to x1 with the window name in a gap in the middle."""
    w = text_w(s, gap=2)
    tx = (x0 + x1 - w) // 2 if im.width != 275 else (275 - w) // 2
    grooves(im, x0, tx - 5, active, y)
    grooves(im, tx + w + 5, x1, active, y)
    text(im, tx, y, s, BONE_HI if active else LABEL_OFF, gap=2)
