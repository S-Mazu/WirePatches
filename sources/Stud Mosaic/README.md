# Stud Mosaic

Stud Mosaic is a source: a brick mosaic of 1×1 pieces on a baseplate, laid in square blocks, with or without alpha. A trigger re-lays some of the blocks piece by piece.

Last updated: 2026-12-07

## Vision

A wall of brick mosaic as in the dot-tile art sets: square blocks of studs, each filled "at random, but with a system", laid next to each other. Square, round, half round, quarter round and triangular pieces in a few colours of one band, with the plate showing through between them. Most blocks share a ground colour, so the wall reads as one surface with motifs on it, not as a patchwork. On a trigger, a share of the blocks is taken apart and laid anew, one piece after the other, as if by hand.

## Requirements

- Resolume Wire / Arena: 7.29.0
- Inputs: none. `Swap` can be driven by Arena's BPM Sync, FFT, a timeline or MIDI.
- Performance: two ISF shaders, one of them a small state pass (1280×720, 32 bit). Not measured; light.

## Files

| File | Purpose |
|---|---|
| `Stud Mosaic.wire` | The patch |
| `Resource/StudMosaic.fs` | Designs every block and draws the pieces, the plate, light and shadow |
| `Resource/StudMosaicState.fs` | Keeps for every stud which design it shows and when it is re-laid; detects `Swap` events; keeps its state from frame to frame |

## Installation

1. Copy this whole folder into your Resolume Wire patches folder (`Documents/Resolume Wire/Patches/`).
2. No further setup required.

## Timing

`Clock` (0 to 1000, default 0) drives only the re-laying after a `Swap`: each piece of a chosen block changes at its own moment within `Swap Time` clock units.

- Start value: in Arena set the phase source of `Clock` to `Timeline` with `Duration` = 1000 s (about 1 clock unit per second).
- While `Clock` stands, nothing is re-laid; the picture stands still.
- Running `Clock` backwards undoes the re-laying; the jump from 1000 back to 0 of a looping timeline is seamless.

## Playing to the music

| Kind | Controls | How |
|---|---|---|
| An event per rise through 1 | `Swap` | Slider from 0 to 2. Every time the value rises through 1, `Swap Blocks` of the blocks are picked and re-laid; it has to fall below 1 again before the next one. BPM Sync with In 0 and Out 2 gives one swap per cycle; Arena's FFT gives one per peak. A block can be picked again while it is still being re-laid; it continues from what it shows at that moment. |
| A value for Arena | any other slider | Ordinary sliders. |

With Arena's FFT and a long `Swap Time`, many swaps overlap and the picture gets restless; use a short `Swap Time` or few `Swap Blocks` with FFT.

## Parameters

- `Scale` (0 to 10, default 1): size of all elements relative to the output height. At 1, one stud is 2 % of the output height.
- `Clock` (0 to 1000, default 0): see Timing.

**Grid**
- `Cell Count` (5 to 10, default 6): studs per block side, the same for all blocks.
- `Random Blocks` (0 to 1, default 0.1): share of the blocks that are filled completely at random (every stud its own piece, orientation and colour). 0 = only designed blocks.
- `Seed` (0 to 999, default 1): another mosaic with the same settings.

**Pieces**
- `Squares On`, `Circles On`, `Half Circles On`, `Quarter Circles On`, `Triangles On`, `Open Studs On` (default on): switch a kind of piece off. It is not left out but replaced by the next kind that is on, in the same colour: a quarter circle by a triangle in the same corner and the other way round; a square by a circle, a circle by a square; otherwise by the next kind on. A quarter circle or triangle that stands in for another piece grows from the corner facing the block centre, a half circle points away from it, so every block keeps its symmetry. An open stud (the plate shows) becomes a square in the background colour. With every kind off, only the bare plate shows.

**Colors**
- `Color Count` (1 to 12, default 4): the first N colours are used.
- `Color 1` … `Color 12`: preset as a band from blue-black over saturated blue and light blue to a very light blue, followed by accents. Gradients run along neighbouring colours in this order (`Color 1`, `Color 2`, `Color 3`, …), so the order matters.
- `Light Source` (0 to 360, default 135): where the light comes from (0 = right, 90 = up); sets the lit edges and the shadows of pieces and studs.

