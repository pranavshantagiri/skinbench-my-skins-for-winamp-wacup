# skinbench previewer

A browser previewer for classic Winamp-format skins (`.wsz`), for skin authors.
Plain HTML/CSS/JS, no dependencies, no build step. It implements
[`docs/SKIN-FORMAT.md`](../docs/SKIN-FORMAT.md).

## Opening it

- **Double-click `previewer/index.html`.** It works from `file://`.
- **Or serve the repo root** (`python -m http.server 8765`) and open
  `http://localhost:8765/previewer/`. Serving it is required for `?skin=` URLs.

You can load a skin in any of these ways:

- drop a `.wsz` / `.zip` on the page, or paste one (Ctrl+V)
- use **Open…** for an archive or a set of loose files
- use **Folder…**, or drop a folder of loose BMP/TXT/CUR files (subfolders are searched)
- use **Watch folder**: pick the folder you are editing. It is polled every 750 ms and only changed files are re-read, so saving a BMP updates the preview within a second, and zoom, window positions and player state are kept. If the folder holds no BMPs but does hold `.wsz`/`.zip` files, the newest archive is watched. In Chrome and Edge, dropping a folder also starts watching it.
- use **Audio…**, or drop an mp3/ogg/wav/flac file, to play it for real. It drives time, seek, volume, balance (StereoPanner) and the visualizer (AnalyserNode). Without audio, playback is simulated.

## Features

- **Windows:** main, equalizer and playlist, docked by default. You can drag them by their title bars (the main window also from its body), and they snap together; moving main moves windows docked to it. Clicking a window makes it active, and the others get inactive title bars. Double-click a title bar, or use the shade button, for windowshade mode.
- **Main window:** every button shows its pressed sprite while held, and the action fires when you release inside it. Other parts:
  - shuffle, repeat, and the EQ/PL toggles (these show or hide the windows)
  - seek, volume and balance sliders with the correct frames and a pressed thumb. While you drag, the marquee shows `VOLUME: 50%`, `BALANCE: CENTER` or `SEEK TO: …`.
  - the scrolling text.bmp marquee and the kbps/kHz text
  - time digits: click to toggle remaining time (minus sign). They blink while paused.
  - mono/stereo and play-state indicators, clutterbar pressed states, and windowshade mode with a mini seek bar and time
  - visualizer: spectrum (19 bars plus peaks) or oscilloscope (dots, lines or solid), using `viscolor.txt`. Click it to cycle modes; Shift+click to cycle the scope style.
- **EQ:** ON/AUTO toggles, PRESETS pressed state (clicking cycles a few curves), preamp and 10 draggable bands with frames and thumbs, a spline graph using the colour strip, the preamp line, and shade mode from `eq_ex.bmp`.
- **Playlist:**
  - a tiled frame, resizable in 25x29 steps from the bottom-right corner
  - a fake track list in the `pledit.txt` colours and font: click, Ctrl-click and Shift-click to select; double-click to play
  - scroll thumb and wheel scrolling
  - ADD/REM/SEL/MISC/LIST popup menus: press, move, release. Some actions work: SEL all/none/invert, REM sel/crop, MISC sort, ADD file.
  - shade mode
- **region.txt:** applied as a hard-edged per-pixel mask that samples pixel centres, so integer vertices exclude the right and bottom edge, as GDI does. Clicks outside the region pass through to whatever is underneath. You can switch between even-odd and nonzero, and show the outline.
- **Lint panel:** errors, warnings and info for the archive, missing files, bitmaps, text files and visual problems (pressed sprite identical to normal, active title identical to inactive). Click a bitmap item to open it in the inspector.
- **Sprite inspector:** pick a bitmap to see it zoomed, with every sprite rect from `js/sprites.js` outlined and labelled. Uncertain [U] rects are amber, and rects outside the bitmap are red. Hovering a rect highlights where it lands in the preview.
- **State panel:** force all title bars active or inactive, windowshade each window, show or hide EQ/PL, set the playlist size, stop/play/pause, mono/stereo, time/volume/balance, visualizer mode, show all pressed sprites, freeze animation, show hit areas, and use the skin's `.cur` cursors.
- **Zoom:** presets 1x, 1.5x, 1.75x, 2x and 3x, plus a free numeric field.
  - **CSS px:** the zoom is in CSS pixels, so on a 150% Windows display 1x is 1.5 device pixels per skin pixel, which is what Windows does to a non-DPI-aware Winamp.
  - **device px:** the zoom is in physical pixels.
  - **smooth:** bilinear stretching, like Windows DPI virtualisation.
  - Each window is drawn at 1x into an offscreen canvas and copied to an on-screen canvas whose backing store is exactly `round(w * zoom * dpr)` device pixels.
- **Background:** checker, black, white, teal or a custom colour.
- **Export PNG:** saves the visible windows at the current device scale. The background is transparent when it is set to checker.

