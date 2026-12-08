from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()


def _env_bool(key: str, default: bool = False) -> bool:
    val = os.environ.get(key, "").strip().lower()
    if not val:
        return default
    return val in ("1", "true", "yes", "on")


@dataclass(frozen=True)
class Settings:
    blender_exe: str | None
    ollama_url: str
    ollama_model: str
    ollama_enabled: bool
    default_render_engine: str
    default_resolution_x: int
    default_resolution_y: int
    default_fps: int
    assets_root: Path
    projects_root: Path
    output_root: Path

    @staticmethod
    def load() -> Settings:
        return Settings(
            blender_exe=os.environ.get("STORYSCENE_BLENDER_EXE") or None,
            ollama_url=os.environ.get("STORYSCENE_OLLAMA_URL", "http://localhost:11434"),
            ollama_model=os.environ.get("STORYSCENE_OLLAMA_MODEL", "qwen2.5:latest"),
            ollama_enabled=_env_bool("STORYSCENE_OLLAMA_ENABLED", False),
            default_render_engine=os.environ.get(
                "STORYSCENE_DEFAULT_RENDER_ENGINE", "BLENDER_EEVEE_NEXT"
            ),
            default_resolution_x=int(os.environ.get("STORYSCENE_DEFAULT_RESOLUTION_X", "1280")),
            default_resolution_y=int(os.environ.get("STORYSCENE_DEFAULT_RESOLUTION_Y", "720")),
            default_fps=int(os.environ.get("STORYSCENE_DEFAULT_FPS", "24")),
            assets_root=Path(os.environ.get("STORYSCENE_ASSETS_ROOT", "assets")),
            projects_root=Path(os.environ.get("STORYSCENE_PROJECTS_ROOT", "projects")),
            output_root=Path(os.environ.get("STORYSCENE_OUTPUT_ROOT", "output")),
        )


def get_settings() -> Settings:
    return Settings.load()