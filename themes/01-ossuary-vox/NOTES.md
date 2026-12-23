# Working notes: OSSUARY VOX IX

## Redraw (2026-12-24, current version)
- **Why:** the first version was rendered as textured 3D relief at 8x and shrunk to 275x116. It came out muddy, labels were clipped, and controls were hard to recognise.
- **Now:** everything is drawn at native size with a small flat palette. Rules: bone = clickable, green = signal, red = on or pressed.
- **Names:** the windows are called EQUALIZER, PLAYLIST and VIDEO instead of the Latin titles.
- **Shape:** plain windows with slightly rounded corners; no irregular region.
- **Playlist font is Arial:** WACUP also prints the small playlist times in this font, and Segoe UI is too tall for that slot and gets clipped.
- **Checked:** previewer lint (0 errors, 0 warnings), previewer screenshots (playing, pressed, collapsed), and captures from real WACUP of the main window, equalizer, playlist and Big Clock.
- **Not checked in WACUP:** collapsed bars, pop-up menus, media library, video window.

The rest of this file is about the first version. Its WACUP findings still hold; its art and script descriptions apply to `scripts/legacy_relief/`.


These notes keep the decisions, discoveries, progress and open work in one place, so any session can pick the project up.

## Identity (decided)
- **Fiction:** the Ordo Telemetriae, 1974. A reliquary receiver built in an ossuary chapel to catch the "Vox Mortuorum", the voices of the dead in radio static (an electronic-voice-phenomenon research cult).
- **Concept:** chosen out of 8 candidates; see [research/CONCEPTS.md](research/CONCEPTS.md).
- **Palette:** bone, silver, void black. **Sanctuary red** means "alive" (play, active, toggled on). **Ectoplasm green** is used only for signals (digits, lettering, trace).
- **Composition:**
  - one solid iron body that everything is mounted on
  - a sinew cord with domed rivet studs as the title bar, with a spire rising through it
  - a reliquary on the left holding the crystal oculus
  - silver cases for the marquee, bitrate, rate, channels and levels
  - a femur as the seek bar, with a tendon running through it
  - transport keys strung on sinew
  - the Order's halo, bottom right
- **Asymmetry:** the heavy reliquary sits on the left.
- **Legibility pass:** the first version hung its cases from the spine on bone struts and had ribs, spiked vertebrae and sinew discs everywhere. That read as clutter at 1x. Now:
  - the body is one solid plate;
  - the title bars use rivet studs;
  - the struts, ribs and arching bone are gone;
  - labels are bone-white on a drop shadow;
  - the 5x6 text font has no halo, so its pixels stay crisp;
  - the digits are brighter with fainter ghost segments;
  - the playlist uses Segoe UI in a brighter green.

## Technical discoveries (verified)
- **The base skin is only a spec.** `base-2.91.wsz` has 29 files, all 8 bpp, many RLE8. See [research/INVENTORY.md](research/INVENTORY.md).
- **Why the earlier "ABYSS build002" attempt failed.** Every bitmap was byte-for-byte the base skin. Only `REGION.TXT` and `VISCOLOR.TXT` differed, and its region only shaved a few corner pixels, so the shape was invisible against unchanged base art.
- **WACUP does apply region.txt.** It is verified on the live window with `GetWindowRgn`: the region is COMPLEXREGION with 6,997 transparent pixels. It matches our polygons to within 274 px, all along slanted edges where GDI rasterizes diagonals slightly differently. There is no WACUP toggle for regions. Opacity is a different, whole-window feature.
- **Region rules from the base skin's own region notes:**
  - each PointList must be on one line;
  - only the first definition of a section is used;
  - coordinates are pixel corners (0..275, 0..116).
- **Our region is designed to be robust:**
  - polygons never overlap, and holes are split along vertical seams, so ALTERNATE and WINDING give the same result (verified: 0 px difference);
  - it is about 330 points after Douglas-Peucker. That is close to the largest known-good real skin (Microchip, 349 points), so we stay below unknown line-length limits.
- **WACUP's song-title font.** WACUP may draw the main title with a system font instead of text.bmp, depending on a preference. The kbps and kHz fields always use text.bmp, verified during playback.
- **Playback check in WACUP:** relic digits, the play-lamp indicator, STEREO lit, kbps/kHz lettering and visualizer colours all render.
- **Volume while testing:** WACUP resets its volume when a file is opened from the command line. Mute after playback has started, not before.
- **Glass must stay flat.** Digits, text and the visualizer are opaque sprites drawn over the crystal, so the glass renders with a fixed view vector and has no noise. The build asserts this: max deviation 0 in the marquee sample.
- **Opaque sprites.** All classic sprites are opaque rectangles with no transparency, which is why sprites are cut from full-window renders of each state.

## Tooling
- **Blender isn't installed** (searched the whole C: drive). The relief renderer covers this skin, which is essentially bas-relief seen from the front. Blender would only help for free-standing sculpted props.
- **No Pillow-incompatible BMPs.** Our output is 24-bit BI_RGB. Base-skin RLE8 files were read with Python's zipfile and header parsing only.

## Progress
- [x] Concepts, selection, palette
- [x] Relief renderer, materials calibrated (`previews/material_test_*`)
- [x] Main window: all sprites, states, digits, text, viscolor, pledit.txt colours, region
- [x] Packaged `.wsz`; tested in WACUP for the region, idle state and playback state
- [x] Main window art pass 2: clutterbar letters; shade-bar caps carry glyphs; pressed unshade is rendered
- [x] [WindowShade] region
- [x] Equalizer: `eqmain.bmp` and `eq_ex.bmp`, plus the [Equalizer] and [EqualizerWS] regions
- [x] Playlist: `pledit.bmp`, tiled from one periodic virtual window
- [x] `gen.bmp` (variable-width title letters, separator colour (255,0,255)), `genex.bmp` (controls plus list colours in row 0), `video.bmp`
- [x] Cursors
- [x] Verified in WACUP (`tests/wacup_probe.py`):
  - **EQ region:** applied, 3,268 transparent px against our 3,306 (the gap is GDI diagonals).
  - **Shade-mode regions:** EQ shade 1,474 transparent px, exactly ours; main shade 1,238 against our 1,247.
  - **Rendering:** playlist, media library (gen + genex) and all three shade bars render correctly.
  - **Shade-bar fix:** the unshade glyph and the playlist shade strip were fixed after this pass. The fixed sheets are checked only in the bitmaps.
- **WACUP resumes playback on launch.** Pause it right after a test launch.
- [ ] Possible: richer scrollwork on the large silver cases

## Layout sources
The sprite rectangles for `gen.bmp`, `genex.bmp` and `video.bmp` were measured from the base skin and a reference skin in `samples/` (layout only; no art is used). `scripts/frames.py` and `scripts/build_windows.py` carry the measured offsets.
