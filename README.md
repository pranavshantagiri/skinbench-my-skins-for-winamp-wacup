# skinbench

My skins for Winamp and WACUP, and the browser tool I made to preview them.

[![VESPERTINE, a bat-wing gothic player](themes/02-vespertine/previews/player_2x.png)](themes/02-vespertine/)

## The skins

| | |
|---|---|
| [**VESPERTINE**](themes/02-vespertine/) | My favourite, start here. Bat wings, black iron, gold and crimson. |
| [**OSSUARY VOX IX**](themes/01-ossuary-vox/) | Bone keys and skulls on dark iron, in the normal Winamp layout. |
| [**HOMUNCULUS**](themes/03-homunculus/) | A synthetic head in acid green and chrome. The eyes react to the music. |

<img src="themes/01-ossuary-vox/previews/look_main_hires.png" alt="OSSUARY VOX IX" width="49%"> <img src="themes/03-homunculus/previews/player_2x.png" alt="HOMUNCULUS" width="49%">

Each skin's page says how to install it. OSSUARY VOX IX is a classic skin. The other two are modern skins, for WACUP or Winamp 5.

## The previewer

![The previewer with OSSUARY VOX loaded: player, equaliser and playlist](docs/previewer.webp)

Checking a skin used to mean installing it, looking at it, deleting it, changing a pixel and doing it again. I did that until I broke my WACUP install and had to wipe it. So I made this.

Open `previewer/index.html` in Chrome or Edge and drop a `.wsz` on it. Nothing to install.

- Everything works: buttons, sliders, equaliser, playlist, shade mode, the visualiser.
- **Watch folder** reloads the skin every time you save a file.
- It warns you about missing files, wrong sizes and pressed buttons that look the same as normal ones.
- Any zoom. My screen is at 150%, where 1x is tiny and 2x is huge.

It handles classic `.wsz` skins, not modern ones. [More about it](previewer/README.md)

## Making your own

[docs/SKIN-FORMAT.md](docs/SKIN-FORMAT.md) lists every bitmap, size and config file in a classic skin. A `.wsz` is only a zip with those files at the top level. Test in the real player before you share one, because a browser can't prove the window shape or the cursors.

The art here is mine, so please don't reupload it as yours.
