# OSSUARY VOX IX

A classic skin for WACUP and Winamp 2.x: bone keys on dark iron. It behaves like an ordinary Winamp, and every control says what it is.

![main window](previews/main_composite_3x.png)

## How it reads

- **Bone is clickable.** Every main button and slider handle is a bone key with a dark symbol or word on it.
- **Green is signal.** Time, song title, bitrate, the visualizer and the EQ levels.
- **Red is on, or being pressed.** The lamps on EQ, PL, SHUFFLE, REP, ON and AUTO, and any title-bar button you hold down.
- **Skulls** mark the menu button in the title bar and the bottom right corner of the player.

## What's in it

![all windows](previews/windows_2x.png)

- **Main player**, with a volume wedge that goes from green to red and a balance groove with a centre mark
- **Equalizer:** each band fills from the 0 dB line, so a boost and a cut look different
- **Playlist**, resizable, with its pop-up menus
- **Plugin windows** (media library, Big Clock and others) and the **video window**
- **Collapsed bars** for the main player, equalizer and playlist
- 27 bone cursors

## Build

Python 3.10+ with Pillow:

```
python scripts/build.py
```

It takes about a second and writes `skin/`, `dist/OSSUARY_VOX_IX.wsz` and `previews/`.

- `scripts/pixel.py`: palette, lettering, keys, icons
- `scripts/build.py`: main window, equalizer, text files, packaging
- `scripts/windows.py`: playlist, plugin windows, video
- `scripts/cursors.py` and `relief.py`: the cursors (needs `numpy` and `scipy`; only run it to redraw them)
- `scripts/legacy_relief/`: the first version's renderer, kept for reference

## Install

Copy `dist/OSSUARY_VOX_IX.wsz` into WACUP's `Skins` folder, then pick it under *Skins* in the main menu.
