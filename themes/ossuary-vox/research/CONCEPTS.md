# Concepts

Every concept is judged at **native 275x116**, because that is what people actually see. A concept that only works at 8x is a wallpaper, not a skin.

Scores run from 1 to 5. The columns are originality, depth, silhouette, materials, usability, feasibility and how it reads at native size.

## 1. OSSUARY VOX IX: reliquary receiver for the voices of the dead (chosen)

**Fiction.** In 1974 a small order calling itself the *Ordo Telemetriae* builds a radio receiver inside a bone chapel. The order is a fusion of two real ideas:
- the cemetery-chapel ossuaries of Central Europe, where monks built chandeliers and coats of arms out of human bone;
- the 1960s–70s "electronic voice phenomena" researchers, who believed the dead could be heard in radio static.

The receiver is cast silver over real bone, with gold filigree calibration rings and a crystal oculus. It was built to sift static for the *Vox Mortuorum*. It happens to play your MP3s.

**Why it wins:**
- It merges two of the three brief aesthetics. Biomechanical horror is in the bone, tendon and vertebra structure; religious techno-occultism is in the reliquary, oculus and liturgical red sanctuary lamp. The acidware side survives only as the unstable phosphor trace.
- It is not about a franchise, so there is no fan-art trap. It is an object from an invented world that sits next to real history, which makes it feel found rather than designed.
- Its silhouette is natural:
  - a vertebral column forms the title bar, and the window's top edge follows the vertebrae;
  - ribs hang off the bottom edge with real transparent gaps between them;
  - a lancet-arch reliquary head holds the display.

  All of this is carved with region.txt.
- The materials read at 1x. Bone, black void and bright silver edge highlights are high-contrast forms, so they survive downsampling better than fine texture does.
- The visualizer has a story: the oscilloscope is the *listening trace*, a pale ectoplasm-green line on black crystal. Line or Dots mode reads like an EVP recording.

| Orig | Depth | Silh | Mat | Use | Feas | 1x |
|---|---|---|---|---|---|---|
| 5 | 5 | 5 | 4 | 4 | 4 | 4 |

## 2. CANTOR-7: angelic machinery choir console

The control desk of a mechanical angel's voicebox, with brass organ pipes, feathers made of hammered steel, and a celestial orrery as the visualizer.

It is beautiful at 4x, but feathers and orrery rings turn into noise at 1x. The silhouette, an organ-pipe skyline, is good.

Scores: 4 / 4 / 4 / 3 / 4 / 3 / 2

## 3. HYPNAGOGIC EEG RECORDER, "SLEEP INSTITUTE No. 9"

A fictional 1970s sleep-research lab recorder: cream enamel, bakelite, paper chart drum, a red tally lamp.

It is very readable and very usable, but too tasteful. It is retro-lab, not horror, and the silhouette stays a rectangle.

Scores: 3 / 4 / 2 / 4 / 5 / 5 / 5

## 4. SIGIL ENGINE DR-303: acid-chrome ritual sequencer

An acid house rave artefact: liquid chrome tendrils grown around a TB-303-like core, cyber-sigil typography, and a lime-and-chrome palette.

The silhouette is strong and the acidware is pure. The risk is that chrome tendrils are the cliché the brief bans as "random spikes", and the result reads as a 2020s trend.

Scores: 3 / 3 / 5 / 4 / 3 / 4 / 3

## 5. THE COMMON TASK: Cosmist ancestor resonator

From Russian Cosmism, the real 19th-century philosophy of Nikolai Fedorov whose *Common Task* was to resurrect every ancestor through science. The object is a Soviet-icon-gold resonator that rebuilds the dead from sound.

The ideas are deep and fascinating. Visually it splits between icon gold and Soviet bakelite, and the lettering would want to be Cyrillic, which can't be read at 5x6 px.

**Its EVP idea is folded into concept 1.**

Scores: 5 / 5 / 3 / 4 / 3 / 3 / 3

## 6. LITHOPHONE: instrument carved from a single meteorite

A dark iron meteorite with Widmanstätten etching, played by striking it. The controls are inlaid quartz keys.

It is a single material and very elegant, but monotone at 1x, and the meteorite texture loses its pattern below 4x.

Scores: 4 / 3 / 4 / 5 / 4 / 4 / 2

## 7. FLESH TERMINAL "KANSHI": biomechanical archive console

A terminal grown from muscle and cable, with a pulsing display; a Tetsuo/Scorn mood.

It is strong in mood, but body-horror flesh at 275x116 reads as brown mush, and it drifts toward the Giger fan-art the brief warns against.

Scores: 3 / 3 / 4 / 3 / 3 / 4 / 2

## 8. DUNE-SPICE WATER-RECLAMATION METER

An ornithopter-cockpit-style stillsuit meter.

It depends too much on its franchise, and it fails the "manufactured inside the universe" test without franchise iconography.

Scores: 3 / 3 / 3 / 3 / 4 / 4 / 3

## Decision

**OSSUARY VOX IX.** Everything else in this theme follows from one question: *what would the Ordo Telemetriae have built?*

### Design rules
1. **Every control is a part of the body or the reliquary.**
   - Transport keys are vertebral knuckles capped with silver.
   - The seek bar is a tendon running in a bone groove.
   - Volume and balance are silver bead-runners on a rib.
   - The title bar is the spine.
2. **The silhouette comes from region.txt, not from paint.**
   - Ribs hang below the button row with real transparent gaps.
   - The spine's processes break the top edge.
   - The reliquary head is a lancet arch.
   - Polygons never overlap, because Winamp's fill rule for overlaps is unreliable.
3. **One accent colour.**
   - Liturgical red, the sanctuary-lamp colour, marks "alive": play, active, current track.
   - Ectoplasm green-white is used only for signals: the display, the trace and the digits.
   - Everything else is bone, silver and void.
4. **Asymmetric on purpose.** The heavy reliquary head sits on the left and the rib cage tapers to the right.
5. **Original lettering.** A narrow incised lapidary capital for text.bmp. The digits are tall "relic numerals" built from bone-segment strokes.

### Palette

| Role | Hex | Name |
|---|---|---|
| Void | `#07080a` | crystal black |
| Bone, light | `#e2d6b8` | |
| Bone, mid | `#a8987a` | |
| Bone, shadow | `#4a3d2e` | |
| Silver, highlight | `#f2f4f2` | |
| Silver, body | `#8d9496` | |
| Silver, tarnish | `#2b3133` | |
| Gold filigree | `#b48d42` | |
| Sanctuary red | `#c3141e` | glow `#ff4a3a` |
| Ectoplasm | `#c9ffe6` | mid `#5fd8a8`, deep `#0f4c3b` |
