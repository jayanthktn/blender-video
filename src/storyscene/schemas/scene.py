from __future__ import annotations

from enum import Enum
from pydantic import BaseModel, Field, field_validator, model_validator


class SceneFormat(str, Enum):
    THREE_D = "3d"
    TWO_D = "2d"


SUPPORTED_ACTIONS = frozenset({"idle", "walk", "turn", "stop", "run", "point", "wave"})


class Resolution(BaseModel):
    width: int = Field(ge=64, le=7680)
    height: int = Field(ge=64, le=4320)


class EnvironmentSpec(BaseModel):
    preset: str = "simple_ground"
    reference_images: list[str] = Field(default_factory=list)


class LightingSpec(BaseModel):
    preset: str = "default_studio"


class ActionSpec(BaseModel):
    action_id: str
    type: str
    start_seconds: float = Field(ge=0)
    end_seconds: float = Field(gt=0)
    target: list[float] | None = None

    @field_validator("type")
    @classmethod
    def action_type_supported(cls, v: str) -> str:
        if v not in SUPPORTED_ACTIONS:
            raise ValueError(f"Unsupported action type: {v}")
        return v

    @model_validator(mode="after")
    def time_order(self) -> ActionSpec:
        if self.start_seconds >= self.end_seconds:
            raise ValueError("start_seconds must be less than end_seconds")
        return self


class CharacterInstance(BaseModel):
    character_id: str
    instance_id: str
    position: list[float] = Field(default_factory=lambda: [0.0, 0.0, 0.0])
    rotation_euler: list[float] = Field(default_factory=lambda: [0.0, 0.0, 0.0])
    model_blend_path: str | None = None
    actions: list[ActionSpec] = Field(default_factory=list)

    @field_validator("position", "rotation_euler")
    @classmethod
    def length3(cls, v: list[float]) -> list[float]:
        if len(v) != 3:
            raise ValueError("Expected 3 floats")
        return v


class CameraShot(BaseModel):
    shot_id: str
    label: str = "wide"
    start_seconds: float = 0
    end_seconds: float | None = None


class CameraSpec(BaseModel):
    shots: list[CameraShot] = Field(default_factory=list)


class DialogueCue(BaseModel):
    character_id: str
    text: str
    start_seconds: float = 0


class AudioSpec(BaseModel):
    dialogue: list[DialogueCue] = Field(default_factory=list)


class ManifestMetadata(BaseModel):
    created_by: str = "storyscene-ai"
    source_brief: str = ""
    brief_hash: str | None = None


class SceneManifest(BaseModel):
    schema_version: str = "1.0"
    scene_id: str
    project_id: str
    title: str
    format: SceneFormat = SceneFormat.THREE_D
    duration_seconds: float = Field(gt=0)
    fps: int = Field(default=24, ge=1, le=120)
    resolution: Resolution = Field(default_factory=lambda: Resolution(width=1280, height=720))
    environment: EnvironmentSpec = Field(default_factory=EnvironmentSpec)
    lighting: LightingSpec = Field(default_factory=LightingSpec)
    characters: list[CharacterInstance] = Field(default_factory=list)
    camera: CameraSpec = Field(default_factory=CameraSpec)
    audio: AudioSpec = Field(default_factory=AudioSpec)
    metadata: ManifestMetadata = Field(default_factory=ManifestMetadata)

    @model_validator(mode="after")
    def actions_within_duration(self) -> SceneManifest:
        for ch in self.characters:
            for act in ch.actions:
                if act.end_seconds > self.duration_seconds:
                    raise ValueError(
                        f"Action {act.action_id} ends after scene duration"
                    )
        return self