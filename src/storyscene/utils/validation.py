from __future__ import annotations

from pathlib import Path

from storyscene.exceptions import AssetError


def resolve_under_root(path: Path, root: Path) -> Path:
    """Resolve path and ensure it stays under root."""
    root_resolved = root.resolve()
    try:
        resolved = path.resolve()
    except OSError as e:
        raise AssetError(f"Cannot resolve path: {path}") from e
    if resolved == root_resolved:
        return resolved
    try:
        resolved.relative_to(root_resolved)
    except ValueError as e:
        raise AssetError(f"Path escapes allowed root: {path}") from e
    return resolved


def normalize_brief_path(brief: Path, workspace: Path | None = None) -> Path:
    base = workspace or Path.cwd()
    p = brief if brief.is_absolute() else (base / brief)
    return p.resolve()