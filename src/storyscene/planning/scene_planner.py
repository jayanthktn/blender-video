from __future__ import annotations

import re
from pathlib import Path

from storyscene.brief.brief_models import ParsedBrief
from storyscene.brief.reference_resolver import resolve_brief_project_id
from storyscene.config import Settings
from storyscene.exceptions import ValidationError
from storyscene.planning.defaults import infer_environment_preset, infer_lighting_preset
from storyscene.schemas.scene import (
    ActionSpec,
    CameraShot,
    CameraSpec,
    CharacterInstance,
    EnvironmentSpec,
    LightingSpec,
    ManifestMetadata,
    Resolution,
    SceneFormat,
    SceneManifest,
)
from storyscene.assets.character_registry import CharacterRegistry


def brief_to_manifest(
    brief: ParsedBrief,
    brief_path: Path,
    settings: Settings,
    registry: CharacterRegistry | None = None,
) -> SceneManifest:
    if brief.scene_format not in ("3d", "2d"):
        raise ValidationError(f"Unsupported format: {brief.scene_format}")
    scene_id = brief_path.stem
    project_id = resolve_brief_project_id(brief_path)
    registry = registry or CharacterRegistry(settings)
    positions: dict[str, list[float]] = {}
    characters: list[CharacterInstance] = []
    for i, (cid, _notes) in enumerate(brief.characters):
        x = -3.0 + i * 3.0
        positions[cid] = [x, 0.0, 0.0]

    for i, (cid, _notes) in enumerate(brief.characters):
        meta = registry.get(cid)
        model_path = None
        if meta and meta.model_blend_path:
            model_path = meta.model_blend_path
        instance_id = f"{scene_id}_{cid}"
        actions = _actions_for_character(
            brief, cid, brief.duration_seconds, positions
        )
        characters.append(
            CharacterInstance(
                character_id=cid,
                instance_id=instance_id,
                position=positions[cid],
                model_blend_path=model_path,
                actions=actions,
            )
        )
    env_preset = infer_environment_preset(brief.environment_text)
    light_preset = infer_lighting_preset(brief.lighting_text or brief.environment_text)
    shots = _camera_from_text(brief.camera_text, brief.duration_seconds)
    return SceneManifest(
        scene_id=scene_id,
        project_id=project_id,
        title=brief.title,
        format=SceneFormat.THREE_D if brief.scene_format == "3d" else SceneFormat.TWO_D,
        duration_seconds=brief.duration_seconds,
        fps=settings.default_fps,
        resolution=Resolution(
            width=settings.default_resolution_x,
            height=settings.default_resolution_y,
        ),
        environment=EnvironmentSpec(preset=env_preset),
        lighting=LightingSpec(preset=light_preset),
        characters=characters,
        camera=CameraSpec(shots=shots),
        metadata=ManifestMetadata(source_brief=str(brief_path)),
    )


def _actions_for_character(
    brief: ParsedBrief,
    character_id: str,
    duration: float,
    positions: dict[str, list[float]],
) -> list[ActionSpec]:
    actions: list[ActionSpec] = []
    aid = 0
    for raw in brief.actions_raw:
        if not raw.lower().startswith(character_id):
            continue
        aid += 1
        lower = raw.lower()
        atype = "idle"
        if "walk" in lower:
            atype = "walk"
        elif "turn" in lower:
            atype = "turn"
        elif "stop" in lower:
            atype = "stop"
        end = min(duration, 5.0)
        target = _walk_target_from_text(lower, character_id, positions)
        actions.append(
            ActionSpec(
                action_id=f"{character_id}_action_{aid:03d}",
                type=atype,
                start_seconds=0,
                end_seconds=end,
                target=target,
            )
        )
    if not actions:
        actions.append(
            ActionSpec(
                action_id=f"{character_id}_action_001",
                type="idle",
                start_seconds=0,
                end_seconds=min(2.0, duration),
            )
        )
    return actions


def _walk_target_from_text(
    lower: str, character_id: str, positions: dict[str, list[float]]
) -> list[float] | None:
    if "toward" not in lower and "towards" not in lower:
        return None
    for cid, pos in positions.items():
        if cid == character_id:
            continue
        if cid in lower and "walk" in lower:
            return list(pos)
    return None


def _camera_from_text(text: str, duration: float) -> list[CameraShot]:
    if not text.strip():
        return [
            CameraShot(shot_id="shot_001", label="wide", start_seconds=0, end_seconds=duration)
        ]
    labels = re.findall(r"\b(wide|medium|close-up|close)\b", text.lower())
    if not labels:
        labels = ["wide"]
    shots: list[CameraShot] = []
    seg = duration / len(labels)
    for i, lab in enumerate(labels):
        label = "close" if "close" in lab else lab
        shots.append(
            CameraShot(
                shot_id=f"shot_{i + 1:03d}",
                label=label,
                start_seconds=i * seg,
                end_seconds=(i + 1) * seg if i < len(labels) - 1 else duration,
            )
        )
    return shots