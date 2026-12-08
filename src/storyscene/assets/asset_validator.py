from pathlib import Path

from storyscene.exceptions import AssetError


def require_file(path: Path, label: str) -> Path:
    if not path.is_file():
        raise AssetError(f"{label} not found: {path}")
    return path