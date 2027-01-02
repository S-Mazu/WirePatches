# Patch rules

For `sources/` and `effects/`. Examples, tools and the archive: see the last section. Control names follow the [glossary](GLOSSARY.md).

## Folder, names and paths

- A patch folder contains everything the patch needs (`.wire`, `.fs`, scripts, images). Copying the folder must be enough.
- Folder name = patch name = `.wire` file name, with spaces. No version or status in names; git is the history.
- A patch that needs a tool is named `<Tool Name> - <Patch Name>`.
- No absolute paths anywhere. Shaders are referenced as `Resource/<Shader>.fs`, relative to the `.wire` file.
- Wire stores a shader set by absolute path as absolute. Before every commit, run from the repository root; it must return nothing:
  ```bash
  grep -alE '(^|[^A-Za-z])[A-Za-z]:[\\/]|/Users/|/home/|OneDrive' */*/*.wire */*/*.fs */*/*.py */*/Resource/*.fs */*/Resource/*.py 2>/dev/null
  ```

## Surface model

Every patch works on one projector and on three projectors side by side or stacked.

1. **Height is the reference.** Everything scales with the output height. The width only decides how much of the scene is visible. Nothing is stretched.
2. **`Scale`** multiplies all sizes, distances and speeds. Default 1. A smaller `Scale` shows more scene.
3. **Full width.** Content fills the whole width (generated, repeating or distributed).
4. **Anchors.** Each element has an anchor (bottom, top, left, right or center); its offset from the anchor is in scene units. Percent of the frame only for zones that are meant to grow with the frame.

The implementation is binding, as in [Scaler](../examples/Scaler/):
- Wire: one `Camera 2D` with `zoom = clamp(1/aspect, 1, 1000000) × safeScale`, where `safeScale = clamp(Scale, 0.001, 1000)`, connected to every render node of the final picture.
- ISF: one transform at the start of `main()`, as in [Rolling Landscape](../sources/Rolling%20Landscape/): `ppu = 0.5 × RENDERSIZE.y × safeScale`, `p = (gl_FragCoord.xy − 0.5 × RENDERSIZE) / ppu`. All quantities in these scene units. Never multiply by `Scale` by hand.
- Visible area: y ±1/`safeScale`, x ±aspect/`safeScale`.
- Read the output size at runtime (`Patch Info`, `RENDERSIZE`). No hard-coded resolutions, no pixel units.
- The README states: a clip keeps the size it was loaded with. To change it, set `Width`/`Height` on the clip or reload it.

## Content

- No illegal, religious or political symbols, at any setting or seed. A plus cross is allowed, a Latin cross is not.
- Generators exclude them by design (e.g. a motif with rotational symmetry and no mirror axis can form a swastika). Check a large sample of output before every commit.

## Controls

- No controls for what Arena already does for the whole clip (opacity, position, scale, rotation).
- Names from the glossary. Labels at most 20 characters.
- Related controls are grouped.
- Ranges wider than needed.
- NaN-safe: invalid values are caught inside the patch, never by narrowing a range. Stable at all slider extremes.

## Source and effect

- Source: `sources/`, `patch.meta.category` is `source`.
- Effect: `effects/`, category `effect`. No `Backdrop`.
- Effect: `Texture In` receives the clip below. It must be listed in the patch's input order, or Arena delivers a black 1×1 image. It is not shown in Arena.
- If the type changes, move the folder with `git mv`.

## Patches that use a tool

- Stable when the tool is not running: no motion, but no black, frozen or NaN output.
- The interface is defined in the tool README under `Output`; the patch README links to it.

## Metadata and README

- `patch.meta`: `author` Stefan Mazur, `mail` S.Mazur@cati-co.de, `url` https://github.com/S-Mazu/WirePatches, `licenseName` GPL-3.0-or-later. `identifier` unique per patch.
- Every patch has a README based on [Source](templates/Source.md) or [Effect](templates/Effect.md). A change to one template is made in both.
- The `description` in the `.wire` file matches the README.
- Every patch change updates its README in the same commit, including `Last updated` and the changelog.
- Code by others: only under a license compatible with GPL-3.0-or-later. Its copyright and license notice stays in the file; the README names source and license.

## Examples, tools, archive

- **Example**: a Wire patch that demonstrates a technique. Patch rules apply; glossary and control rules where they fit. Template: [Example](templates/Example.md).
- **Tool**: a program outside Wire that feeds patches. Only "self-contained" and "no absolute paths" apply. Named by function, not by device; the device goes into the README under `Hardware`. Scripts directly in the tool folder, `requirements.txt` with versions, runtime data in `.gitignore`. Template: [Tool](templates/Tool.md).
- **Archive**: `git mv` to `archive/<Name>/`. The README starts with a note (since when, why, what replaces it) and a changelog entry; the root README lists it under "Archive". Only "no absolute paths" applies; do not fix or test archived work. Its issues are closed as `not_planned`. Delete only when the user says so.
