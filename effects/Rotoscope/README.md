# Rotoscope

Rotoscope is an effect over the clip below: it draws running film by hand, with a pencil on white paper, scratched into black film with a needle, or with an ink brush. Few clear lines, heavy outlines, hatching only in the shade. The drawing is renewed at its own pace, freely or on the beat.

Last updated: 2027-01-02

## Vision

**Pencil:** the pencil sequences of the music video "Take On Me" (a-ha, 1985): real film traced by hand, about 12 drawings per second, with much empty paper. The look is meant to be sparse: few lines that close cleanly, long and outer lines heavier, small leftovers turned into hatching.

**Scratch:** Len Lye's film "Free Radicals" (1958/79), scratched into black film frame by frame: short straight pieces with hard kinks, uneven thickness, frayed edges, grooves in the stroke, every frame scratched anew. Only the stroke is taken from it, there are no figures in that film.

**Ink Brush:** the brush drawings of the Japanese monk Hakuin (1686 to 1769): broad strokes in one sweep that start full and run out of ink at the end, where the bristles leave streaks. Only the stroke is taken from them. There is no ink wash. Fine things and short strokes get lost, and that is wanted.

All looks draw the same lines, hatching and filled places; only the stroke differs. The effect is made for trying out with film material; it does not have to work with every clip.

## Requirements

