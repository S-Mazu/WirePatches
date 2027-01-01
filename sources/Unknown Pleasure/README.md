# Unknown Pleasure

Unknown Pleasure is a source: densely stacked lines that rise into mountains with the music, band by band. The sound analysis runs inside the patch. With or without alpha.

Last updated: 2027-01-01

## Vision

The stacked-line plot of the pulsar CP 1919 (Harold D. Craft Jr., 1970) inspired the patch: line upon line, each one hiding the lines behind it, so that a calm signal becomes a landscape. Here the music draws the lines. A song becomes a mountain range that flows towards the back, line by line, or a set of lines in which every band writes its own history.

No existing image is rebuilt. Line count, mountains, stacks, perspective and colour create looks of their own. The patch adapts to any kind of music.

## Requirements

- Resolume Wire / Arena: 7.29.0
- Inputs: audio via `Spectrum In` (Composition, Clip or External).
- Performance: three ISF shaders: the drawing, a small analysis pass and a band history of 7200×64 (32 bit). Runs smoothly at 1920×1080. Many stacks with a high `Amplitude` cost the most; a fixed upper limit of line tests per pixel keeps the load bounded at any setting.

## Files

| File | Purpose |
|---|---|
| `Unknown Pleasure.wire` | The patch |
| `Resource/UnknownPleasure.fs` | Draws the stacked lines: smooth curves through the band levels, each line hiding the lines behind it, with perspective, mountains, stacks, colour and backdrop |
| `Resource/UnknownPleasureAnalysis.fs` | Sound analysis: one Mel band per line over the frequency range that is actually playing, each band measured against the music's own recent level; gate, fade and smoothing. Keeps its state from frame to frame |
| `Resource/UnknownPleasureHistory.fs` | Band history: the band levels of the last 120 seconds, 60 moments per second; `Band Blend` is applied here |

## Installation

1. Copy this whole folder into your Resolume Wire patches folder (`Documents/Resolume Wire/Patches/`).
2. In Arena, set `Spectrum In` to Composition (music played in Arena), Clip or External (a band or a DJ).

## Timing

The patch has no `Clock`. The lines move in real time: a mountain range made of sound only makes sense at the speed of the music. `History` sets how many seconds of sound the stack shows, and with it the speed at which the lines travel.

## Playing to the music

The analysis splits the frequency range that is playing into as many Mel bands as there are lines (`Line Count`). Mel bands are spaced as the ear hears pitch. Each band is measured against the music's own recent level, not against a fixed threshold. Its level is half its own 2.5 s average (the calm base) and half the amount above that average (the accent). So quiet and loud recordings both work, and no single band or style sets the scale. The method and its values come from Night Sky.

`Time Axis` decides what a line is:
- **Front to Back**, **Back to Front** (flow): every line is one moment, and the bands lie across each mountain. A new line appears at the front (or back) every `History` / `Line Count` seconds, and the range flows away from it.
- **Left to Right**, **Right to Left** (scrolling): every line is one band, the lowest at the front. Its history runs across each mountain, the newest moment on the side named first.

All other sliders can be played with Arena's FFT, BPM Sync or a timeline.

## Parameters

- `Scale` (0 to 10, default 1): size of all elements relative to the output height.
- `Spectrum In`: the audio source.

**Sound Input**
- `Boost` (0 to 20, default 1): gain on top of the automatic level.
- `Gate` (0 to 1, default 0.05): band levels below this stay flat.
- `Fade` (0.01 to 5, default 0.3): how long a band takes to sink back to 0, in seconds. The level rises within about 0.1 s.
- `Smoothing` (0 to 2, default 0.2): time constant of a low-pass on each band level, in seconds. Calms the lines without slowing them down much; 0 = off.
- `Band Balance` (0 to 1, default 0.5): what each band is measured against. 0 = its own loudest moment of the last seconds: every band moves as much as the others, quiet high bands included. 1 = the loudest band of the last seconds: the loud bands of the moment stand out, quiet ones stay low. Both are the music's own level; the reference levels fall back over about 10 s.

**Lines**
- `Line Count` (1 to 64, default 48): lines per stack, and the number of sound bands.
- `Line Width` (0 to 0.2, default 0.005): thickness of the lines. Lines thinner than a pixel are drawn one pixel wide and dimmer, so they do not flicker.
- `Line Jitter` (0 to 0.2, default 0.003): a fine, steady trembling of every line, so no line is ever perfectly straight; 0 = smooth. In flow it belongs to the line's moment and travels with it; in scrolling it runs with the history.
- `Amplitude` (0 to 4, default 0.3): how high a band at full level lifts its line.
- `Base Hill` (0 to 1, default 1): 1 = the full band levels. Towards 0 the floor shared by all bands at that moment (the mean of the quietest quarter) is taken away, so only what stands out rises: a steady tone stays up, a broad wash of sound flattens.
- `Time Axis` (Front to Back, Back to Front, Left to Right, Right to Left; default Front to Back): see Playing to the music.
- `Band Layout` (Low to High, Center Out; default Low to High): flow only. Low to High: low bands on the left of each mountain, high bands on the right. Center Out: the low bands in the middle, mirrored to both sides.
- `Band Blend` (0 to 1, default 0): each band takes in its neighbours with a Gaussian weight (width up to 3 bands at 1), so a swing runs through several lines. A broad level stays as high as it was.
- `History` (0.5 to 60, default 20): seconds of sound the stack shows. Flow: from the newest line to the oldest. Scrolling: across the width of a mountain.
- `Back Edge Stutter` (0 to 64, default 0): number of lines at the back edge that jump instead of flowing. In flow they keep showing the moment at the edge of that zone, so their shape keeps changing while they move. In scrolling their history stands still and jumps on every `History` / `Line Count` seconds; 0 = off.

