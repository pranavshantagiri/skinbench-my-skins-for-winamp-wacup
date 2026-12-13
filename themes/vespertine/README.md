# VESPERTINE

*A gothic bat-wing reliquary for the night hours: black iron, antique gold and crimson.*

![player](previews/player_2x.png)

VESPERTINE is a **freeform** skin for WACUP and Winamp 5. It uses the modern (Wasabi) skin engine, so the window is cut to the exact outline of the painting: wing tips, spires, torn membrane and all.

- **Orb:** the visualizer.
- **Glass plate:** scrolling title and time.
- **Ribbed track:** seek.
- **Five gems:** previous, play, pause, stop, next.
- **Left wing panel:** the 10-band equalizer.
- **Right wing panel:** volume, plus LIST, LIB, SHUF, REP, EJECT and EQ on/off.
- **Window gems:** the apex gem opens the main menu, the left panel's top gem minimizes, the right panel's top gem closes.
- **Other windows:** the playlist, media library and other standard windows get a header cut from the painted frame, with bat-wing corners, on a black, crimson and gold restyle.

## Install
1. Run `python scripts/build.py`. It needs numpy, Pillow and WACUP installed (see below).
2. Copy the folder `skin/VESPERTINE` into WACUP's `Skins` folder (`C:\Program Files (x86)\WACUP\Skins`, which needs admin).
3. Pick **VESPERTINE** from the skins menu.

## How it's built
The art is painted (`art/player_src.png`, `art/frame_src.png`, on flat green). `scripts/build.py`:
1. **Keys out the green** and despills the edges.
2. **Cleans the plate:** lifts the painted slider knobs off the EQ, volume and seek grooves, keeping them as the slider thumbs, and blanks the display glass for live text.
3. **Adds controls:** draws the transport glyphs and toggle labels.
4. **Cuts states:** normal, hover, pressed and lit sprites for every control, scaled 1/3 with premultiplied alpha and a hard edge for the window region.
5. **Writes XML:** `skin.xml` and `player.xml`. Every control position is a source-pixel constant at the top of the script.

**Standard windows:**
- WACUP's bundled **Winamp Modern** skin provides the standard-window layouts.
- The build copies those layouts into `skin/VESPERTINE/wm/`, gradient-maps their images onto the palette, and swaps the header for pieces of the painted frame (with a taller header to fit the wings).
- `wm/` and `dist/` are derived from Winamp's art, so they're generated locally and not committed.

## Notes (verified in WACUP)
- **Included XML files must be bare fragments.** A file pulled in with `<include>` that has its own `<?xml?>`/`<WasabiXML>` wrapper loses its `<elements>`.
- **The window shape is the body layer's alpha** (`regionop="1" sysregion="1"`). WACUP's region matches the art: 43.5% of the rectangle is cut away.
- **Winamp Modern's `color-presets.xml` is left out.** Its "Text" gamma group inverts custom text colours (gold came out navy).
- **The frame's `*.region` layers (`sysregion="-2"`) subtract from the shape.** They're neutralised so the painted corners stay visible.
- **WACUP remembers each skin's window size** in `%APPDATA%\WACUP\studio.xnf`. The layout pins min and max size, but a stale entry from an older build can still clip the player. Delete the `Skin:VESPERTINE` main-container rect to reset it.
- **`desktopalpha="1"` made the window invisible** in this WACUP build, so the shape uses a hard-edged region.
