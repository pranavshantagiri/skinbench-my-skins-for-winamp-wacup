# Classic skin (.wsz) format: rendering spec

This is the reference both the previewer and the themes in this repo are built against.

Confidence markers:
- **[V]** verified against real skins (sizes, file contents, sampled pixels)
- **[H]** standard layout that the main reimplementations agree on
- **[U]** uncertain (could be ±1–2 px, or the formula is unknown). The previewer keeps every [U] value in one table so it can be tuned against a real WACUP screenshot.

Rects are `x,y,w,h`. "Src" means the position in the skin bitmap; "dst" means the position in the window.

## 0. Archive

- A `.wsz` is a plain zip, and `.zip` works too. Match files by **basename, case-insensitive**, anywhere in the zip; if a name appears twice, use the shallowest copy. **[V]** Seen: `MAIN.BMP`, `posBar.bmp`, `plEdit.txt`, everything inside an `ASCII_Amp/` subfolder, and an `.exe` bundled inside the skin. Never execute anything from a skin.
- Decode BMPs with our own decoder. **[V]** Real skins use 4/8/24/32 bpp, `BI_RLE8` and bottom-up rows. Also support 1/16 bpp, RLE4, BITFIELDS, top-down and the 12-byte core header.
- **32 bpp: ignore alpha and force it opaque.** Winamp blits with GDI. **[V]** One real skin's `monoster.bmp` has alpha = 0 everywhere.
- **Undersized bitmaps:** draw only the part of a sprite that lies inside the bitmap and let the background show through. That is how "thumbless" sliders work: posbar 248x10, volume 68x420.

| File | Use | Required |
|---|---|---|
| main.bmp | main window background | yes |
| titlebar.bmp | title bars, title buttons, clutterbar, main shade mode | yes |
| cbuttons.bmp | transport buttons | yes |
| shufrep.bmp | shuffle/repeat, EQ/PL toggles | yes |
| posbar.bmp | seek bar | yes |
| volume.bmp | volume | yes |
| balance.bmp | balance (falls back to volume.bmp) | no |
| monoster.bmp | mono/stereo | yes |
| playpaus.bmp | play state indicator | yes |
| nums_ex.bmp / numbers.bmp | time digits (nums_ex wins) | one of them |
| text.bmp | 5x6 font | yes |
| eqmain.bmp | equalizer | yes |
| eq_ex.bmp | equalizer shade | no |
| pledit.bmp + pledit.txt | playlist + colours/font | bmp yes |
| viscolor.txt | 24 visualizer colours | no |
| region.txt | window shapes | no |
| gen.bmp, genex.bmp | generic windows (Winamp 5 / WACUP plugin windows) | no |
| video.bmp, mb.bmp, avs.bmp | video / minibrowser / AVS | no |
| *.cur | cursors | no |

## 1. Main window 275x116

Draw order: main.bmp, title bar, clutterbar, indicators/digits/text, visualizer, sliders, buttons.

**main.bmp:** src 0,0,275,116 drawn at 0,0. If the bitmap is bigger, crop it to the top-left.

### titlebar.bmp (344x87) [H]

| Sprite | src | dst |
|---|---|---|
| bar active / inactive | 27,0 / 27,15 (275x14) | 0,0 |
| options btn normal / pressed | 0,0 / 0,9 (9x9) | 6,3 |
| minimize normal / pressed | 9,0 / 9,9 | 244,3 |
| close normal / pressed | 18,0 / 18,9 | 264,3 |
| shade normal / pressed | 0,18 / 9,18 | 254,3 |
| shade-mode bar active / inactive | 27,29 / 27,42 (275x14) | 0,0 |
| unshade normal / pressed | 0,27 / 9,27 | 254,3 |
| shade mini-seek track | 0,36,17,7 | 226,4 [U] |
| shade mini-seek thumb L/M/R | 17,36 / 20,36 / 23,36 (3x7) | 226..240, y4 [U] |
| clutterbar background | 304,0,8,43 (disabled: 312,0) | 10,22 |
| clutter O/A/I/D/V pressed | 304,47,8,8 / 312,55,8,7 / 320,62,8,7 / 328,69,8,8 / 336,77,8,7 | 10,25 / 10,33 / 10,40 / 10,47 / 10,55 |

### cbuttons.bmp (136x36) [H]

Normal sprites are at y=0, pressed at y=18. Eject is the exception: normal at y=0, pressed at y=16, height 16.

| Button | src x, w | dst |
|---|---|---|
| prev | 0, 23 | 16,88 |
| play | 23, 23 | 39,88 |
| pause | 46, 23 | 62,88 |
| stop | 69, 23 | 85,88 |
| next | 92, 22 | 108,88 |
| eject | 114, 22 | 136,89 |

### shufrep.bmp (92x85) [H]

