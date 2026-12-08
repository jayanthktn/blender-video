# Scene brief format

Markdown briefs use `## Section` headers. Unknown sections are preserved as notes.

## Required sections (MVP)

- `# Scene: <title>` or title in first H1
- `## Format` — `3d` or `2d` (MVP: only `3d` executes)
- `## Duration` — seconds (integer)

## Common optional sections

- `## Environment` — free text (maps to preset when recognized)
- `## Characters` — bullets: `char_id: placement notes`
- `## Actions` — bullets (parsed; unsupported types fail validation)
- `## Camera` — free text (wide/medium/close hints)
- `## Lighting` — overrides default preset
- `## Visual style` — notes only in MVP

## Example

See `examples/minimal_scene/scene_001.md`.

## Defaults

When omitted: `fps=24`, resolution `1280x720`, lighting `default_studio`, environment `simple_ground`, format `3d`.