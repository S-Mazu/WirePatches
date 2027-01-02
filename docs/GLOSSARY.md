# Glossary

Fixed terms for control names. The same thing has the same name in every patch. New terms are added only after the names have been extracted from the patches and reconciled; never guessed.

## Control order

1. `Scale`
2. `Clock`, if the patch has one
3. `Show Field`, in patches that use the Motion Bridge
4. `Spectrum In`, in patches that react to sound
5. The groups. Patches that use the Motion Bridge start with `Field`.

Items 1 to 4 are not in any group.

## General

- `<Element>` is the thing the control acts on (`Fan`, `Leaf`, `Ring`). If the label exceeds 20 characters, drop the prefix; the group names the element.
- Plural for several elements (`Strings Opacity`), singular for one (`Moon Opacity`).
- Lengths (size, width, height, spacing, offset) are in scene units ([PATCH_RULES](PATCH_RULES.md), "Surface model"). Never pixels.
- Time is in seconds, angles are in degrees as in "Angles"; labels carry no unit for them. Other units are named in the label: `(Hz)`, `(fps)`.

## Terms

| Term | Meaning | Rule |
|---|---|---|
| `Scale` | Size of all elements relative to the output height | Default 1, wide range. |
| `Clock` | Speed of the patch | Only for patches with a sequence (e.g. Rolling Landscape). No `Clock` for physical effects whose look breaks when slowed down or sped up (fire). Case by case where slow motion just shows less action (Autumn Wind). |
| `Spectrum In` | Sound source | |
| `Sound Input` | Group: conditioning of the sound | `Boost`, `Gate`, `Fade`, then patch-specific controls. |
| `Physics` | Group: all physics and motion settings | |
| `Backdrop` | Group: background behind a source | |
| `Performance Cap` | Upper limit of simultaneous items, for performance only | Default high. The README states that on very large surfaces it can limit the density. |
| `Seed` | Random start value | |
| `Light Source` | Position of the light, as an angle | Not a `Direction`. |
| `History` | How many seconds of sound a patch shows at once | |
| `Smoothing` | Time constant of a low-pass on a sound level | In `Sound Input`, after `Fade`. 0 = off. |
| `Sharpness` | Sharpness of a projected image (light through glass, a lens) | 1 = sharp, lower values blur. |
| `Drawing Rate (fps)` | How many new drawings per second a patch makes from a running clip | The highest value redraws every frame. Without effect while `Beat Sync` is on. |
| `Beat Sync` | Switch: the pace follows Arena's tempo instead of a rate | If the tempo stands still, so does the picture. |
| `Drawings per Beat` | New drawings per beat while `Beat Sync` is on | Steps 1/4, 1/2, 1, 2, 4, 8. |
| `Shadow Lift` | Brightens the dark places of the clip for the drawing only, so that what is hidden there gets drawn | 0 = off. The clip itself stays as it is. |
| `Cutout` | Switch: people are cut out of the clip and drawn apart from the rest | Off = the whole picture is treated alike. |
| `Scenery Opacity` | Opacity of what is drawn around the people who are cut out | 0 = only the people. Without effect while `Cutout` is off. |
| `Look` | Choice: the style in which the whole patch draws (`Pencil`, `Scratch`, `Ink Brush`) | All other controls act in every look. Also the name of its group. |
| `Background` | Choice: what lies behind the drawing of an effect | `Off` = transparent. Sources have the group `Backdrop` instead. |
| `Frame` | Switch: draws the edge of black bars in the clip as a frame | |

## Naming patterns

| Pattern | Meaning | Rule |
|---|---|---|
| `<Element> X`, `<Element> Y` | Position | |
| `<Element> Z` | Depth | Only in a scene with parallax. |
| `<Element> Size` | Size | Point-like elements (stars) use a factor instead, 1 = default look. |
| `<Element> Count` | Number of parts of one object (rays, blades, layers, copies) | Does not grow with the surface. |
| `<Element> Density` | Amount per reference area (output height × output height at `Scale` 1) | Grows with the surface. |
| `<Element> Width` | Thickness of a line (line, edge, outline, border, ray, ring) | |
| `<Element> Width`, `<Element> Height` | Dimensions of an element, used as a pair | |
| `<Element> Aspect` | Proportions of a shape | |
| `<Element> Spacing` | Distance between copies | |
| `<Thing> Direction` | Where something moves or points to | Where it goes, never where it comes from. |
| `<Thing> Direction Z` | Where something moves in depth | Together with `<Thing> Direction`. |
| `<Element> Rotation` | Orientation in the picture plane | 0 = rest position. |
| `<Element> Tilt` | Tilt out of the picture plane | |
| `<Element> Opacity` | Opacity of an element that covers what lies behind it (moon, dust, clouds) | Light uses `Brightness`. |
| `<Element> Brightness` | Brightness of an element that gives light (glow, aurora, nebula) | 0 = off. |
| `<Element> Color` | Color | |
| `<Element> Life` | Lifetime of emitted elements | |
| `<Element> Twinkle` | Flicker of each element on its own | 0 = steady. Strength, not speed. |
| `<Element> Jitter` | Fine, steady trembling of an element's shape | 0 = smooth. Strength, not speed. |
| `<Element> Threshold` | How strong something in the clip must be before the element is drawn (`Line Threshold`, `Hatching Threshold`) | Higher = less of the element. |
| `<Force> Strength` | Strength of a force or reaction (`Wind Strength`, `Fall Strength`) | 0 = no effect. Negative only where the reverse makes sense. |
| `<Thing> Speed` | Speed of a motion that runs in real time (`Ripple Speed`, `Wave Speed`) | 0 = stands still, 1 = the reference speed the README names. For patches without `Clock`. |
| `<Element>` | Switches an element on or off (`Cutout`, `Frame`) | The label never contains `On` or `Off`; the switch shows them. |
| `<Event>` | Starts an event (`Shooting Star`, `Lightning`) | Label is the event's name alone. 0 to 2, default 0: every rise through 1 starts one event; the value must fall below 1 before the next one. Nothing else in the patch starts it. Made for Arena's FFT, BPM Sync, a timeline or MIDI. |
| `Show <X>` | Helper view or overlay (`Show Field`, `Show Meter`) | |
| `Scatter` | Random position offset per item | Stable over time. |
| `<Property> Variation` | Random deviation per item from the base value, ± | Stable over the item's life. Share of the base value; angles and hue in degrees. |

## Angles

- 0 = right, 90 = up, 180 = left, 270 = down. Positive turns are counter-clockwise. Example: rising smoke is 90.
- `Direction`: 0 to 360.
- `Direction Z`: 0 to 360. 0 = away from the viewer (tailwind), 180 = towards the viewer (headwind), 90 = in the picture plane along `Direction`, 270 = against it.
- `Rotation`: -180 to 180.
- `Tilt`: -180 to 180. 0 = facing the viewer, 90 = edge-on with the top edge turned away.
- `Light Source`: 0 to 360, like `Direction`, but the position.
- Amounts of turning that are not an orientation (e.g. `Blade Twist`) may exceed one turn.
- Spans (`<Element> Fill`, `Hue Range`): 0 to 360. `<Property> Variation`: 0 to 180.
- Hue: 0 to 360.
- Not used as labels: `Angle`, `Dir`.