- Repeat is 28x15 at x=0 and draws at dst 210,89. Shuffle is 47x15 at x=28 and draws at dst 164,89. For both, the sprite rows are y = 0 (off), 15 (off pressed), 30 (on), 45 (on pressed).
- EQ and PL toggles are 23x12 and draw at dst 219,58 (EQ) and 242,58 (PL):

| State | EQ src | PL src |
|---|---|---|
| off | 0,61 | 23,61 |
| on | 0,73 | 23,73 |
| off pressed | 46,61 | 69,61 |
| on pressed | 46,73 | 69,73 |

### posbar.bmp (307x10) [H]
- Track src 0,0,248,10, dst 16,72.
- Thumb src 248,0 (normal) and 278,0 (pressed), size 29x10. It draws at dst `16+round(p*219)`, y 72.
- Hide the thumb when nothing is loaded.

### volume.bmp (68x433) [H]
- Frame i (0..27) is src `0,15i,68,15`, shown at dst 107,57 with height 13. `i=round(v*27)`.
- Thumb src 15,422 (normal) and 0,422 (pressed), size 14x11. It draws at dst `107+round(v*54)`, y 58 [U].

### balance.bmp (68x433, 47 wide is fine) [H]
- Frame i is src `9,15i,38,15`, shown at dst 177,57 with height 13. `i=round(|b|*27)`, so 0 is centre.
- The thumb uses the same sprites as volume and draws at dst `177+round((b+1)/2*24)`, y 58.

### monoster.bmp (58x24)

| State | src | dst |
|---|---|---|
| stereo lit / unlit | 0,0 / 0,12 (29x12) | 239,41 |
| mono lit / unlit | 29,0 / 29,12 (27x12) | 212,41 |

### playpaus.bmp (42x9)

| Sprite | src | dst |
|---|---|---|
| play / pause / stop | 0 / 9 / 18, y 0 (9x9) | 26,28 |
| not-working / working strip | 36,0 / 39,0 (3x9) | 24,28 [U] |

### Digits
- numbers.bmp (99x13): digit d is at `9d,0,9,13`, blank at 90. Its minus is the slice `20,6,5,1`.
- nums_ex.bmp (108x13): same layout, plus a minus cell at 99.
- Destinations (y 26): 48 / 60 (minutes), 78 / 90 (seconds). Minus at 36,26 [U].
- The colon belongs to main.bmp.

### text.bmp (155x18, cells 5x6) [V]

| Row | Contents |
|---|---|
| 0 | `A`–`Z` `"` `@`, col 28 reserved, cols 29/30 blank (space = col 30) |
| 1 | `0`–`9` `…` `.` `:` `(` `)` `-` `'` `!` `_` `+` `\` `/` `[` `]` `^` `&` `%` `,` `=` `$` `#` |
| 2 | `Å` `Ö` `Ä` `?` `*` |

- Lowercase maps to uppercase.
- Substitutions: `<{`→`[`, `>}`→`]`, `;`→`:`, `` ` ``→`'`, `~`→`-`, `|`→`/`. Anything else draws as a space.

| Field | dst | Size / format |
|---|---|---|
| title marquee | 111,27 | 154x6; scrolls with a `  ***  ` separator |
| kbps | 111,43 | 3 chars |
| kHz | 156,43 | 2 chars |

### Visualizer
- dst 24,43,76,16. Clicking it cycles spectrum → oscilloscope → off.

## 2. Equalizer 275x116: eqmain.bmp (275x315)

| Sprite | src | dst |
|---|---|---|
| background | 0,0,275,116 | 0,0 |
| title active / inactive | 0,134 / 0,149 (275x14) | 0,0 |
| close pressed | 0,116,9,9 [U] | 264,3 |
| ON: off / on / off-pressed / on-pressed | 10 / 69 / 128 / 187, y 119 (26x12) | 14,18 |
| AUTO: same order | 36 / 95 / 154 / 213, y 119 (32x12) | 40,18 |
| PRESETS normal / pressed | 224,164 / 224,176 (44x12) | 217,18 |
| slider thumb normal / pressed | 0,164 / 0,176 (11x11) | sliderX+1, 38+ty |
| graph background | 0,294,113,19 | 86,17 |
| graph colour strip | 115,294,1,19 (row y of the graph uses strip pixel y) [V] | – |
| preamp line | 0,314,113,1 | 86, 17+y(preamp) |

- **Slider frames** are 28 frames of 14x63 at `x=13+(k%14)*15, y=164+floor(k/14)*65`, with `k=round((dB+12)/24*27)` [U direction].
- **Slider dst:** preamp x 21; bands x `78+18i`; all at y 38, size 14x63.
- **Thumb travel:** `ty=round((12-dB)/24*51)`.
- **eq_ex.bmp (275x56+) shade mode:**
  - bar active / inactive: 0,0 / 0,15 (275x14)
  - volume thumbs: 1,30 / 4,30 / 7,30 (3x7), track at 61,4, width 97 [U]
  - balance thumbs: 11,30 / 14,30 / 17,30, track at 164,4, width 43 [U]
  - unshade pressed 1,38; close normal 11,38; close pressed 11,47 [U]

