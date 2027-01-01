# Night Sky

Night Sky is a source: a realistic-looking fantasy night sky with stars, the Milky Way, nebulae, the moon and a comet, with or without alpha. An aurora dances to the music; bright stars, the comet's tail, heat lightning and shooting stars can be played with Arena's FFT, BPM Sync, a timeline or MIDI.

Last updated: 2027-01-01

## Vision

A sky as on a clear night far from the city: calm, dark, full of stars. The sky itself stays still; on top of it, a few elements react to the music and can be played like instruments. The look is realistic (star colours by spectral class, a moon from NASA data with real phases and relief, an aurora with folding ribbons), the sky is invented.

The aurora listens to the music inside the patch and adapts to any kind of music. All other musical elements are plain controls that Arena drives.

## Requirements

- Resolume Wire / Arena: 7.29.0
- Inputs: audio via `Spectrum In` for the aurora (Composition, Clip or External); everything else works without audio.
- Performance: two ISF shaders, one of them a small analysis pass (640×360, 32 bit). Not measured; the aurora, the nebulae and a large `Star Density` cost the most.

## Files

| File | Purpose |
|---|---|
| `Night Sky.wire` | The patch |
| `Resource/NightSky.fs` | Draws the whole sky in one pass: backdrop, horizon glow, Milky Way, nebulae, stars, bright stars, comet, moon, aurora, shooting stars, heat lightning |
| `Resource/NightSkyAnalysis.fs` | Sound analysis for the aurora (16 Mel bands over the frequency range that is actually playing, each measured against its own recent level; gate and fade) and the event state of `Shooting Star` and `Lightning`; keeps its state from frame to frame |
| `Resource/MoonColor.jpg` | Colour map of the moon, 4096×2048, from the [CGI Moon Kit](https://svs.gsfc.nasa.gov/4720) of NASA's Scientific Visualization Studio (LRO camera data) |
| `Resource/MoonSlope.png` | Slopes of the lunar surface, 2048×1024, computed from the height map of the same kit (LRO laser altimeter); gives the relief at the shadow line |

Moon data: NASA's Scientific Visualization Studio, CGI Moon Kit. NASA imagery and texture maps are generally not subject to copyright in the United States; the source is credited here and in the patch description.

## Installation

1. Copy this whole folder into your Resolume Wire patches folder (`Documents/Resolume Wire/Patches/`).
2. In Arena, set `Spectrum In` to Composition (music played in Arena), Clip or External (a band or a DJ) for the aurora.

## Timing

`Clock` (0 to 1000, default 0) drives the slow motion: the stars twinkle, the aurora ribbons drift and fold. If the clock stops, these stop; the music still moves the aurora.

- Start value: in Arena set the phase source of `Clock` to `Timeline` with `Duration` = 1000 s (about 1 clock unit per second).
- Real time, independent of `Clock`: the flashing of the bright stars, heat lightning flashes and the lives of shooting stars (in seconds).

## Playing to the music

| Kind | Controls | How |
|---|---|---|
| Spectrum inside the patch | Aurora | `Spectrum In` and the group `Sound Input`. Low tones lift the ribbons on the left, high tones on the right; the folds move faster while the music gets louder than it just was. Every band is measured against its own recent level: a band that keeps sounding glows calmly, a band that gets louder than it just was lights up. So quiet and loud recordings both work, and no single band or style sets the scale. |
| A value for Arena | `Bright Star Twinkle`, `Tail Size`, `Lightning Brightness` and any other slider | Ordinary sliders. Put Arena's FFT, BPM Sync or a timeline on them. |
| An event per rise through 1 | `Shooting Star`, `Lightning` | Sliders from 0 to 2. Every time the value rises through 1, one event starts (one shooting star, one flash); it has to fall below 1 again before the next one. With In and Out of the phase source you decide how early or late the music triggers: BPM Sync with In 0 and Out 2 gives one event per cycle; Arena's FFT gives one per peak. |

## Parameters

- `Scale` (0 to 10, default 1): size of all elements relative to the output height.
- `Clock` (0 to 1000, default 0): see Timing.
- `Spectrum In`: the audio source for the aurora.

**Sound Input**
- `Boost` (0 to 20, default 1): gain on top of the automatic level.
- `Gate` (0 to 1, default 0.05): quieter content is ignored.
- `Fade` (0 to 5, default 0.5): how long the ribbons take to sink back, in seconds.

**Stars**
- `Star Density` (0 to 20 000, default 1500): stars per area (output height × output height at `Scale` 1). Five brightness classes, with about three times as many stars in each fainter class, as in the real sky.
- `Star Size` (0 to 5, default 1): a factor on the size of all stars; 1 = the default look.
- `Star Twinkle` (0 to 1, default 0.3): each star flickers on its own; 0 = steady.
- `Star Color`: tint over the star colours (from blue-white to orange, by spectral class).
- `Hue Variation` (0 to 180, default 15): random hue shift per star, in degrees.

**Bright Stars**
- `Bright Star Density` (0 to 20, default 1): a few stars per area that are clearly brighter than the rest.
- `Bright Star Size` (0 to 5, default 1): a factor on their size; 1 = the default look.
- `Bright Star Twinkle` (0 to 1, default 0.2): lets them flash in colours, as Sirius does low over the horizon, stronger near the bottom edge; 0 = steady white.

**Milky Way**
- `Milky Way X`, `Milky Way Y` (-10 to 10, defaults -0.6, 0): position of its bright core, in half output heights from the centre. The band runs through it across the whole surface.
- `Milky Way Width` (0 to 2, default 0.35): width of the band relative to the output height.
- `Milky Way Rotation` (-180 to 180, default 60): direction of the band.
- `Milky Way Brightness` (0 to 4, default 1): 0 hides it.
- `Milky Way Color`: tint of the band and its stars.
- `Dust Opacity` (0 to 1, default 0.8): the dark rift and dust lanes in the band.

**Nebula**
- `Nebula Density` (0 to 20, default 1): glowing gas clouds per area.
- `Nebula Size` (0 to 2, default 0.25): their size relative to the output height.
- `Nebula Brightness` (0 to 4, default 1): 0 hides them.
- `Nebula Color`: the main colour; the fringe turns bluish.

**Moon**
- `Moon X`, `Moon Y` (-10 to 10, defaults 0.95, 0.5): position in half output heights from the centre.
- `Moon Opacity` (0 to 1, default 1).
- `Moon Size` (0 to 2, default 0.16): diameter relative to the output height.
- `Moon Phase` (0 to 1, default 0.4): 0 = new moon, 0.25 = first quarter, 0.5 = full, 0.75 = last quarter. The dark side shows a faint earthshine.
- `Moon Rotation` (-180 to 180, default -20): turns the moon and its shadow line.
- `Moon Color`: tint.

**Comet**
- `Comet X`, `Comet Y` (-10 to 10, defaults -1.2, 0.25): position of the head in half output heights from the centre.
- `Comet Size` (0 to 0.5, default 0.04): size of the head relative to the output height.
- `Comet Rotation` (-180 to 180, default 115): where the tail points.
- `Tail Size` (0 to 4, default 0.6): length of the tail relative to the output height.
- `Comet Brightness` (0 to 4, default 1): 0 hides the comet.
- `Comet Color`: head and the curved dust tail; the faint straight ion tail is blue.

**Aurora**
- `Aurora Brightness` (0 to 4, default 1): 0 hides it. Without sound the ribbons glow quietly, with sound they rise and brighten.
- `Aurora Y` (-2 to 4, default 0.35): height of the lower edge above the bottom edge, in output heights.
- `Aurora Height` (0 to 2, default 0.3): height of the curtains, in output heights.
- `Aurora Count` (0 to 6, default 2): number of ribbons.
- `Aurora Twist` (0 to 4, default 1.5): how strongly the ribbons fold into S-curves and curls; 0 = gentle arcs.
- `Aurora Color`: the green at the lower edge (oxygen, 557.7 nm).
- `Aurora Top Color`: the colour at the top.

**Lightning**
- `Lightning` (0 to 2, default 0): every rise through 1 gives one flash of heat lightning: a cell of a distant storm beyond the frame edge lights up from inside, with several strokes and a short afterglow; the anvil and the air spread the light into the sky. Each flash takes another cell. Nothing is visible between flashes.
- `Lightning Brightness` (0 to 4, default 1): how bright a flash is; 0 = no flashes.
- `Lightning Density` (0 to 10, default 3): storm cells per output height along the edge.
- `Light Source` (0 to 360, default 270): the edge the storm lies beyond, as an angle (0 = right, 90 = top, 270 = bottom).
- `Lightning Color`.

**Shooting Star**
- `Shooting Star` (0 to 2, default 0): every rise through 1 starts one shooting star; up to eight at once.
- `Direction` (0 to 360, default 225): where they fly.
- `Spread` (0 to 360, default 30): random range around `Direction`.
- `Shooting Star Size` (0 to 2, default 0.3): length of the path relative to the output height.
- `Shooting Star Life` (0 to 5, default 0.8): duration in seconds.
- `Shooting Star Color`: tint; some get a yellow (sodium), green (nickel) or blue-white (magnesium) touch.

**Horizon**
- `Horizon Color`: the glow of the sky just above the bottom edge.
- `Horizon Brightness` (0 to 4, default 1): 0 = no glow.

**Backdrop**
- `Backdrop On` (default on): off gives alpha: only the lights of the sky over the layers below.
- `Backdrop Color`: the night sky.

- `Seed` (0 to 1000, default 0): another sky with the same settings.

All sliders are safe at their extremes: no NaN, no frozen picture. With every slider at its maximum at once the picture is overexposed; at `Scale` 0 the elements become too small to see.

## How it works

1. **Stars**: a grid of cells per brightness class, one star per cell. Star counts and brightness follow the real sky (about 3× more stars per magnitude, 2.512× less light per magnitude). Stars smaller than a pixel get dimmer instead of disappearing.
2. **Moon**: the NASA colour map on a sphere, lit with the lunar-Lambert model (the full moon has no dark rim, as in reality). The slope map adds relief at the shadow line. The map is supersampled when the moon is small, so it does not sparkle.
3. **Aurora**: ribbons with a sharp lower edge, folded by a slow warp field; vertical rays stand on the edge. The 16 sound bands are spread over the width and smoothed, so an active band lifts a stretch of ribbon. The bands are Mel filters (spaced as the ear hears pitch) over the range that is playing. Each band is divided by its own peak of the last seconds (adaptive whitening, as in onset detection: Stowell & Plumbley 2007, Böck et al. 2012); the level shown is half its own 2.5 s average (the calm glow) and half the amount above that average (the accent), as MilkDrop and Lye Swing do.
4. **Events**: the analysis pass keeps a small state from frame to frame. It turns every rise of `Shooting Star` or `Lightning` through 1 into an event with its start time; the sky shader draws it from there in real time.

## Any surface

- Follows the surface model: height is the reference, width shows more or less scene, nothing is stretched.
- `Scale`: 1 for one projector or any single screen; ⅓ for three stacked to keep the size of the moon and the stars.
- Anchors: the horizon glow and the aurora at the bottom edge; moon, comet and the Milky Way core at the centre (positions in half output heights). Stars, nebulae, the Milky Way band and the aurora fill any width.
- Paths that grow with the frame: shooting stars start anywhere across the surface; the storm of the heat lightning lies along the whole edge that `Light Source` points to; the aurora spreads the spectrum over the whole width.
- On portrait surfaces the moon at its default position lies outside the frame; lower `Scale` or change `Moon X`.
- Notes: a clip takes the composition size when it is loaded and keeps its size when the composition changes. To change it, set `Width`/`Height` on the clip in Arena or reload the clip.

Tested sizes (Arena):

| Size | Aspect | Result |
|---|---|---|
| 1920×1080 | 16:9 | ok |
| 5760×1080 | 3 side by side | ok; stars, Milky Way, aurora and storm cells across the width |
| 1920×3240 | 3 stacked | ok |
| 1080×1920 | 9:16 | ok; moon outside at the default position |
| 4096×512 | 8:1 | ok |
| 512×512 | 1:1 | ok |

## Known issues

See the [issues](https://github.com/S-Mazu/WirePatches/issues).

## Changelog

- 2027-01-01: `licenseName` set to GPL-3.0-or-later (#172).
- 2026-12-08: New aurora sound analysis. Mel bands instead of linear bins (clean low end), and every band measured against its own recent level instead of one level for all bands: a calm glow plus an accent when the band gets louder. Before, the loudest (usually lowest) band set the scale, so quiet songs were driven by the bass. Tested in Arena with tones, silence and six songs of different kinds, `Boost`/`Gate`/`Fade` at both extremes, restart and `Spectrum In` switching.
- 2026-12-07: `Spectrum In` moved to the top, after `Scale` and `Clock` and outside the group `Sound Input` (glossary control order).
- 2026-12-06: Reworked. New aurora with folding ribbons and an adaptive sound analysis that fits any music; star sizes as factors; bright stars, comet, heat lightning from a distant storm, shooting stars; all control names follow the glossary (`Brightness` for light). `Lightning` and `Shooting Star` trigger at 1, `Lightning Brightness` only sets the brightness. Removed: spaceships, constellations, the cloud bank and `Horizon` (Arena's Transform does that). Tested in Arena at all six sizes, sliders at both extremes, with Arena's FFT and BPM Sync and seven songs of different kinds.
- 2026-12-03: First version.

---

Author: Stefan Mazur, https://github.com/S-Mazu/WirePatches
