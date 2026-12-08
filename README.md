# StoryScene AI

Local Python CLI that generates versioned, editable Blender scenes from Markdown briefs.

## Quick start

```bash
poetry install
cp .env.example .env
# Set STORYSCENE_BLENDER_EXE in .env
poetry run storyscene doctor
poetry run storyscene init demo
poetry run storyscene scene generate examples/minimal_scene/scene_001.md
poetry run storyscene render examples/minimal_scene/scene_001.md --quality preview
poetry run storyscene scene open examples/minimal_scene/scene_001.md
```

Refine (optional):

```bash
poetry run storyscene scene refine examples/minimal_scene/scene_001.md \
  --instructions examples/minimal_scene/scene_001_refinement.md
poetry run storyscene render examples/minimal_scene/scene_001.md --quality preview
```

## Documentation

- [Architecture](docs/architecture.md)
- [Scene brief format](docs/scene_brief_format.md)
- [Manifest schema](docs/scene_manifest_schema.md)
- [Blender setup](docs/blender_setup.md)

## MVP scope

3D generation with deterministic manifest, character registry, versioning, optional Ollama planning. No web UI.