**Swap**
- `Swap` (0 to 2, default 0): event; see Playing to the music.
- `Swap Blocks` (0 to 1, default 0.2): share of the blocks picked on each swap.
- `Swap Time` (0 to 100, default 4): clock units over which the pieces of a picked block change; 0 = all at once.

**Backdrop**
- `Backdrop On` (default on): the baseplate with its studs. Off gives alpha: only the pieces with their shadows.
- `Backdrop Color`: colour of the baseplate.

All sliders are safe at their extremes: no NaN, no frozen picture. At very small `Scale` the studs get smaller than a pixel and blend into the average colour of their block.

## How it works

1. **Blocks**: the surface is a grid of `Cell Count` × `Cell Count` studs per block, anchored at the bottom left edge. Every block is designed on its own from its position, the `Seed` and how often it has been swapped.
2. **Colours**: most blocks share a ground colour: one of the two colours nearest to the middle brightness of the palette, switched by a slow field over the blocks (lighter and darker zones). A few blocks take another background. Each block adds a figure colour that stands out from its background and, from three colours on, an accent.
3. **Library**: a designed block is built by one entry of a library, all with at least one mirror axis.
   - The rule: the studs are grouped by the block's symmetry (fourfold mirrored, or mirrored on both axes); each group gets one piece, colour and orientation, mirrored into every stud of the group. A stud on a mirror axis only takes pieces that are symmetric to that axis.
   - 15 motif families, each with its own structure parameters (size, width, number of steps, corners, centre, kind of piece): gradients side to side and corner to corner; squares, circles and diamonds inwards; disc; ring; quarter circles from one, two or four corners; half circles from one or two edges; diagonal split; plus cross; frame; stripes; checker; dots. Compact motifs leave a margin and may get an ornament: dots in the corners, a dotted edge, or quarter circles in the corners that form whole circles where four blocks meet. Figures round off with quarter and half circles where they end.
   - Backgrounds mix square and round pieces on a fixed grid, with light dots sprinkled in, or show the bare plate.
4. **Laid by hand**: every piece sits slightly turned (up to 2°) and shifted on its stud and differs a little in brightness; fixed per piece, so nothing flickers.
5. **Swap**: the state pass keeps, for every stud, the design before and after the last swap and the clock time at which it changes. A new swap starts from what a stud shows at that moment, so overlapping swaps never jump.

## Any surface

- Follows the surface model: height is the reference, width shows more or less scene, nothing is stretched.
- `Scale`: 1 for one projector or any single screen; ⅓ for three stacked to keep the stud size.
- Anchors: the grid at the bottom left edge; blocks fill any width and height.
- The swap state covers 128 blocks across and 71 up; beyond that, blocks far apart share their swap timing. This only happens at very small `Scale`.
- Notes: a clip takes the composition size when it is loaded and keeps its size when the composition changes. To change it, set `Width`/`Height` on the clip in Arena or reload the clip. Reloading the clip starts the swap state fresh: every block shows its first design again.

Tested sizes (Arena):

| Size | Aspect | Result |
|---|---|---|
| 1920×1080 | 16:9 | ok |
| 5760×1080 | 3 side by side | ok |
| 1920×3240 | 3 stacked | ok at `Scale` ⅓ |
| 1080×1920 | 9:16 | ok |
| 4096×512 | 8:1 | ok |
| 512×512 | 1:1 | ok |

## Known issues

See [open issues for this patch](https://github.com/S-Mazu/WirePatches/issues?q=is%3Aissue+is%3Aopen+label%3Apatch%3Astud_mosaic).

## Changelog

- 2026-12-07: First version (#78). Library of a symmetry rule and 15 motif families, shared ground colours, mixed round and square pieces, pieces laid by hand, switches for each kind of piece, `Swap` event that re-lays blocks piece by piece over `Clock`. Tested in Arena at all six sizes, `Cell Count` 5, 6 and 10, `Color Count` 1, 2, 4 and 12, `Backdrop On` off, `Scale` 0.1, `Random Blocks` 1, BPM Sync and FFT on `Swap`; about 600 generated blocks of this version checked by eye for forbidden symbols.

---

Author: Stefan Mazur, https://github.com/S-Mazu/WirePatches