**Mountains**
- `Mountain Count` (1 to 32, default 1): mountains side by side; each one shows all bands (flow) or the whole history (scrolling).
- `Mountain Spacing` (-20 to 20, default 0.3): gap between neighbouring mountains, edge to edge. 0 = touching, negative = overlapping; overlapping mountains blend without a seam.
- `Mountain Width` (0 to 20, default 0.9): width of each mountain. Outside the mountains the lines lie flat.
- `Mountain Edge` (0 to 1, default 0.4): share of each mountain half that eases softly into the flat line; 0 = a hard edge.

**Stack**
- `Stack Count` (1 to 8, default 1): stacks of lines one behind the other; each shows the same sound.
- `Stack Height` (0 to 20, default 1.4): distance from the first to the last line of a stack, whatever the `Line Count`.
- `Stack Spacing` (0 to 10, default 0.2): gap between neighbouring stacks; 0 = the next stack goes on at line spacing.
- `Stack Tilt` (-180 to 180, default 0): tilt of the ground the lines stand on, seen through a normal lens (50 mm). 0 = lines straight above one another, as in a plot; towards 90 the ground tilts back into the picture; beyond 90 the stack is seen from behind. Negative values hang the mountains down like a landscape on a ceiling.

**Color**
- `Line Color` (default white): colour of the lines at rest.
- `Peak Color` (default white): colour the lines move towards as they rise; at full level the line has this colour.
- `Hue Variation` (0 to 180, default 0): random hue turn per line, in degrees; white and grey stay as they are.

**Backdrop**
- `Backdrop On` (default on): off gives alpha: the lines over the layers below. Each line still hides the lines behind it.
- `Backdrop Color` (default black): the ground and the space between the lines.

All sliders are safe at their extremes: no NaN, no frozen picture. At `Amplitude` 4 with eight stacks the mountains reach far out of the frame.

## How it works

1. **Analysis**: learns the used frequency range (it widens quickly and narrows again over 20 s) and splits it into `Line Count` Mel bands. Each band is divided by its own peak of the last seconds (adaptive whitening, as in onset detection: Stowell & Plumbley 2007, Böck et al. 2012); `Band Balance` mixes this with the shared peak of all bands. Then the level of base and accent, gate, rise, fade and `Smoothing`.
2. **History**: a ring of 120 seconds with 60 moments per second. Every frame writes all moments since the last frame, so a dropped frame leaves no gap, and the values between two frames are interpolated, so there are no steps below 60 fps.
3. **Drawing**: every line is a smooth curve (Catmull-Rom) through the band values. It hangs like a curtain from its baseline to its curve. Walked from the nearest line to the farthest, the first curtain that reaches a pixel hides everything behind it (floating horizon). `Stack Tilt` puts the lines on a ground seen through a 50 mm lens.

## Any surface

- Follows the surface model: height is the reference, width shows more or less scene, nothing is stretched.
- `Scale`: 1 for one projector or any single screen; ⅓ for three stacked to keep the line spacing.
- Anchors: the stack and its mountains sit at the centre. The lines run across the whole width; outside the mountains they lie flat. To fill a wide surface with mountains, raise `Mountain Count` or `Mountain Width`.
- Size-dependent parameters: line width, jitter and line spacing are in scene units and scale with the output height.
- Notes: a clip takes the composition size when it is loaded and keeps its size when the composition changes. To change it, set `Width`/`Height` on the clip in Arena or reload the clip.

Tested sizes (Arena):

| Size | Aspect | Result |
|---|---|---|
| 1920×1080 | 16:9 | ok |
| 5760×1080 | 3 side by side | ok; lines across the whole width, mountain in the middle |
| 1920×3240 | 3 stacked | ok; the mountain fills the narrower width |
| 1080×1920 | 9:16 | ok |
| 4096×512 | 8:1 | ok; clean thin lines |
| 512×512 | 1:1 | ok |

## Known issues

See the [issues](https://github.com/S-Mazu/WirePatches/issues).

## Changelog

- 2027-01-01: `licenseName` set to GPL-3.0-or-later (#172).
- 2026-12-12: First version. Tested in Arena with tones, silence and songs of different kinds (Joy Division, Mick Harvey, Nina Simone, Agnes Obel), in all four `Time Axis` modes, sliders at both extremes, at all six sizes, with `Backdrop` off over an image, frame rate at 1920×1080 and clip restart.

---

Author: Stefan Mazur, https://github.com/S-Mazu/WirePatches
