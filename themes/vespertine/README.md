# VESPERTINE

*A gothic reliquary for the night hours: black lacquer, gold and silver, with crimson bat wings.*

![player](previews/player_2x.png)

VESPERTINE is a **freeform** skin for WACUP and Winamp 5. It uses the modern (Wasabi) skin engine, so the window isn't a rectangle: it's cut to the shape of the art. The design:
- **Body:** a gothic shield with a rose window. The visualizer lives inside the rose.
- **Left wing:** the equalizer (preamp and 10 bands).
- **Right wing:** volume and balance, plus playlist, library, shuffle, repeat, eject and EQ toggles.
- **Claw gems:** menu, minimize and close.

## Install
1. Run `python scripts/build.py`. It needs WACUP installed, because it reads WACUP's bundled **Winamp Modern** skin.
2. Copy the folder `skin/VESPERTINE` into WACUP's `Skins` folder (`C:\Program Files (x86)\WACUP\Skins`, which needs admin).
3. Pick **VESPERTINE** from the skins menu.

**The other windows:**
- The playlist, media library, video and other standard windows use Winamp Modern's layouts.
- The build copies those layouts into `skin/VESPERTINE/wm/` and gradient-maps their images onto the VESPERTINE palette (black, crimson, gold), with gold-on-black list colours.
- The maki scripts stay shared with the installed Winamp Modern.
- `wm/` and `dist/` are derived from Winamp's art, so they're generated on your machine and not committed.

## Build
```
python scripts/build.py                  # about 40 s; region mode (hard-edged shape)
python scripts/build.py --desktop-alpha  # per-pixel alpha + soft shadow (see notes)
```
The build needs numpy, scipy and Pillow, and reuses the relief renderer from `../ossuary-vox/scripts/relief.py`. It renders at 4x supersampling and downsamples with coverage-weighted colour, which gives clean edges with no dark fringe. It cuts every button state (normal, hover, pressed, lit) from full renders, so the sprites always match the body. Then it writes `skin.xml` and `player.xml` and zips the `.wal`.

- `scripts/art.py`: geometry (body, wings, rose window, controls).
- `scripts/build.py`: rendering, sprite cutting, XML and packaging.

## Notes (verified in WACUP)
- **Included XML files must be bare fragments.** A file pulled in with `<include>` that has its own `<?xml?>` / `<WasabiXML>` wrapper silently loses its `<elements>`: only the visualizer drew.
- **The shape comes from the body layer's alpha** with `regionop="1" sysregion="1"`. WACUP applied it as a complex window region.
- **`desktopalpha="1"` made the whole window invisible in this WACUP build**, so region mode is the default. Per-pixel alpha stays available behind a flag.
