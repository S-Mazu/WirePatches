# Aqua Light

Aqua Light is an effect over the clip below: one round spot of rippling water light, like an H2O water-effect projector at a show, cast onto the picture or onto black.

Last updated: 2027-01-01

## Vision

The light of an H2O stage projector: a lamp shines through two turning glass wheels, and the wall or floor fills with soft, flowing light that ripples like water seen from below. For stage floors, wall washes and as a gobo replacement. Add the effect several times for several spots, like several units side by side.

Look and motion were compared with two units in manufacturer videos, the ADJ H2O Two and the LIGHT4ME Water LED:
- **Pattern**: the glass refracts the light, and where the refracted rays converge the light gathers into bright folds (a caustic, computed from the curvature of the glass). `Glass Style` Crinkled gives the crumpled, faceted look of the ADJ with bright and dark creases; Rippled gives round, flowing ripples. With a low `Sharpness` the Rippled glass turns into the soft blobs of the LIGHT4ME.
- **Colour**: the light keeps the hue of `Spot Color`; bright folds saturate to the full colour instead of turning white. White light only comes from a white `Spot Color`.
- **Motion**: the two glass wheels move along `Flow Direction` and against each other. At the defaults the pattern travels a little more than one ripple before a shape has lost half its likeness, so it flows rather than boils. The units in the videos change their shapes much faster, about `Ripple Speed` 2.

## Requirements

- Resolume Wire / Arena: 7.29.0
- Inputs: the clip below (`Texture In`)
- Performance: in Arena 7.29 on an RTX 5080 Laptop GPU (median GPU load): effect bypassed 9 %, one spot at 1920×1080 10 %, three spots at 1920×3240 15 %. The caustic is computed at most at 2160 rows; outside the spot nothing is computed.

## Files

| File | Purpose |
|---|---|
| `Aqua Light.wire` | The patch |
| `Aqua Light.cwired` | Compiled version, for users without an up-to-date Wire (needs Arena 7.29 or newer) |
| `Resource/AquaLight.fs` | ISF shader: time, wheel positions and pattern angle; the caustic of the two glass wheels; a chain of smaller copies for the blur; spot, colour and output |

## Installation

1. Copy this whole folder into your Resolume Wire patches folder (`Documents/Resolume Wire/Patches/`).
2. No further setup required. For light on black, put the effect on a black clip (e.g. Solid Color).

## Timing

There is no `Clock`: the light runs in real time and does not depend on the frame rate. `Flow Speed`, `Rotation Speed` and `Ripple Speed` set the motion (see Physics); 0 stops each motion.

## Parameters

All ranges are deliberately wide; the extremes are safe.

- `Scale` (0 to 10, default 1): size of everything (spot, core, ripples) relative to the output height. 0 = nothing visible.

**Spot**
- `Spot X`, `Spot Y` (-5 to 5, default 0): position of the spot centre. 0 = centre, -1 and 1 = edges of the frame.
- `Spot Size` (0 to 10, default 0.8): radius of the light, where its edge is at half brightness; at `Scale` 1, 1 = half the output height. Only the opening changes, the ripples keep their size: a small spot shows a few ripples, a large one many. 0 = no light.
- `Core Size` (0 to 10, default 0.3): radius of the fully bright core, in the same units. From the core the light falls off to `Edge Brightness` at `Spot Size`. At or above `Spot Size` the whole spot is fully bright.
- `Edge Brightness` (0 to 1, default 0.35): brightness just inside the edge as a share of the core. 0 = falls off to dark, 1 = even light.
- `Edge Softness` (0 to 1, default 0.15): width of the soft edge as a share of the radius, centred on `Spot Size`. 0 = hard edge.
- `Spot Color` (default cyan): colour of the light, with Arena's colour picker; a change shows at once in the whole spot.

**Glass**
- `Glass Style` (default Rippled): Rippled = round, flowing ripples; Crinkled = crumpled glass with bright and dark creases.
- `Ripple Size` (0.01 to 2, default 0.35): wavelength of the glass ripples, crest to crest, in the same units as `Spot Size`. At the minimum a ripple is only a few pixels wide at 1080p and the light becomes a fine, grainy glow.
- `Sharpness` (0 to 1, default 1): 1 = sharp folds and creases; lower values blur them like a lens out of focus, linearly up to a quarter of a ripple at 0 (soft blobs).

**Physics**
- `Flow Speed` (0 to 10, default 0.5): how fast the pattern travels, in ripples per second.
- `Flow Direction` (0 to 360, default 270): where the pattern travels to; 0 = right, 90 = up, 270 = down.
- `Rotation Speed` (-10 to 10, default 0): the pattern turns about the spot centre; 1 = one turn per minute, positive values turn counter-clockwise.
- `Ripple Speed` (0 to 10, default 0.1): how fast the two glass wheels move against each other, in ripples per second, so the shapes change. At 1 a shape loses half its likeness in about 0.25 s, at the default in about 2.5 s.

## Any surface

- Follows the surface model: height is the reference, width shows more or less scene, nothing is stretched.
- `Scale`: 1 for any single screen; ⅓ for three stacked to keep the size of one screen.
- Exception: `Spot X` and `Spot Y` are relative to the frame on purpose, so a spot on the edge stays on the edge on any surface.
- Size-dependent parameters: spot, core and ripples are in scene units and grow with `Scale`. Folds are limited to about one pixel, so they stay sharp at any resolution; the blur of `Sharpness` is a share of a ripple and looks the same at every size.
- Floor or wall in perspective: put the effect on a black clip on a layer of its own (blend mode Add) and tilt the layer's Transform, e.g. `Rotation X` 65 and `Position Y` 300 for a floor. Arena then draws the spot with real perspective.
- Notes: a clip takes the composition size when it is loaded and keeps its size when the composition changes. To change it, set `Width`/`Height` on the clip in Arena or reload the clip.

Tested sizes (in Arena, black Solid Color clip with `Width`/`Height` set):

| Size | Aspect | Result |
|---|---|---|
| 1920×1080 | 16:9 | ok |
| 5760×1080 | 3 side by side | ok |
| 1920×3240 | 3 stacked | ok; three spots at `Scale` ⅓ |
| 1080×1920 | 9:16 | ok; at `Scale` 1 the spot is wider than the frame |
| 4096×512 | 8:1 | ok |
| 512×512 | 1:1 | ok |

## Known issues

See the [issues](https://github.com/S-Mazu/WirePatches/issues).

## Changelog

- 2027-01-01: `licenseName` set to GPL-3.0-or-later (#172).
- 2026-12-17: First version (#77). Caustic of two glass wheels (Rippled, Crinkled), hue-preserving light, beam with core and falloff, `Sharpness`, flow, rotation and changing shapes as separate motions.

---

Author: Stefan Mazur, https://github.com/S-Mazu/WirePatches
