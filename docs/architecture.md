# StoryScene AI — Architecture (MVP)

## Overview

Local-first CLI that turns Markdown scene briefs into versioned Blender `.blend` files. Host Python never imports `bpy`; Blender runs as a subprocess with generated scripts.

## Canonical CLI (v1)

| Command | Purpose |
|---------|---------|
| `storyscene doctor` | Environment and Blender checks |
| `storyscene init <project-name>` | Create project scaffold |
| `storyscene character add <id> --photo <path>` | Register character reference |
| `storyscene character list` | List registered characters |
| `storyscene scene plan <brief-md-path>` | Brief → draft manifest (optional AI) |
| `storyscene scene generate <brief-md-path>` | Manifest → Blender → artifacts |
| `storyscene scene refine <brief-md-path> --instructions <md>` | New version from refinements |
| `storyscene scene open <brief-md-path>` | Open latest successful `.blend` |
| `storyscene scene validate <manifest-json-path>` | Validate manifest JSON |
| `storyscene render <brief-md-path> [--quality preview\|final] [--version vNNN]` | Render MP4 from latest or chosen `.blend` |

Legacy aliases (`storyscene generate`, `scene-id` open) are not supported in MVP.

## Identity

- **Primary locator:** canonical path to the scene brief Markdown file.
- **Derived:** `project_id` from project folder/metadata, `scene_id` from brief filename stem, `version` as `v001`, `v002`, ...

## Output layout

```text
output/<project_id>/<scene_id>/latest.json
output/<project_id>/<scene_id>/versions/vNNN/scene.blend
output/<project_id>/<scene_id>/versions/vNNN/manifest.json
output/<project_id>/<scene_id>/versions/vNNN/build_scene.py
output/<project_id>/<scene_id>/versions/vNNN/preview.png
output/<project_id>/<scene_id>/versions/vNNN/blender.log
output/<project_id>/<scene_id>/versions/vNNN/generation.json
output/<project_id>/<scene_id>/versions/vNNN/preview.mp4
output/<project_id>/<scene_id>/versions/vNNN/final.mp4
output/<project_id>/<scene_id>/versions/vNNN/render.log
output/<project_id>/<scene_id>/versions/vNNN/render.json
```

## Process boundary

1. Host loads/validates manifest, resolves assets, renders `build_scene.py` via Jinja2.
2. `subprocess` invokes `blender --background --python build_scene.py -- --manifest ... --output ...`
3. Logs captured; exit code and artifacts verified; `latest.json` updated on success only.

## Collections in Blender

`SCENE_ROOT` with `GENERATED_*` collections and `USER_CONTENT` (never deleted on regenerate).