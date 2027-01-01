# Take On Me

Take On Me is an effect over the clip below: it turns running film into a pencil drawing on white paper, with few clear lines, heavy outlines and hatching only in the shade. The drawing is renewed at its own pace, freely or on the beat.

Last updated: 2027-01-01

## Vision

The pencil sequences of the music video "Take On Me" (a-ha, 1985): real film traced by hand, about 12 drawings per second, with much empty paper. The look is meant to be sparse: few lines that close cleanly, long and outer lines heavier, small leftovers turned into hatching. It is made for trying out with film material; it does not have to work with every clip.

## Requirements

- Resolume Wire / Arena: 7.29.0 (uses Wire's `Human Segmentation`)
- Inputs: the clip below (`Texture In`)
- Performance: heavy. In Arena 7.29 on an RTX 5080 Laptop GPU at 1920×1080 the GPU load was 28 % with the effect bypassed and 61 % with it. Larger surfaces are not measured yet. `Cutout On` Off does not save any load, the segmentation keeps running.

## Files

| File | Purpose |
|---|---|
| `Take On Me.wire` | The patch |
| `Take On Me.cwired` | Compiled version, for users without an up-to-date Wire (needs Arena 7.29 or newer) |
| `Resource/TakeOnMe.fs` | ISF shader: pace and hold buffer, detection of black bars, smoothing, lines along the edges, line weight by length, hatching, paper and graphite. Written from the papers named in its header, no code taken over |

## Installation

1. Copy this whole folder into your Resolume Wire patches folder (`Documents/Resolume Wire/Patches/`).
2. No further setup required.

## Timing

There is no `Clock`. The clip is taken over only when a new drawing starts; until then the picture stands still.
- `Beat Sync` Off: `Drawing Rate (fps)` sets the pace in real time.
- `Beat Sync` On: the pace follows Arena's tempo with `Drawings per Beat`. If the tempo stands still, so does the drawing; this is intended.
- The hatching is redrawn at most 12 times per second, more would flicker.

## Parameters

- `Scale` (0 to 10, default 1): size of the strokes relative to the output height. The clip itself keeps its size.

**Timing**
- `Drawing Rate (fps)` (1 to 60, default 12): new drawings per second while `Beat Sync` is Off. 60 = every frame.
- `Beat Sync` (default Off): On = the drawings follow Arena's tempo.
- `Drawings per Beat` (1/4, 1/2, 1, 2, 4, 8; default 4): while `Beat Sync` is On. 1/4 = one drawing every 4 beats.

**Cutout**
- `Cutout On` (default On): On = people are cut out and drawn in full, everything else with long lines only. Off = the whole picture is drawn in full, for clips without people or when the cutout fails.
- `Scenery Opacity` (0 to 1, default 0.25): strength of the lines around the people. 0 = only the people. Without effect while `Cutout On` is Off.

**Lines**
- `Line Threshold` (0 to 1, default 0.5): how strong and how long an edge must be to get a line. Higher = fewer lines.
- `Line Width` (0.003 to 0.06, default 0.01): thickness of the lines in scene units (1 = half the output height at `Scale` 1).

**Hatching**
- `Hatching Threshold` (0 to 1, default 0.5): how dark, and how close to a line, a place must be to be hatched. Higher = less hatching, 1 = none.

**Paper**
- `Paper On` (default On): On = white paper. Off = only the strokes on a transparent background, for mixing and coloring.
- `Frame On` (default On): On = the edge of black bars in the clip is drawn as a frame. Off = no line there. Only for clips with black bars.

## Coloring

Arena's `Colorize` after this effect colors the drawing:

| Goal | `Paper On` | `Colorize` |
|---|---|---|
| Color the paper | On | Mode Color, Invert off |
| Color the lines, transparent background | Off | Mode Color, Invert on |
| Colored lines on black | On | Mode Color, Invert on |
| Color lines and paper together | On | Mode Palette |

## Any surface

- Follows the surface model for the strokes: they scale with the output height and `Scale`, nothing is stretched. The clip fills the frame as Arena delivers it.
- Size-dependent parameters: line width, hatching and grain are in scene units. Lines are found at up to 1080 rows and 3840 columns and drawn at full resolution.
- Notes: a clip takes the composition size when it is loaded and keeps its size when the composition changes. To change it, set `Width`/`Height` on the clip in Arena or reload the clip.

Tested sizes:

| Size | Aspect | Result |
|---|---|---|
| 1920×1080 | 16:9 | ok |
| 5760×1080 | 3 side by side | not tested yet |
| 1920×3240 | 3 stacked | not tested yet |
| 1080×1920 | 9:16 | not tested yet |
| 4096×512 | 8:1 | not tested yet |
| 512×512 | 1:1 | not tested yet |

## Known issues

- Only sharp edges become lines: fog and soft light stay almost empty, dense dust becomes a teeming pattern.
- The cutout finds people only and can lose some of them for a few drawings; they then turn pale.
- `Frame On` Off is not tested in Arena yet.

See also the [issues](https://github.com/S-Mazu/WirePatches/issues).

## Changelog

- 2027-01-01: First version (#168).

---

Author: Stefan Mazur, https://github.com/S-Mazu/WirePatches
