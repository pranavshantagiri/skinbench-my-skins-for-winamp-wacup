# Plan

## Previewer phases

| Phase | What | Parallel? |
|---|---|---|
| 0 | Scaffold: one global `SB` namespace, event bus, script tags in index.html, `.gitignore` for samples | serial |
| 1A | Loader: own zip reader (DecompressionStream deflate-raw), own BMP decoder (RLE4/8, 1–32 bpp, alpha forced opaque), pledit/viscolor/region parsers | ‖ 1B ‖ 1C |
| 1B | Data: sprite rects + window layout tables (single source of truth for rendering, hit-testing, inspector and lint) | ‖ |
| 1C | Shell + input: drop / paste / picker / folder / `?skin=` URL; zoom 1x–3x plus free value; background swatches | ‖ |
| 2 | Render core + main window: canvas per window, device-pixel-exact scaling, interaction state machine, region clip | serial |
| 3A / 3B / 3C | Equalizer / playlist (25x29 resize grid) / visualizer + optional real audio | parallel |
| 4A / 4B / 4C | Lint panel / sprite inspector / forced-state toggles | parallel |
| 5 | Watch folder (File System Access API, polling); fallback is re-drop | can start after 2 |
| 6A / 6B | Compare two skins / PNG export | parallel |
| 7 | Polish: shortcuts, accessibility overlay, remembered settings | serial |

**Rendering decision:** each window is drawn into a 1x canvas, then scaled once with nearest-neighbour to `zoom × devicePixelRatio`. This gives consistent pixels at fractional zooms on a 150% display, and makes PNG export and region clipping simple. A "smooth" toggle mimics the blur Windows adds when it stretches the app to 150%.

**Testing:**
- a Node script runs the loader and parsers against every sample skin;
- headless Chrome screenshots of `?skin=…&zoom=…&freeze=1` are inspected by eye;
- sample skins stay in the gitignored `samples/`.

## Theme pipeline

1. Inspect the reference and write the sprite inventory.
2. Choose a concept from 6–8 candidates.
3. Build the main window art.
4. Cut sprites from full-window state renders.
5. Generate the region from the silhouette.
6. Package.
7. Preview in skinbench.
8. Verify in WACUP: `GetWindowRgn` for the shape, a capture for the look, a muted playback test for the live states.
9. Only after the main window holds up: equalizer, playlist, generic windows, cursors.
