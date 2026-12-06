# Glossary

Fixed terms for control names. Every patch and every revision uses only these.

- **Consistent names**: the same thing has the same name in every patch.
- New terms are added only after the names have been extracted from the patches and reconciled; never guessed.
- Label length: at most 20 characters (see [PATCH_RULES.md](PATCH_RULES.md), "Controls").

## Terms

| Term | Meaning | Rule |
|---|---|---|
| `Clock` | Controls the speed of the patch | Label exactly `Clock`. Directly after `Scale`, not in any group. Only for patches with a sequence (e.g. Rolling Landscape). Physical effects whose look breaks when slowed down or sped up (e.g. fire) have no `Clock`. Decide case by case for effects where slow motion just shows less action (e.g. Autumn Wind). |
| `Backdrop` | Background behind the source | Group `Backdrop` containing `Backdrop On` and `Backdrop Color`. |
| `Physics` | All physics and motion settings of a patch | One group `Physics` holding all of them. |
| `Scale` | Size of all elements relative to the output height (surface model) | Label exactly `Scale`. Default 1, wide range. First parameter of every patch, not in any group. |
| `Sound Input` | Audio input and its conditioning | Group `Sound Input`. `Spectrum In` is its first entry, followed by `Boost`, `Gate`, `Fade`, then patch-specific controls. |
| `Performance Cap` | Upper limit of simultaneous items, for performance only | Default high. The README states that on very large surfaces it can limit the density. |
| `Seed` | Random start value | |
| `Light Source` | Where the light comes from | Angle as in "Angles": 0 = right, 90 = up, 135 = top left. Describes the position of the source, so it is not a `Direction`. |

## Naming patterns

`<Element>` is the thing the control acts on (e.g. `Fan`, `Leaf`, `Ring`). If the prefixed label exceeds 20 characters, drop the prefix; the group name identifies the element.

| Pattern | Meaning | Rule |
|---|---|---|
| `<Element> X`, `<Element> Y` | Position of an element | |
| `<Element> Z` | Depth | Only for depth in a scene with parallax. |
| `<Element> Size` | Size of an element | Relative to the output height, multiplied by `Scale`. Exception: elements that are points without a real size (stars) use a factor instead, 1 = the default look (`Star Size` in Rolling Landscape and Night Sky). |
| `<Element> Count` | Explicit number of parts of one object (rays, blades, layers, copies) | Does not grow with the surface. |
| `<Element> Density` | Population: amount per reference area (output height × output height at `Scale` 1) | Grows with the surface. |
| `<Element> Width` | Thickness of a line (line, edge, outline, border, ray, ring) | Relative to the output height, multiplied by `Scale`; never pixels. |
| `<Element> Width`, `<Element> Height` | Dimensions of an element, used as a pair | Relative to the output height, multiplied by `Scale`; never pixels. |
| `<Thing> Direction` | Where something moves or points to (wind, fall, flight) | Angle as in "Angles", 0 to 360. Always where it goes, never where it comes from. |
| `<Thing> Direction Z` | Where something moves in depth, for a scene with real depth (e.g. wind towards the viewer) | Angle as in "Angles", 0 to 360, together with `<Thing> Direction`: 0 = away from the viewer into the depth (tailwind), 180 = towards the viewer (headwind), 90 = in the picture plane along `<Thing> Direction`, 270 = in the picture plane against it. |
| `<Element> Rotation` | Orientation of an element | Angle as in "Angles", -180 to 180. 0 = the element's rest position. |
| `<Element> Tilt` | Tilt of a flat element out of the picture plane, into depth | Angle as in "Angles", -180 to 180. 0 = facing the viewer, 90 = seen edge-on with its top edge turned away. `Rotation` turns in the picture plane, `Tilt` out of it. |
| `<Element> Aspect` | Proportions of a shape | |
| `<Element> Spacing` | Distance between copies | Relative to the output height, multiplied by `Scale`; never pixels. |
| `<Element> Opacity` | Opacity of an element | Plural for several elements (`Strings Opacity`), singular for one (`Moon Opacity`). Only for elements that cover what lies behind them (moon, dust, clouds); light uses `<Element> Brightness`. |
| `<Element> Brightness` | Brightness of an element that gives light (glow, aurora, nebula) | 0 = off. Plural for several elements, singular for one, as with `Opacity`. |
| `<Element> Color` | Color of an element | |
| `<Element> Life` | Lifetime of emitted elements | |
| `<Element> Twinkle` | Flicker of each element on its own, as stars twinkle | 0 = steady. Strength of the flicker, not its speed. |
| `<Force> Strength` | Strength of a force or of a reaction (`Wind Strength`, `Fall Strength`, later e.g. `Wave Strength`) | 0 = no effect. Negative only where the reverse makes sense. |
| `<Element> On` | Switches an element on or off | |
| `<Event>` | Starts an event (`Shooting Star`, `Lightning`) | Label is the event's name alone. 0 to 2, default 0: every rise through 1 starts one event, and the value must fall below 1 before the next one. Nothing else in the patch decides when an event starts. Made for Arena's FFT, BPM Sync, a timeline or MIDI; In, Out and Gain of the phase source fit how early or late it triggers. |
| `Show <X>` | Helper view or overlay (`Show Input`, `Show Meter`) | |
| `Scatter` | Random offset per copy | Stable over time, in reference units multiplied by `Scale`. |
| `Spread` | Random range around a point or direction | |
| `<Property> Variation` | Random deviation per item | Stable over the item's life, as a share of the base value. Hue in degrees. |

## Angles

One convention for every angle in every patch:

- 0 = to the right, 90 = up, 180 = to the left, 270 = down. Positive turns are counter-clockwise.
  Example: rising smoke is 90; an element at `Rotation` 90 that pointed right now points up.
- Directions (`<Thing> Direction`): 0 to 360, where something goes.
  In depth (`<Thing> Direction Z`): 0 = away from the viewer, 180 = towards the viewer, 90 = along `<Thing> Direction` in the picture plane.
- Rotations (`<Element> Rotation`): -180 to 180, one full turn with the rest position in the middle.
- Tilts (`<Element> Tilt`): -180 to 180; 0 = facing the viewer, 90 = edge-on.
  Amounts of turning that are not an orientation (e.g. `Blade Twist`) may exceed one turn.
- Spans (`Spread`, `<Element> Fill`, `Hue Range`): 0 to 360; `<Property> Variation` 0 to 180.
- Hue: 0 to 360 on the color wheel.
- Not used as labels: `Angle`, `Dir`.

## Units

- Time is in seconds and angles are in degrees; labels carry no unit for them.
- Other units are named in the label: `(Hz)`.
