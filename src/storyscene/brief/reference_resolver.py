from __future__ import annotations

from pathlib import Path

from storyscene.config import Settings
from storyscene.utils.validation import resolve_under_root


def resolve_brief_project_id(brief_path: Path) -> str:
    """Infer project_id from path: .../projects/<project_id>/.../scene.md"""
    parts = brief_path.resolve().parts
    if "projects" in parts:
        idx = parts.index("projects")
        if idx + 1 < len(parts):
            return parts[idx + 1]
    if "examples" in parts:
        idx = parts.index("examples")
        if idx + 1 < len(parts):
            return parts[idx + 1]
    return brief_path.parent.name or "default"


def scene_output_dir(settings: Settings, project_id: str, scene_id: str) -> Path:
    return settings.output_root.resolve() / project_id / scene_id