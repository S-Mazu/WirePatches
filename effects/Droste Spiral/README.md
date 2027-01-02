# Droste Spiral

Droste Spiral is an effect over the clip below: the clip winds into itself. Its edge never closes but runs on as a spiral into the next, smaller copy of the same clip, endlessly inwards and outwards.

Last updated: 2027-01-01

## Vision

The Droste effect of the well-known photo montages: a picture that contains itself, with a frame that opens and continues as a spiral into the next picture. Here it runs live with any clip. The clip keeps playing in every copy while the spiral turns and the viewer flies into it without end. With or without a black bar along the seam, rectangular like a picture frame or round like a lens. For tunnels, intros and outros.

It is not a stack of closed copies inside each other: the seam is an open spiral with one or two arms.

## Requirements

- Resolume Wire / Arena: 7.29.0
- Inputs: the clip below (`Texture In`)
- Performance: one ISF shader with eight passes. Measured in Arena on an RTX 5080 Laptop, GPU load with / without the effect: 7.0 / 6.0 % at 1920×1080, 9.7 / 8.1 % at 5760×1080, 9.9 / 8.1 % at 1920×3240.

## Files

| File | Purpose |
|---|---|
| `Droste Spiral.wire` | The patch |
| `Resource/DrosteSpiral.fs` | ISF shader: makes halved versions of the clip for the small copies and bends the clip into the spiral |

## Installation

1. Copy this whole folder into your Resolume Wire patches folder (`Documents/Resolume Wire/Patches/`).
2. No further setup required.

If the clip has a different aspect ratio than the composition, put the effect before the clip's `Transform`; the spiral then has the size of the clip. Behind it, the empty margins beside the clip become part of the picture and show up in every copy.

## Timing

There is no `Clock`: the spiral has two independent motions, and neither runs by itself. Animate them in Arena, with the phase source `Timeline` or `BPM Sync` and play mode `Loop`:

- `Spiral Zoom` from 0 to 1 flies exactly one picture deeper and loops without a jump. Start with a duration of 12 s. Backwards flies out.
- `Spiral Rotation` from -180 to 180 is one full turn and loops without a jump. Start with a duration of 60 s.

## Parameters

Ranges are deliberately wide; the extremes are safe and always fill the whole surface.

- `Scale` (0 to 10, default 1): size of the spiral relative to the output height. At 1, with everything else at its default, the outer picture is about as high as the output.
- `Texture In`: the clip below.

**Spiral**
- `Spiral Rotation` (-180 to 180, default 0): turns the whole spiral; positive values turn counter-clockwise. Unlike turning the clip in Arena, this leaves no empty corners.
- `Spiral Zoom` (0 to 1, default 0): flies into the spiral. 1 is one picture deeper and looks identical to 0.
- `Spiral Reverse` (Off / On, default Off): winds the other way. With `Copy Rotation` 0 the seam is mirrored exactly. Otherwise the number of pictures per turn changes too, and with it the look; set `Copy Rotation` to the opposite sign to get the mirrored seam.
- `Arm Count` (1 / 2, default 1): number of arms of the seam. With 2 arms and `Copy Count` 2 the arms lie exactly opposite each other and every second picture is upside down. There are never more than 2, because 3 and 4 arms can form pinwheels that look like forbidden symbols.

**Picture**
- `Picture Shape` (Rectangle / Round, default Rectangle): Rectangle uses the whole clip. Round uses the largest circle in the middle of the clip; the rest of the clip is not shown.
- `Border Width` (0 to 0.5, default 0.04): width of the black bar along the seam, where 1 is half the height of the picture. 0 = no bar. The bar shrinks with every copy. It takes at most 80 % of the narrowest gap between two copies, so it never covers the picture.

**Copy** (the next, smaller picture)
- `Copy Size` (0.05 to 0.9, default 0.5): size of the next picture as a share of the one before. Small values give few, large pictures, high values many narrow windings.
- `Copy X`, `Copy Y` (-1 to 1, defaults 0.3, 0): the point of the clip the spiral vanishes into. 0 = centre, -1 and 1 = edges of the clip. It decides which part of the clip the next picture covers; in the output this point is always the centre.
- `Copy Rotation` (-180 to 180, default 0): tilt of the next picture inside the one before; positive values turn counter-clockwise. It also changes the number of pictures per turn. With `Arm Count` 2 and `Copy Count` 1 the spiral opens more and more towards -180 (with `Spiral Reverse` towards 180), until only two almost straight edges are left.
- `Copy Count` (1 to 8, default 1): pictures per turn of the spiral, in whole numbers. At 1 and `Copy Rotation` 0 all pictures stand upright; at 2 every second one is upside down.

### Starting points

Controls not listed stay at their default.

| Look | Settings |
|---|---|
| Picture held in the hands | `Copy Size` 0.43, `Copy X` 0.1, `Copy Y` -0.3, `Border Width` 0.03 |
| Tilted picture frames | `Copy Size` 0.46, `Copy X` 0.2, `Copy Y` -0.1, `Copy Rotation` 12, `Spiral Rotation` -28, `Border Width` 0.1 |
| Broad ring | Round, `Copy Size` 0.24, `Copy X` -0.1, `Copy Y` 0.2, `Border Width` 0.3 |
| Plate, three pictures per turn | Round, `Spiral Reverse` On, `Copy Size` 0.32, `Copy X` 0.05, `Copy Rotation` -172, `Border Width` 0.06 |
| Lens, two opposite arms | Round, `Arm Count` 2, `Copy Count` 2, `Copy Size` 0.087, `Copy X` 0, `Border Width` 0.25 |

## Any surface

- Follows the surface model: height is the reference, width shows more or less scene, nothing is stretched. The spiral has no outer end, so it fills any surface.
- `Scale`: 1 on any surface. Because the spiral repeats endlessly, another `Scale` mostly changes which copy is in front, like `Spiral Zoom`.
- Exceptions: `Copy X` and `Copy Y` are relative to the clip on purpose, so the spiral vanishes into the same part of the clip in every format. `Copy Size` is a ratio and `Border Width` belongs to the picture, because every copy has a different size.
- Size-dependent: Rectangle takes the shape of the clip, so on very wide surfaces the spiral is flat and long. Round stays circular there; its outer pictures are enlarged a lot and look softer towards the sides.
- Notes: a clip takes the composition size when it is loaded and keeps its size when the composition changes. To change it, set `Width`/`Height` on the clip in Arena or reload the clip.

Tested sizes (in Arena, Rectangle and Round):

| Size | Aspect | Result |
|---|---|---|
| 1920×1080 | 16:9 | ok |
| 5760×1080 | 3 side by side | ok |
| 1920×3240 | 3 stacked | ok |
| 1080×1920 | 9:16 | ok |
| 4096×512 | 8:1 | ok |
| 512×512 | 1:1 | ok |

## Known issues

See the [issues](https://github.com/S-Mazu/WirePatches/issues).

## References

- B. de Smit, H. W. Lenstra: [The Mathematical Structure of Escher's Print Gallery](https://pub.math.leidenuniv.nl/~lenstrahw/PUBLICATIONS/2003a/art.pdf), Notices of the AMS 50 (2003). The shader uses this method.

## Changelog

- 2027-01-01: `licenseName` set to GPL-3.0-or-later (#172).
- 2026-12-13: First version (#79).

---

Author: Stefan Mazur, https://github.com/S-Mazu/WirePatches
