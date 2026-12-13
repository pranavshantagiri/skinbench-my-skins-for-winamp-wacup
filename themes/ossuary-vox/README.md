# OSSUARY VOX IX

*Reliquary receiver of the Ordo Telemetriae, 1974.*

This classic skin for WACUP and Winamp 2.x is built as an object from an invented world. A small order is said to have built this receiver in a bone chapel, to listen for the voices of the dead in radio static. It is cast in silver over bone, with a crystal oculus for the signal and a sanctuary lamp that lights while something is playing. It also plays your music.

![main window](previews/main_composite_3x.png)

## What's in it

![all windows](previews/windows_2x.png)

- **Main player:**
  - every button in its normal and pressed state, plus active and inactive title bars
  - toggles, sliders, indicators, relic-numeral digits and lettering
  - the window-shade bar
  - the visualizer palette
  - an irregular window shape
- **Equalizer, the *Chorus Ossium*:**
  - ten finger bones standing in reliquary rails, plus the preamp
  - each band's level is an ectoplasm column that turns red at strong boosts
  - the knuckle is the slider thumb
  - the fingertips hang free below the window, engraved with their frequencies
  - ON/AUTO/PRESETS keys, the response graph, and a shade bar with volume and balance
  - its own window shapes
- **Playlist, the *Catalogus*:**
  - a tiled frame that resizes seamlessly
  - glass panels where the player prints times, a bone scroll thumb
  - the pop-up menus and the shaded strip
- **Generic plugin windows** (Big Clock, Waveform Seeker and WACUP's own panels): frame, title lettering, buttons, scrollbars and list colours (`gen.bmp`, `genex.bmp`).
- **Video window**, the *Speculum*.
- **Cursors:** 27 of them, including a bone stylus and lamp pointers.

## Build

You need Python 3.10+ with `numpy`, `scipy` and `Pillow`. Install them with `pip install -r requirements.txt`. No GPU or Blender is required.

```
python scripts/build.py          # full build, about 6 minutes on a laptop
python scripts/build.py --fast   # skips most slider frames, for quick art iterations
```

The build writes:
- `skin/`: the loose skin files (BMP, TXT). Point the skinbench previewer's *Watch folder* here.
- `dist/OSSUARY_VOX_IX.wsz`: the installable skin.
- `previews/`: native-size and enlarged composites, plus the region mask.

## Install

Copy `dist/OSSUARY_VOX_IX.wsz` into WACUP's `Skins` folder. If WACUP is in Program Files, that needs admin rights. Then pick the skin under *Skins* in the main menu.

Recommended setup:
- **Visualizer:** oscilloscope, *Lines* style. The trace is the listening signal.
- **Song title font:** WACUP can draw the song title with a system font instead of the skin's bitmap lettering. Turn on the skinned (bitmap) font for the title to see the skin's own letters.

## How it's made

There's no hand painting and no recoloured Winamp art. Everything comes from scripts:
- `scripts/relief.py` is a 2.5D relief renderer:
  - Shapes are height fields built at 8x.
  - Bones and tendons are true round tubes that taper.
  - Silver and gold reflect a chapel environment map, with Fresnel, hammered-metal texture and tarnish in the crevices.
  - Bone is waxy, stained and pitted.
  - Lighting includes cast shadows, ambient occlusion and bloom from the lamps.
  - The result is area-averaged down to native size in linear light.
- `scripts/eq_window.py` is the equalizer anatomy.
- `scripts/frames.py` holds the tiled frames: playlist, generic windows, video and the genex controls. Each window is rendered as one virtual window whose repeating parts are exactly periodic, in both geometry and noise, so tiles join without seams.
- `scripts/build_windows.py` cuts the equalizer, playlist, generic and video sprite sheets.
- `scripts/main_window.py` is the main window's anatomy. Every functional rectangle comes from the classic layout, and the object is composed around them.
- `scripts/build.py` renders every state of the whole window (resting, pressed, toggled on, inactive, thumbs, 28 slider levels) and cuts each sprite from those renders, so sprites always match the background beneath them.
- `scripts/regions.py` traces the rendered silhouette into region.txt polygons:
  - Tracing uses the pixel-corner lattice, so it is exact before simplification.
  - Holes are split along seams, so polygons never overlap and the shape is the same under either Windows fill rule.
  - It checks that every control stays inside the shape.
- `scripts/font.py` holds the 5x6 incised lettering.
- `tests/wacup_probe.py` reads the region Windows actually applied to the running WACUP window, and captures the windows.
