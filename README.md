# skinbench

A workbench for classic Winamp-format skins (`.wsz`). It has two parts:

1. **[previewer/](previewer/)**: a browser tool. Drop in a `.wsz`, or point it at a folder of skin files, and you immediately see how the skin **looks and behaves**:
   - buttons and their pressed states, sliders, toggles
   - the scrolling title, time digits, visualizer
   - equalizer, playlist, windowshade mode, active/inactive title bars
   - the region.txt window shape

   It runs locally with no install and no build step.
2. **[themes/](themes/)**: the skins I make, each with its source, build scripts and a packaged `.wsz`.

## Why I made this

I design my own skins for WACUP (the community-updated Winamp). The only way I had to check a skin was to install it into the player, look at it, delete it, change something, and install it again. Every small edit meant another round of that. The loop is slow, and it's risky too. While fiddling with WACUP's files and settings I eventually broke my install badly enough that I had to uninstall it, wipe its settings and reinstall it from scratch.

On top of that, my display runs at 150% scaling. Classic skins are 275x116 pixels, so at 1x a skin looks tiny, and WACUP's "double size" makes it huge. I wanted to judge sizes like 1.5x and 1.75x without changing any player or Windows settings.

So I wanted one place where a skin can be previewed in seconds, outside the player, without touching my WACUP install at all.

## Why I think it'll help me

- **No more install/delete loop.** Drop the file in the browser and it renders. With *Watch folder*, I edit a BMP, save, and the preview updates by itself.
- **States I can't easily see in the player.** I can force pressed buttons, inactive title bars, shade mode, playing/paused/stopped, and slider positions, and check every sprite without clicking through the real app.
- **It catches mistakes before WACUP does.** A lint panel flags:
  - missing files
  - wrong bitmap sizes
  - sprites that fall outside their bitmap
  - broken `pledit.txt` / `viscolor.txt`
  - region.txt point counts that don't add up
  - pressed sprites that look identical to normal ones
- **It shows how the sprite sheets map onto the window.** The sprite inspector outlines every sprite rectangle on each bitmap and highlights the matching control.
- **Any zoom.** 1x, 1.5x, 1.75x, 2x, 3x or any number, so I can see what a skin looks like on my 150% screen before committing to it.
- **My themes live next to the tool.** The skins I build are versioned here with the scripts that generate them, so I can rebuild and re-preview them any time.

## Using the previewer

Open `previewer/index.html` in Chrome or Edge, then drop a `.wsz` onto the page. Full details are in [previewer/README.md](previewer/README.md).

## Adding a theme to this repo

Every theme gets its own folder under `themes/`:

```
themes/<theme-name>/
  README.md          what it is, a preview image, how to build/install it
  NOTES.md           design decisions, discoveries, what's left to do
  skin/              the loose skin files (main.bmp, titlebar.bmp, ..., *.txt)
  dist/<NAME>.wsz    the packaged skin, ready to drop into WACUP
  previews/          screenshots / composites for the README
  scripts/           (optional) anything that generates the art or packages the skin
  art/               (optional) source artwork: layered files, renders, textures
  research/          (optional) concepts, references, sprite notes
  reference/         (optional, NOT committed) third-party reference skins
```

Steps:

1. **Create the folder.** Number it in the order the skins are made, then a lowercase name with dashes, for example `themes/03-next-skin/`.
2. **Work on the loose files in `skin/`.** Keep the previewer open with *Watch folder* pointed at that folder, so every save shows up immediately. Fix whatever the lint panel complains about.
3. **Package it.** A `.wsz` is just a zip of the files in `skin/`, with no subfolder inside. Put the result in `dist/`. If the theme has a build script, it should do this step itself.
4. **Test in WACUP.** Copy the `.wsz` into WACUP's `Skins` folder and check the things a browser can't prove: the window shape, cursors and real playback. Write down what you verified in `NOTES.md`.
5. **Write the README.** Add a short `README.md` with a preview image and install steps, then commit.

Rules:
- **Only my own art goes in the repo.** Third-party skins I use for testing go in `samples/` or a theme's `reference/` folder. Both are in `.gitignore`, so they never get committed. Winamp's base skin is a reference for sizes and positions, not something to copy from.
- **Use the fixed file names and sizes.** Classic skins depend on them. [docs/SKIN-FORMAT.md](docs/SKIN-FORMAT.md) lists every bitmap, sprite rectangle and config file, and the previewer uses the same data.

## Themes

### ★ Main skin: [VESPERTINE](themes/02-vespertine/)

[![VESPERTINE, a bat-wing gothic player](themes/02-vespertine/previews/player_2x.png)](themes/02-vespertine/)

My favourite, and the one to try first: a bat-wing gothic reliquary in black iron, gold and crimson.

### All skins

| # | Theme | Status | |
|---|---|---|---|
| 01 | [OSSUARY VOX IX](themes/01-ossuary-vox/) | All windows: main, EQ, playlist, plugin, video, cursors | Bone keys on dark iron: a clear, ordinary Winamp layout with skulls |
| 02 ★ | [VESPERTINE](themes/02-vespertine/) | Freeform modern skin (WACUP / Winamp 5): shaped player with EQ, shade mode, painted playlist, library and plugin frames, cursors | A bat-wing gothic reliquary in black iron, gold and crimson |
| 03 | [HOMUNCULUS](themes/03-homunculus/) | Freeform modern skin (WACUP / Winamp 5) with a MAKI script: shaped head, album art, folding EQ and playlist arms, expressions that follow playback, eyes that react to the music, cursors | A synthetic head in acid green, chrome and translucent plastic |

## Repo layout

```
previewer/   the browser previewer (plain HTML/CSS/JS, no dependencies)
themes/      my skins
docs/        skin format spec and planning notes
samples/     local test skins (gitignored)
```