Missing bitmaps are drawn as a magenta/black checker placeholder, and no original or third-party art is bundled. Balance falls back to `volume.bmp`, and `nums_ex.bmp` wins over `numbers.bmp`.

## Keyboard

| Key | Action |
|---|---|
| Z X C V B | prev / play / pause / stop / next |
| S / R | shuffle / repeat |
| G / E | show/hide equalizer / playlist |
| W | windowshade the active window |
| I | title bars: auto → all active → all inactive |
| P | show all pressed sprites |
| F | freeze animation |
| O / H | region outline / hit areas |
| 1–5 | zoom 1x / 1.5x / 1.75x / 2x / 3x |
| + / - | zoom ±0.25 |
| Ctrl+O / Ctrl+S | open skin / export PNG |

## URL parameters (for automated screenshots)

These need the page to be served over http.

```
index.html?skin=../samples/xmms.wsz&zoom=1.75&mode=device&freeze=1&state=play,remaining
```

- `skin`: URL of a `.wsz` or `.zip`
- `zoom`: any number. `mode=css|device`, `smooth=1`
- `freeze=1`: no animation, a deterministic visualizer frame, and the marquee at offset 0
- `state=`: a comma list of these tokens:
  - `play`, `pause`, `stop`
  - `mono`, `stereo`
  - `active`, `inactive`
  - `shade`, `shade-main`, `shade-eq`, `shade-pl`
  - `pressed`, `noeq`, `nopl`
  - `spectrum`, `osc`, `visoff`, `dots`, `lines`, `solid`
  - `remaining`, `outline`, `nonzero`, `hit`, `shuffle`, `repeat`, `eqoff`, `auto`
- `time=83`: seconds. Playing or paused states default to 1:23.
- `vol=0..100`, `bal=-100..100`, `plsize=AxB` (playlist steps)
- `bg=checker|black|white|teal|RRGGBB`, `region=0`, `tab=lint|sprites|state|help`

`document.body.dataset.ready` becomes `"1"` after the first render with the skin, or right away when no skin was requested or loading failed.

Note: with Python's `http.server` on Windows, headless Chrome sometimes stalls partway through downloading larger `.wsz` files (curl downloads them fine). If a screenshot never becomes ready, use another static server.

## Tests

```
node previewer/tools/test-node.js            # all samples/*.wsz
node previewer/tools/test-node.js my.wsz     # specific skins
```

This loads the zip, BMP, text-config, skin, lint and region modules into a Node `vm` context (Node 18+). It runs decoder self-tests, then builds and lints every sample, prints a summary, and exits non-zero on any exception.

## Browser support

Recent Chrome and Edge support everything. Firefox 113+ and Safari 16.4+ work too (`DecompressionStream('deflate-raw')` is required to read zips), but they have no **Watch folder** because it needs `showDirectoryPicker`; use **Folder…** there instead.

## Code layout

- `js/core.js`: the `SB` namespace, event bus and helpers
- `js/zip.js`, `js/bmp.js`, `js/textcfg.js`: parsers
- `js/sprites.js` (source rects) and `js/layout.js` (destinations and every tunable number): all coordinates live in these two files
- `js/skin.js`: builds the SkinModel. `js/lint.js`: lint rules
- `js/render/`: region masks, blitting (`gfx.js`) and the per-window canvases (`stage.js`)
- `js/windows/`: main, eq, playlist (drawing and hit areas)
- `js/state.js`, `js/vis.js`, `js/audio.js`, `js/input.js`, `js/watch.js`
- `js/ui/`: toolbar, drop/paste/inputs, lint panel, inspector, state panel. `js/app.js`: boot

## Known approximations ([U] in the spec)

These are all in `js/layout.js` or `js/sprites.js` and are worth checking against a real WACUP screenshot:

- volume/balance thumb y (58), the work-indicator strip at 24,28, the numbers.bmp minus slice at 36,32, and the nums_ex minus cell at 36,26
- main windowshade: mini seek track/thumb (226,4; travel 14), time glyph positions (125/130/135/145/150, y 4), mini-vis 79,5,38,5, and invisible transport hit areas
- EQ close-pressed sprite (eqmain 0,116), shade-pressed sprite (eq_ex 1,47), eq_ex volume/balance tracks (61/97, 164/43), and the EQ slider frame direction
- EQ graph: natural cubic spline over 10 evenly spaced points, mapped to rows 0–18
- playlist: row height 13 px, 9 px font (rendered antialiased by the browser, not GDI), bottom-bar button hit areas, info/mini-time text positions, and popup-menu bar sprites/heights
- visualizer: background dot pattern, oscilloscope row colours, bar/peak fall speeds, and the windowshade mini-vis
- marquee: steps 5 px every 200 ms. Paused time blinks every 500 ms.
- region: polygon edges are rasterised by sampling pixel centres, which may differ by a pixel from GDI on diagonals
