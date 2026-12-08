from __future__ import annotations

import os
import shutil
from pathlib import Path

from storyscene.config import Settings
from storyscene.exceptions import ConfigError


def discover_blender_exe(settings: Settings) -> Path:
    if settings.blender_exe:
        path = Path(settings.blender_exe)
        if path.is_file():
            return path
        raise ConfigError(
            f"STORYSCENE_BLENDER_EXE is set but not found: {path}\n"
            "See docs/blender_setup.md"
        )

    found = shutil.which("blender")
    if found:
        return Path(found)

    for candidate in _windows_default_paths():
        if candidate.is_file():
            return candidate

    raise ConfigError(
        "Blender executable not found. Set STORYSCENE_BLENDER_EXE in .env "
        "(see docs/blender_setup.md)."
    )


def _windows_default_paths() -> list[Path]:
    if os.name != "nt":
        return []
    paths: list[Path] = []
    pf = os.environ.get("ProgramFiles", r"C:\Program Files")
    for version in ("Blender 4.2", "Blender 4.3", "Blender 4.4"):
        paths.append(Path(pf) / "Blender Foundation" / version / "blender.exe")
    return paths