- Resolume Wire / Arena: 7.29.0 (uses Wire's `Human Segmentation`)
- Inputs: the clip below (`Texture In`)
- Performance: medium to heavy. Arena 7.29 on an RTX 5080 Laptop GPU, 24 pictures per second, 12 drawings per second: 22 % of the GPU at 1920×1080 with `Cutout` Off, 28 % with it On, 33 % at 5760×1080 with it On. With a 120 Hz screen Arena renders more pictures and the load rises, at 1920×1080 with `Cutout` Off to 41 to 45 % in all three looks; with 24 drawings per second to 56 % with Scratch and 59 % with Ink Brush. At 5760×1080 Ink Brush takes 59 % with 12 drawings per second, Scratch 76 % with 24. The clip alone takes 1 to 4 %. Between two drawings the patch rests, so a lower `Drawing Rate (fps)` saves load; 60 redraws every picture (38 %, `Cutout` Off).

## Files

| File | Purpose |
|---|---|
| `Rotoscope.wire` | The patch |
| `Rotoscope.cwired` | Compiled version with the presets inside, for users without an up-to-date Wire (needs Arena 7.29 or newer) |
| `Presets/*.json` | The presets, one file each. After a change the patch has to be compiled again |
| `Resource/Rotoscope.fs` | ISF shader: pace and hold buffer, detection of black bars, smoothing, lines along the edges, line weight by length, hatching, pencil, scratches, brush strokes and background. Written from the papers named in its header, no code taken over |

## Installation

1. Copy this whole folder into your Resolume Wire patches folder (`Documents/Resolume Wire/Patches/`).
2. No further setup required.

## Timing

There is no `Clock`. The clip is taken over only when a new drawing starts; until then the picture stands still.
- `Beat Sync` Off: `Drawing Rate (fps)` sets the pace in real time.
- `Beat Sync` On: the pace follows Arena's tempo with `Drawings per Beat`. If the tempo stands still, so does the drawing; this is intended.
- The hatching is redrawn at most 12 times per second, more would flicker.

## Presets

In Arena, the `P` in the title bar of the effect opens the list; the presets are under "Wire". Each one sets all controls of the patch. Arena's own `Opacity` and blend mode of the effect stay as they are.

| Preset | Model | Settings that differ from the default |
|---|---|---|
| Take on Me | The music video by a-ha | none |
| Len Lye Scratches | "Free Radicals" by Len Lye | `Look` Scratch, `Background` Film, `Line Color` white, `Frame` Off, `Cutout` Off, `Drawing Rate (fps)` 24, `Line Width` 0.014, `Line Jitter` 0.5 |
| Hakuin Ink Brush | The brush drawings of Hakuin: single figures on empty paper | `Look` Ink Brush, `Frame` Off, `Line Width` 0.018, `Line Threshold` 0.65, `Hatching Threshold` 0.8 |

Take on Me and Hakuin Ink Brush cut out people (`Cutout` On). In film without people, or with very small ones, they stay pale; set `Cutout` to Off there.

## Parameters

- `Scale` (0 to 10, default 1): size of the strokes relative to the output height. The clip itself keeps its size.

**Look**
- `Look` (Pencil / Scratch / Ink Brush, default Pencil): the stroke everything is drawn with. Scratch needs a light `Line Color` and looks best with `Background` Film. Ink Brush draws lines about three times as broad as Pencil at the same `Line Width`.
- `Background` (Paper / Film / Off, default Paper): Paper = white. Film = black. Off = only the strokes on a transparent background, for mixing and coloring.
- `Frame` (default On): On = the edge of black bars in the clip is drawn as a frame. Off = no line there. Only for clips with black bars.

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
- `Line Jitter` (0 to 1, default 0): shifts and bends the lines at random with every new drawing; in between they stand still. 0 = the lines lie on the edges in the film. Hatching and filled places are not shifted.
- `Line Color` (default pencil gray, #202020): color of all strokes, also the hatching. A lower alpha makes the strokes more transparent. The background keeps its color.

**Hatching**
- `Hatching Threshold` (0 to 1, default 0.5): how dark, and how close to a line, a place must be to be hatched. Higher = less hatching, 1 = none.

## Scratch

A good start, close to the original: `Look` Scratch, `Background` Film, `Line Color` white, `Line Width` 0.014, `Line Jitter` 0.5, `Drawing Rate (fps)` 24. Up to a `Line Width` of about 0.02 the single scratches stay visible, from about 0.04 on they clump together. Filled dark places such as hair turn light.

## Ink Brush

A good start: `Look` Ink Brush, `Line Width` 0.018, `Line Threshold` 0.65, `Hatching Threshold` 0.62. With fewer lines and less hatching the single strokes stand free. For white ink on black set `Background` Film and a light `Line Color`.

Each line is one stroke: it starts full, swells, and breaks into streaks at the end, where the ground shows through. Very long lines are divided into several strokes. The hatching is made of small strokes of the same kind. `Scale` from about 0.7 to 4 works best: below that the strokes break into pieces, above it they fray.

## Coloring

`Line Color` colors the strokes. Arena's `Colorize` after this effect does the rest. Colored lines on black need only `Background` Film.

| Goal | `Background` | `Colorize` |
|---|---|---|
| Color the paper | Paper | Mode Color, Invert off |
| Color lines and paper by brightness | Paper | Mode Palette |

## Lines over the film

The effect can also draw over the running film instead of replacing it. One clip is enough; set the blend mode and `Opacity` of the effect itself:

| Film | `Background` | `Line Color` | Blend mode | `Opacity` |
|---|---|---|---|---|
| Dark or colorful | Off | a light color | `Add`, `Screen` or `Lighten` | 0.5 |
| Bright | Paper | dark | `Multiply` | 0.5 |
| Film only inside the strokes, the rest white | Paper | black | `Add` | 0.5 |

At 0.5 the film keeps its full brightness, above 0.5 Arena fades it out. Dark strokes cannot be seen on dark film. With the blend mode `Alpha` the white paper turns the film gray.

The last one works best with wide strokes, so with a high `Scale`.

## What Scale does to the look

`Scale` sizes everything at once: the strokes of lines and hatching, the smallest detail that still counts, and the dark spots that are filled with black. At 1 only small spots such as eyes and mouth are filled, at 2 to 4 also hair, trousers and shadows, which makes the drawing bolder. Above 6 it turns abstract, below 0.4 the lines break up, with Scratch into single splinters. For black areas with fine lines use `Scale` 3 and `Line Width` 0.0035; with `Hatching Threshold` 1 it looks like ink.

## Trails

Arena's `Trails` does not fade on a transparent ground: the lines pile up to a white area. Use `Background` Film with a light `Line Color` and set `Trails` to `Lighten`: the older drawings fade on black.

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
- The cutout finds people only and can lose some of them for a few drawings; they then turn pale. On black this is more noticeable than on paper.

See also the [issues](https://github.com/S-Mazu/WirePatches/issues).

## Changelog

- 2027-01-02: Renamed from Take On Me to Rotoscope. Three presets added: Take on Me, Len Lye Scratches, Hakuin Ink Brush. The picture stays the same.
- 2027-01-02: Third look, `Ink Brush`, after the brush drawings of Hakuin. Pencil and Scratch stay as they were.
- 2027-01-02: Second look, scratched into black film after Len Lye: `Look`, `Background` (replaces the switch `Paper`) and `Line Jitter` added, new group `Look` at the top. With the default values nothing changes (#168).
- 2027-01-02: About half the GPU load with the same picture: computes only when a new drawing starts or a control is moved, and the detection of people rests while `Cutout` is Off. Trails described, all sizes tested (#168).
- 2027-01-01: `Shadow Lift` added (#168).
- 2027-01-01: `Line Color` added; lines over the running film described (#168).
- 2027-01-01: Smoother lines without jagged edges, `Frame` Off leaves hardly any remains of the edge, `Paper On`, `Frame On` and `Cutout On` renamed to `Paper`, `Frame` and `Cutout` (#168).
- 2027-01-01: First version (#168).

---

Author: Stefan Mazur, https://github.com/S-Mazu/WirePatches
