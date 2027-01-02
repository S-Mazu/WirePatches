# WirePatches

A collection of [Resolume Wire](https://resolume.com/software/wire) patches for Resolume Arena/Avenue, mostly built with Claude via MCP.

## Sources

Patches that render their own image. In Arena they fill a clip slot.

| Patch | Description |
|---|---|
| [Bass Strings](sources/Bass%20Strings/) | Four double bass strings vibrate with the music, one frequency band per string. |
| [Flower Sax](sources/Flower%20Sax/) | A Len Lye–style instrument of your choice blows seven kinds of flowers into the room. |
| [Geo Tiles](sources/Geo%20Tiles/) | Tile collage of 67 flat geometric motifs in three colors. |
| [Lye Swing](sources/Lye%20Swing/) | Painted big-band score after Len Lye; five shapes follow the music, one per sound band. |
| [Night Sky](sources/Night%20Sky/) | Realistic-looking fantasy night sky with stars, Milky Way, nebulae, a NASA moon and a comet; an aurora dances to the music, heat lightning and shooting stars are played from Arena. |
| [Pride Flag](sources/Pride%20Flag/) | A flag moves lightly in the wind: Rainbow, Straight Ally or Progress. |
| [Rolling Landscape](sources/Rolling%20Landscape/) | Art Deco night skyline of the 1930s as scrolling parallax silhouettes. |
| [Scale Colors](sources/Scale%20Colors/) | Shows which of the 12 tones of the octave are sounding right now. |
| [Stud Mosaic](sources/Stud%20Mosaic/) | Brick mosaic of 1×1 pieces in square blocks, each laid by a symmetry rule or a motif family; a trigger re-lays blocks piece by piece. |
| [Unknown Pleasure](sources/Unknown%20Pleasure/) | Densely stacked lines rise into mountains with the music, band by band, flowing back line by line or writing each band's history. |

## Effects

Patches that process the clip below. In Arena they go onto a clip, layer, group or the composition.

| Patch | Description |
|---|---|
| [Aqua Light](effects/Aqua%20Light/) | The light of an H2O water-effect projector: one spot of rippling water light with core and falloff, rippled or crumpled glass, sharp or soft, flowing and turning. |
| [Autumn Wind](effects/Autumn%20Wind/) | 16 kinds of items (leaves, hats, newspapers, …) drift through a real space over the clip, across the picture, towards or away from the viewer, with gusts, tumble and eddies. |
| [Deco Fan](effects/Deco%20Fan/) | One Art Deco fan of rays and rings; add it several times for several fans. |
| [Deco Marquee](effects/Deco%20Marquee/) | Art Deco theatre frame with chasing marquee lamps. |
| [Droste Spiral](effects/Droste%20Spiral/) | The clip winds into itself as an endless spiral, rectangular or round, with or without a black bar along the seam; it turns and zooms without end. |
| [Fire Edges](effects/Fire%20Edges/) | Flames and smoke grow from the edges of the frame, from a glow to an inferno. |
| [Fire Mask](effects/Fire%20Mask/) | The brightness of the clip decides what burns: logos, text, silhouettes. |
| [Fire Point](effects/Fire%20Point/) | Flames and smoke rise from one burning shape: point, square or heart. |
| [Galaxy](effects/Galaxy/) | A glowing, twinkling galaxy over the clip that turns, morphs from spiral to bar, ellipse or chaos, and lets supernovae flash on a trigger. |
| [Iris Diaphragm](effects/Iris%20Diaphragm/) | Mechanical blade iris with overlapping blades that closes over the clip. |
| [Motion Bridge - Autumn Wind](effects/Motion%20Bridge%20-%20Autumn%20Wind/) | Autumn Wind on the Motion Bridge field: the same 16 kinds of items in the same space; motion stirs them up, stillness holds them. The field lies freely in the picture, flat or on the floor. |
| [Motion Bridge - Fabric Wind](effects/Motion%20Bridge%20-%20Fabric%20Wind/) | Ribbons of fabric (rags, silk, velvet, …) blow in the wind over the floor or across the screen, flow around whatever stands there and flutter where something moves; driven by the Motion Bridge field. |
| [Motion Bridge - Fireflies](effects/Motion%20Bridge%20-%20Fireflies/) | Fireflies blink and fly about, swarm around whoever stands still and flee from motion; `Reverse` swaps the roles; driven by the Motion Bridge field. |
| [Rotoscope](effects/Rotoscope/) | The clip drawn by hand, with a pencil on white paper, scratched into black film or with an ink brush: few clear lines, people cut out, hatching in the shade, redrawn at its own pace or on the beat. With presets after a-ha's "Take On Me", Len Lye and Hakuin. |
| [Star Globe](effects/Star%20Globe/) | Glowing points over the clip: fireflies across the frame, or stars in a vessel that fall, collide and simmer. |
| [Water Drops](effects/Water%20Drops/) | View onto water over the clip: drops, stones or hearts fall in and send out rings that bend the picture. |

## Examples

Patches without show content that demonstrate a technique for building patches.

| Example | Description |
|---|---|
| [Scaler](examples/Scaler/) | Shows live how our patches handle oversized surfaces: height as the reference, `Scale`, anchors. |
| [Field Viewer](examples/Field%20Viewer/) | Shows the Motion Bridge field texture as it arrives in a clip effect on the Spout clip and measures the bridge contract: size, band position, frames per second, time since the last frame. For checking the bridge in Arena. |

## Tools

Programs that run outside Wire and feed patches.

| Tool | Description |
|---|---|
| [Motion Bridge](tools/Motion%20Bridge/) | Reads a 2D lidar (LDROBOT STL-27L or STL-19P) and sends patches a Spout texture that says where in a drawn area something is and where something moves (occupancy and motion). Mouse-driven room map, simulated objects for testing. |

## Archive

No longer developed, kept for reference. Not maintained and not tested with current versions.

| Name | Kind | Description |
|---|---|---|
| [Kinect](archive/Kinect/) | tool | Discontinued 2026-11-08. Sent the outlines and skeletons of people from a Kinect v2 to Arena and Wire via Spout. Replaced by the [Motion Bridge](tools/Motion%20Bridge/). |

## Installation

Copy a patch folder (e.g. `effects/Fire Mask/`) into your Wire patches folder (`Documents/Resolume Wire/Patches/`). Keep all files of the folder together. Tools have their own installation steps in their README.

## Bugs and ideas

Use the [issues](https://github.com/S-Mazu/WirePatches/issues). Issue titles start with the patch, example or tool name.

## Building patches

- [Patch rules](docs/PATCH_RULES.md): self-contained folders, paths, surface model, controls
- [Glossary](docs/GLOSSARY.md): fixed control names and naming patterns
- [Templates](docs/templates/): READMEs and checklists for sources, effects, examples and tools

## License

[GNU General Public License](LICENSE), version 3 or later (`GPL-3.0-or-later`), with an [additional permission](LICENSE-EXCEPTION.md) to run and pass on the patches together with Resolume Wire, Arena and Avenue. Code by others keeps its own license, named in the README of the patch.

Until 2027-01-01 the repository was in the public domain (Unlicense). Versions published before then stay available under those terms.
