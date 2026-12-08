from __future__ import annotations

from pathlib import Path

from storyscene.ai.ollama_provider import OllamaPlannerProvider
from storyscene.brief.brief_models import ParsedBrief
from storyscene.brief.reference_resolver import resolve_brief_project_id
from storyscene.config import Settings
from pydantic import ValidationError

from storyscene.exceptions import StorySceneError
from storyscene.planning.scene_planner import brief_to_manifest
from storyscene.schemas.scene import SceneManifest


SCHEMA_HINT = """
Required: schema_version, scene_id, project_id, title, format, duration_seconds,
fps, resolution{width,height}, environment{preset}, lighting{preset}, characters[], camera{shots[]}.
"""


def plan_scene_manifest(
    brief: ParsedBrief,
    brief_path: Path,
    settings: Settings,
) -> SceneManifest:
    if not settings.ollama_enabled:
        return brief_to_manifest(brief, brief_path, settings)

    provider = OllamaPlannerProvider(settings)
    try:
        raw = provider.plan_scene(brief, SCHEMA_HINT)
        raw.setdefault("scene_id", brief_path.stem)
        raw.setdefault("project_id", resolve_brief_project_id(brief_path))
        return SceneManifest.model_validate(raw)
    except (StorySceneError, ValidationError):
        repaired = _repair_attempt(brief, brief_path, settings, provider)
        if repaired:
            return repaired
        raise StorySceneError(
            "AI planning failed; use deterministic plan or fix Ollama. "
            "Run without STORYSCENE_OLLAMA_ENABLED or use scene plan fallback."
        )


def _repair_attempt(
    brief: ParsedBrief,
    brief_path: Path,
    settings: Settings,
    provider: OllamaPlannerProvider,
) -> SceneManifest | None:
    try:
        base = brief_to_manifest(brief, brief_path, settings)
        prompt_brief = ParsedBrief(
            title=brief.title,
            scene_format=brief.scene_format,
            duration_seconds=brief.duration_seconds,
            environment_text=brief.environment_text,
            characters=brief.characters,
            actions_raw=brief.actions_raw,
            camera_text=brief.camera_text,
        )
        raw = provider.plan_scene(
            prompt_brief,
            SCHEMA_HINT + "\nFix to satisfy pydantic validation; keep scene_id and project_id.\n",
        )
        raw["scene_id"] = base.scene_id
        raw["project_id"] = base.project_id
        return SceneManifest.model_validate(raw)
    except Exception:
        return None


def plan_with_fallback(brief: ParsedBrief, brief_path: Path, settings: Settings) -> SceneManifest:
    try:
        if settings.ollama_enabled:
            return plan_scene_manifest(brief, brief_path, settings)
    except StorySceneError:
        pass
    return brief_to_manifest(brief, brief_path, settings)