# CLAUDE.md

**Change this file only when the user explicitly instructs it.**

## Working principles

1. **The user's vision comes first.** Build what the user envisions, even when a cheaper or easier way exists. Never fall back to a simpler solution silently or present it as good enough. If something is technically impossible, say so and back it with sources or a test.
2. **Research before guessing.** Before choosing a value, a method or a fix, look for known solutions: documentation, datasheets, specifications, examples. In the past, Claude proposed poor solutions where a much better one was a single search away; this must not happen again. Measure and try only when research has failed, and say so.
3. **Plan in plan mode.** All coding and building (patches, shaders, tools, rebuilds, fixes) is planned in plan mode and approved by the user before any file is changed.
4. **Sound reactions fit any music.** Never build a reaction around one genre, and never use techno as reference or test material. Measure each reaction against the music's own recent level, not against fixed thresholds. Test with several kinds of recordings before reporting a reaction as working.

## Language

- Everything in the repo is **English**: code, comments, patch descriptions, READMEs, issues, commit messages.
- In chat, reply in the language the user writes in.

## Working environments

- Cloud sessions only work on git and docs. No changes to `.wire` or `.fs` files.
- Claude Code tests every patch thoroughly in Wire and Arena before reporting it as working.

## Repository layout

```
/
├── CLAUDE.md                 this file
├── README.md                 overview: sources, effects, examples, tools (one line each, link to the folder)
├── LICENSE
├── .gitignore
├── sources/<Patch Name>/     source patches, one folder per patch, self-contained
│   ├── <Patch Name>.wire
│   ├── <Patch Name>.cwired   compiled version, for users without an up-to-date Wire
│   ├── README.md
│   └── Resource/             all other required files (*.fs, *.py, images, …), as Wire's Consolidate lays them out
├── effects/<Patch Name>/     effect patches, same layout as sources
├── examples/<Example Name>/  patches that demonstrate a technique (e.g. Scaler)
├── tools/<Tool Name>/        programs outside Wire that feed patches (e.g. a sensor bridge)
├── archive/<Name>/           patches, examples and tools that are no longer developed but kept (e.g. Kinect)
└── docs/
    ├── PATCH_RULES.md        rules for patches, examples and tools
    ├── GLOSSARY.md           fixed control names, naming patterns, units
    └── templates/            README templates and checklists: Source.md, Effect.md, Example.md, Tool.md
```

Top-level folders are lowercase. Patch, example and tool folders keep their names with spaces.

## Patch rules and glossary

Binding for Claude:

@docs/PATCH_RULES.md

@docs/GLOSSARY.md

## Editing `.wire` files

- Wire patches are built and edited via MCP.
- Edit a `.wire` file by hand only where MCP cannot do it (e.g. resetting absolute shader paths). Keep the tab-indented formatting, do not renumber nodes, and validate afterwards with `python3 -m json.tool "<file>.wire" > /dev/null`.

## Issues

All bugs, tasks and ideas live in GitHub Issues in `S-Mazu/WirePatches`.

**Keep issues lean.** Fixing beats documenting.
- Report findings in chat first. Create an issue only when the user agrees, or when the work clearly cannot be done right away.
- No parent issues or sub-issue trees unless the user asks for them.
- Do not document problems in patches that may still be deleted.
- **Title**: starts with the patch, example or tool name, as in commits: `Autumn Wind: leaves vanish at the left edge`.
- **Labels** (lowercase):
  - Type: `bug`, `enhancement`, `documentation`, `idea`, `question`, `invalid`.
  - `claude`: an issue the user hands to Claude. Bring these up at the start of each planning phase and agree on scope before starting. Remove the label when the issue is closed.
  - `stefan`: work for the user. Claude adds it and assigns the issue to `S-Mazu`.
  - If another label is needed, ask the user.
- **Closing**: always with a reason (`completed`, `not_planned`, `duplicate`) and a reference to the fixing commit.

## Commits

- English, imperative mood, prefixed with the patch name where applicable: `Twirl: fix aspect handling`.
- Keep `README.md` (root) in sync when adding, renaming, moving, archiving or removing a patch, example or tool.
- Change `docs/PATCH_RULES.md` and `docs/GLOSSARY.md` only when the user explicitly instructs it, like this file.
- One branch per task (issue or instruction), named `claude/<topic>`. In a cloud session, use the branch the session assigns.
- One commit per patch, referencing its issue with `Refs #<n>`.
- Before opening a PR, compile every source and effect changed on the branch (`.wire`, `.fs` or any other resource) and put the result next to its `.wire`, in the patch's commit:
  `"C:\Program Files\Resolume Wire\Wire.exe" compile "<Patch Name>.wire" -o "<Patch Name>.cwired"`
- One PR per branch, closing its issues with `Fixes #<n>`.
- Claude merges only when the user explicitly says so.

## Reference documentation

Resolume publishes no PDF manual since version 7; the documentation is web-based.

**Wire** ([index](https://resolume.com/support/en/wire)):
- [Introduction](https://resolume.com/support/en/wire-introduction)
- [User Interface](https://resolume.com/support/en/wire-user-interface)
- [Nodes](https://resolume.com/support/en/wire-node-anatomy): node types; signal, event and attribute flow
- [Integration with Arena/Avenue](https://resolume.com/support/en/wire-resolume-integration): exposed controls, bit depth, resolution
- [Saving & Sharing](https://resolume.com/support/en/wire-saving-consolidating): resource handling when sharing patches
- [Fast Patching](https://resolume.com/support/en/fast-patching)
- [Slices](https://resolume.com/support/en/wire-slices)
- [MIDI](https://resolume.com/support/en/wire-midi)
- [OSC](https://resolume.com/support/en/wire-osc)
- [FFT](https://resolume.com/support/en/wire-fft)
- [Syphon and Spout](https://resolume.com/support/en/wire-syphon-and-spout)
- [ISF](https://resolume.com/support/en/isf)
- [Release notes](https://resolume.com/update/releaseNotes_updates_wire.html): check for new nodes and behavior changes

Each Wire node also ships with an example patch, opened from the node's context menu or the node panel.

**Arena/Avenue**:
- [Support index](https://resolume.com/support/en)
- [Arena/Avenue articles](https://resolume.com/support/avenue-arena)

**ISF**:
- [ISF specification](https://github.com/mrRay/ISF_Spec): `RENDERSIZE`, passes, imported images (paths relative to the `.fs` file)
- [isf.video](https://isf.video/): editor, examples
