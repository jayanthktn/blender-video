# Scene manifest schema (v1.0)

JSON contract between planning and Blender build. Validated with Pydantic models in `storyscene.schemas.scene`.

## Top-level fields

| Field | Type | Notes |
|-------|------|-------|
| `schema_version` | string | `"1.0"` |
| `scene_id` | string | Brief stem |
| `project_id` | string | Parent project folder name |
| `title` | string | |
| `format` | enum | `3d` \| `2d` |
| `duration_seconds` | float | > 0 |
| `fps` | int | default 24 |
| `resolution` | object | `width`, `height` |
| `environment` | object | `preset`, optional `reference_images` |
| `characters` | array | placements and actions |
| `camera` | object | `shots[]` |
| `lighting` | object | `preset` |
| `metadata` | object | `source_brief`, hashes |

## Character instance

```json
{
  "character_id": "char_001",
  "instance_id": "scene_001_char_001",
  "position": [-3.0, 0.0, 0.0],
  "rotation_euler": [0, 0, 0],
  "model_blend_path": "optional relative to assets",
  "actions": []
}
```

## Supported action types (MVP)

`idle`, `walk`, `turn`, `stop` — must fit within `duration_seconds`.

## Validation rules

- Character IDs must exist in registry when `model_blend_path` is required.
- Paths resolved only under configured project/asset roots.
- No executable code in string fields.