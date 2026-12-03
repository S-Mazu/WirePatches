# Night Sky

Night Sky is a source: a realistic-looking fantasy night sky with stars, the Milky Way, nebulae, the moon and clouds on the horizon, with or without alpha. Single elements dance to the music: an aurora, colour-flashing stars, heat lightning, shooting stars, spaceships, constellations and a comet.

Last updated: 2026-12-03

## Vision

A sky as on a clear night on the coast: calm, dark, full of stars. The sky itself stays still; on top of it, a few elements react to the music and can be played like instruments. The look is realistic (star colours by spectral class, a moon from NASA data with real phases and relief), the sky is invented (constellations, nebulae, spaceships).

The aurora listens to the music inside the patch. All other musical elements are plain controls that Arena's FFT, a timeline, BPM Sync or MIDI can drive.

## Requirements

- Resolume Wire / Arena: 7.29.0
- Inputs: audio via `Spectrum In` for the aurora (Composition, Clip or External); everything else works without audio.
- Performance: two ISF shaders. Not measured; the aurora, the nebulae and a large `Star Density` cost the most.

## Files

| File | Purpose |
|---|---|
| `Night Sky.wire` | The patch |
| `Resource/NightSky.fs` | Draws the whole sky in one pass: backdrop, Milky Way, nebulae, stars, prism stars, constellations, comet, moon, aurora, spaceships, shooting stars, clouds with heat lightning |
| `Resource/NightSkyAnalysis.fs` | Sound analysis for the aurora: 16 bands over the frequency range that is actually playing, with gate and fade (the method of Bass Strings) |
| `Resource/MoonColor.jpg` | Colour map of the moon, 4096×2048, from the [CGI Moon Kit](https://svs.gsfc.nasa.gov/4720) of NASA's Scientific Visualization Studio (LRO camera data) |
| `Resource/MoonSlope.png` | Slopes of the lunar surface, 2048×1024, computed from the height map of the same kit (LRO laser altimeter); gives the relief at the shadow line |

Moon data: NASA's Scientific Visualization Studio, CGI Moon Kit. NASA imagery and texture maps are generally not subject to copyright in the United States; the source is credited here and in the patch description.

## Installation

1. Copy this whole folder into your Resolume Wire patches folder (`Documents/Resolume Wire/Patches/`).
2. In Arena, set `Spectrum In` to Composition (music played in Arena), Clip or External (a band or a DJ) for the aurora.
3. Drive the musical controls with Arena's FFT, see "Playing to the music".

## Timing

`Clock` (0 to 1000, default 0) drives the slow motion: the stars twinkle, the aurora curtains drift. If the clock stops, these stop; the sound still moves the aurora.

- Start value: in Arena set the phase source of `Clock` to `Timeline` with `Duration` = 1000 s (about 1 clock unit per second).
- Real time, independent of `Clock`: the flashing of the prism stars, the strokes of the heat lightning, the strobe of the spaceships, and the lives of shooting stars, spaceships and constellation strokes (in seconds).

## Playing to the music

Three kinds of musical controls:

| Kind | Controls | How |
|---|---|---|
| Spectrum inside the patch | Aurora | `Spectrum In` and the group `Sound Input`. Low tones lift the curtains on the left, high tones on the right; the bass makes them fold faster. |
| A value for Arena's FFT | `Prism Twinkle`, `Lightning Opacity`, `Tail Size` | Ordinary sliders. In Arena, set their phase source to Composition/External FFT and choose band, gain and fallback. |
| An event per rise through 1 | `Shooting Star`, `Spaceship`, `Constellation` | Sliders from 0 to 2. Every time the value rises through 1, one event starts (one shooting star, one spaceship, one stroke); it has to fall below 1 again before the next one. Put Arena's FFT on them with In 0 and Out 2, or drag them, or use a timeline or MIDI. |

FFT tips for the event controls: a short `Fallback` (about 100 to 200 ms) lets the value fall below 1 between beats, so every kick gives a new event. Raise `Gain` until the peaks pass 1; with quiet sources that can be +20 dB or more. Narrow the frequency range to the bass for kicks or to the highs for hi-hats.

## Parameters

- `Scale` (0 to 10, default 1): size of all elements relative to the output height.
- `Clock` (0 to 1000, default 0): see Timing.

**Backdrop**
- `Backdrop On` (default on): off gives alpha: only stars, Milky Way, moon, aurora and the other elements, over the layers below.
- `Backdrop Color`: the night sky at the top.
- `Horizon Color`: the brighter glow above the bottom edge.

**Stars**
- `Star Density` (0 to 20 000, default 1500): stars per area (output height × output height at `Scale` 1). Five brightness classes, with about three times as many stars in each fainter class, as in the real sky.
- `Star Size` (0 to 0.5, default 0.004): diameter of the brightest stars relative to the output height.
- `Star Twinkle` (0 to 1, default 0.3): stars fade in and out in three groups with their own rhythm; 0 = steady.
- `Star Color`: tint over the star colours (from blue-white to orange, by spectral class).
- `Hue Variation` (0 to 180, default 15): random hue shift per star and nebula, in degrees.

**Prism**
- `Prism Density` (0 to 100, default 3): a few bright stars per area that flash in colours, as Sirius does low over the horizon.
- `Prism Size` (0 to 0.5, default 0.008): their diameter relative to the output height.
- `Prism Twinkle` (0 to 2, default 0.3): how strongly and how colourfully they flash; 0 = a steady white star. Made for Arena's FFT.

**Milky Way**
- `Milky Way Opacity` (0 to 2, default 0.6): 0 hides it.
- `Milky Way Width` (0 to 10, default 0.35): its width relative to the output height.
- `Milky Way Rotation` (-180 to 180, default 35): direction of the band.
- `Milky Way X`, `Milky Way Y` (-10 to 10, defaults -0.6, -0.3): position of its bright core, in half output heights from the centre. The band runs through it across the whole surface.
- `Milky Way Color`: tint; the core is warmer, the arms cooler.
- `Dust Opacity` (0 to 1, default 0.7): the dark rift and dust lanes in the band.

**Nebula**
- `Nebula Density` (0 to 100, default 1): glowing gas clouds per area.
- `Nebula Size` (0 to 10, default 0.25): their size relative to the output height.
- `Nebula Opacity` (0 to 2, default 0.25).
- `Nebula Color`: the main colour; the fringe gets a complementary blue.

**Moon**
- `Moon X`, `Moon Y` (-10 to 10, defaults 0.95, 0.45): position in half output heights from the centre.
- `Moon Size` (0 to 10, default 0.16): diameter relative to the output height.
- `Moon Phase` (0 to 1, default 0.4): 0 = new moon, 0.25 = first quarter, 0.5 = full, 0.75 = last quarter. The dark side shows a faint earthshine.
- `Moon Rotation` (-180 to 180, default -20): turns the moon and its shadow line.
- `Moon Opacity` (0 to 1, default 1).
- `Moon Color`: tint.

**Aurora**
- `Aurora Opacity` (0 to 2, default 0.8): brightness; without sound the curtains glow quietly, with sound they rise and brighten.
- `Aurora Y` (-10 to 10, default 0.15): height of the lower edge above the bottom edge, relative to the output height.
- `Aurora Height` (0 to 10, default 0.45): height of the curtains relative to the output height.
- `Aurora Color`: the green at the bottom (oxygen, 557.7 nm).
- `Aurora Top Color`: the colour at the top (oxygen, 630 nm). Loud passages also give a pink-violet lower fringe.

**Sound Input**
- `Spectrum In`: the audio source.
- `Boost` (0 to 20, default 1): input gain.
- `Gate` (0 to 1, default 0.05): quieter content is ignored.
- `Fade` (0 to 5, default 0.5): how long the curtains take to sink back, in seconds.

**Lightning**
- `Lightning Opacity` (0 to 2, default 0): heat lightning in the clouds on the horizon: they light up from inside in bursts of strokes, at changing places. Made for Arena's FFT.
- `Lightning Color`.
- `Cloud Height` (0 to 10, default 0.12): height of the cloud bank above the bottom edge relative to the output height; 0 = no clouds.
- `Cloud Opacity` (0 to 1, default 1): how much the clouds cover the sky.

**Shooting Star**
- `Shooting Star` (0 to 2, default 0): each rise through 1 starts one shooting star; up to eight at once.
- `Direction` (0 to 360, default 210): where they fly.
- `Shooting Star Spread` (0 to 360, default 30): random range around `Direction`.
- `Shooting Star Size` (0 to 10, default 0.35): length of the path relative to the output height.
- `Shooting Star Life` (0 to 10, default 1): duration in seconds.
- `Shooting Star Color`: some get a green (magnesium) or orange (sodium) touch.

**Spaceship**
- `Spaceship` (0 to 2, default 0): each rise through 1 sends one spaceship across the surface; up to two at once.
- `Spaceship Direction` (0 to 360, default 0): where they fly; each one varies by a few degrees.
- `Spaceship Size` (0 to 10, default 0.06): length relative to the output height.
- `Spaceship Life` (0 to 60, default 8): time to cross the whole surface, in seconds.
- `Spaceship Color`: the engine glow. Navigation lights: red on the left, green on the right, a white strobe once per second.

**Constellation**
- `Constellation` (0 to 2, default 0): each rise through 1 draws the next stroke in every figure. Strokes 1 to 6, the 7th lights up the figures, the 8th starts a new reading of the same stars while the old lines fade.
- `Density` (0 to 100, default 3): figures per area, each of 4 to 7 bright stars.
- `Line Width` (0 to 0.5, default 0.0015): relative to the output height.
- `Line Opacity` (0 to 2, default 0.6).
- `Line Color`.

**Comet**
- `Comet X`, `Comet Y` (-10 to 10, defaults -1.1, 0.55): position of the head in half output heights from the centre.
- `Comet Size` (0 to 10, default 0.012): size of the head relative to the output height.
- `Comet Rotation` (-180 to 180, default 160): where the tail points.
- `Tail Size` (0 to 10, default 0.3): length of the tail relative to the output height; a longer tail is also brighter. Made for Arena's FFT.
- `Comet Opacity` (0 to 2, default 0): 0 hides the comet.
- `Comet Color`: head and the curved dust tail; the straight ion tail is blue.

- `Seed` (0 to 1000, default 0): another sky with the same settings.

All sliders are safe at their extremes: no NaN, no frozen picture. At the maximum of every slider at once the picture is overexposed, at `Scale` 0 the stars become too small to see.

## How it works

1. **Stars**: a grid of cells per brightness class, one star per cell. Star counts and brightness follow the real sky (about 3× more stars per magnitude, 2.512× less light), the perceived brightness the eye's response. Stars smaller than a pixel get dimmer instead of disappearing.
2. **Moon**: the NASA colour map on a sphere, lit with the lunar-Lambert model (the full moon has no dark rim, as in reality). The slope map adds relief, visible at the shadow line. The map is supersampled when the moon is small, so it does not sparkle.
3. **Aurora**: three curtains at different distances; vertical rays, a sharp lower edge, a diffuse veil above. The 16 sound bands are spread over the width and smoothed, so a loud band lifts a stretch of curtain.
4. **Events**: Wire turns each rise through 1 into an event and hands it round-robin to a slot with its own envelope (linear, `Life` seconds) and random seed; the shader draws the slots.

## Any surface

- Follows the surface model: height is the reference, width shows more or less scene, nothing is stretched.
- `Scale`: 1 for one projector or any single screen; ⅓ for three stacked to keep the size of the moon and the stars.
- Anchors: clouds, aurora and the horizon glow at the bottom edge; moon, comet and the Milky Way core at the centre (positions in half output heights). Stars, nebulae, constellations and the Milky Way band fill any width.
- Paths that grow with the frame: shooting stars start anywhere across the width in the upper part; spaceships always cross the whole surface; the aurora spreads the spectrum over the whole width.
- On portrait surfaces the moon at its default position lies outside the frame; lower `Scale` or `Moon X`.
- Notes: a clip takes the composition size when it is loaded and keeps its size when the composition changes. To change it, set `Width`/`Height` on the clip in Arena or reload the clip.

Tested sizes:

| Size | Aspect | Result |
|---|---|---|
| 1920×1080 | 16:9 | ok |
| 5760×1080 | 3 side by side | ok; stars, Milky Way and aurora across the width |
| 1920×3240 | 3 stacked | ok at `Scale` ⅓; at `Scale` 1 the moon lies outside, as by the model |
| 1080×1920 | 9:16 | ok; moon outside at the default position |
| 4096×512 | 8:1 | ok |
| 512×512 | 1:1 | ok |

## Known issues

See [open issues for this patch](https://github.com/S-Mazu/WirePatches/issues?q=is%3Aissue+is%3Aopen+label%3Apatch%3Anight_sky).

## Changelog

- 2026-12-03: First version. Tested in Arena (1920×1080) with Arena's FFT on `Shooting Star` and music on `Spectrum In`; sizes 5760×1080, 1920×3240, 1080×1920, 4096×512, 512×512 and all sliders at both extremes tested in Wire. Patch loads in Wire.

---

Author: Stefan Mazur, https://github.com/S-Mazu/WirePatches
