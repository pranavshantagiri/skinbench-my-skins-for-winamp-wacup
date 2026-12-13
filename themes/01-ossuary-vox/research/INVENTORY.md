# Reference inventory: base-2.91.wsz

The archive is kept untouched in `reference/` (gitignored, because it's Winamp's art). It was read with header parsing only.

| File | Bytes | Size | bpp | Compression |
|---|---|---|---|---|
| BALANCE.BMP | 16336 | 68x433 | 8 | RLE8 |
| CBUTTONS.BMP | 3720 | 136x36 | 8 | RLE8 |
| EQ_EX.BMP | 23652 | 275x82 | 8 | none |
| EQMAIN.BMP | 67100 | 275x315 | 8 | RLE8 |
| GEN.BMP | 12144 | 194x109 | 8 | RLE8 |
| GENEX.BMP | 10076 | 130x75 | 8 | none |
| MAIN.BMP | 26680 | 275x116 | 8 | RLE8 |
| MB.BMP | 29160 | 234x119 | 8 | none |
| MONOSTER.BMP | 2564 | 58x24 | 8 | RLE8 |
| NUMBERS.BMP | 2030 | 99x13 | 8 | RLE8 |
| PLAYPAUS.BMP | 476 | 42x9 | 8 | none |
| PLEDIT.BMP | 53160 | 280x186 | 8 | none |
| POSBAR.BMP | 3184 | 307x10 | 8 | RLE8 |
| SHUFREP.BMP | 4444 | 92x85 | 8 | RLE8 |
| TEXT.BMP | 6820 | 155x74 | 8 | RLE8 |
| TITLEBAR.BMP | 31008 | 344x87 | 8 | none |
| VIDEO.BMP | 29164 | 234x119 | 8 | none |
| VOLUME.BMP | 30524 | 68x433 | 8 | none |

**Text files:**
- `PLEDIT.TXT`: `[Text]` section with Normal, Current, NormalBG, SelectedBG and Font.
- `VISCOLOR.TXT`: 24 lines with `//` comments.
- `REGION.TXT`: 5.8 KB of commented-out tutorial examples. No section is active.

**Cursors:** CLOSE, EQSLID, EQTITLE, MAINMENU, POSBAR, PSIZE, TITLEBAR, VOLBAL. Each is 766 bytes, a 32x32 4-bpp .cur.

The sprite rectangles, destinations and behaviour for every file are in [../../../docs/SKIN-FORMAT.md](../../../docs/SKIN-FORMAT.md). OSSUARY VOX writes 24-bit uncompressed BMPs at exactly these sizes. text.bmp is 155x18, because the extra rows in the base skin's 155x74 are unused.
