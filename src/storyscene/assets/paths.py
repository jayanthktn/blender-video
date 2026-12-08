from __future__ import annotations

from pathlib import Path

from storyscene.config import Settings


def characters_metadata_dir(settings: Settings) -> Path:
    return settings.assets_root / "characters" / "metadata"


def characters_references_dir(settings: Settings) -> Path:
    return settings.assets_root / "characters" / "references"