## 3. Playlist: pledit.bmp (280x186)

### Sprites

| Piece | src (active) | inactive version |
|---|---|---|
| top-left corner | 0,0,25,20 | y 21 |
| title | 26,0,100,20 | y 21 |
| top filler | 127,0,25,20 | y 21 |
| top-right corner | 153,0,25,20 | y 21 |

| Piece | src |
|---|---|
| left side tile | 0,42,12,29 |
| right side tile (scroll groove) | 31,42,20,29 |
| bottom-left (buttons) | 0,72,125,38 |
| bottom-right | 126,72,150,38 |
| bottom filler | 179,0,25,38 |
| mini-vis background | 205,0,75,38 |
| scroll thumb normal / pressed | 52,53 / 61,53 (8x18) |
| close pressed | 52,42 |
| shade pressed | 62,42 |
| shade-mode left piece | 72,42,25,14 |
| shade-mode filler | 72,57,25,14 |
| shade-mode right, active / inactive | 99,42,50,14 / 99,57 |

- **Popup menus:** items are 22x18, the hovered version is at x+23, and each menu has a left bar 3 px wide.
  - ADD at x0: URL / DIR / FILE at y 111 / 130 / 149
  - REM at x54: ALL / CROP / SEL / MISC
  - SEL at x104: INV / ZERO / ALL
  - MISC at x154: SORT / INFO / OPTS
  - LIST at x204: NEW / SAVE / LOAD

### Layout
- **Size:** `W=275+25a`, `H=116+29b`.
- **Top row (height 20):** corners at 0 and W-25, title at floor((W-100)/2), filler between.
- **Sides:** from y20 to H-38; left at x0, right at W-20.
- **Bottom row (H-38):** bottom-left at 0, bottom-right at W-150, filler between. When W≥350, the mini-vis goes at W-225.
- **Track list:** 12,20,W-32,H-58.

### pledit.txt
`[Text]` keys: `Normal`, `Current`, `NormalBG`, `SelectedBG`, `Font`. Keys are case-insensitive. Defaults: `#00FF00`, `#FFFFFF`, `#000000`, `#0000FF`, Arial.

## 4. viscolor.txt
- Take the first 24 lines that match `r,g,b`. Trailing commas, `//` comments and trailer text are allowed. Clamp values to 0..255. Fill any missing lines with defaults.
- Index meanings:
  - 0: background
  - 1: background dots
  - 2–17: spectrum rows, top to bottom
  - 18–22: oscilloscope, brightest to dimmest
  - 23: peak dots
- Oscilloscope row colour: `18+[3,3,2,2,1,1,0,0,1,1,2,2,3,3,4,4][y]` [U].

## 5. region.txt
- **Sections:** `[Normal]`, `[WindowShade]`, `[Equalizer]`, `[EqualizerWS]`, matched case-insensitively. The playlist has no region.
- **Keys:** `NumPoints = n1, n2, …` gives vertex counts. `PointList = x,y, x,y …` lists all polygons concatenated. Split on commas and whitespace, drop empty tokens. **[V]** A real skin has `, ,` in its PointList.
- **Comments:** lines starting `;`, `//` or `#`.
- **Validation:** `sum(NumPoints)*2` must equal the token count, otherwise ignore the region.
- **Clipping:** even-odd fill [U: GDI may use winding]. Integer vertices exclude the right and bottom edges, the same as a GDI region. Outside the region the window is transparent and clicks pass through.

## 6. Cursors
- **Main window:** normal, titlebar, mainmenu, min, close, winbut, posbar, volbal, songname.
- **Main window shade mode:** wsnormal, wsclose, wsmin, wswinbut, wsposbar, mmenu.
- **EQ:** eqnormal, eqtitle, eqclose, eqslid.
- **Playlist:** pnormal, ptbar, pclose, pwinbut, pvscroll, psize, pwsnorm, pwssize.

## 7. Missing files
- Winamp falls back to its built-in base skin for any missing file. We can't ship that art, so the previewer draws a magenta/black checkerboard placeholder for missing sprites and lists the missing files in its lint panel.
- Missing text files fall back to their defaults.

## 8. Lint
- **Archive:** not a zip; nested folder (W); duplicate basenames (W); executables inside (W); filename case (I); extra files (I).
- **Missing files:**
  - error: main, titlebar, cbuttons, text
  - warning: posbar, volume, monoster, playpaus, shufrep, eqmain, pledit, digits
  - info: balance, eq_ex, txt files, cursors
- **Bitmaps:** not a BMP, or BI_JPEG/PNG compression (E); 32 bpp with alpha (W/I); any sprite falling outside its bitmap (W, named by sprite); oversized bitmap (I).
- **Text files:** pledit missing `[Text]`; bad hex; viscolor with fewer than 24 colours; region count mismatch (E); polygon with fewer than 3 points; unknown sections.
- **Visual:** pressed sprite identical to normal; active title bar identical to inactive.
