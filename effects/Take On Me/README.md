# Take On Me

Take On Me is an effect over the clip below: it turns running film into a pencil drawing on white paper, with few clear lines, heavy outlines and hatching only in the shade. The drawing is renewed at its own pace, freely or on the beat.

Last updated: 2027-01-02

## Vision

The pencil sequences of the music video "Take On Me" (a-ha, 1985): real film traced by hand, about 12 drawings per second, with much empty paper. The look is meant to be sparse: few lines that close cleanly, long and outer lines heavier, small leftovers turned into hatching. It is made for trying out with film material; it does not have to work with every clip.

## Requirements

- Resolume Wire / Arena: 7.29.0 (uses Wire's `Human Segmentation`)
- Inputs: the clip below (`Texture In`)
- Performance: medium to heavy. Arena 7.29 on an RTX 5080 Laptop GPU, 24 pictures per second, 12 drawings per second: 22 % of the GPU at 1920×1080 with `Cutout` Off, 28 % with it On, 33 % at 5760×1080 with it On. The clip alone takes 1 %. Between two drawings the patch rests, so a lower `Drawing Rate (fps)` saves load; 60 redraws every picture (38 %, `Cutout` Off).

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
- `Cutout` (default On): On = people are cut out and drawn in full, everything else with long lines only. Off = the whole picture is drawn in full, for clips without people or when the cutout fails.
- `Scenery Opacity` (0 to 1, default 0.25): strength of the lines around the people. 0 = only the people. Without effect while `Cutout` is Off.

**Lines**
- `Line Threshold` (0 to 1, default 0.5): how strong and how long an edge must be to get a line. Higher = fewer lines.
- `Shadow Lift` (0 to 1, default 0): brightens the dark places before the lines and the hatching are found, so that what is hidden there gets drawn. 0 = off. Only the drawing changes, not the film below it. On bright film higher values thin out the drawing.
- `Line Width` (0.003 to 0.06, default 0.01): thickness of the lines in scene units (1 = half the output height at `Scale` 1).
- `Line Color` (default pencil gray, #202020): color of all strokes, also the hatching. A lower alpha makes the strokes more transparent. The paper stays white.

**Hatching**
- `Hatching Threshold` (0 to 1, default 0.5): how dark, and how close to a line, a place must be to be hatched. Higher = less hatching, 1 = none.

**Paper**
- `Paper` (default On): On = white paper. Off = only the strokes on a transparent background, for mixing and coloring.
- `Frame` (default On): On = the edge of black bars in the clip is drawn as a frame. Off = no line there. Only for clips with black bars.

## Coloring

`Line Color` colors the strokes. Arena's `Colorize` after this effect does the rest:

| Goal | `Paper` | `Colorize` |
|---|---|---|
| Color the paper | On | Mode Color, Invert off |
| Colored lines on black | On | Mode Color, Invert on |
| Color lines and paper by brightness | On | Mode Palette |

## Lines over the film

The effect can also draw over the running film instead of replacing it. One clip is enough; set the blend mode and `Opacity` of the effect itself:

| Film | `Paper` | `Line Color` | Blend mode | `Opacity` |
|---|---|---|---|---|
| Dark or colorful | Off | a light color | `Add`, `Screen` or `Lighten` | 0.5 |
| Bright | On | dark | `Multiply` | 0.5 |
| Film only inside the strokes, the rest white | On | black | `Add` | 0.5 |

At 0.5 the film keeps its full brightness, above 0.5 Arena fades it out. Dark strokes cannot be seen on dark film. With the blend mode `Alpha` the white paper turns the film gray.

The last one works best with wide strokes, so with a high `Scale`.

## What Scale does to the look

`Scale` sizes everything at once: the strokes of lines and hatching, the smallest detail that still counts, and the dark spots that are filled with black. At 1 only small spots such as eyes and mouth are filled, at 2 to 4 also hair, trousers and shadows, which makes the drawing bolder. Above 6 it turns abstract, below 0.4 the lines break up. For black areas with fine lines use `Scale` 3 and `Line Width` 0.0035; with `Hatching Threshold` 1 it looks like ink.

## Trails

Arena's `Trails` does not fade on a transparent ground: the lines pile up to a white area. Put `Invert RGB` between the two effects instead, with `Paper` On, a black `Line Color` and `Trails` set to `Lighten`. The result is white lines on black whose older drawings fade.

## Dark film

Little is drawn where the film is almost black. `Shadow Lift` brings such places back, 0.5 to 0.75 is a good start; higher values also draw the noise.

## Any surface

- Follows the surface model for the strokes: they scale with the output height and `Scale`, nothing is stretched. The clip fills the frame as Arena delivers it.
- Size-dependent parameters: line width, hatching and grain are in scene units. Lines are found at up to 1080 rows and 3840 columns and drawn at full resolution.
- Notes: a clip takes the composition size when it is loaded and keeps its size when the composition changes. To change it, set `Width`/`Height` on the clip in Arena or reload the clip.

Tested sizes:

| Size | Aspect | Result |
|---|---|---|
| 1920×1080 | 16:9 | ok |
| 5760×1080 | 3 side by side | ok |
| 1920×3240 | 3 stacked | ok |
| 1080×1920 | 9:16 | ok |
| 4096×512 | 8:1 | ok |
| 512×512 | 1:1 | ok |

## Known issues

- From `Scale` 3 on a fine grid can show in dark areas, clearly from 6 on.
- Only sharp edges become lines: fog and soft light stay almost empty, dense dust becomes a teeming pattern.
- The cutout finds people only and can lose some of them for a few drawings; they then turn pale.

See also the [issues](https://github.com/S-Mazu/WirePatches/issues).

## Changelog

- 2027-01-02: About half the GPU load with the same picture: computes only when a new drawing starts or a control is moved, and the detection of people rests while `Cutout` is Off. Trails described, all sizes tested (#168).
- 2027-01-01: `Shadow Lift` added (#168).
- 2027-01-01: `Line Color` added; lines over the running film described (#168).
- 2027-01-01: Smoother lines without jagged edges, `Frame` Off leaves hardly any remains of the edge, `Paper On`, `Frame On` and `Cutout On` renamed to `Paper`, `Frame` and `Cutout` (#168).
- 2027-01-01: First version (#168).

---

Author: Stefan Mazur, https://github.com/S-Mazu/WirePatches
